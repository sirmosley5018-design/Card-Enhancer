#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
THIRD_PARTY="$PROJECT_ROOT/third_party"
DEST="$THIRD_PARTY/Real-ESRGAN"
REPO="https://github.com/xinntao/Real-ESRGAN.git"
COMMIT="a4abfb2979a7bbff3f69f58f58ae324608821e27"

mkdir -p "$THIRD_PARTY"
if [[ -d "$DEST/.git" ]]; then
  git -C "$DEST" fetch --depth 1 origin "$COMMIT"
else
  git clone --filter=blob:none --no-checkout "$REPO" "$DEST"
  git -C "$DEST" fetch --depth 1 origin "$COMMIT"
fi

git -C "$DEST" checkout --detach "$COMMIT"
echo "Real-ESRGAN pinned at $COMMIT"
