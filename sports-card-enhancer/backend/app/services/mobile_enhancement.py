"""Condition-aware sports-card enhancement for mobile capture."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import cv2
import numpy as np

from app.models.mobile import EnhancementMode, MobileEngine, MobileEnhancementOptions


class RestorationEngine(Protocol):
    @property
    def name(self) -> str: ...

    def available(self) -> bool: ...

    def upscale(self, image: np.ndarray, scale: int) -> np.ndarray: ...


@dataclass(frozen=True)
class MobileEnhancementResult:
    image_bytes: bytes
    metadata: dict[str, Any]


def _order_quad(points: np.ndarray) -> np.ndarray:
    pts = points.reshape(4, 2).astype(np.float32)
    result = np.zeros((4, 2), dtype=np.float32)
    sums = pts.sum(axis=1)
    diffs = np.diff(pts, axis=1).reshape(-1)
    result[0] = pts[np.argmin(sums)]
    result[2] = pts[np.argmax(sums)]
    result[1] = pts[np.argmin(diffs)]
    result[3] = pts[np.argmax(diffs)]
    return result


def _warp_quad(image: np.ndarray, quad: np.ndarray) -> np.ndarray:
    tl, tr, br, bl = _order_quad(quad)
    width_top = np.linalg.norm(tr - tl)
    width_bottom = np.linalg.norm(br - bl)
    height_left = np.linalg.norm(bl - tl)
    height_right = np.linalg.norm(br - tr)
    width = max(1, int(round(max(width_top, width_bottom))))
    height = max(1, int(round(max(height_left, height_right))))

    dst = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(np.array([tl, tr, br, bl]), dst)
    warped = cv2.warpPerspective(image, matrix, (width, height), flags=cv2.INTER_CUBIC)
    if warped.shape[1] > warped.shape[0]:
        warped = cv2.rotate(warped, cv2.ROTATE_90_CLOCKWISE)
    return warped


def _find_card_quad(image: np.ndarray) -> np.ndarray | None:
    height, width = image.shape[:2]
    image_area = float(height * width)
    if image_area <= 0:
        return None

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 140)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    candidates: list[tuple[float, np.ndarray]] = []
    for mask in (edges, otsu, cv2.bitwise_not(otsu)):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < image_area * 0.15 or area > image_area * 0.98:
                continue
            perimeter = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.025 * perimeter, True)
            if len(approx) != 4 or not cv2.isContourConvex(approx):
                continue
            rect = cv2.minAreaRect(approx)
            rw, rh = rect[1]
            if min(rw, rh) <= 0:
                continue
            ratio = min(rw, rh) / max(rw, rh)
            if not 0.45 <= ratio <= 0.90:
                continue
            candidates.append((area, approx))

    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]


def _condition_safe_cleanup(image: np.ndarray, *, sharpen: float, denoise: float) -> np.ndarray:
    """Improve capture quality without inpainting or defect removal."""
    work = image
    if denoise > 0:
        strength = max(1, int(round(denoise * 6)))
        work = cv2.fastNlMeansDenoisingColored(work, None, strength, strength, 7, 21)

    if sharpen > 0:
        blurred = cv2.GaussianBlur(work, (0, 0), 0.8)
        amount = 0.10 + (0.35 * sharpen)
        work = cv2.addWeighted(work, 1.0 + amount, blurred, -amount, 0)

    return work


class MobileEnhancementService:
    def __init__(
        self,
        restoration_engine: RestorationEngine | None = None,
        engines: dict[MobileEngine, RestorationEngine] | None = None,
    ) -> None:
        self.engines: dict[MobileEngine, RestorationEngine] = dict(engines or {})
        if restoration_engine is not None:
            self.engines.setdefault(MobileEngine.REAL_ESRGAN, restoration_engine)

    def _select_engine(self, requested: MobileEngine) -> RestorationEngine | None:
        if requested == MobileEngine.LOCAL:
            return None
        if requested in self.engines:
            candidate = self.engines[requested]
            return candidate if candidate.available() else None
        if requested == MobileEngine.AUTO:
            for key in (MobileEngine.REAL_ESRGAN, MobileEngine.SWIN2SR):
                candidate = self.engines.get(key)
                if candidate is not None and candidate.available():
                    return candidate
        return None

    def enhance_bytes(
        self,
        image_bytes: bytes,
        options: MobileEnhancementOptions,
    ) -> MobileEnhancementResult:
        array = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(array, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Could not decode image bytes")

        source_shape = image.shape[:2]
        rectified = False
        if options.auto_rectify:
            quad = _find_card_quad(image)
            if quad is not None:
                image = _warp_quad(image, quad)
                rectified = True

        image = _condition_safe_cleanup(
            image,
            sharpen=options.sharpen,
            denoise=options.denoise,
        )

        engine_used = "local"
        condition_safe = options.mode == EnhancementMode.LISTING

        if options.upscale > 1:
            if options.mode == EnhancementMode.RESTORATION_PREVIEW:
                engine = self._select_engine(options.engine)
                if engine is not None:
                    image = engine.upscale(image, options.upscale)
                    engine_used = engine.name
                else:
                    image = cv2.resize(
                        image,
                        (image.shape[1] * options.upscale, image.shape[0] * options.upscale),
                        interpolation=cv2.INTER_LANCZOS4,
                    )
            else:
                image = cv2.resize(
                    image,
                    (image.shape[1] * options.upscale, image.shape[0] * options.upscale),
                    interpolation=cv2.INTER_LANCZOS4,
                )

        ok, encoded = cv2.imencode(
            ".png",
            image,
            [cv2.IMWRITE_PNG_COMPRESSION, 3],
        )
        if not ok:
            raise RuntimeError("Could not encode enhanced image")

        return MobileEnhancementResult(
            image_bytes=encoded.tobytes(),
            metadata={
                "mode": options.mode.value,
                "engine_requested": options.engine.value,
                "engine_used": engine_used,
                "condition_safe": condition_safe,
                "rectified": rectified,
                "upscale": options.upscale,
                "source_height": source_shape[0],
                "source_width": source_shape[1],
                "output_height": image.shape[0],
                "output_width": image.shape[1],
                "defect_removal": False,
            },
        )
