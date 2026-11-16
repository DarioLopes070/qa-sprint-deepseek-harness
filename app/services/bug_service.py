"""Serviços para o modelo Bug."""

from typing import Optional, List
from app.extensions import db
from app.models import Bug, Project, BugSeverity, BugStatus
from app.validators import (
    BugValidationError,
    validate_bug_data,
    validate_project_exists_for_bug,
    validate_bug_exists,
    validate_bug_can_be_deleted,
)


class BugServiceError(Exception):
    """Exceção base para erros do BugService."""
    pass


class BugNotFoundError(BugServiceError):
    """Levantado quando bug não é encontrado."""
    pass


class BugDeletionError(BugServiceError):
    """Levantado quando bug não pode ser excluído."""
    pass


def create_bug(
    project_id: int,
    title: str,
    severity: BugSeverity,
    status: BugStatus = BugStatus.OPEN,
    description: Optional[str] = None
) -> Bug:
    """
    Cria um novo bug.
    
    Args:
        project_id: ID do projeto
        title: Título do bug (obrigatório, máx 200 chars)
        severity: Severidade (obrigatório: low, medium, high, critical)
        status: Status (padrão: open)
        description: Descrição opcional
        
    Returns:
        Bug: Bug criado
        
    Raises:
        BugValidationError: Se dados inválidos ou projeto não existe
    """
    # Valida se projeto existe
    project = db.session.get(Project, project_id)
    validate_project_exists_for_bug(project, project_id)
    
    # Valida dados de entrada
    validated = validate_bug_data(project_id, title, severity, status, description)
    
    bug = Bug(
        project_id=validated["project_id"],
        title=validated["title"],
        description=validated["description"],
        severity=validated["severity"],
        status=validated["status"],
    )
    
    db.session.add(bug)
    db.session.commit()
    
    return bug


def get_bug(bug_id: int) -> Optional[Bug]:
    """
    Busca bug por ID.
    
    Args:
        bug_id: ID do bug
        
    Returns:
        Bug ou None se não encontrado
    """
    return db.session.get(Bug, bug_id)


def get_bug_or_404(bug_id: int) -> Bug:
    """
    Busca bug por ID ou levanta exceção.
    
    Args:
        bug_id: ID do bug
        
    Returns:
        Bug
        
    Raises:
        BugNotFoundError: Se não encontrado
    """
    bug = get_bug(bug_id)
    if bug is None:
        raise BugNotFoundError(f"Bug com ID {bug_id} não encontrado")
    return bug


def list_bugs(project_id: Optional[int] = None) -> List[Bug]:
    """
    Lista bugs, opcionalmente filtrados por projeto.
    
    Args:
        project_id: ID do projeto para filtrar (opcional)
        
    Returns:
        Lista de bugs
    """
    query = Bug.query
    
    if project_id is not None:
        query = query.filter_by(project_id=project_id)
    
    return query.order_by(Bug.created_at.desc()).all()


def update_bug(
    bug_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    severity: Optional[BugSeverity] = None,
    status: Optional[BugStatus] = None
) -> Bug:
    """
    Atualiza um bug existente.
    
    Args:
        bug_id: ID do bug
        title: Novo título (opcional)
        description: Nova descrição (opcional)
        severity: Nova severidade (opcional)
        status: Novo status (opcional)
        
    Returns:
        Bug atualizado
        
    Raises:
        BugNotFoundError: Se bug não existe
        BugValidationError: Se dados inválidos
    """
    bug = get_bug_or_404(bug_id)
    
    if title is not None:
        validated = validate_bug_data(
            bug.project_id, title, bug.severity, bug.status, bug.description
        )
        bug.title = validated["title"]
    
    if description is not None:
        validated = validate_bug_data(
            bug.project_id, bug.title, bug.severity, bug.status, description
        )
        bug.description = validated["description"]
    
    if severity is not None:
        validated = validate_bug_data(
            bug.project_id, bug.title, severity, bug.status, bug.description
        )
        bug.severity = validated["severity"]
    
    if status is not None:
        validated = validate_bug_data(
            bug.project_id, bug.title, bug.severity, status, bug.description
        )
        bug.status = validated["status"]
    
    db.session.commit()
    
    return bug


def delete_bug(bug_id: int) -> None:
    """
    Exclui um bug.
    
    Args:
        bug_id: ID do bug
        
    Raises:
        BugNotFoundError: Se bug não existe
        BugDeletionError: Se bug não pode ser excluído (não há dependências no modelo atual)
    """
    bug = get_bug_or_404(bug_id)
    
    # Valida se pode ser excluído (regras de negócio)
    try:
        validate_bug_can_be_deleted(bug)
    except BugValidationError as e:
        raise BugDeletionError(str(e))
    
    db.session.delete(bug)
    db.session.commit()