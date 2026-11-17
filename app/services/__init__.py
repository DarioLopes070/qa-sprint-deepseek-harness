"""Pacote de serviços."""

from app.services.project_service import (
    ProjectServiceError,
    ProjectNotFoundError,
    ProjectDeletionError,
    create_project,
    get_project,
    get_project_or_404,
    list_projects,
    update_project,
    delete_project,
)

from app.services.test_case_service import (
    TestCaseServiceError,
    TestCaseNotFoundError,
    TestCaseDeletionError,
    create_test_case,
    get_test_case,
    get_test_case_or_404,
    list_test_cases,
    update_test_case,
    delete_test_case,
)

from app.services.test_run_service import (
    TestRunServiceError,
    TestRunNotFoundError,
    TestRunDeletionError,
    create_test_run,
    get_test_run,
    get_test_run_or_404,
    list_test_runs,
    list_test_runs_for_test_case,
    update_test_run,
    delete_test_run,
)

from app.services.bug_service import (
    BugServiceError,
    BugNotFoundError,
    BugDeletionError,
    create_bug,
    get_bug,
    get_bug_or_404,
    list_bugs,
    update_bug,
    delete_bug,
)

__all__ = [
    # Project
    "ProjectServiceError",
    "ProjectNotFoundError",
    "ProjectDeletionError",
    "create_project",
    "get_project",
    "get_project_or_404",
    "list_projects",
    "update_project",
    "delete_project",
    # TestCase
    "TestCaseServiceError",
    "TestCaseNotFoundError",
    "TestCaseDeletionError",
    "create_test_case",
    "get_test_case",
    "get_test_case_or_404",
    "list_test_cases",
    "update_test_case",
    "delete_test_case",
    # TestRun
    "TestRunServiceError",
    "TestRunNotFoundError",
    "TestRunDeletionError",
    "create_test_run",
    "get_test_run",
    "get_test_run_or_404",
    "list_test_runs",
    "list_test_runs_for_test_case",
    "update_test_run",
    "delete_test_run",
    # Bug
    "BugServiceError",
    "BugNotFoundError",
    "BugDeletionError",
    "create_bug",
    "get_bug",
    "get_bug_or_404",
    "list_bugs",
    "update_bug",
    "delete_bug",
]