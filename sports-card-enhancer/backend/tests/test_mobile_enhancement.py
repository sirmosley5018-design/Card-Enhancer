from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
import pytest

from app.models.mobile import EnhancementMode, MobileEngine, MobileEnhancementOptions
from app.services.mobile_enhancement import MobileEnhancementService


@dataclass
class FakeRestorationEngine:
    calls: int = 0

    @property
    def name(self) -> str:
        return "fake-restoration"

    def available(self) -> bool:
        return True

    def upscale(self, image: np.ndarray, scale: int) -> np.ndarray:
        self.calls += 1
        return cv2.resize(
            image,
            (image.shape[1] * scale, image.shape[0] * scale),
            interpolation=cv2.INTER_NEAREST,
        )


def make_card_image() -> bytes:
    canvas = np.zeros((1000, 800, 3), dtype=np.uint8)
    pts = np.array([[180, 100], [650, 140], [620, 850], [150, 810]], dtype=np.int32)
    cv2.fillConvexPoly(canvas, pts, (235, 235, 235))
    cv2.rectangle(canvas, (260, 270), (540, 570), (50, 120, 220), -1)
    ok, encoded = cv2.imencode(".png", canvas)
    assert ok
    return encoded.tobytes()


def test_listing_mode_never_calls_restoration_engine():
    engine = FakeRestorationEngine()
    service = MobileEnhancementService(restoration_engine=engine)

    result = service.enhance_bytes(
        make_card_image(),
        MobileEnhancementOptions(
            mode=EnhancementMode.LISTING,
            engine=MobileEngine.REAL_ESRGAN,
            auto_rectify=False,
            upscale=2,
        ),
    )

    assert engine.calls == 0
    assert result.metadata["engine_used"] == "local"
    assert result.metadata["condition_safe"] is True


def test_restoration_preview_calls_external_engine():
    engine = FakeRestorationEngine()
    service = MobileEnhancementService(restoration_engine=engine)

    result = service.enhance_bytes(
        make_card_image(),
        MobileEnhancementOptions(
            mode=EnhancementMode.RESTORATION_PREVIEW,
            engine=MobileEngine.REAL_ESRGAN,
            auto_rectify=False,
            upscale=2,
        ),
    )

    assert engine.calls == 1
    assert result.metadata["engine_used"] == "fake-restoration"
    assert result.metadata["condition_safe"] is False


def test_auto_rectify_reduces_background_and_returns_portrait_card():
    service = MobileEnhancementService()

    result = service.enhance_bytes(
        make_card_image(),
        MobileEnhancementOptions(
            mode=EnhancementMode.LISTING,
            auto_rectify=True,
            upscale=1,
        ),
    )

    image = cv2.imdecode(np.frombuffer(result.image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert image is not None
    assert result.metadata["rectified"] is True
    assert image.shape[0] > image.shape[1]
    assert image.shape[0] < 1000
    assert image.shape[1] < 800


def test_invalid_image_bytes_raise_value_error():
    service = MobileEnhancementService()
    with pytest.raises(ValueError, match="decode"):
        service.enhance_bytes(b"not-an-image", MobileEnhancementOptions())
