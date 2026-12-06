#!/usr/bin/env bash
# Agent helper: run the prompt tester (Gradio) on a free Colab T4 and print its public Cloudflare link.
#   colab_studio.sh start [LORA_URL] ["TRIGGER"]   default: the Maya demo LoRA from vaqasai.in
#   colab_studio.sh status                        progress and the link
#   colab_studio.sh log                           last lines of the logs (when something fails)
#   colab_studio.sh stop                          stop the runtime: always do this when finished
# Uses scripts/colab_gpu.sh, so it tries every logged-in account until one gets a T4.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
here="$(cd "$(dirname "$0")" && pwd)"; S=studio
st="$HOME/.cache/influencer-studio"; mkdir -p "$st"
DEF_URL=https://vaqasai.in/media/loras/vqx_maya_zimage_v2.safetensors; DEF_TRIG="vqx_maya woman"

c() { if [ -s "$st/home" ]; then HOME="$(cat "$st/home")" colab "$@"; else colab "$@"; fi; }
remote() { printf '%s\n' "$1" > "$st/remote.py"; c exec -s "$S" -f "$st/remote.py" --timeout 60 </dev/null; }
status() { remote "import pathlib
t = pathlib.Path('/content/studio/studio.log')
t = t.read_text().splitlines() if t.exists() else []
a = pathlib.Path('/content/studio/app.log')
a = [l for l in a.read_text().splitlines() if l.startswith(('MODEL', 'STUDIO_URL:'))] if a.exists() else []
print('\\n'.join([l for l in t if l.startswith(('STEP:', 'STUDIO_URL:', 'FAILED'))][-2:] + a[-1:]) or 'not started')"; }

case "${1:-status}" in
  start)
    url="${2:-$DEF_URL}"; trig="${3:-$DEF_TRIG}"
    out="$(bash "$here/colab_gpu.sh" "$S" T4)"; rc=$?; echo "$out"; [ $rc = 0 ] || exit $rc
    use="$(sed -n 's/^USE: //p' <<<"$out")"
    case "$use" in HOME=*) h="${use#HOME=}"; echo "${h%% *}" > "$st/home" ;; *) rm -f "$st/home" ;; esac
    existing="$(status 2>/dev/null || true)"
    if grep -q 'STUDIO_URL:' <<<"$existing" && grep -q 'MODEL READY' <<<"$existing"; then
      echo "$existing"
      exit 0
    fi
    remote "import os; os.makedirs('/content/studio', exist_ok=True)" >/dev/null
    c upload -s "$S" "$here/colab/studio_run.sh" /content/studio/studio_run.sh </dev/null >/dev/null &&
      c upload -s "$S" "$here/colab/studio_app.py" /content/studio/studio_app.py </dev/null >/dev/null &&
      c upload -s "$S" "$here/colab/studio_reference.py" /content/studio/studio_reference.py </dev/null >/dev/null ||
      { echo "Upload failed."; exit 1; }
    args="$(python3 -c 'import json,sys; print(json.dumps(json.dumps(sys.argv[1:])))' "$url" "$trig")"
    remote "import json, subprocess
subprocess.Popen(['bash', '/content/studio/studio_run.sh', *json.loads($args)], stdout=open('/content/studio/studio.log', 'w'),
                 stderr=subprocess.STDOUT, start_new_session=True)
print('Setup started on Colab.')"
    echo "First time on a new runtime: about 15-20 minutes. Progress:"
    last=""
    for _ in $(seq 120); do
      s="$(status 2>/dev/null)"
      [ "$s" != "$last" ] && { echo "$s"; last="$s"; }
      grep -qE 'FAILED|MODEL FAILED' <<<"$s" && { echo "Setup failed. Run: bash $0 log"; exit 1; }
      link="$(sed -n 's/^STUDIO_URL: //p' <<<"$s")"
      if [ -n "$link" ] && grep -q "MODEL READY" <<<"$s"; then
        echo; echo "STUDIO LINK: $link"
        echo "Open it in any browser. The model is ready."
        exit 0
      fi
      sleep 20
    done
    echo "Still not ready after 40 minutes. Run: bash $0 log"; exit 1 ;;
  status) status ;;
  log) remote "import subprocess; print(subprocess.run('tail -25 /content/studio/studio.log; echo ---; tail -25 /content/studio/app.log', shell=True, capture_output=True, text=True).stdout)" ;;
  stop) c stop -s "$S" </dev/null && rm -f "$st/home" && echo "Stopped." ;;
  *) sed -n '2,7p' "$0"; exit 2 ;;
esac
