"""Testes de integração para UI de Bugs."""

import pytest
from app import db
from app.models import Project, Bug, BugSeverity, BugStatus


@pytest.fixture
def project(app):
    with app.app_context():
        p = Project(name="Projeto Teste", description="Descrição")
        db.session.add(p)
        db.session.commit()
        return db.session.get(Project, p.id)


@pytest.fixture
def project_with_bugs(app, project):
    with app.app_context():
        bug1 = Bug(
            project_id=project.id,
            title="Bug 1",
            description="Descrição do bug 1",
            severity=BugSeverity.HIGH,
            status=BugStatus.OPEN,
        )
        bug2 = Bug(
            project_id=project.id,
            title="Bug 2",
            description="Descrição do bug 2",
            severity=BugSeverity.LOW,
            status=BugStatus.RESOLVED,
        )
        db.session.add_all([bug1, bug2])
        db.session.commit()
        return [db.session.get(Bug, b.id) for b in [bug1, bug2]]


class TestBugList:
    def test_list_bugs_empty(self, client, project):
        resp = client.get(f"/projects/{project.id}/bugs/")
        assert resp.status_code == 200
        assert b"Nenhum bug cadastrado" in resp.data

    def test_list_bugs_with_items(self, client, project_with_bugs):
        p_id = project_with_bugs[0].project_id
        resp = client.get(f"/projects/{p_id}/bugs/")
        assert resp.status_code == 200
        assert b"Bug 1" in resp.data
        assert b"Bug 2" in resp.data
        assert b"HIGH" in resp.data
        assert b"LOW" in resp.data

    def test_list_bugs_wrong_project_404(self, client, project):
        resp = client.get("/projects/9999/bugs/")
        assert resp.status_code == 404


class TestBugCreate:
    def test_create_bug_get(self, client, project):
        resp = client.get(f"/projects/{project.id}/bugs/novo")
        assert resp.status_code == 200
        assert b"Criar Bug" in resp.data

    def test_create_bug_post_valid(self, client, project):
        data = {
            "csrf_token": "valid",
            "title": "Novo Bug",
            "description": "Descrição do novo bug",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"Bug criado com sucesso" in resp.data
        assert b"Novo Bug" in resp.data

    def test_create_bug_post_invalid_title_empty(self, client, project):
        data = {
            "csrf_token": "valid",
            "title": "",
            "description": "Descrição",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 200
        assert b"obrigat" in resp.data.lower()

    def test_create_bug_post_invalid_severity(self, client, project):
        data = {
            "csrf_token": "valid",
            "title": "Bug",
            "description": "Desc",
            "severity": "invalid",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 200
        assert b"Not a valid choice." in resp.data

    def test_create_bug_post_invalid_status(self, client, project):
        data = {
            "csrf_token": "valid",
            "title": "Bug",
            "description": "Desc",
            "severity": "high",
            "status": "invalid",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 200
        assert b"Not a valid choice." in resp.data

    def test_create_bug_post_description_too_long(self, client, project):
        long_desc = "x" * 65536
        data = {
            "csrf_token": "valid",
            "title": "Bug com descricao longa",
            "description": long_desc,
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"exceder" in resp.data.lower() or b"longa" in resp.data.lower()

    def test_create_bug_post_csrf_missing_400(self, client, project):
        data = {
            "title": "Bug",
            "description": "Desc",
            "severity": "high",
            "status": "open",
        }
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 400

    def test_create_bug_post_csrf_invalid_400(self, client, project):
        data = {
            "csrf_token": "invalid",
            "title": "Bug",
            "description": "Desc",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 400


class TestBugDetail:
    def test_detail_bug_ok(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        resp = client.get(f"/projects/{bug.project_id}/bugs/{bug.id}")
        assert resp.status_code == 200
        assert bug.title.encode() in resp.data
        assert bug.severity.name.encode() in resp.data

    def test_detail_bug_not_found_404(self, client, project):
        resp = client.get(f"/projects/{project.id}/bugs/9999")
        assert resp.status_code == 404

    def test_detail_bug_wrong_project_404(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        resp = client.get(f"/projects/9999/bugs/{bug.id}")
        assert resp.status_code == 404


class TestBugEdit:
    def test_edit_bug_get(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        resp = client.get(f"/projects/{bug.project_id}/bugs/{bug.id}/editar")
        assert resp.status_code == 200
        assert bug.title.encode() in resp.data

    def test_edit_bug_post_valid(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        data = {
            "csrf_token": "valid",
            "title": "Bug Atualizado",
            "description": "Nova descrição",
            "severity": "critical",
            "status": "in_progress",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"Bug atualizado com sucesso" in resp.data
        assert b"Bug Atualizado" in resp.data

    def test_edit_bug_post_invalid_title_too_long(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        long_title = "x" * 201
        data = {
            "csrf_token": "valid",
            "title": long_title,
            "description": "Desc",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data)
        assert resp.status_code == 200
        assert b"exceder" in resp.data.lower()

    def test_edit_bug_post_invalid_severity(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        data = {
            "csrf_token": "valid",
            "title": "Bug",
            "description": "Desc",
            "severity": "invalid_severity",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data)
        assert resp.status_code == 200
        assert b"Not a valid choice." in resp.data

    def test_edit_bug_post_description_empty_string_normalized(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        data = {
            "csrf_token": "valid",
            "title": bug.title,
            "description": "",
            "severity": bug.severity.value,
            "status": bug.status.value,
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"Bug atualizado com sucesso" in resp.data

        # Reconsulta e verifica que description foi normalizado para None
        with client.application.app_context():
            reloaded = db.session.get(Bug, bug.id)
            assert reloaded.description is None

    def test_edit_bug_post_bugvalidationerror_rollback(self, client, project_with_bugs, monkeypatch):
        bug = project_with_bugs[0]
        original_title = bug.title
        long_desc = "x" * 65536
        data = {
            "csrf_token": "valid",
            "title": "Título Válido Novo",
            "description": long_desc,
            "severity": bug.severity.value,
            "status": bug.status.value,
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"

        # Wrapper para contar chamadas de rollback
        rollback_count = {"count": 0}
        original_rollback = db.session.rollback

        def counting_rollback():
            rollback_count["count"] += 1
            original_rollback()

        monkeypatch.setattr(db.session, "rollback", counting_rollback)

        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"exceder" in resp.data.lower() or b"longa" in resp.data.lower()
        assert rollback_count["count"] == 1

        # Reconsulta com sessão nova e verifica rollback real
        with client.application.app_context():
            db.session.remove()
            reloaded = db.session.get(Bug, bug.id)
            assert reloaded.title == original_title, "Rollback falhou: título foi alterado"


class TestCSRF:
    def test_csrf_missing_create_400(self, client, project):
        data = {"title": "Bug", "description": "D", "severity": "high", "status": "open"}
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 400

    def test_csrf_invalid_create_400(self, client, project):
        data = {"csrf_token": "wrong", "title": "Bug", "description": "D", "severity": "high", "status": "open"}
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data)
        assert resp.status_code == 400

    def test_csrf_missing_edit_400(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        data = {"title": "Bug", "description": "D", "severity": "high", "status": "open"}
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data)
        assert resp.status_code == 400

    def test_csrf_invalid_edit_400(self, client, project_with_bugs):
        bug = project_with_bugs[0]
        data = {"csrf_token": "wrong", "title": "Bug", "description": "D", "severity": "high", "status": "open"}
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data)
        assert resp.status_code == 400


class TestIntegrityError:
    def test_integrity_error_on_create_rollback_flash(self, client, project, monkeypatch):
        # Simula IntegrityError no create_bug
        import app.web.routes.bugs as bugs_module

        def failing_create(*args, **kwargs):
            from sqlalchemy.exc import IntegrityError
            raise IntegrityError("mock", "mock", "mock")

        monkeypatch.setattr(bugs_module, "create_bug", failing_create)

        data = {
            "csrf_token": "valid",
            "title": "Bug",
            "description": "D",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{project.id}/bugs/novo", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"Erro ao salvar bug" in resp.data

    def test_integrity_error_on_edit_rollback_flash(self, client, project_with_bugs, monkeypatch):
        bug = project_with_bugs[0]
        import app.web.routes.bugs as bugs_module

        def failing_update(*args, **kwargs):
            from sqlalchemy.exc import IntegrityError
            raise IntegrityError("mock", "mock", "mock")

        monkeypatch.setattr(bugs_module, "update_bug", failing_update)

        data = {
            "csrf_token": "valid",
            "title": "Bug",
            "description": "D",
            "severity": "high",
            "status": "open",
        }
        with client.session_transaction() as sess:
            sess["csrf_token"] = "valid"
        resp = client.post(f"/projects/{bug.project_id}/bugs/{bug.id}/editar", data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b"Erro ao atualizar bug" in resp.data