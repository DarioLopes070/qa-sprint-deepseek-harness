"""Testes de integração para UI de Casos de Teste."""

import pytest
from sqlalchemy.exc import IntegrityError
from unittest.mock import patch

from app.services import (
    create_project,
    create_test_case,
    create_test_run,
    get_test_case,
    list_test_cases,
    TestCaseDeletionError,
)
from app.models import TestRunStatus


def _get_csrf_token(client):
    """Extrai token CSRF da sessão do cliente de teste, criando se necessário."""
    with client.session_transaction() as sess:
        if "csrf_token" not in sess:
            import secrets
            sess["csrf_token"] = secrets.token_urlsafe(32)
        return sess["csrf_token"]


class TestTestCaseList:
    """Testes da listagem de casos de teste."""

    def test_list_test_cases_empty(self, client, db):
        """GET /projects/<id>/test-cases/ vazio retorna 200."""
        project = create_project("Projeto Vazio")
        response = client.get(f"/projects/{project.id}/test-cases/")
        assert response.status_code == 200
        assert b"Nenhum caso de teste cadastrado" in response.data

    def test_list_test_cases_with_data(self, client, db):
        """GET /projects/<id>/test-cases/ com casos lista todos."""
        project = create_project("Projeto Com Casos")
        create_test_case(project.id, "Caso A", "Passos A", "Resultado A")
        create_test_case(project.id, "Caso B", "Passos B", "Resultado B")

        response = client.get(f"/projects/{project.id}/test-cases/")
        assert response.status_code == 200
        assert b"Caso A" in response.data
        assert b"Caso B" in response.data
        assert b"Passos A" in response.data
        assert b"Passos B" in response.data


class TestTestCaseCreate:
    """Testes de criação de caso de teste."""

    def test_create_test_case_valid(self, client, db):
        """POST válido cria caso e redireciona para detalhe."""
        project = create_project("Projeto Criacao")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={
                "title": "Caso Válido",
                "steps": "Passos do caso",
                "expected_result": "Resultado esperado",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Caso V\xc3\xa1lido" in response.data
        assert b"Passos do caso" in response.data
        assert b"Resultado esperado" in response.data

    def test_create_test_case_invalid_title_empty(self, client, db):
        """Título vazio retorna erro."""
        project = create_project("Projeto Title Empty")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "", "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_create_test_case_invalid_title_too_long(self, client, db):
        """Título >200 retorna erro."""
        project = create_project("Projeto Title Long")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "A" * 201, "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"200" in response.data

    def test_create_test_case_invalid_steps_empty(self, client, db):
        """Passos vazios retornam erro."""
        project = create_project("Projeto Steps Empty")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "Caso", "steps": "", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_create_test_case_invalid_expected_result_empty(self, client, db):
        """Resultado esperado vazio retorna erro."""
        project = create_project("Projeto Expected Empty")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "Caso", "steps": "Passos", "expected_result": "", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_create_test_case_project_not_found(self, client, db):
        """POST em projeto inexistente retorna 404."""
        csrf = _get_csrf_token(client)
        response = client.post(
            "/projects/999/test-cases/novo",
            data={"title": "Caso", "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404


class TestTestCaseDetail:
    """Testes de detalhe de caso de teste."""

    def test_detail_test_case_exists(self, client, db):
        """GET caso existente retorna 200."""
        project = create_project("Projeto Detail")
        tc = create_test_case(project.id, "Caso Detail", "Passos", "Resultado")
        response = client.get(f"/projects/{project.id}/test-cases/{tc.id}")
        assert response.status_code == 200
        assert b"Caso Detail" in response.data
        assert b"Passos" in response.data
        assert b"Resultado" in response.data

    def test_detail_test_case_not_found(self, client, db):
        """GET caso inexistente retorna 404."""
        project = create_project("Projeto Detail 404")
        response = client.get(f"/projects/{project.id}/test-cases/999")
        assert response.status_code == 404

    def test_detail_test_case_wrong_project(self, client, db):
        """GET caso de outro projeto retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        response = client.get(f"/projects/{project2.id}/test-cases/{tc.id}")
        assert response.status_code == 404


class TestTestCaseEdit:
    """Testes de edição de caso de teste."""

    def test_edit_test_case_valid(self, client, db):
        """POST edição válida atualiza e redireciona."""
        project = create_project("Projeto Edit")
        tc = create_test_case(project.id, "Original", "Passos Orig", "Resultado Orig")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/editar",
            data={
                "title": "Atualizado",
                "steps": "Novos Passos",
                "expected_result": "Novo Resultado",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Atualizado" in response.data
        assert b"Novos Passos" in response.data
        assert b"Novo Resultado" in response.data

    def test_edit_test_case_invalid_title_empty(self, client, db):
        """Título vazio na edição retorna erro."""
        project = create_project("Projeto Edit Empty")
        tc = create_test_case(project.id, "Original", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/editar",
            data={"title": "", "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_edit_test_case_invalid_title_too_long(self, client, db):
        """Título >200 na edição retorna erro."""
        project = create_project("Projeto Edit Long")
        tc = create_test_case(project.id, "Original", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/editar",
            data={"title": "A" * 201, "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"200" in response.data

    def test_edit_test_case_not_found(self, client, db):
        """POST edição de caso inexistente retorna 404."""
        project = create_project("Projeto Edit 404")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/999/editar",
            data={"title": "Caso", "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_edit_test_case_wrong_project(self, client, db):
        """POST edição de caso de outro projeto retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project2.id}/test-cases/{tc.id}/editar",
            data={"title": "Caso", "steps": "Passos", "expected_result": "Resultado", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404


class TestTestCaseDelete:
    """Testes de exclusão de caso de teste."""

    def test_delete_test_case_success(self, client, db):
        """POST excluir sem dependências exclui e redireciona."""
        project = create_project("Projeto Delete")
        tc = create_test_case(project.id, "Caso Delete", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/excluir",
            data={"csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"exclu\xc3\xaddo com sucesso" in response.data
        assert get_test_case(tc.id) is None

    def test_delete_test_case_blocked_by_test_runs(self, client, db):
        """POST excluir com execuções bloqueia e redireciona para detail com flash danger."""
        project = create_project("Projeto Bloqueado")
        tc = create_test_case(project.id, "Caso Com Runs", "Passos", "Resultado")
        create_test_run(tc.id, TestRunStatus.PASSED)
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/excluir",
            data={"csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"execu\xc3\xa7\xc3\xb5es associadas" in response.data
        assert b"Caso Com Runs" in response.data
        # Caso ainda existe
        assert get_test_case(tc.id) is not None

    def test_delete_test_case_not_found(self, client, db):
        """POST excluir caso inexistente retorna 404."""
        project = create_project("Projeto Delete 404")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/999/excluir",
            data={"csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_delete_test_case_wrong_project(self, client, db):
        """POST excluir caso de outro projeto retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project2.id}/test-cases/{tc.id}/excluir",
            data={"csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_delete_blocked_returns_302_with_danger_flash(self, client, db):
        """Exclusão bloqueada retorna 302 sem follow_redirects e flash danger."""
        project = create_project("Projeto 302")
        tc = create_test_case(project.id, "Caso 302", "Passos", "Resultado")
        create_test_run(tc.id, TestRunStatus.PASSED)
        csrf = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/excluir",
            data={"csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 302
        assert response.location.endswith(f"/projects/{project.id}/test-cases/{tc.id}")

        with client.session_transaction() as sess:
            flashes = sess.get("_flashes", [])
            assert any(cat == "danger" for cat, _ in flashes)


class TestCSRF:
    """Testes de proteção CSRF."""

    def test_csrf_missing_returns_400(self, client, db):
        """POST sem token CSRF retorna 400."""
        project = create_project("Projeto CSRF")
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "Caso", "steps": "Passos", "expected_result": "Resultado"},
            follow_redirects=False,
        )
        assert response.status_code == 400

    def test_csrf_invalid_returns_400(self, client, db):
        """POST com token CSRF inválido retorna 400."""
        project = create_project("Projeto CSRF Inv")
        response = client.post(
            f"/projects/{project.id}/test-cases/novo",
            data={"title": "Caso", "steps": "Passos", "expected_result": "Resultado", "csrf_token": "invalido"},
            follow_redirects=False,
        )
        assert response.status_code == 400


class TestIntegrityErrorGeneric:
    """Testes de IntegrityError genérico nas rotas."""

    def test_create_integrity_error_generic(self, client, db):
        """IntegrityError genérico em create_test_case mostra erro e faz rollback.
        
        Prova a chamada de rollback, não a recuperação real da sessão.
        """
        project = create_project("Projeto IE Create")
        csrf = _get_csrf_token(client)
        
        with patch("app.web.routes.test_cases.create_test_case", 
                   side_effect=IntegrityError("x", {}, Exception("x"))):
            with patch("app.web.routes.test_cases.db") as mock_db:
                resp = client.post(
                    f"/projects/{project.id}/test-cases/novo",
                    data={"title": "TC", "steps": "s", "expected_result": "r", "csrf_token": csrf},
                    follow_redirects=True,
                )
        
        assert resp.status_code == 200
        assert b"Erro ao criar caso de teste" in resp.data
        mock_db.session.rollback.assert_called_once()
        # Prova a chamada de rollback, não a recuperação real da sessão.

    def test_edit_integrity_error_generic(self, client, db):
        """IntegrityError genérico em update_test_case mostra erro e faz rollback.
        
        Prova a chamada de rollback, não a recuperação real da sessão.
        """
        project = create_project("Projeto IE Edit")
        tc = create_test_case(project.id, "Original", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        
        with patch("app.web.routes.test_cases.update_test_case", 
                   side_effect=IntegrityError("x", {}, Exception("x"))):
            with patch("app.web.routes.test_cases.db") as mock_db:
                resp = client.post(
                    f"/projects/{project.id}/test-cases/{tc.id}/editar",
                    data={"title": "TC", "steps": "s", "expected_result": "r", "csrf_token": csrf},
                    follow_redirects=True,
                )
        
        assert resp.status_code == 200
        assert b"Erro ao atualizar caso de teste" in resp.data
        mock_db.session.rollback.assert_called_once()
        # Prova a chamada de rollback, não a recuperação real da sessão.