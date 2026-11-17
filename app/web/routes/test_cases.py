"""Blueprint de rotas para CRUD de Casos de Teste."""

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

from app.services import (
    create_test_case,
    get_test_case,
    get_test_case_or_404,
    list_test_cases,
    update_test_case,
    delete_test_case,
    TestCaseNotFoundError,
    TestCaseDeletionError,
)
from app.validators import (
    TestCaseValidationError,
    validate_test_case_title,
    validate_test_case_steps,
    validate_test_case_expected_result,
    validate_project_exists_for_test_case,
)
from app.web.forms.test_case_form import TestCaseForm
from sqlalchemy.exc import IntegrityError
from app import db
from app.web.utils.csrf import validate_csrf


test_cases_bp = Blueprint("test_cases", __name__, url_prefix="/projects/<int:project_id>/test-cases")


@test_cases_bp.before_request
def _csrf_protect():
    validate_csrf()


@test_cases_bp.route("/")
def list_test_cases_view(project_id):
    """Lista casos de teste de um projeto."""
    from app.services import get_project
    project = get_project(project_id)
    if project is None:
        abort(404)
    cases = list_test_cases(project_id=project_id)
    return render_template("test_cases/list.html", cases=cases, project_id=project_id)


@test_cases_bp.route("/novo", methods=["GET", "POST"])
def new_test_case(project_id):
    """Cria um novo caso de teste."""
    from app.services import get_project
    project = get_project(project_id)
    if project is None:
        abort(404)

    form = TestCaseForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            tc = create_test_case(
                project_id,
                validate_test_case_title(form.title.data),
                validate_test_case_steps(form.steps.data),
                validate_test_case_expected_result(form.expected_result.data),
            )
            flash("Caso de teste criado com sucesso", "success")
            return redirect(url_for("test_cases.detail_test_case", project_id=project_id, tc_id=tc.id))
        except TestCaseValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao criar caso de teste", "danger")
        except Exception:
            db.session.rollback()
            flash("Erro ao criar caso de teste", "danger")

    return render_template("test_cases/form.html", form=form, action="Criar", project_id=project_id)


@test_cases_bp.route("/<int:tc_id>")
def detail_test_case(project_id, tc_id):
    """Detalha um caso de teste."""
    from app.models import TestRun
    tc = get_test_case(tc_id)
    if tc is None or tc.project_id != project_id:
        abort(404)
    # Query test runs ordered by run_at desc
    test_runs = TestRun.query.filter_by(test_case_id=tc.id).order_by(TestRun.run_at.desc()).all()
    return render_template("test_cases/detail.html", test_case=tc, test_runs=test_runs)


@test_cases_bp.route("/<int:tc_id>/editar", methods=["GET", "POST"])
def edit_test_case(project_id, tc_id):
    """Edita um caso de teste existente."""
    tc = get_test_case(tc_id)
    if tc is None or tc.project_id != project_id:
        abort(404)

    if request.method == "GET":
        form = TestCaseForm(data={"title": tc.title, "steps": tc.steps, "expected_result": tc.expected_result})
    else:
        form = TestCaseForm(request.form)

    if request.method == "POST" and form.validate():
        try:
            update_test_case(
                tc_id,
                validate_test_case_title(form.title.data),
                validate_test_case_steps(form.steps.data),
                validate_test_case_expected_result(form.expected_result.data),
            )
            flash("Caso de teste atualizado com sucesso", "success")
            return redirect(url_for("test_cases.detail_test_case", project_id=project_id, tc_id=tc_id))
        except TestCaseValidationError as e:
            flash(str(e), "danger")
        except IntegrityError:
            db.session.rollback()
            flash("Erro ao atualizar caso de teste", "danger")
        except Exception:
            db.session.rollback()
            flash("Erro ao atualizar caso de teste", "danger")

    return render_template("test_cases/form.html", form=form, action="Editar", project_id=project_id)


@test_cases_bp.route("/<int:tc_id>/excluir", methods=["POST"])
def delete_test_case_view(project_id, tc_id):
    """Exclui um caso de teste (apenas POST)."""
    tc = get_test_case(tc_id)
    if tc is None or tc.project_id != project_id:
        abort(404)

    try:
        delete_test_case(tc_id)
        flash("Caso de teste excluído com sucesso", "success")
        return redirect(url_for("test_cases.list_test_cases_view", project_id=project_id))
    except TestCaseDeletionError as e:
        flash(str(e), "danger")
        return redirect(url_for("test_cases.detail_test_case", project_id=project_id, tc_id=tc_id))
    except TestCaseNotFoundError:
        abort(404)