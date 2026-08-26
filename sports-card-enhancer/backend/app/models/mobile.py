"""Schemas for the iOS/mobile enhancement path.

The mobile path intentionally separates condition-preserving listing output
from restoration previews that may synthesize detail.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class EnhancementMode(str, Enum):
    LISTING = "listing"
    RESTORATION_PREVIEW = "restoration_preview"


class MobileEngine(str, Enum):
    AUTO = "auto"
    LOCAL = "local"
    REAL_ESRGAN = "real_esrgan"
    SWIN2SR = "swin2sr"


class MobileEnhancementOptions(BaseModel):
    mode: EnhancementMode = EnhancementMode.LISTING
    engine: MobileEngine = MobileEngine.AUTO
    auto_rectify: bool = True
    upscale: int = Field(default=2, ge=1, le=4)
    sharpen: float = Field(default=0.18, ge=0.0, le=1.0)
    denoise: float = Field(default=0.08, ge=0.0, le=1.0)
    output_quality: int = Field(default=96, ge=70, le=100)
