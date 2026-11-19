"""Teste de integração completo: fluxo E2E projeto → caso de teste → execução → bug → dashboard."""

import pytest
from app import db
from app.models import Project, TestCase, TestRun, Bug, TestRunStatus, BugSeverity, BugStatus


def _get_csrf_token(client):
    """Extrai token CSRF da sessão do cliente de teste, criando se necessário."""
    with client.session_transaction() as sess:
        if "csrf_token" not in sess:
            import secrets
            sess["csrf_token"] = secrets.token_urlsafe(32)
        return sess["csrf_token"]


from tests.integration.test_dashboard_ui import parse_dashboard


class TestFullIntegration:
    def test_full_flow_project_testcase_testrun_bug_dashboard(self, client, db):
        """Fluxo E2E completo: projeto → caso de teste → execução → bug → dashboard."""
        # 1. Criar Projeto
        csrf = _get_csrf_token(client)
        resp = client.post(
            "/projects/novo",
            data={
                "name": "Projeto E2E",
                "description": "Fluxo E2E completo",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200

        # Obter o projeto criado
        project = db.session.query(Project).filter_by(name="Projeto E2E").first()
        assert project is not None
        pid = project.id

        # 2. Criar Caso de Teste
        csrf = _get_csrf_token(client)
        resp = client.post(
            f"/projects/{pid}/test-cases/novo",
            data={
                "title": "Caso E2E",
                "steps": "Passos do caso E2E",
                "expected_result": "Resultado esperado E2E",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200

        tc = TestCase.query.filter_by(title="Caso E2E").first()
        assert tc is not None
        tcid = tc.id

        # 3. Criar Execução de Teste
        csrf = _get_csrf_token(client)
        resp = client.post(
            f"/projects/{pid}/test-cases/{tcid}/execucoes/nova",
            data={
                "status": "passed",
                "observation": "Execução E2E OK",
                "run_at": "2024-01-15T10:30",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200

        # 4. Criar Bug
        csrf = _get_csrf_token(client)
        resp = client.post(
            f"/projects/{pid}/bugs/novo",
            data={
                "title": "Bug E2E",
                "description": "Bug encontrado no fluxo E2E",
                "severity": "high",
                "status": "open",
                "csrf_token": csrf,
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200

        # 5. Verificar Dashboard com filtro por projeto
        resp = client.get(f"/dashboard?project_id={pid}")
        assert resp.status_code == 200

        metrics, dists = parse_dashboard(resp.get_data(as_text=True))

        # Totais GLOBAIS (invariantes ao project_id)
        # Banco inicialmente vazio + fluxo E2E cria 1 de cada
        assert metrics["total_projects"] == "1"
        assert metrics["total_test_cases"] == "1"
        assert metrics["total_test_runs"] == "1"
        assert metrics["total_bugs"] == "1"

        # Distribuições FILTRADAS por project_id
        assert dists["test_runs_by_status"]["passed"] == "1"
        assert dists["bugs_by_severity"]["high"] == "1"
        assert dists["bugs_by_status"]["open"] == "1"

        # Verificar que outros buckets estão zerados
        assert dists["test_runs_by_status"]["failed"] == "0"
        assert dists["test_runs_by_status"]["blocked"] == "0"
        assert dists["bugs_by_severity"]["low"] == "0"
        assert dists["bugs_by_severity"]["medium"] == "0"
        assert dists["bugs_by_severity"]["critical"] == "0"
        assert dists["bugs_by_status"]["in_progress"] == "0"
        assert dists["bugs_by_status"]["resolved"] == "0"