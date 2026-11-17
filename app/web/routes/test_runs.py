"""Blueprint de rotas para Execuções de Teste."""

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
    create_test_run,
    get_test_run,
    get_test_run_or_404,
    list_test_runs_for_test_case,
    update_test_run,
    TestRunNotFoundError,
    TestRunDeletionError,
)
from app.validators import TestRunValidationError
from app.web.forms.test_run_form import TestRunForm
from sqlalchemy.exc import IntegrityError
from app import db
from app.web.utils.csrf import validate_csrf
from app.models import TestRunStatus


test_runs_bp = Blueprint("test_runs", __name__, url_prefix="/projects/<int:project_id>/test-cases/<int:tc_id>/execucoes")


@test_runs_bp.before_request
def _csrf_protect():
    validate_csrf()


def _validate_project_and_test_case(project_id: int, tc_id: int):
    """Valida que o projeto e o caso de teste existem e estão vinculados."""
    from app.services import get_project, get_test_case
    project = get_project(project_id)
    if project is None:
        abort(404)
    tc = get_test_case(tc_id)
    if tc is None or tc.project_id != project_id:
        abort(404)
    return tc


@test_runs_bp.route("/")
def list_test_runs_view(project_id: int, tc_id: int):
    """Lista execuções de um caso de teste (sem paginação)."""
    _validate_project_and_test_case(project_id, tc_id)
    test_runs = list_test_runs_for_test_case(tc_id)
    return render_template("test_runs/list.html", test_runs=test_runs, project_id=project_id, tc_id=tc_id)


@test_runs_bp.route("/nova", methods=["GET", "POST"])
def new_test_run(project_id: int, tc_id: int):
    """Cria uma nova execução de teste. run_at sem fuso é interpretado pelo service como UTC e datas futuras são aceitas, sem validação de negócio."""
    tc = _validate_project_and_test_case(project_id, tc_id)

    form = TestRunForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            status = TestRunStatus(form.status.data)
        except ValueError:
            flash("Status inválido", "danger")
            return render_template("test_runs/form.html", form=form, action="Criar", project_id=project_id, tc_id=tc_id), 400

        try:
            tr = create_test_run(
                test_case_id=tc.id,
                status=status,
                observation=form.observation.data,
                run_at=form.run_at.data if form.run_at.data else None,
            )
            flash("Execução criada com sucesso", "success")
            return redirect(url_for("test_runs.detail_test_run", project_id=project_id, tc_id=tc_id, tr_id=tr.id))
        except TestRunValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao salvar execução", "danger")

    return render_template("test_runs/form.html", form=form, action="Criar", project_id=project_id, tc_id=tc_id)


@test_runs_bp.route("/<int:tr_id>")
def detail_test_run(project_id: int, tc_id: int, tr_id: int):
    """Detalha uma execução de teste."""
    _validate_project_and_test_case(project_id, tc_id)
    try:
        test_run = get_test_run_or_404(tr_id)
    except TestRunNotFoundError:
        abort(404)
    if test_run.test_case_id != tc_id:
        abort(404)
    return render_template("test_runs/detail.html", test_run=test_run, project_id=project_id, tc_id=tc_id)


@test_runs_bp.route("/<int:tr_id>/editar", methods=["GET", "POST"])
def edit_test_run(project_id: int, tc_id: int, tr_id: int):
    """Edita uma execução de teste (status e observação)."""
    _validate_project_and_test_case(project_id, tc_id)
    try:
        test_run = get_test_run_or_404(tr_id)
    except TestRunNotFoundError:
        abort(404)
    if test_run.test_case_id != tc_id:
        abort(404)

    if request.method == "GET":
        form = TestRunForm(data={"status": test_run.status.value, "observation": test_run.observation})
    else:
        form = TestRunForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            status = TestRunStatus(form.status.data)
        except ValueError:
            flash("Status inválido", "danger")
            return render_template("test_runs/form.html", form=form, action="Editar", project_id=project_id, tc_id=tc_id), 400

        try:
            update_test_run(
                test_run_id=tr_id,
                status=status,
                observation=form.observation.data,
            )
            flash("Execução Atualizada com sucesso", "success")
            return redirect(url_for("test_runs.detail_test_run", project_id=project_id, tc_id=tc_id, tr_id=tr_id))
        except TestRunValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao atualizar execução", "danger")

    return render_template("test_runs/form.html", form=form, action="Editar", project_id=project_id, tc_id=tc_id)