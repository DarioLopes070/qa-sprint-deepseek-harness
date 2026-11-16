"""Validadores para o modelo Bug."""

from typing import Optional
from app.models import Bug, Project, BugSeverity, BugStatus


class BugValidationError(ValueError):
    """Exceção levantada quando a validação de Bug falha."""
    pass


def validate_bug_title(title: str) -> str:
    """
    Valida o título do bug.
    
    Regras:
    - Obrigatório
    - Máximo 200 caracteres
    - Não pode ser apenas espaços em branco
    """
    if title is None:
        raise BugValidationError("Título do bug é obrigatório")
    
    title = title.strip()
    if not title:
        raise BugValidationError("Título do bug não pode ser vazio ou apenas espaços")
    
    if len(title) > 200:
        raise BugValidationError("Título do bug não pode exceder 200 caracteres")
    
    return title


def validate_bug_description(description: Optional[str]) -> Optional[str]:
    """
    Valida a descrição do bug.
    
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
        raise BugValidationError("Descrição do bug não pode exceder 65535 caracteres")
    
    return description


def validate_bug_severity(severity: BugSeverity) -> BugSeverity:
    """
    Valida a severidade do bug.
    
    Regras:
    - Obrigatório
    - Deve ser um valor válido de BugSeverity
    """
    if severity is None:
        raise BugValidationError("Severidade do bug é obrigatória")
    
    if not isinstance(severity, BugSeverity):
        raise BugValidationError(
            f"Severidade inválida: {severity}. Valores permitidos: low, medium, high, critical"
        )
    
    return severity


def validate_bug_status(status: BugStatus) -> BugStatus:
    """
    Valida o status do bug.
    
    Regras:
    - Obrigatório
    - Deve ser um valor válido de BugStatus
    """
    if status is None:
        raise BugValidationError("Status do bug é obrigatório")
    
    if not isinstance(status, BugStatus):
        raise BugValidationError(
            f"Status inválido: {status}. Valores permitidos: open, in_progress, resolved"
        )
    
    return status


def validate_project_exists_for_bug(project: Optional[Project], project_id: int) -> Project:
    """
    Valida se o projeto existe para associar ao bug.
    """
    if project is None:
        raise BugValidationError(f"Projeto com ID {project_id} não encontrado")
    return project


def validate_bug_data(
    project_id: int,
    title: str,
    severity: BugSeverity,
    status: BugStatus = BugStatus.OPEN,
    description: Optional[str] = None
) -> dict:
    """
    Valida todos os dados de um bug (exceto project, validado separadamente).
    
    Retorna dict com dados validados e limpos.
    """
    return {
        "project_id": project_id,
        "title": validate_bug_title(title),
        "description": validate_bug_description(description),
        "severity": validate_bug_severity(severity),
        "status": validate_bug_status(status),
    }


def validate_bug_exists(bug: Optional[Bug], bug_id: int) -> Bug:
    """
    Valida se o bug existe.
    """
    if bug is None:
        raise BugValidationError(f"Bug com ID {bug_id} não encontrado")
    return bug


def validate_bug_can_be_deleted(bug: Bug) -> None:
    """
    Valida se o bug pode ser excluído.
    
    Regras de negócio:
    - Bugs podem ser excluídos livremente (não têm dependências no modelo atual)
    """
    # Bugs não têm relacionamentos que impeçam exclusão no modelo atual
    pass