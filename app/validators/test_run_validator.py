"""Validadores para o modelo TestRun."""

from typing import Optional
from app.models import TestRun, TestCase, TestRunStatus


class TestRunValidationError(ValueError):
    """Exceção levantada quando a validação de TestRun falha."""
    pass


def validate_test_run_status(status: TestRunStatus) -> TestRunStatus:
    """
    Valida o status da execução de teste.
    
    Regras:
    - Obrigatório
    - Deve ser um valor válido de TestRunStatus
    """
    if status is None:
        raise TestRunValidationError("Status da execução é obrigatório")
    
    if not isinstance(status, TestRunStatus):
        raise TestRunValidationError(f"Status inválido: {status}. Valores permitidos: passed, failed, blocked")
    
    return status


def validate_test_run_observation(observation: Optional[str]) -> Optional[str]:
    """
    Valida a observação da execução de teste.
    
    Regras:
    - Opcional
    - Se fornecido, máximo 65535 caracteres (limite do TEXT no SQLite)
    """
    if observation is None:
        return None
    
    observation = observation.strip()
    if not observation:
        return None
    
    if len(observation) > 65535:
        raise TestRunValidationError("Observação não pode exceder 65535 caracteres")
    
    return observation


def validate_test_case_exists_for_test_run(test_case: Optional[TestCase], test_case_id: int) -> TestCase:
    """
    Valida se o caso de teste existe para associar à execução.
    """
    if test_case is None:
        raise TestRunValidationError(f"Caso de teste com ID {test_case_id} não encontrado")
    return test_case


def validate_test_run_data(
    test_case_id: int,
    status: TestRunStatus,
    observation: Optional[str] = None
) -> dict:
    """
    Valida todos os dados de uma execução de teste (exceto test_case, validado separadamente).
    
    Retorna dict com dados validados e limpos.
    """
    return {
        "test_case_id": test_case_id,
        "status": validate_test_run_status(status),
        "observation": validate_test_run_observation(observation),
    }


def validate_test_run_exists(test_run: Optional[TestRun], test_run_id: int) -> TestRun:
    """
    Valida se a execução de teste existe.
    """
    if test_run is None:
        raise TestRunValidationError(f"Execução de teste com ID {test_run_id} não encontrada")
    return test_run


def validate_test_run_can_be_deleted(test_run: TestRun) -> None:
    """
    Valida se a execução de teste pode ser excluída.
    
    Regra de negócio (MVP):
    - Exclusão de execuções NÃO é permitida no MVP
    """
    raise TestRunValidationError("Exclusão de execuções de teste não é permitida no MVP")