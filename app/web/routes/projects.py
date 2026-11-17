"""Blueprint de rotas para CRUD de Projetos."""

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    session,
)
import hmac

from app.services import (
    create_project,
    get_project,
    get_project_or_404,
    list_projects,
    update_project,
    delete_project,
    ProjectNotFoundError,
    ProjectDeletionError,
)
from app.validators import ProjectValidationError, validate_project_name, validate_project_description
from app.web.forms.project_form import ProjectForm
from sqlalchemy.exc import IntegrityError
from app.models.project import Project
from app import db


projects_bp = Blueprint("projects", __name__, url_prefix="/projects")


def _validate_csrf() -> None:
    """Valida token CSRF em requisições POST. Levanta 400 se inválido/ausente."""
    if request.method != "POST":
        return

    token = session.get("csrf_token")
    submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")

    if not token or not submitted or not hmac.compare_digest(token, submitted):
        abort(400, description="Token CSRF inválido ou ausente")


@projects_bp.before_request
def _csrf_protect():
    _validate_csrf()


@projects_bp.route("/")
def list_projects_view():
    """Lista todos os projetos."""
    projects = list_projects()
    return render_template("projects/list.html", projects=projects)


@projects_bp.route("/novo", methods=["GET", "POST"])
def new_project():
    """Cria um novo projeto."""
    form = ProjectForm(request.form)

    if request.method == "POST" and form.validate():
        validated_name = validate_project_name(form.name.data)
        try:
            project = create_project(validated_name, validate_project_description(form.description.data) if form.description.data else None)
            flash("Projeto criado com sucesso", "success")
            return redirect(url_for("projects.detail_project", project_id=project.id))
        except ProjectValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            existing = Project.query.filter_by(name=validated_name).first()
            if existing:
                form.name.errors.append("Já existe um projeto com este nome")
            else:
                flash("Erro ao criar projeto", "danger")
            db.session.rollback()
        except Exception:
            db.session.rollback()
            flash("Erro ao criar projeto", "danger")

    return render_template("projects/form.html", form=form, action="Criar")


@projects_bp.route("/<int:project_id>")
def detail_project(project_id: int):
    """Detalha um projeto."""
    project = get_project(project_id)
    if project is None:
        abort(404)
    return render_template("projects/detail.html", project=project)


@projects_bp.route("/<int:project_id>/editar", methods=["GET", "POST"])
def edit_project(project_id: int):
    """Edita um projeto existente."""
    project = get_project(project_id)
    if project is None:
        abort(404)

    # Pré-preenche o formulário no GET
    if request.method == "GET":
        form = ProjectForm(data={"name": project.name, "description": project.description})
    else:
        form = ProjectForm(request.form)

    if request.method == "POST" and form.validate():
        validated_name = validate_project_name(form.name.data)
        if "description" not in request.form:
            description = None
            clear_description = False
        elif request.form["description"].strip() == "":
            description = None
            clear_description = True
        else:
            description = validate_project_description(request.form["description"])
            clear_description = False
        try:
            update_project(project_id, validated_name, description, clear_description=clear_description)
            flash("Projeto atualizado com sucesso", "success")
            return redirect(url_for("projects.detail_project", project_id=project_id))
        except ProjectValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            existing = Project.query.filter_by(name=validated_name).filter(Project.id != project_id).first()
            if existing:
                form.name.errors.append("Já existe um projeto com este nome")
            else:
                flash("Erro ao atualizar projeto", "danger")
            db.session.rollback()
        except Exception:
            db.session.rollback()
            flash("Erro ao atualizar projeto", "danger")

    return render_template("projects/form.html", form=form, action="Editar", project=project)


@projects_bp.route("/<int:project_id>/excluir", methods=["POST"])
def delete_project_view(project_id: int):
    """Exclui um projeto (apenas POST)."""
    project = get_project(project_id)
    if project is None:
        abort(404)

    try:
        delete_project(project_id)
        flash("Projeto excluído com sucesso", "success")
        return redirect(url_for("projects.list_projects_view"))
    except ProjectDeletionError as e:
        flash(str(e), "danger")
        return redirect(url_for("projects.detail_project", project_id=project_id))
    except ProjectNotFoundError:
        abort(404)