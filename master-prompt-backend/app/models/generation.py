import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Integer, Float, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class GenerationBranch(Base):
    __tablename__ = "generation_branches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    character_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="main")
    parent_branch_id: Mapped[str] = mapped_column(String(36), ForeignKey("generation_branches.id"), nullable=True)
    fork_point_record_id: Mapped[str] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    records: Mapped[list["GenerationRecord"]] = relationship(
        back_populates="branch", cascade="all, delete-orphan", lazy="selectin"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "character_id": self.character_id,
            "name": self.name,
            "parent_branch_id": self.parent_branch_id,
            "fork_point_record_id": self.fork_point_record_id,
            "record_count": len(self.records) if self.records else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class GenerationRecord(Base):
    """Each generation is a 'commit' in the version control system."""
    __tablename__ = "generation_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    branch_id: Mapped[str] = mapped_column(String(36), ForeignKey("generation_branches.id"), nullable=False)
    character_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    parent_record_id: Mapped[str] = mapped_column(String(36), nullable=True)

    prompt_used: Mapped[str] = mapped_column(Text, nullable=False)
    negative_prompt_used: Mapped[str] = mapped_column(Text, nullable=True, default="")
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    model_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    sampler: Mapped[str] = mapped_column(String(50), nullable=True)
    steps: Mapped[int] = mapped_column(Integer, nullable=True)
    cfg_scale: Mapped[float] = mapped_column(Float, nullable=True)
    width: Mapped[int] = mapped_column(Integer, nullable=True)
    height: Mapped[int] = mapped_column(Integer, nullable=True)

    image_path: Mapped[str] = mapped_column(String(500), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    weight_snapshot: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    commit_message: Mapped[str] = mapped_column(Text, nullable=True, default="")

    quality_score: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    branch: Mapped["GenerationBranch"] = relationship(back_populates="records")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "branch_id": self.branch_id,
            "character_id": self.character_id,
            "parent_record_id": self.parent_record_id,
            "prompt_used": self.prompt_used,
            "negative_prompt_used": self.negative_prompt_used,
            "seed": self.seed,
            "model_hash": self.model_hash,
            "sampler": self.sampler,
            "steps": self.steps,
            "cfg_scale": self.cfg_scale,
            "width": self.width,
            "height": self.height,
            "image_path": self.image_path,
            "metadata_json": self.metadata_json,
            "weight_snapshot": self.weight_snapshot,
            "commit_message": self.commit_message,
            "quality_score": self.quality_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
