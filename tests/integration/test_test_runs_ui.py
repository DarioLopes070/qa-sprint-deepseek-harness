"""Testes de integração para UI de Execuções de Teste."""

import pytest
from sqlalchemy.exc import IntegrityError
from unittest.mock import patch

from app.services import (
    create_project,
    create_test_case,
    create_test_run,
    get_test_case,
    list_test_runs_for_test_case,
    TestRunNotFoundError,
    TestRunDeletionError,
)
from app.models import TestRunStatus


def _get_csrf_token(client):
    """Extrai token CSRF da sessao do cliente de teste, criando se necessario."""
    with client.session_transaction() as sess:
        if "csrf_token" not in sess:
            import secrets
            sess["csrf_token"] = secrets.token_urlsafe(32)
        return sess["csrf_token"]


class TestTestRunList:
    """Testes da listagem de execucoes de teste."""

    def test_list_test_runs_empty(self, client, db):
        """GET /projects/<id>/test-cases/<tc_id>/execucoes/ vazio retorna 200."""
        project = create_project("Projeto Vazio Exec")
        tc = create_test_case(project.id, "Caso Vazio", "Passos", "Resultado")
        response = client.get(f"/projects/{project.id}/test-cases/{tc.id}/execucoes/")
        assert response.status_code == 200
        assert b"Nenhuma execu\xc3\xa7\xc3\xa3o registrada" in response.data

    def test_list_test_runs_with_data(self, client, db):
        """GET /projects/<id>/test-cases/<tc_id>/execucoes/ com execucoes lista todas."""
        project = create_project("Projeto Com Execs")
        tc = create_test_case(project.id, "Caso Com Execs", "Passos", "Resultado")
        create_test_run(tc.id, TestRunStatus.PASSED, "Obs 1")
        create_test_run(tc.id, TestRunStatus.FAILED, "Obs 2")

        response = client.get(f"/projects/{project.id}/test-cases/{tc.id}/execucoes/")
        assert response.status_code == 200
        assert b"passed" in response.data
        assert b"failed" in response.data
        assert b"Obs 1" in response.data
        assert b"Obs 2" in response.data

    def test_list_test_runs_wrong_project(self, client, db):
        """GET /projects/<outro_projeto>/test-cases/<tc_id>/execucoes/ retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")

        response = client.get(f"/projects/{project2.id}/test-cases/{tc.id}/execucoes/")
        assert response.status_code == 404


class TestTestRunCreate:
    """Testes de criacao de execucao de teste."""

    def test_create_test_run_valid(self, client, db):
        """POST valido cria execucao e redireciona para detalhe."""
        project = create_project("Projeto Criacao Exec")
        tc = create_test_case(project.id, "Caso Criacao", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={
                "status": "passed",
                "observation": "Execu\xc3\xa7\xc3\xa3o de teste",
                "run_at": "2024-01-15T10:30",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"passed" in response.data
        assert b"Execu\xc3\xa7\xc3\xa3o criada com sucesso" in response.data

    def test_create_test_run_invalid_status(self, client, db):
        """Status invalido retorna erro."""
        project = create_project("Projeto Status Inv")
        tc = create_test_case(project.id, "Caso Status", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "invalido", "observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"choice" in response.data.lower() or b"escolha" in response.data.lower()

    def test_create_test_run_missing_status(self, client, db):
        """Status ausente retorna erro."""
        project = create_project("Projeto Status Missing")
        tc = create_test_case(project.id, "Caso Status Missing", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"obrigat" in response.data.lower()

    def test_create_test_run_observation_too_long(self, client, db):
        """Observacao >65535 retorna erro."""
        project = create_project("Projeto Obs Long")
        tc = create_test_case(project.id, "Caso Obs", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        long_obs = "A" * 65536
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "passed", "observation": long_obs, "run_at": "2024-01-15T10:30", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"65535" in response.data

    def test_create_test_run_invalid_run_at(self, client, db):
        """run_at invalido retorna erro."""
        project = create_project("Projeto RunAt Inv")
        tc = create_test_case(project.id, "Caso RunAt", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "passed", "observation": "Obs", "run_at": "invalido", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"datetime" in response.data.lower() or b"data" in response.data.lower() or b"hora" in response.data.lower()

    def test_create_test_run_test_case_not_found(self, client, db):
        """POST em caso inexistente retorna 404."""
        project = create_project("Projeto TC Not Found")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/999/execucoes/nova",
            data={"status": "passed", "observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_create_test_run_wrong_project(self, client, db):
        """POST em caso de outro projeto retorna 404 (GET e POST)."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        csrf = _get_csrf_token(client)

        # GET
        response = client.get(f"/projects/{project2.id}/test-cases/{tc.id}/execucoes/nova")
        assert response.status_code == 404

        # POST com CSRF valido
        response = client.post(
            f"/projects/{project2.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "passed", "observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404
        # Verifica que nenhuma execucao foi criada
        runs = list_test_runs_for_test_case(tc.id)
        assert len(runs) == 0


class TestTestRunDetail:
    """Testes de detalhe de execucao de teste."""

    def test_detail_test_run_exists(self, client, db):
        """GET execucao existente retorna 200."""
        project = create_project("Projeto Detail Exec")
        tc = create_test_case(project.id, "Caso Detail", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs Detail")
        response = client.get(f"/projects/{project.id}/test-cases/{tc.id}/execucoes/{tr.id}")
        assert response.status_code == 200
        assert b"passed" in response.data
        assert b"Obs Detail" in response.data

    def test_detail_test_run_not_found(self, client, db):
        """GET execucao inexistente retorna 404."""
        project = create_project("Projeto Detail 404")
        tc = create_test_case(project.id, "Caso Detail 404", "Passos", "Resultado")
        response = client.get(f"/projects/{project.id}/test-cases/{tc.id}/execucoes/999")
        assert response.status_code == 404

    def test_detail_test_run_wrong_test_case(self, client, db):
        """GET execucao de outro caso retorna 404."""
        project = create_project("Projeto Wrong TC")
        tc1 = create_test_case(project.id, "Caso 1", "Passos", "Resultado")
        tc2 = create_test_case(project.id, "Caso 2", "Passos", "Resultado")
        tr = create_test_run(tc1.id, TestRunStatus.PASSED, "Obs")
        response = client.get(f"/projects/{project.id}/test-cases/{tc2.id}/execucoes/{tr.id}")
        assert response.status_code == 404

    def test_detail_test_run_wrong_project(self, client, db):
        """GET execucao de caso de outro projeto retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc1 = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        tr = create_test_run(tc1.id, TestRunStatus.PASSED, "Obs")
        response = client.get(f"/projects/{project2.id}/test-cases/{tc1.id}/execucoes/{tr.id}")
        assert response.status_code == 404


class TestTestRunEdit:
    """Testes de edicao de execucao de teste."""

    def test_edit_test_run_valid(self, client, db):
        """POST edicao valida atualiza e redireciona."""
        project = create_project("Projeto Edit Exec")
        tc = create_test_case(project.id, "Caso Edit", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs Original")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/{tr.id}/editar",
            data={"status": "failed", "observation": "Obs Atualizada", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"failed" in response.data
        assert b"Obs Atualizada" in response.data
        assert b"Atualizada com sucesso" in response.data

    def test_edit_test_run_invalid_status(self, client, db):
        """Status invalido na edicao retorna erro."""
        project = create_project("Projeto Edit Status Inv")
        tc = create_test_case(project.id, "Caso Edit", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/{tr.id}/editar",
            data={"status": "invalido", "observation": "Obs", "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"choice" in response.data.lower() or b"escolha" in response.data.lower()

    def test_edit_test_run_observation_too_long(self, client, db):
        """Observacao >65535 na edicao retorna erro."""
        project = create_project("Projeto Edit Obs Long")
        tc = create_test_case(project.id, "Caso Edit", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs")
        csrf = _get_csrf_token(client)
        long_obs = "A" * 65536
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/{tr.id}/editar",
            data={"status": "passed", "observation": long_obs, "csrf_token": csrf},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"65535" in response.data

    def test_edit_test_run_not_found(self, client, db):
        """POST edicao de execucao inexistente retorna 404."""
        project = create_project("Projeto Edit 404")
        tc = create_test_case(project.id, "Caso Edit 404", "Passos", "Resultado")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/999/editar",
            data={"status": "passed", "observation": "Obs", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_edit_test_run_wrong_test_case(self, client, db):
        """POST edicao de execucao de outro caso retorna 404."""
        project = create_project("Projeto Edit Wrong TC")
        tc1 = create_test_case(project.id, "Caso 1", "Passos", "Resultado")
        tc2 = create_test_case(project.id, "Caso 2", "Passos", "Resultado")
        tr = create_test_run(tc1.id, TestRunStatus.PASSED, "Obs")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc2.id}/execucoes/{tr.id}/editar",
            data={"status": "passed", "observation": "Obs", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404

    def test_edit_test_run_wrong_project(self, client, db):
        """POST edicao de execucao de caso de outro projeto retorna 404."""
        project1 = create_project("Projeto 1")
        project2 = create_project("Projeto 2")
        tc = create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs")
        csrf = _get_csrf_token(client)
        response = client.post(
            f"/projects/{project2.id}/test-cases/{tc.id}/execucoes/{tr.id}/editar",
            data={"status": "passed", "observation": "Obs", "csrf_token": csrf},
            follow_redirects=False,
        )
        assert response.status_code == 404


class TestCSRF:
    """Testes de protecao CSRF."""

    def test_csrf_missing_returns_400(self, client, db):
        """POST sem token CSRF retorna 400."""
        project = create_project("Projeto CSRF Exec")
        tc = create_test_case(project.id, "Caso CSRF", "Passos", "Resultado")
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "passed", "observation": "Obs", "run_at": "2024-01-15T10:30"},
            follow_redirects=False,
        )
        assert response.status_code == 400

    def test_csrf_invalid_returns_400(self, client, db):
        """POST com token CSRF invalido retorna 400."""
        project = create_project("Projeto CSRF Inv Exec")
        tc = create_test_case(project.id, "Caso CSRF Inv", "Passos", "Resultado")
        response = client.post(
            f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
            data={"status": "passed", "observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": "invalido"},
            follow_redirects=False,
        )
        assert response.status_code == 400


class TestIntegrityErrorGeneric:
    """Testes de IntegrityError generico nas rotas."""

    def test_create_integrity_error_generic(self, client, db):
        """IntegrityError generico em create_test_run mostra erro e faz rollback.

        Prova a chamada de rollback, nao a recuperacao real da sessao.
        """
        project = create_project("Projeto IE Create")
        tc = create_test_case(project.id, "Caso IE", "Passos", "Resultado")
        csrf = _get_csrf_token(client)

        with patch("app.web.routes.test_runs.create_test_run",
                   side_effect=IntegrityError("x", {}, Exception("x"))):
            with patch("app.web.routes.test_runs.db") as mock_db:
                resp = client.post(
                    f"/projects/{project.id}/test-cases/{tc.id}/execucoes/nova",
                    data={"status": "passed", "observation": "Obs", "run_at": "2024-01-15T10:30", "csrf_token": csrf},
                    follow_redirects=True,
                )

        assert resp.status_code == 200
        assert b"Erro ao salvar execu" in resp.data
        mock_db.session.rollback.assert_called_once()
        # Prova a chamada de rollback, nao a recuperacao real da sessao.

    def test_edit_integrity_error_generic(self, client, db):
        """IntegrityError generico em update_test_run mostra erro e faz rollback.

        Prova a chamada de rollback, nao a recuperacao real da sessao.
        """
        project = create_project("Projeto IE Edit")
        tc = create_test_case(project.id, "Original", "Passos", "Resultado")
        tr = create_test_run(tc.id, TestRunStatus.PASSED, "Obs")
        csrf = _get_csrf_token(client)

        with patch("app.web.routes.test_runs.update_test_run",
                   side_effect=IntegrityError("x", {}, Exception("x"))):
            with patch("app.web.routes.test_runs.db") as mock_db:
                resp = client.post(
                    f"/projects/{project.id}/test-cases/{tc.id}/execucoes/{tr.id}/editar",
                    data={"status": "failed", "observation": "Obs", "csrf_token": csrf},
                    follow_redirects=True,
                )

        assert resp.status_code == 200
        assert b"Erro ao atualizar execu" in resp.data
        mock_db.session.rollback.assert_called_once()
        # Prova a chamada de rollback, nao a recuperacao real da sessao.