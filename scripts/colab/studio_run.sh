#!/usr/bin/env bash
# Runs ON the Colab runtime. Started in the background by scripts/colab_studio.sh.
# Installs WanGP (Z-Image Turbo), downloads the LoRA, starts the prompt tester and a Cloudflare tunnel.
# Usage: studio_run.sh LORA_URL "TRIGGER"      Log: /content/studio/studio.log
set -euo pipefail
trap 'echo "FAILED at line $LINENO"' ERR
url="$1"; trig="$2"; S=/content/studio
unset MPLBACKEND   # Colab's notebook plot backend breaks scripts in the WanGP venv
cd /content
mkdir -p "$S"
exec 9>"$S/setup.lock"
flock -n 9 || { echo "Setup is already running. Check studio status."; exit 0; }

echo "STEP: 1/4 install WanGP (about 10 minutes on a new runtime)"
command -v uv >/dev/null || python -m pip install -q uv
[ -d WanGP ] || git clone --depth 1 https://github.com/deepbeepmeep/Wan2GP.git WanGP
cd WanGP
[ -x .venv/bin/python ] || uv venv --python 3.11 --managed-python .venv
if [ ! -f .venv/.studio_ok ]; then
  uv pip install --python .venv/bin/python torch==2.10.0 torchvision==0.25.0 torchaudio==2.10.0 --index-url https://download.pytorch.org/whl/cu130
  uv pip install --python .venv/bin/python -r requirements.txt
  touch .venv/.studio_ok
fi

echo "STEP: 2/4 download the LoRA"
mkdir -p loras/z_image
lora="$(basename "${url%%\?*}")"
[ -s "loras/z_image/$lora" ] || curl -fL --retry 3 -o "loras/z_image/$lora" "$url"

echo "STEP: 3/4 download cloudflared"
if [ ! -x "$S/cloudflared" ]; then
  curl -fsSL -o "$S/cloudflared" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x "$S/cloudflared"
fi

echo "STEP: 4/4 start the app and the public link"
pkill -f studio_app.py || true
pkill -f "cloudflared tunnel" || true
sleep 2
STUDIO_LORA="$lora" STUDIO_TRIGGER="$trig" PYTHONPATH=/content/WanGP PYTHONUNBUFFERED=1 \
  nohup .venv/bin/python "$S/studio_app.py" > "$S/app.log" 2>&1 9>&- &
for _ in $(seq 120); do curl -fs -o /dev/null http://127.0.0.1:7860/ && break; sleep 5; done
curl -fs -o /dev/null http://127.0.0.1:7860/ || { echo "FAILED: the app did not start"; tail -20 "$S/app.log"; exit 1; }
u=""
for attempt in 1 2 3; do
  nohup "$S/cloudflared" tunnel --no-autoupdate --url http://127.0.0.1:7860 > "$S/tunnel.log" 2>&1 9>&- &
  tunnel_pid=$!
  for _ in $(seq 30); do
    u="$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$S/tunnel.log" | head -1 || true)"
    [ -n "$u" ] && break
    kill -0 "$tunnel_pid" 2>/dev/null || break
    sleep 2
  done
  [ -n "$u" ] && break
  kill "$tunnel_pid" 2>/dev/null || true
  echo "STEP: retrying Cloudflare link ($attempt/3)"
  sleep 15
done
[ -n "$u" ] || { echo "FAILED: no tunnel link"; tail -10 "$S/tunnel.log"; exit 1; }
echo "STUDIO_URL: $u"
