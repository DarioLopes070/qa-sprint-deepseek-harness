"""Blueprint de rotas para Dashboard."""

from flask import (
    Blueprint,
    render_template,
    request,
)

from app.services import (
    list_projects,
    list_test_cases,
    list_test_runs,
    list_bugs,
    get_project,
)
from app.models import TestRun, TestCase, Bug, TestRunStatus, BugSeverity, BugStatus
from sqlalchemy import func
from app import db


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("")
def dashboard_view():
    """Dashboard com métricas e filtros."""
    # Obter e validar parâmetros de filtro
    project_id = request.args.get("project_id", type=str)
    severity = request.args.get("severity", type=str)
    status = request.args.get("status", type=str)
    run_status = request.args.get("run_status", type=str)

    # Obter lista de projetos uma única vez (para total e para o seletor)
    all_projects = list_projects()
    total_projects = len(all_projects)

    # Validar project_id
    project = None
    if project_id:
        try:
            pid = int(project_id)
            if pid > 0:
                project = get_project(pid)
        except (ValueError, TypeError):
            pass

    # Totais globais (sempre sem filtro)
    total_test_cases = len(list_test_cases())
    total_test_runs = len(list_test_runs())
    total_bugs = len(list_bugs())

    # Distribuições com filtros
    # Execuções por Status
    runs_query = db.session.query(TestRun.status, func.count(TestRun.id))
    if project:
        runs_query = runs_query.join(TestCase, TestRun.test_case_id == TestCase.id).filter(TestCase.project_id == project.id)
    if run_status:
        try:
            rs = TestRunStatus(run_status)
            runs_query = runs_query.filter(TestRun.status == rs)
        except ValueError:
            pass
    runs_by_status = runs_query.group_by(TestRun.status).all()

    # Bugs por Severidade
    bugs_sev_query = db.session.query(Bug.severity, func.count(Bug.id))
    if project:
        bugs_sev_query = bugs_sev_query.filter(Bug.project_id == project.id)
    if severity:
        try:
            sev = BugSeverity(severity)
            bugs_sev_query = bugs_sev_query.filter(Bug.severity == sev)
        except ValueError:
            pass
    bugs_by_severity = bugs_sev_query.group_by(Bug.severity).all()

    # Bugs por Status
    bugs_status_query = db.session.query(Bug.status, func.count(Bug.id))
    if project:
        bugs_status_query = bugs_status_query.filter(Bug.project_id == project.id)
    if status:
        try:
            st = BugStatus(status)
            bugs_status_query = bugs_status_query.filter(Bug.status == st)
        except ValueError:
            pass
    bugs_by_status = bugs_status_query.group_by(Bug.status).all()

    # Converter para dicts com keys = enum.value
    runs_by_status_dict = {r[0].value: r[1] for r in runs_by_status}
    bugs_by_severity_dict = {b[0].value: b[1] for b in bugs_by_severity}
    bugs_by_status_dict = {b[0].value: b[1] for b in bugs_by_status}

    return render_template(
        "dashboard/index.html",
        total_projects=total_projects,
        total_test_cases=total_test_cases,
        total_test_runs=total_test_runs,
        total_bugs=total_bugs,
        runs_by_status=runs_by_status_dict,
        bugs_by_severity=bugs_by_severity_dict,
        bugs_by_status=bugs_by_status_dict,
        project=project,
        all_projects=all_projects,
        project_id=project_id,
        severity=severity,
        status=status,
        run_status=run_status,
    )