# Sports Card Enhancer — iOS Client

This adds a private iPhone capture/review client to the existing Card Enhancer backend.

## Product invariant

`Listing` mode is condition-preserving. It can crop, perspective-correct, reduce capture noise, apply conservative sharpening, and Lanczos-upscale, but it **never** calls Real-ESRGAN/Swin2SR and never performs blemish removal or inpainting.

`Restoration Preview` is explicitly separate and may call Real-ESRGAN or Hugging Face Swin2SR. Do not use restoration output to represent a card's physical condition in a marketplace listing.

## Backend

Use the new ASGI entrypoint so the existing API and the mobile API are both mounted:

```bash
cd sports-card-enhancer/backend
uvicorn app.asgi:app --host 0.0.0.0 --port 8000
```

Mobile endpoints:

- `GET /v1/mobile/engines`
- `POST /v1/mobile/enhance`

The response is PNG data with metadata in `X-Card-Metadata` plus condition-safety and engine headers.

## iOS

The source target is iOS 17+ SwiftUI. The repository includes an XcodeGen spec so the project file is reproducible instead of hand-maintained.

```bash
cd sports-card-enhancer/ios
xcodegen generate
open SportsCardEnhancer.xcodeproj
```

Set the backend URL in the app's Settings tab. `http://127.0.0.1:8000` is suitable for Simulator only; use your private HTTPS/Cloudflare endpoint on a physical iPhone.

## Engines

The repository already has a Real-ESRGAN integration. The new mobile adapter wraps that service rather than duplicating the implementation. `scripts/bootstrap_upstream.*` can materialize the pinned upstream source checkout for inspection/reproducibility.

The optional Swin2SR backend loads `caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr` lazily when `torch` and `transformers` are installed.
