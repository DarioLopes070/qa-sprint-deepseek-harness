from datetime import datetime, timezone
from app.extensions import db


class TestCase(db.Model):
    __tablename__ = "test_cases"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id"), nullable=False
    )
    title = db.Column(db.String(200), nullable=False)
    steps = db.Column(db.Text, nullable=False)
    expected_result = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relacionamentos
    project = db.relationship("Project", back_populates="test_cases")
    test_runs = db.relationship(
        "TestRun", back_populates="test_case", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<TestCase {self.title}>"