"""Testes unitários para os validadores."""

import pytest
from app.models import TestRunStatus, BugSeverity, BugStatus
from app.validators import (
    # Project
    ProjectValidationError,
    validate_project_name,
    validate_project_description,
    validate_project_data,
    validate_project_exists,
    validate_project_can_be_deleted,
    # TestCase
    TestCaseValidationError,
    validate_test_case_title,
    validate_test_case_steps,
    validate_test_case_expected_result,
    validate_project_exists_for_test_case,
    validate_test_case_data,
    validate_test_case_can_be_deleted,
    # TestRun
    TestRunValidationError,
    validate_test_run_status,
    validate_test_run_observation,
    validate_test_case_exists_for_test_run,
    validate_test_run_data,
    validate_test_run_can_be_deleted,
    # Bug
    BugValidationError,
    validate_bug_title,
    validate_bug_description,
    validate_bug_severity,
    validate_bug_status,
    validate_project_exists_for_bug,
    validate_bug_data,
    validate_bug_can_be_deleted,
)


class TestProjectValidators:
    """Testes para validadores de Project."""

    def test_validate_project_name_valid(self):
        assert validate_project_name("Projeto Válido") == "Projeto Válido"
        assert validate_project_name("  Projeto com espaços  ") == "Projeto com espaços"
        assert validate_project_name("A" * 120) == "A" * 120

    def test_validate_project_name_invalid_none(self):
        with pytest.raises(ProjectValidationError, match="obrigatório"):
            validate_project_name(None)

    def test_validate_project_name_invalid_empty(self):
        with pytest.raises(ProjectValidationError, match="não pode ser vazio"):
            validate_project_name("")
        with pytest.raises(ProjectValidationError, match="não pode ser vazio"):
            validate_project_name("   ")

    def test_validate_project_name_invalid_too_long(self):
        with pytest.raises(ProjectValidationError, match="exceder 120"):
            validate_project_name("A" * 121)

    def test_validate_project_description_valid(self):
        assert validate_project_description("Descrição válida") == "Descrição válida"
        assert validate_project_description("  Com espaços  ") == "Com espaços"
        assert validate_project_description(None) is None
        assert validate_project_description("") is None
        assert validate_project_description("   ") is None
        assert validate_project_description("A" * 65535) == "A" * 65535

    def test_validate_project_description_invalid_too_long(self):
        with pytest.raises(ProjectValidationError, match="exceder 65535"):
            validate_project_description("A" * 65536)

    def test_validate_project_data_valid(self):
        data = validate_project_data("Projeto", "Descrição")
        assert data["name"] == "Projeto"
        assert data["description"] == "Descrição"

    def test_validate_project_data_invalid_name(self):
        with pytest.raises(ProjectValidationError):
            validate_project_data("", "Desc")

    def test_validate_project_exists_valid(self, db):
        from app.models import Project
        project = Project(name="Teste_validador")
        db.session.add(project)
        db.session.commit()
        result = validate_project_exists(project, project.id)
        assert result == project

    def test_validate_project_exists_invalid(self):
        with pytest.raises(ProjectValidationError, match="não encontrado"):
            validate_project_exists(None, 999)

    def test_validate_project_can_be_deleted_valid(self, db):
        from app.models import Project
        project = Project(name="Projeto sem dependências_validador")
        db.session.add(project)
        db.session.commit()
        # Não deve levantar exceção
        validate_project_can_be_deleted(project)

    def test_validate_project_can_be_deleted_with_test_cases(self, db):
        from app.models import Project, TestCase
        project = Project(name="Projeto com casos_validador")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        with pytest.raises(ProjectValidationError, match="casos de teste"):
            validate_project_can_be_deleted(project)

    def test_validate_project_can_be_deleted_with_bugs(self, db):
        from app.models import Project, Bug, BugSeverity, BugStatus
        project = Project(name="Projeto com bugs_validador")
        db.session.add(project)
        db.session.commit()
        
        bug = Bug(
            project_id=project.id,
            title="Bug",
            severity=BugSeverity.LOW
        )
        db.session.add(bug)
        db.session.commit()
        
        with pytest.raises(ProjectValidationError, match="bugs"):
            validate_project_can_be_deleted(project)

    def test_validate_project_can_be_deleted_with_test_cases_and_runs(self, db):
        from app.models import Project, TestCase, TestRun, TestRunStatus
        project = Project(name="Projeto com casos e execuções_validador")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        test_run = TestRun(
            test_case_id=test_case.id,
            status=TestRunStatus.PASSED
        )
        db.session.add(test_run)
        db.session.commit()
        
        # Validador bloqueia no primeiro check (test_cases > 0)
        # Execuções só existem via casos; teste cobre ambos
        with pytest.raises(ProjectValidationError, match="casos de teste associados"):
            validate_project_can_be_deleted(project)


class TestTestCaseValidators:
    """Testes para validadores de TestCase."""

    def test_validate_test_case_title_valid(self):
        assert validate_test_case_title("Título Válido") == "Título Válido"
        assert validate_test_case_title("  Com espaços  ") == "Com espaços"
        assert validate_test_case_title("A" * 200) == "A" * 200

    def test_validate_test_case_title_invalid_none(self):
        with pytest.raises(TestCaseValidationError, match="obrigatório"):
            validate_test_case_title(None)

    def test_validate_test_case_title_invalid_empty(self):
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio"):
            validate_test_case_title("")
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio"):
            validate_test_case_title("   ")

    def test_validate_test_case_title_invalid_too_long(self):
        with pytest.raises(TestCaseValidationError, match="exceder 200"):
            validate_test_case_title("A" * 201)

    def test_validate_test_case_steps_valid(self):
        assert validate_test_case_steps("Passo 1\nPasso 2") == "Passo 1\nPasso 2"
        assert validate_test_case_steps("A" * 65535) == "A" * 65535

    def test_validate_test_case_steps_invalid_none(self):
        with pytest.raises(TestCaseValidationError, match="obrigatórios"):
            validate_test_case_steps(None)

    def test_validate_test_case_steps_invalid_empty(self):
        with pytest.raises(TestCaseValidationError, match="não podem ser vazios"):
            validate_test_case_steps("")
        with pytest.raises(TestCaseValidationError, match="não podem ser vazios"):
            validate_test_case_steps("   ")

    def test_validate_test_case_steps_invalid_too_long(self):
        with pytest.raises(TestCaseValidationError, match="exceder 65535"):
            validate_test_case_steps("A" * 65536)

    def test_validate_test_case_expected_result_valid(self):
        assert validate_test_case_expected_result("Resultado") == "Resultado"
        assert validate_test_case_expected_result("A" * 65535) == "A" * 65535

    def test_validate_test_case_expected_result_invalid_none(self):
        with pytest.raises(TestCaseValidationError, match="obrigatório"):
            validate_test_case_expected_result(None)

    def test_validate_test_case_expected_result_invalid_empty(self):
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio"):
            validate_test_case_expected_result("")
        with pytest.raises(TestCaseValidationError, match="não pode ser vazio"):
            validate_test_case_expected_result("   ")

    def test_validate_test_case_expected_result_invalid_too_long(self):
        with pytest.raises(TestCaseValidationError, match="exceder 65535"):
            validate_test_case_expected_result("A" * 65536)

    def test_validate_project_exists_for_test_case_valid(self, db):
        from app.models import Project
        project = Project(name="Teste_testcase")
        db.session.add(project)
        db.session.commit()
        result = validate_project_exists_for_test_case(project, project.id)
        assert result == project

    def test_validate_project_exists_for_test_case_invalid(self):
        with pytest.raises(TestCaseValidationError, match="não encontrado"):
            validate_project_exists_for_test_case(None, 999)

    def test_validate_test_case_data_valid(self):
        data = validate_test_case_data(1, "Título", "Passos", "Resultado")
        assert data["project_id"] == 1
        assert data["title"] == "Título"
        assert data["steps"] == "Passos"
        assert data["expected_result"] == "Resultado"

    def test_validate_test_case_can_be_deleted_valid(self, db):
        from app.models import Project, TestCase
        project = Project(name="Projeto_testcase_del")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso sem execuções",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        # Não deve levantar exceção
        validate_test_case_can_be_deleted(test_case)

    def test_validate_test_case_can_be_deleted_with_test_runs(self, db):
        from app.models import Project, TestCase, TestRun, TestRunStatus
        project = Project(name="Projeto_testcase_del_runs")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso com execuções",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        test_run = TestRun(
            test_case_id=test_case.id,
            status=TestRunStatus.PASSED
        )
        db.session.add(test_run)
        db.session.commit()
        
        with pytest.raises(TestCaseValidationError, match="execuções associadas"):
            validate_test_case_can_be_deleted(test_case)


class TestTestRunValidators:
    """Testes para validadores de TestRun."""

    def test_validate_test_run_status_valid(self):
        assert validate_test_run_status(TestRunStatus.PASSED) == TestRunStatus.PASSED
        assert validate_test_run_status(TestRunStatus.FAILED) == TestRunStatus.FAILED
        assert validate_test_run_status(TestRunStatus.BLOCKED) == TestRunStatus.BLOCKED

    def test_validate_test_run_status_invalid_none(self):
        with pytest.raises(TestRunValidationError, match="obrigatório"):
            validate_test_run_status(None)

    def test_validate_test_run_status_invalid_type(self):
        with pytest.raises(TestRunValidationError, match="inválido"):
            validate_test_run_status("passed")
        with pytest.raises(TestRunValidationError, match="inválido"):
            validate_test_run_status(123)

    def test_validate_test_run_observation_valid(self):
        assert validate_test_run_observation("Obs") == "Obs"
        assert validate_test_run_observation(None) is None
        assert validate_test_run_observation("") is None
        assert validate_test_run_observation("A" * 65535) == "A" * 65535

    def test_validate_test_run_observation_invalid_too_long(self):
        with pytest.raises(TestRunValidationError, match="exceder 65535"):
            validate_test_run_observation("A" * 65536)

    def test_validate_test_case_exists_for_test_run_valid(self, db):
        from app.models import Project, TestCase
        project = Project(name="Teste_testrun")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        result = validate_test_case_exists_for_test_run(test_case, test_case.id)
        assert result == test_case

    def test_validate_test_case_exists_for_test_run_invalid(self):
        with pytest.raises(TestRunValidationError, match="não encontrado"):
            validate_test_case_exists_for_test_run(None, 999)

    def test_validate_test_run_data_valid(self):
        data = validate_test_run_data(1, TestRunStatus.PASSED, "Obs")
        assert data["test_case_id"] == 1
        assert data["status"] == TestRunStatus.PASSED
        assert data["observation"] == "Obs"

    def test_validate_test_run_can_be_deleted_always_fails(self, db):
        from app.models import Project, TestCase, TestRun, TestRunStatus
        project = Project(name="Projeto_testrun_del")
        db.session.add(project)
        db.session.commit()
        
        test_case = TestCase(
            project_id=project.id,
            title="Caso",
            steps="Passos",
            expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()
        
        test_run = TestRun(
            test_case_id=test_case.id,
            status=TestRunStatus.PASSED
        )
        db.session.add(test_run)
        db.session.commit()
        
        # Sempre deve falhar no MVP
        with pytest.raises(TestRunValidationError, match="não é permitida no MVP"):
            validate_test_run_can_be_deleted(test_run)


class TestBugValidators:
    """Testes para validadores de Bug."""

    def test_validate_bug_title_valid(self):
        assert validate_bug_title("Título Válido") == "Título Válido"
        assert validate_bug_title("  Com espaços  ") == "Com espaços"
        assert validate_bug_title("A" * 200) == "A" * 200

    def test_validate_bug_title_invalid_none(self):
        with pytest.raises(BugValidationError, match="obrigatório"):
            validate_bug_title(None)

    def test_validate_bug_title_invalid_empty(self):
        with pytest.raises(BugValidationError, match="não pode ser vazio"):
            validate_bug_title("")
        with pytest.raises(BugValidationError, match="não pode ser vazio"):
            validate_bug_title("   ")

    def test_validate_bug_title_invalid_too_long(self):
        with pytest.raises(BugValidationError, match="exceder 200"):
            validate_bug_title("A" * 201)

    def test_validate_bug_description_valid(self):
        assert validate_bug_description("Descrição") == "Descrição"
        assert validate_bug_description(None) is None
        assert validate_bug_description("") is None
        assert validate_bug_description("A" * 65535) == "A" * 65535

    def test_validate_bug_description_invalid_too_long(self):
        with pytest.raises(BugValidationError, match="exceder 65535"):
            validate_bug_description("A" * 65536)

    def test_validate_bug_severity_valid(self):
        assert validate_bug_severity(BugSeverity.LOW) == BugSeverity.LOW
        assert validate_bug_severity(BugSeverity.MEDIUM) == BugSeverity.MEDIUM
        assert validate_bug_severity(BugSeverity.HIGH) == BugSeverity.HIGH
        assert validate_bug_severity(BugSeverity.CRITICAL) == BugSeverity.CRITICAL

    def test_validate_bug_severity_invalid_none(self):
        with pytest.raises(BugValidationError, match="obrigatória"):
            validate_bug_severity(None)

    def test_validate_bug_severity_invalid_type(self):
        with pytest.raises(BugValidationError, match="inválida"):
            validate_bug_severity("low")
        with pytest.raises(BugValidationError, match="inválida"):
            validate_bug_severity(123)

    def test_validate_bug_status_valid(self):
        assert validate_bug_status(BugStatus.OPEN) == BugStatus.OPEN
        assert validate_bug_status(BugStatus.IN_PROGRESS) == BugStatus.IN_PROGRESS
        assert validate_bug_status(BugStatus.RESOLVED) == BugStatus.RESOLVED

    def test_validate_bug_status_invalid_none(self):
        with pytest.raises(BugValidationError, match="obrigatório"):
            validate_bug_status(None)

    def test_validate_bug_status_invalid_type(self):
        with pytest.raises(BugValidationError, match="inválido"):
            validate_bug_status("open")
        with pytest.raises(BugValidationError, match="inválido"):
            validate_bug_status(123)

    def test_validate_project_exists_for_bug_valid(self, db):
        from app.models import Project
        project = Project(name="Teste_bug")
        db.session.add(project)
        db.session.commit()
        result = validate_project_exists_for_bug(project, project.id)
        assert result == project

    def test_validate_project_exists_for_bug_invalid(self):
        with pytest.raises(BugValidationError, match="não encontrado"):
            validate_project_exists_for_bug(None, 999)

    def test_validate_bug_data_valid(self):
        data = validate_bug_data(1, "Título", BugSeverity.HIGH, BugStatus.OPEN, "Desc")
        assert data["project_id"] == 1
        assert data["title"] == "Título"
        assert data["description"] == "Desc"
        assert data["severity"] == BugSeverity.HIGH
        assert data["status"] == BugStatus.OPEN

    def test_validate_bug_can_be_deleted_valid(self, db):
        from app.models import Project, Bug, BugSeverity, BugStatus
        project = Project(name="Projeto_bug_del")
        db.session.add(project)
        db.session.commit()
        
        bug = Bug(
            project_id=project.id,
            title="Bug",
            severity=BugSeverity.LOW
        )
        db.session.add(bug)
        db.session.commit()
        
        # Não deve levantar exceção (bugs podem ser excluídos)
        validate_bug_can_be_deleted(bug)