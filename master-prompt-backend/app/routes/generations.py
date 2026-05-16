from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.generation import GenerationRecord, GenerationBranch
from app.engines.version_control import VersionControlEngine, GenerationCommit
from app.engines.seed_anchoring import SeedAnchorEngine

router = APIRouter(prefix="/api/generations", tags=["generations"])

vc_engine = VersionControlEngine()
seed_engine = SeedAnchorEngine()


class BranchCreate(BaseModel):
    character_id: str
    name: str = "main"
    parent_branch_id: str | None = None
    fork_point_record_id: str | None = None


class RecordCreate(BaseModel):
    branch_id: str
    character_id: str
    parent_record_id: str | None = None
    prompt_used: str
    negative_prompt_used: str = ""
    seed: int
    model_hash: str = ""
    sampler: str = "Euler a"
    steps: int = 20
    cfg_scale: float = 7.0
    width: int = 512
    height: int = 512
    image_path: str = ""
    weight_snapshot: dict = {}
    metadata_json: dict = {}
    commit_message: str = ""


class MergeRequest(BaseModel):
    record_id_a: str
    record_id_b: str
    merge_ratio: float = 0.5


class SeedAnchorRequest(BaseModel):
    seed: int
    character_id: str


class SeedVariationRequest(BaseModel):
    anchor_seed: int
    count: int = 5
    min_strength: float = 0.05
    max_strength: float = 0.35


class SeedBlendRequest(BaseModel):
    seed_a: int
    seed_b: int
    blend_ratio: float = 0.5


# ── Branches ──

@router.get("/branches")
async def list_branches(
    character_id: str | None = None, db: AsyncSession = Depends(get_db)
):
    query = select(GenerationBranch).order_by(GenerationBranch.created_at.desc())
    if character_id:
        query = query.where(GenerationBranch.character_id == character_id)
    result = await db.execute(query)
    branches = result.scalars().all()
    return [b.to_dict() for b in branches]


@router.post("/branches")
async def create_branch(data: BranchCreate, db: AsyncSession = Depends(get_db)):
    branch = GenerationBranch(
        character_id=data.character_id,
        name=data.name,
        parent_branch_id=data.parent_branch_id,
        fork_point_record_id=data.fork_point_record_id,
    )
    db.add(branch)
    await db.commit()
    await db.refresh(branch)
    return branch.to_dict()


# ── Records (Commits) ──

@router.get("/records")
async def list_records(
    branch_id: str | None = None,
    character_id: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(GenerationRecord).order_by(GenerationRecord.created_at.desc()).limit(limit)
    if branch_id:
        query = query.where(GenerationRecord.branch_id == branch_id)
    if character_id:
        query = query.where(GenerationRecord.character_id == character_id)
    result = await db.execute(query)
    records = result.scalars().all()
    return [r.to_dict() for r in records]


@router.post("/records")
async def create_record(data: RecordCreate, db: AsyncSession = Depends(get_db)):
    record = GenerationRecord(
        branch_id=data.branch_id,
        character_id=data.character_id,
        parent_record_id=data.parent_record_id,
        prompt_used=data.prompt_used,
        negative_prompt_used=data.negative_prompt_used,
        seed=data.seed,
        model_hash=data.model_hash,
        sampler=data.sampler,
        steps=data.steps,
        cfg_scale=data.cfg_scale,
        width=data.width,
        height=data.height,
        image_path=data.image_path,
        weight_snapshot=data.weight_snapshot,
        metadata_json=data.metadata_json,
        commit_message=data.commit_message,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record.to_dict()


@router.get("/records/{record_id}")
async def get_record(record_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(GenerationRecord).where(GenerationRecord.id == record_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record.to_dict()


# ── Diff & Merge ──

@router.post("/diff")
async def diff_records(
    record_id_a: str, record_id_b: str, db: AsyncSession = Depends(get_db)
):
    """Calculate diff between two generation records."""
    result_a = await db.execute(select(GenerationRecord).where(GenerationRecord.id == record_id_a))
    result_b = await db.execute(select(GenerationRecord).where(GenerationRecord.id == record_id_b))
    rec_a = result_a.scalar_one_or_none()
    rec_b = result_b.scalar_one_or_none()

    if not rec_a or not rec_b:
        raise HTTPException(status_code=404, detail="Record not found")

    commit_a = GenerationCommit(
        prompt=rec_a.prompt_used,
        negative_prompt=rec_a.negative_prompt_used or "",
        seed=rec_a.seed,
        model_hash=rec_a.model_hash or "",
        weight_snapshot=rec_a.weight_snapshot or {},
    )
    commit_b = GenerationCommit(
        prompt=rec_b.prompt_used,
        negative_prompt=rec_b.negative_prompt_used or "",
        seed=rec_b.seed,
        model_hash=rec_b.model_hash or "",
        weight_snapshot=rec_b.weight_snapshot or {},
    )

    diff = vc_engine.diff_commits(commit_a, commit_b)

    return {
        "added_tokens": diff.added_tokens,
        "removed_tokens": diff.removed_tokens,
        "weight_changes": diff.weight_changes,
        "seed_changed": diff.seed_changed,
        "model_changed": diff.model_changed,
        "summary": diff.summary,
    }


@router.post("/merge")
async def merge_records(data: MergeRequest, db: AsyncSession = Depends(get_db)):
    """Merge two generation records' prompts."""
    result_a = await db.execute(select(GenerationRecord).where(GenerationRecord.id == data.record_id_a))
    result_b = await db.execute(select(GenerationRecord).where(GenerationRecord.id == data.record_id_b))
    rec_a = result_a.scalar_one_or_none()
    rec_b = result_b.scalar_one_or_none()

    if not rec_a or not rec_b:
        raise HTTPException(status_code=404, detail="Record not found")

    merged = vc_engine.merge_prompts(
        prompt_a=rec_a.prompt_used,
        prompt_b=rec_b.prompt_used,
        weights_a=rec_a.weight_snapshot or {},
        weights_b=rec_b.weight_snapshot or {},
        merge_ratio=data.merge_ratio,
    )

    return merged


@router.get("/graph/{character_id}")
async def get_history_graph(character_id: str, db: AsyncSession = Depends(get_db)):
    """Get visual graph data for a character's generation history."""
    result = await db.execute(
        select(GenerationRecord)
        .where(GenerationRecord.character_id == character_id)
        .order_by(GenerationRecord.created_at.asc())
    )
    records = result.scalars().all()
    record_dicts = [r.to_dict() for r in records]

    graph = vc_engine.build_history_graph(record_dicts)
    return graph


# ── Seed Anchoring ──

@router.post("/seed/anchor")
async def anchor_seed(data: SeedAnchorRequest):
    """Register a golden seed for a character."""
    return seed_engine.anchor_seed(data.seed, data.character_id)


@router.post("/seed/variations")
async def generate_seed_variations(data: SeedVariationRequest):
    """Generate a series of seed variations from an anchor."""
    variations = seed_engine.generate_variational_series(
        anchor_seed=data.anchor_seed,
        count=data.count,
        strength_range=(data.min_strength, data.max_strength),
    )
    return [
        {
            "seed": v.seed,
            "variation_strength": v.variation_strength,
            "deviation_estimate": v.deviation_estimate,
            "method": v.method,
            "parent_seed": v.parent_seed,
        }
        for v in variations
    ]


@router.post("/seed/blend")
async def blend_seeds(data: SeedBlendRequest):
    """Blend two seeds together for character merging."""
    return seed_engine.blend_seeds(data.seed_a, data.seed_b, data.blend_ratio)


@router.get("/seed/params")
async def get_seed_params(
    anchor_seed: int,
    variation_strength: float = 0.15,
    use_subseed: bool = True,
):
    """Get generation parameters for API calls with seed anchoring."""
    return seed_engine.get_generation_params(anchor_seed, variation_strength, use_subseed)
