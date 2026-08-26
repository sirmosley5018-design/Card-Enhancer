"""First-party API used by the SwiftUI sports-card capture app."""
from __future__ import annotations

import json
from io import BytesIO

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.models.mobile import EnhancementMode, MobileEngine, MobileEnhancementOptions
from app.services.mobile_engines import ExistingRealESRGANAdapter, HuggingFaceSwin2SRAdapter
from app.services.mobile_enhancement import MobileEnhancementService


router = APIRouter(prefix="/v1/mobile", tags=["mobile"])

real_esrgan = ExistingRealESRGANAdapter()
swin2sr = HuggingFaceSwin2SRAdapter()
mobile_service = MobileEnhancementService(
    engines={
        MobileEngine.REAL_ESRGAN: real_esrgan,
        MobileEngine.SWIN2SR: swin2sr,
    }
)


@router.get("/engines")
async def list_engines() -> dict:
    return {
        "engines": [
            {
                "id": "local",
                "available": True,
                "condition_safe": True,
                "description": "Deterministic crop, cleanup, and Lanczos upscale.",
            },
            {
                "id": "real_esrgan",
                "available": real_esrgan.available(),
                "condition_safe": False,
                "description": "Existing Real-ESRGAN restoration service in this repository.",
            },
            {
                "id": "swin2sr",
                "available": swin2sr.available(),
                "condition_safe": False,
                "description": f"Hugging Face {swin2sr.model_id}.",
            },
        ]
    }


@router.post("/enhance")
async def enhance_mobile_image(
    file: UploadFile = File(...),
    mode: EnhancementMode = Form(EnhancementMode.LISTING),
    engine: MobileEngine = Form(MobileEngine.AUTO),
    auto_rectify: bool = Form(True),
    upscale: int = Form(2),
    sharpen: float = Form(0.18),
    denoise: float = Form(0.08),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty image upload")

    try:
        options = MobileEnhancementOptions(
            mode=mode,
            engine=engine,
            auto_rectify=auto_rectify,
            upscale=upscale,
            sharpen=sharpen,
            denoise=denoise,
        )
        result = mobile_service.enhance_bytes(content, options)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Enhancement failed: {exc}") from exc

    metadata = json.dumps(result.metadata, separators=(",", ":"))
    return StreamingResponse(
        BytesIO(result.image_bytes),
        media_type="image/png",
        headers={
            "X-Card-Engine": str(result.metadata["engine_used"]),
            "X-Card-Condition-Safe": str(result.metadata["condition_safe"]).lower(),
            "X-Card-Rectified": str(result.metadata["rectified"]).lower(),
            "X-Card-Metadata": metadata,
            "Cache-Control": "no-store",
        },
    )
