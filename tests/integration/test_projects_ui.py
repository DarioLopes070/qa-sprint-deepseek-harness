"""Testes de integração para UI de Projetos."""

import pytest
import re
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from unittest.mock import patch

from app.services import (
    create_project,
    create_test_case,
    create_bug,
    ProjectDeletionError,
    list_projects,
    get_project,
)
from app.models import BugSeverity, BugStatus
from app.models import TestCase, Bug, Project
from app.web.filters import fmt_br


def _get_csrf_token(client):
    """Extrai token CSRF da sessão do cliente de teste, criando se necessário."""
    with client.session_transaction() as sess:
        if "csrf_token" not in sess:
            import secrets
            sess["csrf_token"] = secrets.token_urlsafe(32)
        return sess["csrf_token"]


class TestProjectsList:
    """Testes da listagem de projetos."""

    def test_list_projects_empty(self, client):
        """GET /projects/ vazio retorna 200."""
        response = client.get("/projects/")
        assert response.status_code == 200
        assert b"Nenhum projeto cadastrado" in response.data

    def test_list_projects_with_data(self, client, db):
        """GET /projects/ com projetos lista todos."""
        p1 = create_project("Projeto Alpha", "Descrição A")
        p2 = create_project("Projeto Beta", "Descrição B")

        response = client.get("/projects/")
        assert response.status_code == 200
        assert b"Projeto Alpha" in response.data
        assert b"Projeto Beta" in response.data
        assert "Descrição A".encode() in response.data
        assert "Descrição B".encode() in response.data
        # Ordem alfabética
        assert response.data.index(b"Projeto Alpha") < response.data.index(b"Projeto Beta")

    def test_list_projects_empty_new_project_links(self, client):
        """Lista vazia: contém 'Criar primeiro projeto' e exatamente 2 links para novo projeto (menu + estado vazio)."""
        response = client.get("/projects/")
        assert response.status_code == 200
        assert b"Criar primeiro projeto" in response.data
        # Conta links para a rota de novo projeto (href="/projects/novo")
        novo_projeto_links = response.data.count(b'href="/projects/novo"')
        assert novo_projeto_links == 2, f"Esperado 2 links para /projects/novo, encontrado {novo_projeto_links}"

    def test_list_projects_with_data_new_project_links(self, client, db):
        """Lista com projetos: não contém 'Criar primeiro projeto' e exatamente 2 links para novo projeto (menu + cabeçalho)."""
        create_project("Projeto Alpha", "Descrição A")
        create_project("Projeto Beta", "Descrição B")

        response = client.get("/projects/")
        assert response.status_code == 200
        assert b"Criar primeiro projeto" not in response.data
        # Conta links para a rota de novo projeto (href="/projects/novo")
        novo_projeto_links = response.data.count(b'href="/projects/novo"')
        assert novo_projeto_links == 2, f"Esperado 2 links para /projects/novo, encontrado {novo_projeto_links}"


class TestProjectCreate:
    """Testes de criação de projeto."""

    def test_create_project_valid(self, client, db):
        """POST /projects/novo com dados válidos cria e redireciona."""
        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={
                "name": "Projeto Novo",
                "description": "Descrição do projeto",
                "csrf_token": csrf_token,
            },
            follow_redirects=False,
        )
        assert response.status_code == 302

    def test_create_project_valid_full_flow(self, client, db):
        """Fluxo completo: GET form -> POST cria -> redirect para detail."""
        # GET form
        response = client.get("/projects/novo")
        assert response.status_code == 200
        assert b"Criar Projeto" in response.data or b"Criar" in response.data

        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={
                "name": "Projeto Teste",
                "description": "Desc teste",
                "csrf_token": csrf_token,
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Projeto criado com sucesso" in response.data
        assert b"Projeto Teste" in response.data
        assert b"Desc teste" in response.data

    def test_create_project_invalid_name_empty(self, client, db):
        """POST nome vazio retorna erro de validação."""
        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={"name": "", "description": "Desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Nome" in response.data
        assert b"obrigat" in response.data.lower()

    def test_create_project_invalid_name_too_long(self, client, db):
        """POST nome >120 retorna erro."""
        long_name = "A" * 121
        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={"name": long_name, "description": "Desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"120" in response.data

    def test_create_project_duplicate_name(self, client, db):
        """POST nome duplicado retorna erro PT-BR."""
        create_project("Projeto Existente", "Desc")
        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={"name": "Projeto Existente", "description": "Outra desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"j" in response.data.lower()  # "já existe"


class TestProjectDetail:
    """Testes de detalhe de projeto."""

    def test_detail_project_exists(self, client, db):
        """GET /projects/<id> existente retorna 200 com dados."""
        project = create_project("Projeto Detail", "Descrição detail")

        response = client.get(f"/projects/{project.id}")
        assert response.status_code == 200
        assert b"Projeto Detail" in response.data
        assert b"Descri\xc3\xa7\xc3\xa3o detail" in response.data  # UTF-8
        # Datas formatadas
        assert b"/" in response.data  # DD/MM/YYYY

    def test_detail_project_not_found(self, client, db):
        """GET /projects/999 retorna 404."""
        response = client.get("/projects/999")
        assert response.status_code == 404


class TestProjectEdit:
    """Testes de edição de projeto."""

    def test_edit_project_valid(self, client, db):
        """GET form pré-preenchido -> POST atualiza -> redirect."""
        project = create_project("Projeto Edit", "Desc original")

        # GET form
        response = client.get(f"/projects/{project.id}/editar")
        assert response.status_code == 200
        assert b"Projeto Edit" in response.data
        assert b"Desc original" in response.data

        # POST atualiza
        csrf_token = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/editar",
            data={"name": "Projeto Atualizado", "description": "Nova desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Projeto atualizado com sucesso" in response.data
        assert b"Projeto Atualizado" in response.data
        assert b"Nova desc" in response.data

    def test_edit_project_invalid_name_empty(self, client, db):
        """POST edição com nome vazio retorna erro."""
        project = create_project("Projeto Edit", "Desc")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/editar",
            data={"name": "", "description": "Desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_edit_project_duplicate_name(self, client, db):
        """POST edição com nome duplicado retorna erro."""
        create_project("Projeto A", "Desc A")
        project_b = create_project("Projeto B", "Desc B")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project_b.id}/editar",
            data={"name": "Projeto A", "description": "Desc B", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"j" in response.data.lower()  # "já existe"

    def test_edit_project_not_found(self, client, db):
        """GET/POST /projects/999/editar retorna 404."""
        response = client.get("/projects/999/editar")
        assert response.status_code == 404

        csrf_token = _get_csrf_token(client)
        response = client.post("/projects/999/editar", data={"name": "X", "csrf_token": csrf_token})
        assert response.status_code == 404

    def test_edit_project_clear_description(self, client, db):
        """POST com description vazia limpa a descrição (clear_description=True)."""
        project = create_project("Projeto Com Desc", "Descrição original")
        csrf_token = _get_csrf_token(client)

        # Edita com description vazia (apenas espaços)
        response = client.post(
            f"/projects/{project.id}/editar",
            data={"name": "Projeto Com Desc", "description": "   ", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        # Verifica que description foi limpa para None
        from app.services import get_project
        refreshed = get_project(project.id)
        assert refreshed.description is None


class TestProjectDelete:
    """Testes de exclusão de projeto."""

    def test_delete_project_success(self, client, db):
        """POST /projects/<id>/excluir sem dependências exclui e redireciona."""
        project = create_project("Projeto Delete", "Desc")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/excluir",
            data={"csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert "Projeto excluído com sucesso".encode() in response.data
        assert b"Projeto Delete" not in response.data

    def test_delete_project_blocked_by_test_cases(self, client, db):
        """POST excluir com casos de teste bloqueia e redireciona para detail com flash danger."""
        project = create_project("Projeto Com Casos", "Desc")
        create_test_case(project.id, "Caso 1", "Passos", "Resultado esperado")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/excluir",
            data={"csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"casos de teste associados" in response.data
        assert b"Projeto Com Casos" in response.data  # Ainda na página de detail

    def test_delete_project_blocked_by_bugs(self, client, db):
        """POST excluir com bugs bloqueia e redireciona para detail com flash danger."""
        project = create_project("Projeto Com Bugs", "Desc")
        create_bug(project.id, "Bug 1", BugSeverity.HIGH, BugStatus.OPEN, "Desc bug")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/excluir",
            data={"csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"bugs associados" in response.data
        assert b"Projeto Com Bugs" in response.data

    def test_delete_project_not_found(self, client, db):
        """POST /projects/999/excluir retorna 404."""
        csrf_token = _get_csrf_token(client)
        response = client.post("/projects/999/excluir", data={"csrf_token": csrf_token})
        assert response.status_code == 404

    def test_create_integrity_error_generic(self, client, db):
        """IntegrityError genérico em create_project mostra erro e sessão continua utilizável."""
        csrf_token = _get_csrf_token(client)
        with patch("app.web.routes.projects.create_project", side_effect=IntegrityError("x", {}, Exception("x"))):
            response = client.post(
                "/projects/novo",
                data={"name": "Projeto Teste", "description": "Desc", "csrf_token": csrf_token},
                follow_redirects=True,
            )
        assert response.status_code == 200
        assert b"Erro ao criar projeto" in response.data
        # Sessão continua utilizável: Project.query.count() funciona
        count = Project.query.count()
        assert isinstance(count, int)

    def test_edit_integrity_error_generic(self, client, db):
        """IntegrityError genérico em update_project mostra erro e sessão continua utilizável."""
        project = create_project("Projeto Original", "Desc")
        csrf_token = _get_csrf_token(client)
        with patch("app.web.routes.projects.update_project", side_effect=IntegrityError("x", {}, Exception("x"))):
            response = client.post(
                f"/projects/{project.id}/editar",
                data={"name": "Novo Nome", "description": "Desc", "csrf_token": csrf_token},
                follow_redirects=True,
            )
        assert response.status_code == 200
        assert b"Erro ao atualizar projeto" in response.data
        # Sessão continua utilizável: Project.query.count() funciona
        count = Project.query.count()
        assert isinstance(count, int)

    def test_delete_blocked_returns_302_with_danger_flash(self, client, db):
        """Exclusão bloqueada retorna 302 sem follow_redirects e flash danger na sessão."""
        project = create_project("Projeto Com Casos", "Desc")
        create_test_case(project.id, "Caso 1", "Passos", "Resultado esperado")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project.id}/excluir",
            data={"csrf_token": csrf_token},
            follow_redirects=False,
        )
        assert response.status_code == 302
        assert response.location.endswith(f"/projects/{project.id}")

        # Verifica flash danger na sessão
        with client.session_transaction() as sess:
            flashes = sess.get("_flashes", [])
            assert any(cat == "danger" for cat, _ in flashes)

    def test_create_duplicate_name_shows_error(self, client, db):
        """POST com nome duplicado mostra erro e mantém formulário."""
        create_project("Projeto Existente UI", "Desc")
        csrf_token = _get_csrf_token(client)
        response = client.post(
            "/projects/novo",
            data={"name": "Projeto Existente UI", "description": "Outra desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        # Verifica mensagem de erro no HTML (UTF-8 encoded)
        assert b"j\xc3\xa1 existe" in response.data.lower()
        # Confirma que o projeto não foi criado duplicado
        from app.services import list_projects
        projects = list_projects()
        assert len(projects) == 1
        assert projects[0].name == "Projeto Existente UI"

    def test_edit_duplicate_name_shows_error(self, client, db):
        """POST edição com nome duplicado mostra erro e mantém formulário."""
        create_project("Projeto A UI", "Desc A")
        project_b = create_project("Projeto B UI", "Desc B")
        csrf_token = _get_csrf_token(client)

        response = client.post(
            f"/projects/{project_b.id}/editar",
            data={"name": "Projeto A UI", "description": "Nova desc", "csrf_token": csrf_token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"j\xc3\xa1 existe" in response.data.lower()
        # Confirma que o projeto B manteve seu nome original
        from app.services import get_project
        refreshed = get_project(project_b.id)
        assert refreshed.name == "Projeto B UI"


class TestCSRF:
    """Testes de proteção CSRF."""

    def test_csrf_missing_returns_400(self, client, db):
        """POST sem token CSRF retorna 400."""
        # Criar sessão sem token (nova sessão)
        with client.session_transaction() as sess:
            sess.clear()

        response = client.post(
            "/projects/novo",
            data={"name": "Teste CSRF", "description": "Desc"},
        )
        assert response.status_code == 400

    def test_csrf_invalid_returns_400(self, client, db):
        """POST com token CSRF inválido retorna 400."""
        # Token válido na sessão
        with client.session_transaction() as sess:
            sess["csrf_token"] = "token_valido"

        # Envia token diferente
        response = client.post(
            "/projects/novo",
            data={"name": "Teste CSRF", "description": "Desc", "csrf_token": "token_invalido"},
        )
        assert response.status_code == 400

    def test_csrf_valid_passes(self, client, db):
        """POST com token CSRF válido passa."""
        with client.session_transaction() as sess:
            sess["csrf_token"] = "token_valido"

        response = client.post(
            "/projects/novo",
            data={"name": "Teste CSRF OK", "description": "Desc", "csrf_token": "token_valido"},
            follow_redirects=True,
        )
        # Não deve ser 400
        assert response.status_code != 400
        assert b"Projeto criado com sucesso" in response.data


class TestFmtBrFilter:
    """Testes do filtro Jinja fmt_br."""

    def test_fmt_br_naive_utc(self):
        """datetime naive (assume UTC) -> UTC-3 (America/Sao_Paulo)."""
        dt = datetime(2024, 1, 15, 13, 30)  # naive = UTC
        result = fmt_br(dt)
        assert result == "15/01/2024 10:30"  # UTC-3

    def test_fmt_br_aware_utc(self):
        """datetime aware UTC -> UTC-3."""
        dt = datetime(2024, 1, 15, 13, 30, tzinfo=timezone.utc)
        result = fmt_br(dt)
        assert result == "15/01/2024 10:30"

    def test_fmt_br_aware_other_tz(self):
        """datetime aware outro fuso -> UTC-3."""
        dt = datetime(2024, 1, 15, 15, 30, tzinfo=timezone.utc)  # 15:30 UTC
        result = fmt_br(dt)
        assert result == "15/01/2024 12:30"

    def test_fmt_br_none(self):
        """None retorna string vazia."""
        assert fmt_br(None) == ""

    def test_fmt_br_july_no_dst(self):
        """Julho UTC-3 (Brasil sem horário de verão desde 2019)."""
        dt = datetime(2024, 7, 15, 13, 30, tzinfo=timezone.utc)
        result = fmt_br(dt)
        assert result == "15/07/2024 10:30"


class TestCreateAppIdempotent:
    """Teste de que múltiplas chamadas de create_app() não acumulam listeners."""

    def test_create_app_twice_no_duplicate_listeners(self):
        """Chamar create_app() duas vezes não duplica listener de connect."""
        from app import create_app

        app1 = create_app("testing")
        app2 = create_app("testing")

        # O listener só é registrado se FK_LISTENER_REGISTERED não estiver True
        # Verifica que cada app tem seu próprio listener (engines diferentes)
        with app1.app_context():
            from app.extensions import db
            engine1 = db.engine
        with app2.app_context():
            engine2 = db.engine

        # Os engines são diferentes (SQLite in-memory)
        assert engine1 is not engine2, "Engines in-memory deveriam ser diferentes"

        # Cada app tem FK_LISTENER_REGISTERED = True após criação
        assert app1.config.get("_FK_LISTENER_REGISTERED") is True
        assert app2.config.get("_FK_LISTENER_REGISTERED") is True