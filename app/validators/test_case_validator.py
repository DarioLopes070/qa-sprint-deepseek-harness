"""Validadores para o modelo TestCase."""

from typing import Optional
from app.models import TestCase, Project


class TestCaseValidationError(ValueError):
    """Exceção levantada quando a validação de TestCase falha."""
    pass


def validate_test_case_title(title: str) -> str:
    """
    Valida o título do caso de teste.
    
    Regras:
    - Obrigatório
    - Máximo 200 caracteres
    - Não pode ser apenas espaços em branco
    """
    if title is None:
        raise TestCaseValidationError("Título do caso de teste é obrigatório")
    
    title = title.strip()
    if not title:
        raise TestCaseValidationError("Título do caso de teste não pode ser vazio ou apenas espaços")
    
    if len(title) > 200:
        raise TestCaseValidationError("Título do caso de teste não pode exceder 200 caracteres")
    
    return title


def validate_test_case_steps(steps: str) -> str:
    """
    Valida os passos do caso de teste.
    
    Regras:
    - Obrigatório
    - Não pode ser apenas espaços em branco
    - Máximo 65535 caracteres (limite do TEXT no SQLite)
    """
    if steps is None:
        raise TestCaseValidationError("Passos do caso de teste são obrigatórios")
    
    steps = steps.strip()
    if not steps:
        raise TestCaseValidationError("Passos do caso de teste não podem ser vazios ou apenas espaços")
    
    if len(steps) > 65535:
        raise TestCaseValidationError("Passos do caso de teste não podem exceder 65535 caracteres")
    
    return steps


def validate_test_case_expected_result(expected_result: str) -> str:
    """
    Valida o resultado esperado do caso de teste.
    
    Regras:
    - Obrigatório
    - Não pode ser apenas espaços em branco
    - Máximo 65535 caracteres (limite do TEXT no SQLite)
    """
    if expected_result is None:
        raise TestCaseValidationError("Resultado esperado do caso de teste é obrigatório")
    
    expected_result = expected_result.strip()
    if not expected_result:
        raise TestCaseValidationError("Resultado esperado não pode ser vazio ou apenas espaços")
    
    if len(expected_result) > 65535:
        raise TestCaseValidationError("Resultado esperado não pode exceder 65535 caracteres")
    
    return expected_result


def validate_project_exists_for_test_case(project: Optional[Project], project_id: int) -> Project:
    """
    Valida se o projeto existe para associar ao caso de teste.
    """
    if project is None:
        raise TestCaseValidationError(f"Projeto com ID {project_id} não encontrado")
    return project


def validate_test_case_data(
    project_id: int,
    title: str,
    steps: str,
    expected_result: str
) -> dict:
    """
    Valida todos os dados de um caso de teste (exceto project, que é validado separadamente).
    
    Retorna dict com dados validados e limpos.
    """
    return {
        "project_id": project_id,
        "title": validate_test_case_title(title),
        "steps": validate_test_case_steps(steps),
        "expected_result": validate_test_case_expected_result(expected_result),
    }


def validate_test_case_exists(test_case: Optional[TestCase], test_case_id: int) -> TestCase:
    """
    Valida se o caso de teste existe.
    """
    if test_case is None:
        raise TestCaseValidationError(f"Caso de teste com ID {test_case_id} não encontrado")
    return test_case


def validate_test_case_can_be_deleted(test_case: TestCase) -> None:
    """
    Valida se o caso de teste pode ser excluído.
    
    Regras de negócio:
    - Não pode excluir se houver execuções de teste associadas
    """
    if test_case.test_runs.count() > 0:
        raise TestCaseValidationError(
            "Não é possível excluir caso de teste que possui execuções associadas"
        )