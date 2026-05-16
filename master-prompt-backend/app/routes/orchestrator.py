from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.engines.api_orchestrator import APIOrchestrator, GenerationRequest

router = APIRouter(prefix="/api/orchestrator", tags=["orchestrator"])


def get_orchestrator() -> APIOrchestrator:
    return APIOrchestrator()


class GenerateRequest(BaseModel):
    prompt: str
    negative_prompt: str = ""
    seed: int = -1
    subseed: int = -1
    subseed_strength: float = 0.0
    steps: int = 20
    cfg_scale: float = 7.0
    width: int = 512
    height: int = 512
    sampler_name: str = "Euler a"
    model_hash: str = ""
    backend: str = "a1111"
    controlnet_args: list[dict] = []
    controlnet_model: str = ""
    controlnet_image: str = ""
    ip_adapter_model: str = ""
    ip_adapter_image: str = ""


class ConnectionTest(BaseModel):
    a1111_url: str = "http://127.0.0.1:7860"
    comfyui_url: str = "http://127.0.0.1:8188"


@router.post("/test-connection")
async def test_connections(data: ConnectionTest):
    """Test connections to AI generation backends."""
    orchestrator = APIOrchestrator(a1111_url=data.a1111_url, comfyui_url=data.comfyui_url)
    try:
        a1111 = await orchestrator.test_a1111_connection()
        comfyui = await orchestrator.test_comfyui_connection()
        return {"a1111": a1111, "comfyui": comfyui}
    finally:
        await orchestrator.close()


@router.post("/generate")
async def generate_image(data: GenerateRequest):
    """Generate an image via configured backend."""
    orchestrator = get_orchestrator()

    request = GenerationRequest(
        prompt=data.prompt,
        negative_prompt=data.negative_prompt,
        seed=data.seed,
        subseed=data.subseed,
        subseed_strength=data.subseed_strength,
        steps=data.steps,
        cfg_scale=data.cfg_scale,
        width=data.width,
        height=data.height,
        sampler_name=data.sampler_name,
        model_hash=data.model_hash,
        controlnet_args=data.controlnet_args or None,
    )

    try:
        if data.backend == "comfyui":
            workflow = orchestrator.build_comfyui_workflow(
                request,
                controlnet_model=data.controlnet_model,
                controlnet_image=data.controlnet_image,
                ip_adapter_model=data.ip_adapter_model,
                ip_adapter_image=data.ip_adapter_image,
            )
            result = await orchestrator.comfyui_queue_prompt(workflow)
            return {"backend": "comfyui", "result": result}
        else:
            result = await orchestrator.a1111_txt2img(request)
            return {
                "backend": "a1111",
                "success": result.success,
                "images": result.images[:1] if result.images else [],
                "seed": result.seed,
                "subseed": result.subseed,
                "error": result.error,
            }
    finally:
        await orchestrator.close()


@router.get("/models")
async def get_models(backend: str = "a1111"):
    """List available models from the generation backend."""
    orchestrator = get_orchestrator()
    try:
        if backend == "comfyui":
            return {"backend": "comfyui", "message": "Use ComfyUI manager for model list"}
        return await orchestrator.a1111_get_models()
    finally:
        await orchestrator.close()


@router.get("/samplers")
async def get_samplers():
    """List available samplers from A1111."""
    orchestrator = get_orchestrator()
    try:
        return await orchestrator.a1111_get_samplers()
    finally:
        await orchestrator.close()


@router.get("/progress")
async def get_progress():
    """Get current generation progress."""
    orchestrator = get_orchestrator()
    try:
        return await orchestrator.a1111_get_progress()
    finally:
        await orchestrator.close()


@router.post("/build-workflow")
async def build_comfyui_workflow(data: GenerateRequest):
    """Build a ComfyUI workflow JSON without executing it."""
    orchestrator = get_orchestrator()

    request = GenerationRequest(
        prompt=data.prompt,
        negative_prompt=data.negative_prompt,
        seed=data.seed,
        steps=data.steps,
        cfg_scale=data.cfg_scale,
        width=data.width,
        height=data.height,
        sampler_name=data.sampler_name,
        model_hash=data.model_hash,
    )

    workflow = orchestrator.build_comfyui_workflow(
        request,
        controlnet_model=data.controlnet_model,
        controlnet_image=data.controlnet_image,
        ip_adapter_model=data.ip_adapter_model,
        ip_adapter_image=data.ip_adapter_image,
    )

    await orchestrator.close()
    return {"workflow": workflow}
