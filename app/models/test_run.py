import enum
from datetime import datetime, timezone
from app.extensions import db


class TestRunStatus(str, enum.Enum):
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"


class TestRun(db.Model):
    __tablename__ = "test_runs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    test_case_id = db.Column(
        db.Integer, db.ForeignKey("test_cases.id"), nullable=False
    )
    status = db.Column(
        db.Enum(TestRunStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    observation = db.Column(db.Text, nullable=True)
    run_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relacionamentos
    test_case = db.relationship("TestCase", back_populates="test_runs")

    def __repr__(self) -> str:
        return f"<TestRun {self.status.value} @ {self.run_at.isoformat()}>"