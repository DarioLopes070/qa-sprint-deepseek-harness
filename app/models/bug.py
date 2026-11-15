import enum
from datetime import datetime, timezone
from app.extensions import db


class BugSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BugStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class Bug(db.Model):
    __tablename__ = "bugs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id"), nullable=False
    )
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    severity = db.Column(
        db.Enum(BugSeverity, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    status = db.Column(
        db.Enum(BugStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=BugStatus.OPEN,
    )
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
    project = db.relationship("Project", back_populates="bugs")

    def __repr__(self) -> str:
        return f"<Bug {self.title} [{self.severity.value}]>"