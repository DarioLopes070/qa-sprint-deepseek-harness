"""Validadores para o modelo Project."""

from typing import Optional
from app.models import Project


class ProjectValidationError(ValueError):
    """Exceção levantada quando a validação de Project falha."""
    pass


def validate_project_name(name: str) -> str:
    """
    Valida o nome do projeto.
    
    Regras:
    - Obrigatório
    - Máximo 120 caracteres
    - Não pode ser apenas espaços em branco
    """
    if name is None:
        raise ProjectValidationError("Nome do projeto é obrigatório")
    
    name = name.strip()
    if not name:
        raise ProjectValidationError("Nome do projeto não pode ser vazio ou apenas espaços")
    
    if len(name) > 120:
        raise ProjectValidationError("Nome do projeto não pode exceder 120 caracteres")
    
    return name


def validate_project_description(description: Optional[str]) -> Optional[str]:
    """
    Valida a descrição do projeto.
    
    Regras:
    - Opcional
    - Se fornecido, máximo 65535 caracteres (limite do TEXT no SQLite)
    """
    if description is None:
        return None
    
    description = description.strip()
    if not description:
        return None
    
    if len(description) > 65535:
        raise ProjectValidationError("Descrição do projeto não pode exceder 65535 caracteres")
    
    return description


def validate_project_data(name: str, description: Optional[str] = None) -> dict:
    """
    Valida todos os dados de um projeto.
    
    Retorna dict com dados validados e limpos.
    """
    return {
        "name": validate_project_name(name),
        "description": validate_project_description(description),
    }


def validate_project_exists(project: Optional[Project], project_id: int) -> Project:
    """
    Valida se o projeto existe.
    
    Levanta ProjectValidationError se não existir.
    """
    if project is None:
        raise ProjectValidationError(f"Projeto com ID {project_id} não encontrado")
    return project


def validate_project_can_be_deleted(project: Project) -> None:
    """
    Valida se o projeto pode ser excluído.
    
    Regras de negócio:
    - Não pode excluir se houver casos de teste associados
    - Não pode excluir se houver bugs associados
    - Execuções de teste só existem via casos de teste (FK), já cobertos pelo primeiro bloqueio
    """
    if project.test_cases.count() > 0:
        raise ProjectValidationError(
            "Não é possível excluir projeto que possui casos de teste associados"
        )
    
    if project.bugs.count() > 0:
        raise ProjectValidationError(
            "Não é possível excluir projeto que possui bugs associados"
        )