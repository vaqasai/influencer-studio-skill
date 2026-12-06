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
command -v colabx >/dev/null && ok "colabx (accounts)" || no "colabx" "bash $here/scripts/setup_colab_cli.sh"
[ -f "$here/SKILL.md" ] && ok "skill at $here" || no "skill" "clone it into .agents/skills/zimage-influencer-lora"

if command -v colabx >/dev/null; then
  echo "  Colab accounts (* = active):"
  colabx list | sed 's/^/           /'
  # stdin closed: if a login is needed, colab stops instead of waiting for a code.
  if timeout 60 colabx sessions </dev/null >/tmp/.colab_check.$$ 2>&1; then
    ok "Colab login (active account)"
  elif grep -q -i "authoriz\|No active account" /tmp/.colab_check.$$; then
    no "Colab login" "run   colabx add main   in your own terminal and paste the code from the link"
  else
    no "Colab CLI works" "last lines:"; tail -5 /tmp/.colab_check.$$ | sed 's/^/           /'
  fi
  rm -f /tmp/.colab_check.$$
fi
