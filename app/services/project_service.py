"""Serviços para o modelo Project."""

from typing import Optional, List
from app.extensions import db
from app.models import Project
from app.validators import (
    ProjectValidationError,
    validate_project_data,
    validate_project_exists,
    validate_project_can_be_deleted,
)


class ProjectServiceError(Exception):
    """Exceção base para erros do ProjectService."""
    pass


class ProjectNotFoundError(ProjectServiceError):
    """Levantado quando projeto não é encontrado."""
    pass


class ProjectDeletionError(ProjectServiceError):
    """Levantado quando projeto não pode ser excluído devido a dependências."""
    pass


def create_project(name: str, description: Optional[str] = None) -> Project:
    """
    Cria um novo projeto.
    
    Args:
        name: Nome do projeto (obrigatório, máx 120 chars)
        description: Descrição opcional
        
    Returns:
        Project: Projeto criado
        
    Raises:
        ProjectValidationError: Se dados inválidos
        IntegrityError: Se nome duplicado (unique constraint)
    """
    # Valida dados de entrada
    validated = validate_project_data(name, description)
    
    project = Project(
        name=validated["name"],
        description=validated["description"],
    )
    
    db.session.add(project)
    db.session.commit()
    
    return project


def get_project(project_id: int) -> Optional[Project]:
    """
    Busca projeto por ID.
    
    Args:
        project_id: ID do projeto
        
    Returns:
        Project ou None se não encontrado
    """
    return db.session.get(Project, project_id)


def get_project_or_404(project_id: int) -> Project:
    """
    Busca projeto por ID ou levanta exceção.
    
    Args:
        project_id: ID do projeto
        
    Returns:
        Project
        
    Raises:
        ProjectNotFoundError: Se não encontrado
    """
    project = get_project(project_id)
    if project is None:
        raise ProjectNotFoundError(f"Projeto com ID {project_id} não encontrado")
    return project


def list_projects() -> List[Project]:
    """
    Lista todos os projetos ordenados por nome.
    
    Returns:
        Lista de projetos
    """
    return Project.query.order_by(Project.name).all()


def update_project(project_id: int, name: Optional[str] = None, description: Optional[str] = None) -> Project:
    """
    Atualiza um projeto existente.
    
    Args:
        project_id: ID do projeto
        name: Novo nome (opcional)
        description: Nova descrição (opcional)
        
    Returns:
        Project atualizado
        
    Raises:
        ProjectNotFoundError: Se projeto não existe
        ProjectValidationError: Se dados inválidos
        IntegrityError: Se nome duplicado
    """
    project = get_project_or_404(project_id)
    
    if name is not None:
        validated_name = validate_project_data(name, project.description)["name"]
        project.name = validated_name
    
    if description is not None:
        validated_desc = validate_project_data(project.name, description)["description"]
        project.description = validated_desc
    
    db.session.commit()
    
    return project


def delete_project(project_id: int) -> None:
    """
    Exclui um projeto.
    
    Args:
        project_id: ID do projeto
        
    Raises:
        ProjectNotFoundError: Se projeto não existe
        ProjectDeletionError: Se projeto tem dependências (casos de teste, bugs, execuções)
    """
    project = get_project_or_404(project_id)
    
    # Valida se pode ser excluído (regras de negócio)
    try:
        validate_project_can_be_deleted(project)
    except ProjectValidationError as e:
        raise ProjectDeletionError(str(e))
    
    db.session.delete(project)
    db.session.commit()