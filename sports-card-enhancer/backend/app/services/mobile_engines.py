"""Adapters from the mobile API to restoration engines already used by Card Enhancer."""
from __future__ import annotations

import importlib.util
from functools import cached_property

import cv2
import numpy as np


class ExistingRealESRGANAdapter:
    @property
    def name(self) -> str:
        return "real-esrgan"

    def available(self) -> bool:
        return importlib.util.find_spec("app.services.real_esrgan_service") is not None

    @cached_property
    def service(self):
        from app.services.real_esrgan_service import RealESRGANService, SRModelType

        return RealESRGANService(
            model_type=SRModelType.REAL_ESRGAN_X4PLUS,
            tile_size=256,
            tile_pad=10,
            use_half_precision=True,
        )

    def upscale(self, image: np.ndarray, scale: int) -> np.ndarray:
        output, _used_sr = self.service.upscale_with_fallback(
            image=image,
            outscale=float(scale),
            fallback_method="lanczos",
        )
        return output


class HuggingFaceSwin2SRAdapter:
    """Optional Hugging Face Swin2SR backend."""

    model_id = "caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr"

    def __init__(self) -> None:
        self._processor = None
        self._model = None

    @property
    def name(self) -> str:
        return "swin2sr-huggingface"

    def available(self) -> bool:
        return (
            importlib.util.find_spec("torch") is not None
            and importlib.util.find_spec("transformers") is not None
        )

    def _load(self):
        if self._processor is not None and self._model is not None:
            return self._processor, self._model

        import torch
        from transformers import Swin2SRForImageSuperResolution, Swin2SRImageProcessor

        self._processor = Swin2SRImageProcessor.from_pretrained(self.model_id)
        self._model = Swin2SRForImageSuperResolution.from_pretrained(self.model_id)
        self._model.eval()
        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
        return self._processor, self._model

    def upscale(self, image: np.ndarray, scale: int) -> np.ndarray:
        import torch
        from PIL import Image

        processor, model = self._load()
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)
        inputs = processor(images=pil_image, return_tensors="pt")
        device = next(model.parameters()).device
        inputs = {key: value.to(device) for key, value in inputs.items()}

        with torch.no_grad():
            reconstruction = model(**inputs).reconstruction

        output = reconstruction.squeeze(0).float().cpu().clamp(0, 1).numpy()
        output = np.moveaxis(output, 0, -1)
        output = np.round(output * 255.0).astype(np.uint8)
        bgr = cv2.cvtColor(output, cv2.COLOR_RGB2BGR)

        if scale != 4:
            target_w = image.shape[1] * scale
            target_h = image.shape[0] * scale
            bgr = cv2.resize(bgr, (target_w, target_h), interpolation=cv2.INTER_AREA)
        return bgr
