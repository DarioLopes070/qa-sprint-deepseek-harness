"""Serviços para o modelo TestRun."""

from typing import Optional, List
from datetime import datetime, timezone
from app.extensions import db
from app.models import TestRun, TestCase, TestRunStatus
from app.validators import (
    TestRunValidationError,
    validate_test_run_data,
    validate_test_case_exists_for_test_run,
    validate_test_run_exists,
    validate_test_run_can_be_deleted,
)


class TestRunServiceError(Exception):
    """Exceção base para erros do TestRunService."""
    pass


class TestRunNotFoundError(TestRunServiceError):
    """Levantado quando execução de teste não é encontrada."""
    pass


class TestRunDeletionError(TestRunServiceError):
    """Levantado quando execução de teste não pode ser excluída (MVP)."""
    pass


def create_test_run(
    test_case_id: int,
    status: TestRunStatus,
    observation: Optional[str] = None,
    run_at: Optional[datetime] = None
) -> TestRun:
    """
    Cria uma nova execução de teste.
    
    Args:
        test_case_id: ID do caso de teste
        status: Status da execução (obrigatório: passed, failed, blocked)
        observation: Observação opcional
        run_at: Data/hora da execução (padrão: agora UTC)
        
    Returns:
        TestRun: Execução criada
        
    Raises:
        TestRunValidationError: Se dados inválidos ou caso de teste não existe
    """
    # Valida se caso de teste existe
    test_case = db.session.get(TestCase, test_case_id)
    validate_test_case_exists_for_test_run(test_case, test_case_id)
    
    # Valida dados de entrada
    validated = validate_test_run_data(test_case_id, status, observation)
    
    if run_at is None:
        run_at = datetime.now(timezone.utc)
    elif run_at.tzinfo is None:
        # Se não tem timezone, assume UTC
        run_at = run_at.replace(tzinfo=timezone.utc)
    
    test_run = TestRun(
        test_case_id=validated["test_case_id"],
        status=validated["status"],
        observation=validated["observation"],
        run_at=run_at,
    )
    
    db.session.add(test_run)
    db.session.commit()
    
    return test_run


def get_test_run(test_run_id: int) -> Optional[TestRun]:
    """
    Busca execução de teste por ID.
    
    Args:
        test_run_id: ID da execução
        
    Returns:
        TestRun ou None se não encontrado
    """
    return db.session.get(TestRun, test_run_id)


def get_test_run_or_404(test_run_id: int) -> TestRun:
    """
    Busca execução de teste por ID ou levanta exceção.
    
    Args:
        test_run_id: ID da execução
        
    Returns:
        TestRun
        
    Raises:
        TestRunNotFoundError: Se não encontrado
    """
    test_run = get_test_run(test_run_id)
    if test_run is None:
        raise TestRunNotFoundError(f"Execução de teste com ID {test_run_id} não encontrada")
    return test_run


def list_test_runs(test_case_id: Optional[int] = None) -> List[TestRun]:
    """
    Lista execuções de teste, opcionalmente filtradas por caso de teste.
    
    Args:
        test_case_id: ID do caso de teste para filtrar (opcional)
        
    Returns:
        Lista de execuções de teste
    """
    query = TestRun.query
    
    if test_case_id is not None:
        query = query.filter_by(test_case_id=test_case_id)
    
    return query.order_by(TestRun.run_at.desc()).all()


def list_test_runs_for_test_case(test_case_id: int) -> List[TestRun]:
    """
    Lista execuções de teste de um caso específico, ordenadas por data decrescente.
    
    Args:
        test_case_id: ID do caso de teste
        
    Returns:
        Lista de execuções de teste ordenadas por run_at decrescente
    """
    return TestRun.query.filter_by(test_case_id=test_case_id).order_by(TestRun.run_at.desc()).all()


def update_test_run(
    test_run_id: int,
    status: Optional[TestRunStatus] = None,
    observation: Optional[str] = None
) -> TestRun:
    """
    Atualiza uma execução de teste existente.
    
    Args:
        test_run_id: ID da execução
        status: Novo status (opcional)
        observation: Nova observação (opcional)
        
    Returns:
        TestRun atualizado
        
    Raises:
        TestRunNotFoundError: Se execução não existe
        TestRunValidationError: Se dados inválidos
    """
    test_run = get_test_run_or_404(test_run_id)
    
    if status is not None:
        # Revalida com os dados atuais + novo status
        validated = validate_test_run_data(test_run.test_case_id, status, test_run.observation)
        test_run.status = validated["status"]
    
    if observation is not None:
        validated = validate_test_run_data(test_run.test_case_id, test_run.status, observation)
        test_run.observation = validated["observation"]
    
    db.session.commit()
    
    return test_run


def delete_test_run(test_run_id: int) -> None:
    """
    Exclui uma execução de teste.
    
    REGRA DE NEGÓCIO (MVP): Exclusão de execuções NÃO é permitida.
    
    Args:
        test_run_id: ID da execução
        
    Raises:
        TestRunNotFoundError: Se execução não existe
        TestRunDeletionError: Sempre (não permitido no MVP)
    """
    test_run = get_test_run_or_404(test_run_id)
    
    # Valida se pode ser excluído (sempre falha no MVP)
    try:
        validate_test_run_can_be_deleted(test_run)
    except TestRunValidationError as e:
        raise TestRunDeletionError(str(e))