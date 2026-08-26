import cv2
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.mobile import router


app = FastAPI()
app.include_router(router)
client = TestClient(app)


def make_png() -> bytes:
    image = np.zeros((500, 400, 3), dtype=np.uint8)
    cv2.rectangle(image, (90, 40), (310, 450), (220, 220, 220), -1)
    ok, encoded = cv2.imencode(".png", image)
    assert ok
    return encoded.tobytes()


def test_mobile_engines_endpoint_reports_local_engine():
    response = client.get("/v1/mobile/engines")
    assert response.status_code == 200
    engines = {item["id"]: item for item in response.json()["engines"]}
    assert engines["local"]["available"] is True
    assert engines["local"]["condition_safe"] is True


def test_mobile_listing_endpoint_returns_png_and_condition_safe_header():
    response = client.post(
        "/v1/mobile/enhance",
        files={"file": ("card.png", make_png(), "image/png")},
        data={"mode": "listing", "engine": "real_esrgan", "upscale": "2"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/png")
    assert response.headers["x-card-condition-safe"] == "true"
    assert response.headers["x-card-engine"] == "local"
    assert response.content.startswith(b"\x89PNG")
