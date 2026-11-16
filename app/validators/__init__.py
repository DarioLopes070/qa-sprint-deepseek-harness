"""Pacote de validadores."""

from app.validators.project_validator import (
    ProjectValidationError,
    validate_project_name,
    validate_project_description,
    validate_project_data,
    validate_project_exists,
    validate_project_can_be_deleted,
)

from app.validators.test_case_validator import (
    TestCaseValidationError,
    validate_test_case_title,
    validate_test_case_steps,
    validate_test_case_expected_result,
    validate_project_exists_for_test_case,
    validate_test_case_data,
    validate_test_case_exists,
    validate_test_case_can_be_deleted,
)

from app.validators.test_run_validator import (
    TestRunValidationError,
    validate_test_run_status,
    validate_test_run_observation,
    validate_test_case_exists_for_test_run,
    validate_test_run_data,
    validate_test_run_exists,
    validate_test_run_can_be_deleted,
)

from app.validators.bug_validator import (
    BugValidationError,
    validate_bug_title,
    validate_bug_description,
    validate_bug_severity,
    validate_bug_status,
    validate_project_exists_for_bug,
    validate_bug_data,
    validate_bug_exists,
    validate_bug_can_be_deleted,
)

__all__ = [
    # Project
    "ProjectValidationError",
    "validate_project_name",
    "validate_project_description",
    "validate_project_data",
    "validate_project_exists",
    "validate_project_can_be_deleted",
    # TestCase
    "TestCaseValidationError",
    "validate_test_case_title",
    "validate_test_case_steps",
    "validate_test_case_expected_result",
    "validate_project_exists_for_test_case",
    "validate_test_case_data",
    "validate_test_case_exists",
    "validate_test_case_can_be_deleted",
    # TestRun
    "TestRunValidationError",
    "validate_test_run_status",
    "validate_test_run_observation",
    "validate_test_case_exists_for_test_run",
    "validate_test_run_data",
    "validate_test_run_exists",
    "validate_test_run_can_be_deleted",
    # Bug
    "BugValidationError",
    "validate_bug_title",
    "validate_bug_description",
    "validate_bug_severity",
    "validate_bug_status",
    "validate_project_exists_for_bug",
    "validate_bug_data",
    "validate_bug_exists",
    "validate_bug_can_be_deleted",
]