import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Float, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    template: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    category: Mapped[str] = mapped_column(String(100), nullable=True)
    max_tokens: Mapped[int] = mapped_column(Integer, default=75)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "template": self.template,
            "variables": self.variables,
            "category": self.category,
            "max_tokens": self.max_tokens,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class GeneratedPrompt(Base):
    __tablename__ = "generated_prompts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    character_id: Mapped[str] = mapped_column(String(36), nullable=True)
    template_id: Mapped[str] = mapped_column(String(36), nullable=True)
    compiled_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    compiled_negative: Mapped[str] = mapped_column(Text, nullable=True, default="")
    token_count: Mapped[int] = mapped_column(Integer, default=0)
    weight_map: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    variables_used: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    quality_score: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "character_id": self.character_id,
            "template_id": self.template_id,
            "compiled_prompt": self.compiled_prompt,
            "compiled_negative": self.compiled_negative,
            "token_count": self.token_count,
            "weight_map": self.weight_map,
            "variables_used": self.variables_used,
            "quality_score": self.quality_score,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
