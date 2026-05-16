from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.character import Character
from app.models.prompt import PromptTemplate, GeneratedPrompt
from app.engines.prompt_compiler import PromptCompiler
from app.engines.weight_balancer import DynamicWeightBalancer

router = APIRouter(prefix="/api/prompts", tags=["prompts"])

compiler = PromptCompiler()
balancer = DynamicWeightBalancer()


class TemplateCreate(BaseModel):
    name: str
    template: str
    variables: dict = {}
    category: str = ""
    max_tokens: int = 75


class CompileRequest(BaseModel):
    character_id: str
    template_id: str | None = None
    variables: dict = {}
    max_tokens: int = 75
    apply_weight_balancing: bool = False
    scene_additions: list[dict] = []


class BalanceRequest(BaseModel):
    character_id: str
    new_additions: list[dict]


# ── Templates ──

@router.get("/templates")
async def list_templates(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PromptTemplate).order_by(PromptTemplate.created_at.desc()))
    templates = result.scalars().all()
    return [t.to_dict() for t in templates]


@router.post("/templates")
async def create_template(data: TemplateCreate, db: AsyncSession = Depends(get_db)):
    template = PromptTemplate(
        name=data.name,
        template=data.template,
        variables=data.variables,
        category=data.category,
        max_tokens=data.max_tokens,
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template.to_dict()


@router.get("/templates/{template_id}")
async def get_template(template_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template.to_dict()


@router.delete("/templates/{template_id}")
async def delete_template(template_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    await db.delete(template)
    await db.commit()
    return {"status": "deleted", "id": template_id}


# ── Compilation ──

@router.post("/compile")
async def compile_prompt(data: CompileRequest, db: AsyncSession = Depends(get_db)):
    """Compile a prompt from character definition and optional template."""
    result = await db.execute(select(Character).where(Character.id == data.character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    traits = [t.to_dict() for t in character.traits] if character.traits else []

    template_str = None
    if data.template_id:
        tmpl_result = await db.execute(
            select(PromptTemplate).where(PromptTemplate.id == data.template_id)
        )
        template = tmpl_result.scalar_one_or_none()
        if template:
            template_str = template.template

    if data.apply_weight_balancing and data.scene_additions:
        report = balancer.get_balance_report(traits, data.scene_additions)
        traits = report["balanced_traits"]
        balance_info = report
    else:
        balance_info = None

    compiled = compiler.compile_to_string(
        base_prompt=character.base_prompt,
        traits=traits,
        negative_prompt=character.negative_prompt or "",
        template=template_str,
        variables=data.variables,
        max_tokens=data.max_tokens,
    )

    generated = GeneratedPrompt(
        character_id=character.id,
        template_id=data.template_id,
        compiled_prompt=compiled["positive"],
        compiled_negative=compiled["negative"],
        token_count=compiled["token_count"],
        weight_map=compiled["weight_map"],
        variables_used=data.variables,
    )
    db.add(generated)
    await db.commit()

    response = {
        "id": generated.id,
        "compiled_prompt": compiled["positive"],
        "compiled_negative": compiled["negative"],
        "token_count": compiled["token_count"],
        "needs_splitting": compiled["needs_splitting"],
        "chunk_count": compiled["chunk_count"],
        "weight_map": compiled["weight_map"],
    }

    if balance_info:
        response["weight_balance"] = balance_info

    return response


@router.post("/balance")
async def balance_weights(data: BalanceRequest, db: AsyncSession = Depends(get_db)):
    """Get weight balance report for adding new elements to a character."""
    result = await db.execute(select(Character).where(Character.id == data.character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    traits = [t.to_dict() for t in character.traits] if character.traits else []
    report = balancer.get_balance_report(traits, data.new_additions)

    return report


# ── Generated prompt history ──

@router.get("/history")
async def list_generated_prompts(
    character_id: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(GeneratedPrompt).order_by(GeneratedPrompt.created_at.desc()).limit(limit)
    if character_id:
        query = query.where(GeneratedPrompt.character_id == character_id)
    result = await db.execute(query)
    prompts = result.scalars().all()
    return [p.to_dict() for p in prompts]
