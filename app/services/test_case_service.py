"""Serviços para o modelo TestCase."""

from typing import Optional, List
from app.extensions import db
from app.models import TestCase, Project
from app.validators import (
    TestCaseValidationError,
    validate_test_case_data,
    validate_project_exists_for_test_case,
    validate_test_case_exists,
    validate_test_case_can_be_deleted,
)


class TestCaseServiceError(Exception):
    """Exceção base para erros do TestCaseService."""
    pass


class TestCaseNotFoundError(TestCaseServiceError):
    """Levantado quando caso de teste não é encontrado."""
    pass


class TestCaseDeletionError(TestCaseServiceError):
    """Levantado quando caso de teste não pode ser excluído devido a dependências."""
    pass


def create_test_case(
    project_id: int,
    title: str,
    steps: str,
    expected_result: str
) -> TestCase:
    """
    Cria um novo caso de teste.
    
    Args:
        project_id: ID do projeto pai
        title: Título do caso de teste (obrigatório, máx 200 chars)
        steps: Passos do teste (obrigatório)
        expected_result: Resultado esperado (obrigatório)
        
    Returns:
        TestCase: Caso de teste criado
        
    Raises:
        TestCaseValidationError: Se dados inválidos ou projeto não existe
        IntegrityError: Se violação de constraint
    """
    # Valida se projeto existe
    project = db.session.get(Project, project_id)
    validate_project_exists_for_test_case(project, project_id)
    
    # Valida dados de entrada
    validated = validate_test_case_data(project_id, title, steps, expected_result)
    
    test_case = TestCase(
        project_id=validated["project_id"],
        title=validated["title"],
        steps=validated["steps"],
        expected_result=validated["expected_result"],
    )
    
    db.session.add(test_case)
    db.session.commit()
    
    return test_case


def get_test_case(test_case_id: int) -> Optional[TestCase]:
    """
    Busca caso de teste por ID.
    
    Args:
        test_case_id: ID do caso de teste
        
    Returns:
        TestCase ou None se não encontrado
    """
    return db.session.get(TestCase, test_case_id)


def get_test_case_or_404(test_case_id: int) -> TestCase:
    """
    Busca caso de teste por ID ou levanta exceção.
    
    Args:
        test_case_id: ID do caso de teste
        
    Returns:
        TestCase
        
    Raises:
        TestCaseNotFoundError: Se não encontrado
    """
    test_case = get_test_case(test_case_id)
    if test_case is None:
        raise TestCaseNotFoundError(f"Caso de teste com ID {test_case_id} não encontrado")
    return test_case


def list_test_cases(project_id: Optional[int] = None) -> List[TestCase]:
    """
    Lista casos de teste, opcionalmente filtrados por projeto.
    
    Args:
        project_id: ID do projeto para filtrar (opcional)
        
    Returns:
        Lista de casos de teste
    """
    query = TestCase.query
    
    if project_id is not None:
        query = query.filter_by(project_id=project_id)
    
    return query.order_by(TestCase.title).all()


def update_test_case(
    test_case_id: int,
    title: Optional[str] = None,
    steps: Optional[str] = None,
    expected_result: Optional[str] = None
) -> TestCase:
    """
    Atualiza um caso de teste existente.
    
    Args:
        test_case_id: ID do caso de teste
        title: Novo título (opcional)
        steps: Novos passos (opcional)
        expected_result: Novo resultado esperado (opcional)
        
    Returns:
        TestCase atualizado
        
    Raises:
        TestCaseNotFoundError: Se caso de teste não existe
        TestCaseValidationError: Se dados inválidos
    """
    test_case = get_test_case_or_404(test_case_id)
    
    # Valida cada campo se fornecido
    if title is not None:
        test_case.title = validate_test_case_data(
            test_case.project_id, title, test_case.steps, test_case.expected_result
        )["title"]
    
    if steps is not None:
        test_case.steps = validate_test_case_data(
            test_case.project_id, test_case.title, steps, test_case.expected_result
        )["steps"]
    
    if expected_result is not None:
        test_case.expected_result = validate_test_case_data(
            test_case.project_id, test_case.title, test_case.steps, expected_result
        )["expected_result"]
    
    db.session.commit()
    
    return test_case


def delete_test_case(test_case_id: int) -> None:
    """
    Exclui um caso de teste.
    
    Args:
        test_case_id: ID do caso de teste
        
    Raises:
        TestCaseNotFoundError: Se caso de teste não existe
        TestCaseDeletionError: Se caso de teste tem execuções associadas
    """
    test_case = get_test_case_or_404(test_case_id)
    
    # Valida se pode ser excluído (regras de negócio)
    try:
        validate_test_case_can_be_deleted(test_case)
    except TestCaseValidationError as e:
        raise TestCaseDeletionError(str(e))
    
    db.session.delete(test_case)
    db.session.commit()