from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.character import Character, CharacterTrait

router = APIRouter(prefix="/api/characters", tags=["characters"])


class TraitCreate(BaseModel):
    name: str
    value: str
    weight: float = 1.0
    trait_type: str = "static"
    category: str = ""


class CharacterCreate(BaseModel):
    name: str
    description: str = ""
    base_prompt: str
    negative_prompt: str = ""
    reference_image_path: str = ""
    model_hash: str = ""
    tags: list[str] = []
    traits: list[TraitCreate] = []


class CharacterUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    base_prompt: str | None = None
    negative_prompt: str | None = None
    reference_image_path: str | None = None
    model_hash: str | None = None
    tags: list[str] | None = None


@router.get("")
async def list_characters(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Character).order_by(Character.updated_at.desc()))
    characters = result.scalars().all()
    return [c.to_dict() for c in characters]


@router.post("")
async def create_character(data: CharacterCreate, db: AsyncSession = Depends(get_db)):
    character = Character(
        name=data.name,
        description=data.description,
        base_prompt=data.base_prompt,
        negative_prompt=data.negative_prompt,
        reference_image_path=data.reference_image_path,
        model_hash=data.model_hash,
        tags=data.tags,
    )
    db.add(character)
    await db.flush()

    for trait_data in data.traits:
        trait = CharacterTrait(
            character_id=character.id,
            name=trait_data.name,
            value=trait_data.value,
            weight=trait_data.weight,
            trait_type=trait_data.trait_type,
            category=trait_data.category,
        )
        db.add(trait)

    await db.commit()
    await db.refresh(character)
    return character.to_dict()


@router.get("/{character_id}")
async def get_character(character_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character.to_dict()


@router.put("/{character_id}")
async def update_character(
    character_id: str, data: CharacterUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)
    return character.to_dict()


@router.delete("/{character_id}")
async def delete_character(character_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    await db.delete(character)
    await db.commit()
    return {"status": "deleted", "id": character_id}


# ── Trait management ──

@router.post("/{character_id}/traits")
async def add_trait(
    character_id: str, data: TraitCreate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    trait = CharacterTrait(
        character_id=character_id,
        name=data.name,
        value=data.value,
        weight=data.weight,
        trait_type=data.trait_type,
        category=data.category,
    )
    db.add(trait)
    await db.commit()
    await db.refresh(trait)
    return trait.to_dict()


@router.put("/{character_id}/traits/{trait_id}")
async def update_trait(
    character_id: str, trait_id: str, data: TraitCreate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CharacterTrait).where(
            CharacterTrait.id == trait_id,
            CharacterTrait.character_id == character_id,
        )
    )
    trait = result.scalar_one_or_none()
    if not trait:
        raise HTTPException(status_code=404, detail="Trait not found")

    trait.name = data.name
    trait.value = data.value
    trait.weight = data.weight
    trait.trait_type = data.trait_type
    trait.category = data.category

    await db.commit()
    await db.refresh(trait)
    return trait.to_dict()


@router.delete("/{character_id}/traits/{trait_id}")
async def delete_trait(
    character_id: str, trait_id: str, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CharacterTrait).where(
            CharacterTrait.id == trait_id,
            CharacterTrait.character_id == character_id,
        )
    )
    trait = result.scalar_one_or_none()
    if not trait:
        raise HTTPException(status_code=404, detail="Trait not found")

    await db.delete(trait)
    await db.commit()
    return {"status": "deleted", "id": trait_id}
