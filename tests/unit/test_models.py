import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text, event
from app import create_app
from app.extensions import db
from app.models import Project, TestCase, TestRun, Bug, TestRunStatus, BugSeverity, BugStatus


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_sqlite_foreign_keys_enabled(app):
    """Verifica se PRAGMA foreign_keys está habilitado (== 1) em conexão DBAPI realmente nova,
    disparando o listener 'connect' registrado no engine da aplicação."""
    with app.app_context():
        # Remove sessão atual e descarta pool para forçar conexão DBAPI nova
        db.session.remove()
        db.engine.dispose()

        # Contador para verificar se listener 'connect' foi disparado
        connect_count = 0

        def count_connect(dbapi_connection, connection_record):
            nonlocal connect_count
            connect_count += 1

        # Registra listener temporário no engine da aplicação
        event.listen(db.engine, "connect", count_connect)
        try:
            # Abre nova conexão — isto deve disparar o listener 'connect'
            with db.engine.connect() as conn:
                result = conn.exec_driver_sql("PRAGMA foreign_keys").scalar()
            assert result == 1, f"PRAGMA foreign_keys = {result}, esperado 1"
            # Verifica que o listener foi disparado ao menos uma vez
            assert connect_count >= 1, f"Listener 'connect' não foi disparado (count={connect_count})"
        finally:
            # Remove listener temporário
            event.remove(db.engine, "connect", count_connect)


def test_project_creation(app):
    with app.app_context():
        project = Project(name="Projeto Teste", description="Descrição do projeto")
        db.session.add(project)
        db.session.commit()

        assert project.id is not None
        assert project.name == "Projeto Teste"
        assert project.description == "Descrição do projeto"
        assert isinstance(project.created_at, datetime)
        assert isinstance(project.updated_at, datetime)


def test_project_unique_name_constraint(app):
    with app.app_context():
        project1 = Project(name="Projeto Único")
        db.session.add(project1)
        db.session.commit()

        project2 = Project(name="Projeto Único")
        db.session.add(project2)
        with pytest.raises(IntegrityError):
            db.session.commit()


def test_test_case_creation(app):
    with app.app_context():
        project = Project(name="Projeto para Casos")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id,
            title="Caso de Teste 1",
            steps="Passo 1\nPasso 2",
            expected_result="Resultado esperado",
        )
        db.session.add(test_case)
        db.session.commit()

        assert test_case.id is not None
        assert test_case.project_id == project.id
        assert test_case.title == "Caso de Teste 1"
        assert test_case.steps == "Passo 1\nPasso 2"
        assert test_case.expected_result == "Resultado esperado"


def test_test_case_project_relationship(app):
    with app.app_context():
        project = Project(name="Projeto Relacionado")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id,
            title="Caso Relacionado",
            steps="Passo",
            expected_result="Resultado",
        )
        db.session.add(test_case)
        db.session.commit()

        assert test_case.project == project
        assert test_case in project.test_cases


def test_test_run_creation_and_enum_storage(app):
    with app.app_context():
        project = Project(name="Projeto para Runs")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id,
            title="Caso para Run",
            steps="Passo",
            expected_result="Resultado",
        )
        db.session.add(test_case)
        db.session.commit()

        test_run = TestRun(
            test_case_id=test_case.id,
            status=TestRunStatus.PASSED,
            observation="Tudo certo",
        )
        db.session.add(test_run)
        db.session.commit()

        assert test_run.id is not None
        assert test_run.status == TestRunStatus.PASSED
        assert test_run.observation == "Tudo certo"

        # Verifica se o enum é armazenado como string no banco (valor bruto)
        raw_status = db.session.execute(
            text("SELECT status FROM test_runs WHERE id = :id"), {"id": test_run.id}
        ).scalar()
        assert raw_status == "passed"


def test_test_run_all_statuses(app):
    with app.app_context():
        project = Project(name="Projeto Status")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id,
            title="Caso Status",
            steps="Passo",
            expected_result="Resultado",
        )
        db.session.add(test_case)
        db.session.commit()

        for status in TestRunStatus:
            run = TestRun(test_case_id=test_case.id, status=status)
            db.session.add(run)
        db.session.commit()

        runs = TestRun.query.filter_by(test_case_id=test_case.id).all()
        assert len(runs) == 3
        assert {r.status for r in runs} == set(TestRunStatus)


def test_bug_creation_and_enums(app):
    with app.app_context():
        project = Project(name="Projeto Bugs")
        db.session.add(project)
        db.session.commit()

        bug = Bug(
            project_id=project.id,
            title="Bug Crítico",
            description="Descrição do bug",
            severity=BugSeverity.CRITICAL,
            status=BugStatus.OPEN,
        )
        db.session.add(bug)
        db.session.commit()

        assert bug.id is not None
        assert bug.severity == BugSeverity.CRITICAL
        assert bug.status == BugStatus.OPEN

        # Verifica se os enums são armazenados como string no banco (valores brutos)
        raw_bug = db.session.execute(
            text("SELECT severity, status FROM bugs WHERE id = :id"), {"id": bug.id}
        ).fetchone()
        assert raw_bug.severity == "critical"
        assert raw_bug.status == "open"


def test_bug_all_severities_and_statuses(app):
    with app.app_context():
        project = Project(name="Projeto Bug Enums")
        db.session.add(project)
        db.session.commit()

        for severity in BugSeverity:
            for status in BugStatus:
                bug = Bug(
                    project_id=project.id,
                    title=f"Bug {severity.value} {status.value}",
                    severity=severity,
                    status=status,
                )
                db.session.add(bug)
        db.session.commit()

        bugs = Bug.query.filter_by(project_id=project.id).all()
        assert len(bugs) == len(BugSeverity) * len(BugStatus)


def test_delete_project_with_test_cases_blocked(app):
    """Excluir projeto com casos de teste vinculados deve ser bloqueado."""
    with app.app_context():
        project = Project(name="Projeto Com Casos")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id, title="Caso", steps="Passo", expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()

        # Tentar excluir projeto deve falhar por violação de FK
        db.session.delete(project)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # Projeto e caso de teste devem permanecer
        assert db.session.get(Project, project.id) is not None
        assert db.session.get(TestCase, test_case.id) is not None


def test_delete_project_with_bugs_blocked(app):
    """Excluir projeto com bugs vinculados deve ser bloqueado."""
    with app.app_context():
        project = Project(name="Projeto Com Bugs")
        db.session.add(project)
        db.session.commit()

        bug = Bug(
            project_id=project.id, title="Bug", severity=BugSeverity.LOW, status=BugStatus.OPEN
        )
        db.session.add(bug)
        db.session.commit()

        # Tentar excluir projeto deve falhar por violação de FK
        db.session.delete(project)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # Projeto e bug devem permanecer
        assert db.session.get(Project, project.id) is not None
        assert db.session.get(Bug, bug.id) is not None


def test_delete_test_case_with_runs_blocked(app):
    """Excluir caso de teste com execuções vinculadas deve ser bloqueado."""
    with app.app_context():
        project = Project(name="Projeto Para TC")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id, title="Caso", steps="Passo", expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()

        run = TestRun(test_case_id=test_case.id, status=TestRunStatus.PASSED)
        db.session.add(run)
        db.session.commit()

        # Tentar excluir caso de teste deve falhar por violação de FK
        db.session.delete(test_case)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # Caso de teste e execução devem permanecer
        assert db.session.get(TestCase, test_case.id) is not None
        assert db.session.get(TestRun, run.id) is not None


def test_no_cascade_in_test_runs_relationship(app):
    """Verifica que não há cascade delete no relacionamento TestCase.test_runs.
    
    Nota: A regra de não-exclusão de TestRun será implementada na camada de serviço (Fase 2).
    Este teste apenas verifica que o modelo não possui configurações de cascade que
    permitiriam exclusão automática de execuções quando o caso de teste é excluído.
    """
    with app.app_context():
        project = Project(name="Projeto Para Run")
        db.session.add(project)
        db.session.commit()

        test_case = TestCase(
            project_id=project.id, title="Caso", steps="Passo", expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.commit()

        run = TestRun(test_case_id=test_case.id, status=TestRunStatus.PASSED)
        db.session.add(run)
        db.session.commit()

        run_id = run.id

        # Tentar excluir execução - em aplicação real isso seria bloqueado na camada de serviço
        # Aqui testamos que o modelo permite a remoção do objeto, mas na prática
        # a regra de negócio impede. Como não há cascade delete no modelo,
        # a exclusão direta via ORM funcionaria, mas o teste documenta a intenção:
        # não há cascade delete configurado no relacionamento test_case -> test_runs
        test_case_obj = db.session.get(TestCase, test_case.id)
        assert test_case_obj.test_runs.count() == 1

        # Verifica que não há cascade delete no relacionamento
        from sqlalchemy.orm import class_mapper
        mapper = class_mapper(TestCase)
        rel = mapper.relationships['test_runs']
        assert 'delete' not in rel.cascade
        assert 'delete-orphan' not in rel.cascade


def test_timestamps_are_utc(app):
    """Verifica que timestamps são gerados como UTC na aplicação.
    
    O SQLite armazena datetimes como valores naïves (sem tzinfo), mas a aplicação
    deve gerá-los usando datetime.now(timezone.utc). Este teste verifica:
    1. Após flush/commit, os valores default são populados como timezone-aware UTC
    2. Após persistência e recarga, os valores representam o momento correto em UTC
    """
    with app.app_context():
        # Teste 1: Project - verifica que created_at/updated_at usam UTC no momento da criação
        project = Project(name="Projeto UTC")
        db.session.add(project)
        db.session.flush()  # Força a geração dos defaults
        
        # Após flush, os valores devem ser timezone-aware UTC
        assert project.created_at is not None
        assert project.created_at.tzinfo is not None
        assert project.created_at.tzinfo.utcoffset(project.created_at) == timedelta(0)
        assert project.updated_at is not None
        assert project.updated_at.tzinfo is not None
        assert project.updated_at.tzinfo.utcoffset(project.updated_at) == timedelta(0)
        
        db.session.commit()

        # Após persistir e recarregar, verifica que o timestamp está próximo de agora em UTC
        project_reloaded = db.session.get(Project, project.id)
        assert project_reloaded.created_at is not None
        assert project_reloaded.updated_at is not None
        # Verifica que o timestamp criado está próximo de datetime.now(timezone.utc) (tolerância de 5 segundos)
        now_utc = datetime.now(timezone.utc)
        diff_created = abs((now_utc - project_reloaded.created_at.replace(tzinfo=timezone.utc)).total_seconds())
        diff_updated = abs((now_utc - project_reloaded.updated_at.replace(tzinfo=timezone.utc)).total_seconds())
        assert diff_created <= 5, f"created_at difere mais de 5s do now UTC: {diff_created}s"
        assert diff_updated <= 5, f"updated_at difere mais de 5s do now UTC: {diff_updated}s"

        # Teste 2: TestCase
        test_case = TestCase(
            project_id=project.id, title="Caso UTC", steps="Passo", expected_result="Resultado"
        )
        db.session.add(test_case)
        db.session.flush()
        
        assert test_case.created_at is not None
        assert test_case.created_at.tzinfo is not None
        assert test_case.created_at.tzinfo.utcoffset(test_case.created_at) == timedelta(0)
        
        db.session.commit()
        
        # Teste 3: TestRun - run_at
        run = TestRun(test_case_id=test_case.id, status=TestRunStatus.PASSED)
        db.session.add(run)
        db.session.flush()
        
        assert run.run_at is not None
        assert run.run_at.tzinfo is not None
        assert run.run_at.tzinfo.utcoffset(run.run_at) == timedelta(0)
        
        db.session.commit()
        
        # Teste 4: Bug
        bug = Bug(
            project_id=project.id, title="Bug UTC", severity=BugSeverity.LOW, status=BugStatus.OPEN
        )
        db.session.add(bug)
        db.session.flush()
        
        assert bug.created_at is not None
        assert bug.created_at.tzinfo is not None
        assert bug.created_at.tzinfo.utcoffset(bug.created_at) == timedelta(0)
        assert bug.updated_at is not None
        assert bug.updated_at.tzinfo is not None
        assert bug.updated_at.tzinfo.utcoffset(bug.updated_at) == timedelta(0)
        
        db.session.commit()