"""
API Orchestration Layer

Manages communication with AI generation backends:
- Automatic1111 (SD WebUI) REST API
- ComfyUI WebSocket API
- Supports ControlNet, IP-Adapter integration
- Handles image upload (Base64), progress tracking, and workflow management
"""

import base64
import json
import asyncio
from pathlib import Path
from dataclasses import dataclass

import httpx


@dataclass
class GenerationRequest:
    """Unified generation request for any backend."""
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
    controlnet_args: list[dict] | None = None
    ip_adapter_args: dict | None = None


@dataclass
class GenerationResult:
    """Result from a generation request."""
    success: bool
    images: list[str]  # base64 encoded images
    seed: int = -1
    subseed: int = -1
    info: dict | None = None
    error: str = ""


class APIOrchestrator:
    """
    Orchestrates communication with AI image generation backends.
    Supports Automatic1111 and ComfyUI APIs.
    """

    def __init__(
        self,
        a1111_url: str = "http://127.0.0.1:7860",
        comfyui_url: str = "http://127.0.0.1:8188",
    ):
        self.a1111_url = a1111_url.rstrip("/")
        self.comfyui_url = comfyui_url.rstrip("/")
        self.http_client = httpx.AsyncClient(timeout=300.0)

    async def close(self) -> None:
        await self.http_client.aclose()

    def image_to_base64(self, image_path: str) -> str:
        """Convert an image file to base64 string."""
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def base64_to_image(self, b64_data: str, output_path: str) -> str:
        """Save a base64 encoded image to file."""
        img_data = base64.b64decode(b64_data)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            f.write(img_data)
        return str(path)

    # ── Automatic1111 API ──

    async def a1111_txt2img(self, request: GenerationRequest) -> GenerationResult:
        """Generate image via Automatic1111 txt2img API."""
        payload: dict = {
            "prompt": request.prompt,
            "negative_prompt": request.negative_prompt,
            "seed": request.seed,
            "subseed": request.subseed,
            "subseed_strength": request.subseed_strength,
            "steps": request.steps,
            "cfg_scale": request.cfg_scale,
            "width": request.width,
            "height": request.height,
            "sampler_name": request.sampler_name,
        }

        if request.controlnet_args:
            payload["alwayson_scripts"] = {
                "controlnet": {
                    "args": request.controlnet_args,
                }
            }

        try:
            resp = await self.http_client.post(
                f"{self.a1111_url}/sdapi/v1/txt2img",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

            info = json.loads(data.get("info", "{}")) if isinstance(data.get("info"), str) else data.get("info", {})

            return GenerationResult(
                success=True,
                images=data.get("images", []),
                seed=info.get("seed", request.seed),
                subseed=info.get("subseed", request.subseed),
                info=info,
            )
        except Exception as e:
            return GenerationResult(
                success=False,
                images=[],
                error=str(e),
            )

    async def a1111_img2img(
        self,
        request: GenerationRequest,
        init_image_b64: str,
        denoising_strength: float = 0.5,
    ) -> GenerationResult:
        """Generate image via Automatic1111 img2img API."""
        payload: dict = {
            "init_images": [init_image_b64],
            "prompt": request.prompt,
            "negative_prompt": request.negative_prompt,
            "seed": request.seed,
            "subseed": request.subseed,
            "subseed_strength": request.subseed_strength,
            "steps": request.steps,
            "cfg_scale": request.cfg_scale,
            "width": request.width,
            "height": request.height,
            "sampler_name": request.sampler_name,
            "denoising_strength": denoising_strength,
        }

        if request.controlnet_args:
            payload["alwayson_scripts"] = {
                "controlnet": {
                    "args": request.controlnet_args,
                }
            }

        try:
            resp = await self.http_client.post(
                f"{self.a1111_url}/sdapi/v1/img2img",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

            info = json.loads(data.get("info", "{}")) if isinstance(data.get("info"), str) else data.get("info", {})

            return GenerationResult(
                success=True,
                images=data.get("images", []),
                seed=info.get("seed", request.seed),
                subseed=info.get("subseed", request.subseed),
                info=info,
            )
        except Exception as e:
            return GenerationResult(
                success=False,
                images=[],
                error=str(e),
            )

    async def a1111_get_progress(self) -> dict:
        """Check current generation progress on A1111."""
        try:
            resp = await self.http_client.get(f"{self.a1111_url}/sdapi/v1/progress")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def a1111_get_models(self) -> list[dict]:
        """List available models on A1111."""
        try:
            resp = await self.http_client.get(f"{self.a1111_url}/sdapi/v1/sd-models")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return [{"error": str(e)}]

    async def a1111_get_samplers(self) -> list[dict]:
        """List available samplers on A1111."""
        try:
            resp = await self.http_client.get(f"{self.a1111_url}/sdapi/v1/samplers")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return [{"error": str(e)}]

    # ── ComfyUI API ──

    async def comfyui_queue_prompt(self, workflow: dict) -> dict:
        """Queue a workflow on ComfyUI."""
        try:
            resp = await self.http_client.post(
                f"{self.comfyui_url}/prompt",
                json={"prompt": workflow},
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def comfyui_get_history(self, prompt_id: str) -> dict:
        """Get generation history for a prompt ID from ComfyUI."""
        try:
            resp = await self.http_client.get(
                f"{self.comfyui_url}/history/{prompt_id}"
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def comfyui_upload_image(self, image_path: str, filename: str = "") -> dict:
        """Upload an image to ComfyUI for use in workflows."""
        path = Path(image_path)
        if not filename:
            filename = path.name

        try:
            with open(path, "rb") as f:
                files = {"image": (filename, f, "image/png")}
                resp = await self.http_client.post(
                    f"{self.comfyui_url}/upload/image",
                    files=files,
                )
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            return {"error": str(e)}

    async def comfyui_get_queue(self) -> dict:
        """Get ComfyUI queue status."""
        try:
            resp = await self.http_client.get(f"{self.comfyui_url}/queue")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return {"error": str(e)}

    def build_comfyui_workflow(
        self,
        request: GenerationRequest,
        controlnet_model: str = "",
        controlnet_image: str = "",
        ip_adapter_model: str = "",
        ip_adapter_image: str = "",
    ) -> dict:
        """
        Build a ComfyUI workflow JSON from a generation request.
        Returns a workflow dict ready to be queued.
        """
        workflow: dict = {
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": request.seed,
                    "steps": request.steps,
                    "cfg": request.cfg_scale,
                    "sampler_name": request.sampler_name.lower().replace(" ", "_"),
                    "scheduler": "normal",
                    "denoise": 1.0,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0],
                },
            },
            "4": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {
                    "ckpt_name": request.model_hash or "v1-5-pruned-emaonly.safetensors",
                },
            },
            "5": {
                "class_type": "EmptyLatentImage",
                "inputs": {
                    "width": request.width,
                    "height": request.height,
                    "batch_size": 1,
                },
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": request.prompt,
                    "clip": ["4", 1],
                },
            },
            "7": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": request.negative_prompt,
                    "clip": ["4", 1],
                },
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2],
                },
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {
                    "filename_prefix": "MasterPrompt",
                    "images": ["8", 0],
                },
            },
        }

        if controlnet_model and controlnet_image:
            workflow["10"] = {
                "class_type": "ControlNetLoader",
                "inputs": {"control_net_name": controlnet_model},
            }
            workflow["11"] = {
                "class_type": "LoadImage",
                "inputs": {"image": controlnet_image},
            }
            workflow["12"] = {
                "class_type": "ControlNetApply",
                "inputs": {
                    "conditioning": ["6", 0],
                    "control_net": ["10", 0],
                    "image": ["11", 0],
                    "strength": 1.0,
                },
            }
            workflow["3"]["inputs"]["positive"] = ["12", 0]

        if ip_adapter_model and ip_adapter_image:
            workflow["20"] = {
                "class_type": "IPAdapterModelLoader",
                "inputs": {"ipadapter_file": ip_adapter_model},
            }
            workflow["21"] = {
                "class_type": "LoadImage",
                "inputs": {"image": ip_adapter_image},
            }
            workflow["22"] = {
                "class_type": "IPAdapterApply",
                "inputs": {
                    "ipadapter": ["20", 0],
                    "clip_vision": ["4", 1],
                    "image": ["21", 0],
                    "model": ["4", 0],
                    "weight": 0.8,
                },
            }
            workflow["3"]["inputs"]["model"] = ["22", 0]

        return workflow

    # ── ControlNet helpers ──

    def build_controlnet_args(
        self,
        reference_image_b64: str,
        module: str = "openpose",
        model: str = "control_v11p_sd15_openpose",
        weight: float = 1.0,
        guidance_start: float = 0.0,
        guidance_end: float = 1.0,
    ) -> dict:
        """Build ControlNet arguments for A1111 API."""
        return {
            "input_image": reference_image_b64,
            "module": module,
            "model": model,
            "weight": weight,
            "guidance_start": guidance_start,
            "guidance_end": guidance_end,
            "resize_mode": 1,
            "pixel_perfect": True,
        }

    # ── Connection testing ──

    async def test_a1111_connection(self) -> dict:
        """Test connection to A1111."""
        try:
            resp = await self.http_client.get(
                f"{self.a1111_url}/sdapi/v1/options",
                timeout=5.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "connected": True,
                "model": data.get("sd_model_checkpoint", "unknown"),
                "backend": "automatic1111",
            }
        except Exception as e:
            return {"connected": False, "error": str(e), "backend": "automatic1111"}

    async def test_comfyui_connection(self) -> dict:
        """Test connection to ComfyUI."""
        try:
            resp = await self.http_client.get(
                f"{self.comfyui_url}/system_stats",
                timeout=5.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "connected": True,
                "system": data,
                "backend": "comfyui",
            }
        except Exception as e:
            return {"connected": False, "error": str(e), "backend": "comfyui"}
