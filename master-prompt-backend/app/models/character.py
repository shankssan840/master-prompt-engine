import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    base_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    negative_prompt: Mapped[str] = mapped_column(Text, nullable=True, default="")
    reference_image_path: Mapped[str] = mapped_column(String(500), nullable=True)
    model_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    tags: Mapped[dict] = mapped_column(JSON, nullable=True, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    traits: Mapped[list["CharacterTrait"]] = relationship(
        back_populates="character", cascade="all, delete-orphan", lazy="selectin"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "base_prompt": self.base_prompt,
            "negative_prompt": self.negative_prompt,
            "reference_image_path": self.reference_image_path,
            "model_hash": self.model_hash,
            "tags": self.tags,
            "traits": [t.to_dict() for t in self.traits] if self.traits else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class CharacterTrait(Base):
    __tablename__ = "character_traits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    character_id: Mapped[str] = mapped_column(String(36), ForeignKey("characters.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    trait_type: Mapped[str] = mapped_column(String(50), default="static")  # static or dynamic
    category: Mapped[str] = mapped_column(String(100), nullable=True)  # facial, body, clothing, accessory

    character: Mapped["Character"] = relationship(back_populates="traits")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "character_id": self.character_id,
            "name": self.name,
            "value": self.value,
            "weight": self.weight,
            "trait_type": self.trait_type,
            "category": self.category,
        }
