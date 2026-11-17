"""Testes unitários para os serviços."""

import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError
from app.models import TestRunStatus, BugSeverity, BugStatus
from app.services import (
    # Project
    create_project,
    get_project,
    get_project_or_404,
    list_projects,
    update_project,
    delete_project,
    ProjectNotFoundError,
    ProjectDeletionError,
    # TestCase
    create_test_case,
    get_test_case,
    get_test_case_or_404,
    list_test_cases,
    update_test_case,
    delete_test_case,
    TestCaseNotFoundError,
    TestCaseDeletionError,
    # TestRun
    create_test_run,
    get_test_run,
    get_test_run_or_404,
    list_test_runs,
    list_test_runs_for_test_case,
    update_test_run,
    delete_test_run,
    TestRunNotFoundError,
    TestRunDeletionError,
    # Bug
    create_bug,
    get_bug,
    get_bug_or_404,
    list_bugs,
    update_bug,
    delete_bug,
    BugNotFoundError,
    BugDeletionError,
)
from app.validators import (
    ProjectValidationError,
    TestCaseValidationError,
    TestRunValidationError,
    BugValidationError,
)


class TestProjectService:
    """Testes para ProjectService."""

    def test_create_project_valid(self, db):
        project = create_project("Projeto Teste_ps1", "Descrição")
        
        assert project.id is not None
        assert project.name == "Projeto Teste_ps1"
        assert project.description == "Descrição"
        assert project.created_at is not None
        assert project.updated_at is not None

    def test_create_project_without_description(self, db):
        project = create_project("Projeto Sem Desc_ps2")
        
        assert project.id is not None
        assert project.name == "Projeto Sem Desc_ps2"
        assert project.description is None

    def test_create_project_invalid_name_empty(self, db):
        with pytest.raises(ProjectValidationError, match="não pode ser vazio ou apenas espaços"):
            create_project("")

    def test_create_project_invalid_name_too_long(self, db):
        with pytest.raises(ProjectValidationError, match="exceder 120 caracteres"):
            create_project("A" * 121)

    def test_create_project_duplicate_name(self, db):
        create_project("Projeto Único_ps3")
        
        with pytest.raises(IntegrityError):
            create_project("Projeto Único_ps3")

    def test_get_project_exists(self, db):
        created = create_project("Projeto para Buscar_ps4")
        found = get_project(created.id)
        
        assert found is not None
        assert found.id == created.id
        assert found.name == "Projeto para Buscar_ps4"

    def test_get_project_not_exists(self, db):
        found = get_project(999)
        assert found is None

    def test_get_project_or_404_exists(self, db):
        created = create_project("Projeto 404_ps5")
        found = get_project_or_404(created.id)
        
        assert found.id == created.id

    def test_get_project_or_404_not_exists(self, db):
        with pytest.raises(ProjectNotFoundError, match="não encontrado"):
            get_project_or_404(999)

    def test_list_projects(self, db):
        create_project("Projeto B_ps6")
        create_project("Projeto A_ps6")
        create_project("Projeto C_ps6")
        
        projects = list_projects()
        
        assert len(projects) == 3
        assert [p.name for p in projects] == ["Projeto A_ps6", "Projeto B_ps6", "Projeto C_ps6"]

    def test_update_project_name(self, db):
        project = create_project("Nome Original_ps7")
        updated = update_project(project.id, name="Novo Nome_ps7")
        
        assert updated.name == "Novo Nome_ps7"
        assert updated.id == project.id

    def test_update_project_description(self, db):
        project = create_project("Projeto_ps8", "Desc Original")
        updated = update_project(project.id, description="Nova Desc")
        
        assert updated.description == "Nova Desc"

    def test_update_project_not_exists(self, db):
        with pytest.raises(ProjectNotFoundError):
            update_project(999, name="Novo")

    def test_update_project_invalid_name(self, db):
        project = create_project("Projeto_ps9")
        
        with pytest.raises(ProjectValidationError, match="exceder 120 caracteres"):
            update_project(project.id, name="A" * 121)

    def test_update_project_duplicate_name(self, db):
        create_project("Projeto 1_ps10")
        project2 = create_project("Projeto 2_ps10")
        
        with pytest.raises(IntegrityError):
            update_project(project2.id, name="Projeto 1_ps10")

    def test_update_project_description_too_long(self, db):
        """Test que valida descrição antes de atribuir, evitando estado parcial."""
        project = create_project("Projeto_desc_too_long_ps10")
        original_name = project.name
        
        with pytest.raises(ProjectValidationError, match="exceder"):
            update_project(project.id, description="A" * 65536)
        
        # Confirma nome inalterado e sessão utilizável
        refreshed = get_project(project.id)
        assert refreshed.name == original_name

    def test_update_project_atomicity_name_and_long_description(self, db):
        """update_project com name novo + description de 65536 chars na mesma chamada.
        Espera ProjectValidationError; nome persistido continua o original.
        Usa expire para garantir leitura do banco, não do identity map."""
        project = create_project("Projeto Original_atomic1")
        original_name = project.name
        
        with pytest.raises(ProjectValidationError, match="exceder"):
            update_project(
                project.id,
                name="Nome Que Não Deve Persistir",
                description="A" * 65536
            )
        
        # Expire a instância para forçar SELECT no banco
        db.session.expire(project)
        refreshed = get_project(project.id)
        assert refreshed.name == original_name

    def test_create_project_duplicate_then_session_usable(self, db):
        """create_project duplicado: guarda primeiro objeto, espera IntegrityError,
        depois consulta get_project(first.id) SEM rollback no teste."""
        first = create_project("Projeto Duplicado_session1")
        first_id = first.id
        
        with pytest.raises(IntegrityError):
            create_project("Projeto Duplicado_session1")
        
        # SEM db.session.rollback() — o service (Contrato A1) já fez rollback
        found = get_project(first_id)
        assert found is not None
        assert found.name == "Projeto Duplicado_session1"

    def test_update_project_duplicate_then_session_usable(self, db):
        """update_project duplicado: mesmo padrão, usando id retornado, sem rollback no teste."""
        create_project("Projeto 1_session2")
        project2 = create_project("Projeto 2_session2")
        project2_id = project2.id
        
        with pytest.raises(IntegrityError):
            update_project(project2_id, name="Projeto 1_session2")
        
        # SEM db.session.rollback() — o service (Contrato A1) já fez rollback
        refreshed = get_project(project2_id)
        assert refreshed is not None
        assert refreshed.name == "Projeto 2_session2"

    def test_delete_project_valid(self, db):
        project = create_project("Projeto para Excluir_ps11")
        delete_project(project.id)
        
        assert get_project(project.id) is None

    def test_delete_project_not_exists(self, db):
        with pytest.raises(ProjectNotFoundError):
            delete_project(999)

    def test_delete_project_with_test_cases(self, db):
        project = create_project("Projeto com Casos_ps12")
        create_test_case(project.id, "Caso", "Passos", "Resultado")
        
        with pytest.raises(ProjectDeletionError, match="casos de teste associados"):
            delete_project(project.id)

    def test_delete_project_with_bugs(self, db):
        project = create_project("Projeto com Bugs_ps13")
        create_bug(project.id, "Bug", BugSeverity.LOW)
        
        with pytest.raises(ProjectDeletionError, match="bugs associados"):
            delete_project(project.id)

    def test_delete_project_with_test_runs(self, db):
        """Testa exclusão bloqueada por execuções via casos de teste.
        
        O validador verifica na ordem: test_cases → bugs → test_runs.
        Como há test_cases (pré-requisito para test_runs), a mensagem será
        'casos de teste associados', nunca 'execuções de teste associadas'.
        """
        project = create_project("Projeto com Execucoes_ps14")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        create_test_run(test_case.id, TestRunStatus.PASSED)
        
        with pytest.raises(ProjectDeletionError, match="casos de teste associados"):
            delete_project(project.id)

    def test_delete_project_blocked_by_bugs(self, db):
        """Testa exclusão bloqueada especificamente por bugs associados.
        
        Mensagem do validador: 'Não é possível excluir projeto que possui bugs associados'
        """
        project = create_project("Projeto com Bugs Bloqueia_ps15")
        create_bug(project.id, "Bug crítico", BugSeverity.HIGH)
        
        with pytest.raises(ProjectDeletionError, match="bugs associados"):
            delete_project(project.id)


class TestTestCaseService:
    """Testes para TestCaseService."""

    def test_create_test_case_valid(self, db):
        project = create_project("Projeto_testcase_tcs1")
        test_case = create_test_case(project.id, "Caso Teste", "Passos", "Resultado")
        
        assert test_case.id is not None
        assert test_case.project_id == project.id
        assert test_case.title == "Caso Teste"
        assert test_case.steps == "Passos"
        assert test_case.expected_result == "Resultado"
        assert test_case.created_at is not None
        assert test_case.updated_at is not None

    def test_create_test_case_invalid_project(self, db):
        with pytest.raises(TestCaseValidationError, match="não encontrado"):
            create_test_case(999, "Caso", "Passos", "Resultado")

    def test_create_test_case_invalid_title_empty(self, db):
        project = create_project("Projeto_testcase_tcs2")
        
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio ou apenas espaços"):
            create_test_case(project.id, "", "Passos", "Resultado")

    def test_create_test_case_invalid_title_too_long(self, db):
        project = create_project("Projeto_testcase_tcs3")
        
        with pytest.raises(TestCaseValidationError, match="exceder 200 caracteres"):
            create_test_case(project.id, "A" * 201, "Passos", "Resultado")

    def test_create_test_case_invalid_steps_empty(self, db):
        project = create_project("Projeto_testcase_tcs4")
        
        with pytest.raises(TestCaseValidationError, match="não podem ser vazios ou apenas espaços"):
            create_test_case(project.id, "Caso", "", "Resultado")

    def test_create_test_case_invalid_expected_result_empty(self, db):
        project = create_project("Projeto_testcase_tcs5")
        
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio ou apenas espaços"):
            create_test_case(project.id, "Caso", "Passos", "")

    def test_get_test_case_exists(self, db):
        project = create_project("Projeto_testcase_tcs6")
        created = create_test_case(project.id, "Caso", "Passos", "Resultado")
        found = get_test_case(created.id)
        
        assert found is not None
        assert found.id == created.id

    def test_get_test_case_not_exists(self, db):
        found = get_test_case(999)
        assert found is None

    def test_get_test_case_or_404_exists(self, db):
        project = create_project("Projeto_testcase_tcs7")
        created = create_test_case(project.id, "Caso", "Passos", "Resultado")
        found = get_test_case_or_404(created.id)
        
        assert found.id == created.id

    def test_get_test_case_or_404_not_exists(self, db):
        with pytest.raises(TestCaseNotFoundError, match="não encontrado"):
            get_test_case_or_404(999)

    def test_list_test_cases_all(self, db):
        project = create_project("Projeto_testcase_tcs8")
        create_test_case(project.id, "Caso B", "Passos", "Resultado")
        create_test_case(project.id, "Caso A", "Passos", "Resultado")
        
        cases = list_test_cases()
        
        assert len(cases) == 2
        assert [c.title for c in cases] == ["Caso A", "Caso B"]

    def test_list_test_cases_by_project(self, db):
        project1 = create_project("Projeto 1_tcs9")
        project2 = create_project("Projeto 2_tcs9")
        create_test_case(project1.id, "Caso P1", "Passos", "Resultado")
        create_test_case(project2.id, "Caso P2", "Passos", "Resultado")
        
        cases = list_test_cases(project_id=project1.id)
        
        assert len(cases) == 1
        assert cases[0].title == "Caso P1"

    def test_update_test_case_title(self, db):
        project = create_project("Projeto_testcase_tcs10")
        test_case = create_test_case(project.id, "Original", "Passos", "Resultado")
        updated = update_test_case(test_case.id, title="Atualizado")
        
        assert updated.title == "Atualizado"

    def test_update_test_case_steps(self, db):
        project = create_project("Projeto_testcase_tcs11")
        test_case = create_test_case(project.id, "Caso", "Originais", "Resultado")
        updated = update_test_case(test_case.id, steps="Novos Passos")
        
        assert updated.steps == "Novos Passos"

    def test_update_test_case_expected_result(self, db):
        project = create_project("Projeto_testcase_tcs12")
        test_case = create_test_case(project.id, "Caso", "Passos", "Original")
        updated = update_test_case(test_case.id, expected_result="Novo Resultado")
        
        assert updated.expected_result == "Novo Resultado"

    def test_update_test_case_not_exists(self, db):
        with pytest.raises(TestCaseNotFoundError):
            update_test_case(999, title="Novo")

    def test_update_test_case_invalid_title(self, db):
        project = create_project("Projeto_testcase_tcs13")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        
        with pytest.raises(TestCaseValidationError, match="exceder 200 caracteres"):
            update_test_case(test_case.id, title="A" * 201)

    def test_delete_test_case_valid(self, db):
        project = create_project("Projeto_testcase_tcs14")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        delete_test_case(test_case.id)
        
        assert get_test_case(test_case.id) is None

    def test_delete_test_case_not_exists(self, db):
        with pytest.raises(TestCaseNotFoundError):
            delete_test_case(999)

    def test_delete_test_case_with_test_runs(self, db):
        project = create_project("Projeto_testcase_tcs15")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        create_test_run(test_case.id, TestRunStatus.PASSED)
        
        with pytest.raises(TestCaseDeletionError, match="execuções associadas"):
            delete_test_case(test_case.id)


class TestTestRunService:
    """Testes para TestRunService."""

    def test_create_test_run_valid(self, db):
        project = create_project("Projeto_testrun_trs1")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        before = datetime.now(timezone.utc)
        test_run = create_test_run(test_case.id, TestRunStatus.PASSED, "Observação")
        after = datetime.now(timezone.utc)
        
        assert test_run.id is not None
        assert test_run.test_case_id == test_case.id
        assert test_run.status == TestRunStatus.PASSED
        assert test_run.observation == "Observação"
        assert test_run.run_at is not None
        # SQLite armazena datetime como naive UTC; verifica se valor está próximo do now UTC
        # Normaliza ambos para naive UTC para comparação (SQLite não preserva tzinfo)
        run_at_utc = test_run.run_at.replace(tzinfo=timezone.utc) if test_run.run_at.tzinfo is None else test_run.run_at.astimezone(timezone.utc)
        assert before <= run_at_utc <= after, f"run_at {run_at_utc} fora do intervalo [{before}, {after}]"

    def test_create_test_run_without_observation(self, db):
        project = create_project("Projeto_testrun_trs2")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        test_run = create_test_run(test_case.id, TestRunStatus.FAILED)
        
        assert test_run.observation is None

    def test_create_test_run_with_custom_run_at(self, db):
        project = create_project("Projeto_testrun_trs3")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        custom_time = datetime(2024, 1, 15, 10, 30, tzinfo=timezone.utc)
        test_run = create_test_run(test_case.id, TestRunStatus.BLOCKED, run_at=custom_time)
        
        # SQLite armazena datetime como naive UTC; normaliza ambos para UTC para comparação
        run_at_utc = test_run.run_at.replace(tzinfo=timezone.utc) if test_run.run_at.tzinfo is None else test_run.run_at.astimezone(timezone.utc)
        expected_utc = custom_time.astimezone(timezone.utc)
        assert run_at_utc == expected_utc, f"run_at {run_at_utc} != expected {expected_utc}"

    def test_create_test_run_invalid_test_case(self, db):
        with pytest.raises(TestRunValidationError, match="não encontrado"):
            create_test_run(999, TestRunStatus.PASSED)

    def test_create_test_run_invalid_status_none(self, db):
        project = create_project("Projeto_testrun_trs4")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        
        with pytest.raises(TestRunValidationError, match="obrigatório"):
            create_test_run(test_case.id, None)

    def test_create_test_run_invalid_status_type(self, db):
        project = create_project("Projeto_testrun_trs5")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        
        with pytest.raises(TestRunValidationError, match="inválido"):
            create_test_run(test_case.id, "passed")

    def test_get_test_run_exists(self, db):
        project = create_project("Projeto_testrun_trs6")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        created = create_test_run(test_case.id, TestRunStatus.PASSED)
        found = get_test_run(created.id)
        
        assert found is not None
        assert found.id == created.id

    def test_get_test_run_not_exists(self, db):
        found = get_test_run(999)
        assert found is None

    def test_get_test_run_or_404_exists(self, db):
        project = create_project("Projeto_testrun_trs7")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        created = create_test_run(test_case.id, TestRunStatus.PASSED)
        found = get_test_run_or_404(created.id)
        
        assert found.id == created.id

    def test_get_test_run_or_404_not_exists(self, db):
        with pytest.raises(TestRunNotFoundError, match="não encontrada"):
            get_test_run_or_404(999)

    def test_list_test_runs_all(self, db):
        project = create_project("Projeto_testrun_trs8")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        create_test_run(test_case.id, TestRunStatus.PASSED)
        create_test_run(test_case.id, TestRunStatus.FAILED)
        
        runs = list_test_runs()
        
        assert len(runs) == 2

    def test_list_test_runs_by_test_case(self, db):
        project = create_project("Projeto_testrun_trs9")
        test_case1 = create_test_case(project.id, "Caso 1", "Passos", "Resultado")
        test_case2 = create_test_case(project.id, "Caso 2", "Passos", "Resultado")
        create_test_run(test_case1.id, TestRunStatus.PASSED)
        create_test_run(test_case2.id, TestRunStatus.FAILED)
        
        runs = list_test_runs(test_case_id=test_case1.id)
        
        assert len(runs) == 1
        assert runs[0].test_case_id == test_case1.id

    def test_update_test_run_status(self, db):
        project = create_project("Projeto_testrun_trs10")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        test_run = create_test_run(test_case.id, TestRunStatus.PASSED)
        updated = update_test_run(test_run.id, status=TestRunStatus.FAILED)
        
        assert updated.status == TestRunStatus.FAILED

    def test_update_test_run_observation(self, db):
        project = create_project("Projeto_testrun_trs11")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        test_run = create_test_run(test_case.id, TestRunStatus.PASSED, "Obs original")
        updated = update_test_run(test_run.id, observation="Nova obs")
        
        assert updated.observation == "Nova obs"

    def test_update_test_run_not_exists(self, db):
        with pytest.raises(TestRunNotFoundError):
            update_test_run(999, status=TestRunStatus.FAILED)

    def test_update_test_run_invalid_status(self, db):
        project = create_project("Projeto_testrun_trs12")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        test_run = create_test_run(test_case.id, TestRunStatus.PASSED)
        
        with pytest.raises(TestRunValidationError, match="inválido"):
            update_test_run(test_run.id, status="invalid")

    def test_delete_test_run_always_fails_mvp(self, db):
        project = create_project("Projeto_testrun_trs13")
        test_case = create_test_case(project.id, "Caso", "Passos", "Resultado")
        test_run = create_test_run(test_case.id, TestRunStatus.PASSED)
        
        with pytest.raises(TestRunDeletionError, match="não é permitida no MVP"):
            delete_test_run(test_run.id)

    def test_list_test_runs_for_test_case_order_desc(self, db):
        """list_test_runs_for_test_case retorna execuções ordenadas por run_at desc."""
        project = create_project("Projeto_trs_order")
        tc = create_test_case(project.id, "Caso Order", "Passos", "Resultado")
        # Cria execuções em ordem cronológica (a primeira será a mais antiga)
        run1 = create_test_run(tc.id, TestRunStatus.PASSED)
        run2 = create_test_run(tc.id, TestRunStatus.FAILED)
        run3 = create_test_run(tc.id, TestRunStatus.BLOCKED)
        
        runs = list_test_runs_for_test_case(tc.id)
        
        assert len(runs) == 3
        # Deve vir em ordem decrescente (mais recente primeiro)
        assert runs[0].id == run3.id
        assert runs[1].id == run2.id
        assert runs[2].id == run1.id
        assert runs[0].run_at >= runs[1].run_at >= runs[2].run_at

    def test_list_test_runs_for_test_case_empty(self, db):
        """list_test_runs_for_test_case retorna lista vazia para caso sem execuções."""
        project = create_project("Projeto_trs_empty")
        tc = create_test_case(project.id, "Caso Vazio", "Passos", "Resultado")
        
        runs = list_test_runs_for_test_case(tc.id)
        
        assert runs == []

    def test_test_run_repr_no_nameerror(self, db):
        """__repr__ de TestRun não levanta NameError (usa self.run_at e self.status.value)."""
        project = create_project("Projeto_trs_repr")
        tc = create_test_case(project.id, "Caso Repr", "Passos", "Resultado")
        run = create_test_run(tc.id, TestRunStatus.PASSED)
        
        # Apenas avalia o repr; se houver NameError, o teste falha
        repr_str = repr(run)
        assert "TestRun" in repr_str
        assert "passed" in repr_str
        assert str(run.run_at.isoformat()) in repr_str or str(run.run_at) in repr_str


class TestBugService:
    """Testes para BugService."""

    def test_create_bug_valid(self, db):
        project = create_project("Projeto_bug_bs1")
        bug = create_bug(project.id, "Bug Teste", BugSeverity.HIGH, BugStatus.OPEN, "Descrição")
        
        assert bug.id is not None
        assert bug.project_id == project.id
        assert bug.title == "Bug Teste"
        assert bug.severity == BugSeverity.HIGH
        assert bug.status == BugStatus.OPEN
        assert bug.description == "Descrição"

    def test_create_bug_default_status(self, db):
        project = create_project("Projeto_bug_bs2")
        bug = create_bug(project.id, "Bug", BugSeverity.MEDIUM)
        
        assert bug.status == BugStatus.OPEN

    def test_create_bug_invalid_project(self, db):
        with pytest.raises(BugValidationError, match="não encontrado"):
            create_bug(999, "Bug", BugSeverity.LOW)

    def test_create_bug_invalid_title_empty(self, db):
        project = create_project("Projeto_bug_bs3")
        
        with pytest.raises(BugValidationError, match="não pode ser vazio ou apenas espaços"):
            create_bug(project.id, "", BugSeverity.LOW)

    def test_create_bug_invalid_title_too_long(self, db):
        project = create_project("Projeto_bug_bs4")
        
        with pytest.raises(BugValidationError, match="exceder 200 caracteres"):
            create_bug(project.id, "A" * 201, BugSeverity.LOW)

    def test_create_bug_invalid_severity_none(self, db):
        project = create_project("Projeto_bug_bs5")
        
        with pytest.raises(BugValidationError, match="obrigatória"):
            create_bug(project.id, "Bug", None)

    def test_create_bug_invalid_severity_type(self, db):
        project = create_project("Projeto_bug_bs6")
        
        with pytest.raises(BugValidationError, match="inválida"):
            create_bug(project.id, "Bug", "high")

    def test_create_bug_invalid_status_type(self, db):
        project = create_project("Projeto_bug_bs7")
        
        with pytest.raises(BugValidationError, match="inválido"):
            create_bug(project.id, "Bug", BugSeverity.LOW, "open")

    def test_get_bug_exists(self, db):
        project = create_project("Projeto_bug_bs8")
        created = create_bug(project.id, "Bug", BugSeverity.LOW)
        found = get_bug(created.id)
        
        assert found is not None
        assert found.id == created.id

    def test_get_bug_not_exists(self, db):
        found = get_bug(999)
        assert found is None

    def test_get_bug_or_404_exists(self, db):
        project = create_project("Projeto_bug_bs9")
        created = create_bug(project.id, "Bug", BugSeverity.LOW)
        found = get_bug_or_404(created.id)
        
        assert found.id == created.id

    def test_get_bug_or_404_not_exists(self, db):
        with pytest.raises(BugNotFoundError, match="não encontrado"):
            get_bug_or_404(999)

    def test_list_bugs_all(self, db):
        project = create_project("Projeto_bug_bs10")
        create_bug(project.id, "Bug B", BugSeverity.LOW)
        create_bug(project.id, "Bug A", BugSeverity.HIGH)
        
        bugs = list_bugs()
        
        assert len(bugs) == 2

    def test_list_bugs_by_project(self, db):
        project1 = create_project("Projeto 1_bs11")
        project2 = create_project("Projeto 2_bs11")
        create_bug(project1.id, "Bug P1", BugSeverity.LOW)
        create_bug(project2.id, "Bug P2", BugSeverity.HIGH)
        
        bugs = list_bugs(project_id=project1.id)
        
        assert len(bugs) == 1
        assert bugs[0].title == "Bug P1"

    def test_update_bug_title(self, db):
        project = create_project("Projeto_bug_bs12")
        bug = create_bug(project.id, "Original", BugSeverity.LOW)
        updated = update_bug(bug.id, title="Atualizado")
        
        assert updated.title == "Atualizado"

    def test_update_bug_description(self, db):
        project = create_project("Projeto_bug_bs13")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW, description="Original")
        updated = update_bug(bug.id, description="Nova")
        
        assert updated.description == "Nova"

    def test_update_bug_severity(self, db):
        project = create_project("Projeto_bug_bs14")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW)
        updated = update_bug(bug.id, severity=BugSeverity.CRITICAL)
        
        assert updated.severity == BugSeverity.CRITICAL

    def test_update_bug_status(self, db):
        project = create_project("Projeto_bug_bs15")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW, BugStatus.OPEN)
        updated = update_bug(bug.id, status=BugStatus.RESOLVED)
        
        assert updated.status == BugStatus.RESOLVED

    def test_update_bug_not_exists(self, db):
        with pytest.raises(BugNotFoundError):
            update_bug(999, title="Novo")

    def test_update_bug_invalid_title(self, db):
        project = create_project("Projeto_bug_bs16")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW)
        
        with pytest.raises(BugValidationError, match="exceder 200 caracteres"):
            update_bug(bug.id, title="A" * 201)

    def test_update_bug_invalid_severity(self, db):
        project = create_project("Projeto_bug_bs17")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW)
        
        with pytest.raises(BugValidationError, match="inválida"):
            update_bug(bug.id, severity="high")

    def test_delete_bug_valid(self, db):
        project = create_project("Projeto_bug_bs18")
        bug = create_bug(project.id, "Bug", BugSeverity.LOW)
        delete_bug(bug.id)
        
        assert get_bug(bug.id) is None

    def test_delete_bug_not_exists(self, db):
        with pytest.raises(BugNotFoundError):
            delete_bug(999)