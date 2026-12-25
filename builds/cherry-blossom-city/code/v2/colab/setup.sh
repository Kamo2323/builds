#!/usr/bin/env bash
# One-time setup on a Colab L4 runtime, or any Linux with an NVIDIA card: bash fall/v2/colab/setup.sh
set -euo pipefail
V2="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="${FALL_TOOLS:-$V2/../tools}"
BL=blender-5.3.1-linux-x64
SHA=32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe
mkdir -p "$TOOLS"

if [ ! -x "$TOOLS/$BL/blender" ]; then
  curl -sSfL -o "$TOOLS/$BL.tar.xz" "https://download.blender.org/release/Blender5.3/$BL.tar.xz"
  echo "$SHA  $TOOLS/$BL.tar.xz" | sha256sum -c -
  tar -xJf "$TOOLS/$BL.tar.xz" -C "$TOOLS"
  rm "$TOOLS/$BL.tar.xz"
fi

if command -v apt-get >/dev/null && [ "$(id -u)" = 0 ]; then
  apt-get update -qq >/dev/null || true
  apt-get install -y -qq libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libsm6 libxkbcommon0 >/dev/null || true
fi

# the finishing pass uses the same library versions as the PC
export PIP_BREAK_SYSTEM_PACKAGES=1     # Ubuntu 24.04 asks for it; --target leaves the system packages alone
python3 -m pip install -q --target "$TOOLS/pylib" numpy==2.4.5 opencv-python-headless==5.0.0.93 OpenEXR==3.5.5

python3 "$V2/colab/fetch_polyhaven.py"

"$TOOLS/$BL/blender" --version | head -1
if command -v nvidia-smi >/dev/null; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
  ldconfig -p | grep -q libnvoptix.so.1 || echo "WARNING: libnvoptix.so.1 is missing, so OptiX will not start. Render with FALL_DEVICE=CUDA."
else
  echo "WARNING: no NVIDIA card is visible. Choose an L4 runtime."
fi
echo "Setup finished."
