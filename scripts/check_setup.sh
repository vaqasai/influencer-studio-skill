#!/usr/bin/env bash
# Read-only check of everything Lecture 6 needs. Prints OK / MISSING per item.
# Never prints tokens. Safe to run any time.
export PATH="$HOME/.local/bin:$PATH"
here="$(cd "$(dirname "$0")/.." && pwd)"
ok() { printf '  OK       %s\n' "$1"; }
no() { printf '  MISSING  %s  ->  %s\n' "$1" "$2"; }

echo "Setup check ($(uname -s))"
[ "$(uname -s)" = Linux ] || [ "$(uname -s)" = Darwin ] && ok "operating system" || no "operating system" "Colab CLI needs Linux or macOS: use your cloud server"
command -v git >/dev/null && ok "git" || no "git" "sudo apt install -y git   (macOS: xcode-select --install)"
command -v python3 >/dev/null && ok "python3 $(python3 -c 'import sys;print(sys.version.split()[0])')" || no "python3" "sudo apt install -y python3"
python3 -c 'import PIL' 2>/dev/null && ok "Pillow (for local scripts)" || no "Pillow" "sudo apt install -y python3-pil   (macOS with Homebrew: brew install pillow)"
command -v uv >/dev/null && ok "uv" || no "uv" "bash $here/scripts/setup_colab_cli.sh"
command -v colab >/dev/null && ok "colab CLI" || no "colab CLI" "bash $here/scripts/setup_colab_cli.sh"
[ -f "$here/SKILL.md" ] && ok "skill at $here" || no "skill" "clone it into .agents/skills/zimage-influencer-lora"

if command -v colab >/dev/null; then
  for h in "$HOME" "$HOME"/.colab-acct*/; do
    [ -d "$h" ] || continue; h="${h%/}"
    label="$([ "$h" = "$HOME" ] && echo "colab" || echo "HOME=$h colab")"
    if HOME="$h" timeout 60 colab sessions </dev/null >/dev/null 2>&1; then ok "Colab login: $label"
    else no "Colab login: $label" "run   $label sessions   in your own terminal and paste the code"; fi
  done
fi
