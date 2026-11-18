"""Blueprint de rotas para Bugs."""

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
)

from app.services import (
    create_bug,
    get_bug_or_404,
    list_bugs,
    update_bug,
    BugNotFoundError,
    get_project_or_404,
    ProjectNotFoundError,
)
from app.validators import BugValidationError
from app.web.forms.bug_form import BugForm
from sqlalchemy.exc import IntegrityError
from app import db
from app.web.utils.csrf import validate_csrf
from app.models import BugSeverity, BugStatus


bugs_bp = Blueprint("bugs", __name__, url_prefix="/projects/<int:project_id>/bugs")


@bugs_bp.before_request
def _csrf_protect():
    validate_csrf()


def _validate_project_and_bug(project_id: int, bug_id: int):
    """Valida que o projeto e o bug existem e estão vinculados."""
    try:
        get_project_or_404(project_id)
    except ProjectNotFoundError:
        abort(404)
    try:
        bug = get_bug_or_404(bug_id)
    except BugNotFoundError:
        abort(404)
    if bug.project_id != project_id:
        abort(404)
    return bug


@bugs_bp.route("/")
def list_bugs_view(project_id: int):
    """Lista bugs de um projeto (sem paginação)."""
    try:
        get_project_or_404(project_id)
    except ProjectNotFoundError:
        abort(404)
    bugs = list_bugs(project_id)
    return render_template("bugs/list.html", bugs=bugs, project_id=project_id)


@bugs_bp.route("/novo", methods=["GET", "POST"])
def new_bug(project_id: int):
    """Cria um novo bug."""
    try:
        get_project_or_404(project_id)
    except ProjectNotFoundError:
        abort(404)

    form = BugForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            severity = BugSeverity(form.severity.data)
        except ValueError:
            flash("Severidade inválida", "danger")
            return render_template("bugs/form.html", form=form, action="Criar", project_id=project_id), 400

        try:
            status = BugStatus(form.status.data)
        except ValueError:
            flash("Status inválido", "danger")
            return render_template("bugs/form.html", form=form, action="Criar", project_id=project_id), 400

        try:
            bug = create_bug(
                project_id=project_id,
                title=form.title.data,
                severity=severity,
                status=status,
                description=form.description.data,
            )
            flash("Bug criado com sucesso", "success")
            return redirect(url_for("bugs.detail_bug", project_id=project_id, bug_id=bug.id))
        except BugValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao salvar bug", "danger")

    return render_template("bugs/form.html", form=form, action="Criar", project_id=project_id)


@bugs_bp.route("/<int:bug_id>")
def detail_bug(project_id: int, bug_id: int):
    """Detalha um bug."""
    bug = _validate_project_and_bug(project_id, bug_id)
    return render_template("bugs/detail.html", bug=bug, project_id=project_id)


@bugs_bp.route("/<int:bug_id>/editar", methods=["GET", "POST"])
def edit_bug(project_id: int, bug_id: int):
    """Edita um bug (título, descrição, severidade, status)."""
    bug = _validate_project_and_bug(project_id, bug_id)

    if request.method == "GET":
        form = BugForm(data={
            "title": bug.title,
            "description": bug.description,
            "severity": bug.severity.value,
            "status": bug.status.value,
        })
    else:
        form = BugForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            severity = BugSeverity(form.severity.data)
        except ValueError:
            flash("Severidade inválida", "danger")
            return render_template("bugs/form.html", form=form, action="Editar", project_id=project_id, bug_id=bug_id), 400

        try:
            status = BugStatus(form.status.data)
        except ValueError:
            flash("Status inválido", "danger")
            return render_template("bugs/form.html", form=form, action="Editar", project_id=project_id, bug_id=bug_id), 400

        try:
            updated = update_bug(
                bug_id=bug_id,
                title=form.title.data,
                description=form.description.data,
                severity=severity,
                status=status,
            )
            flash("Bug atualizado com sucesso", "success")
            return redirect(url_for("bugs.detail_bug", project_id=project_id, bug_id=updated.id))
        except BugValidationError as e:
            db.session.rollback()
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao atualizar bug", "danger")

    return render_template("bugs/form.html", form=form, action="Editar", project_id=project_id, bug_id=bug_id)