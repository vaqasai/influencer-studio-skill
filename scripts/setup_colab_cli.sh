#!/usr/bin/env bash
# Install or update Google's Colab CLI (github.com/googlecolab/google-colab-cli).
# Works on Linux and macOS, with or without a screen (headless server).
# It does NOT log in. Logging in needs a code from a browser, so the student
# runs `colabx add main` in their own terminal after this script.
set -euo pipefail

case "$(uname -s)" in
  Linux|Darwin) ;;
  *) echo "STOP: the Colab CLI supports Linux and macOS only. On Windows, use your cloud server from Lecture 1 (or WSL, not tested by us)."; exit 1 ;;
esac

if ! command -v uv >/dev/null 2>&1; then
  echo "== Installing uv (Python tool installer)"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "== Installing or updating the Colab CLI"
# keyrings.alt gives a file-based password store for servers without a desktop keyring.
uv tool install --upgrade --with keyrings.alt google-colab-cli

# A server has no desktop keyring, so the login would be asked for again on every command.
# Store the login in a private file instead (only your user can read it).
if [ "$(uname -s)" = Linux ] && [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  mkdir -p "$HOME/.config/python_keyring"
  cfg="$HOME/.config/python_keyring/keyringrc.cfg"
  if [ ! -f "$cfg" ]; then
    printf '[backend]\ndefault-keyring=keyrings.alt.file.PlaintextKeyring\n' > "$cfg"
    echo "== Headless server: the Colab login will be saved in a private file under ~/.local/share/python_keyring"
  fi
  mkdir -p "$HOME/.local/share/python_keyring"
  chmod 700 "$HOME/.local/share/python_keyring"
fi

# colabx = colab with several accounts and automatic switching (see references/setup.md).
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.local/bin"
chmod +x "$here/colabx"
ln -sf "$here/colabx" "$HOME/.local/bin/colabx"
echo "== colabx linked: $HOME/.local/bin/colabx"

case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "NOTE: add ~/.local/bin to PATH: echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc && source ~/.bashrc" ;;
esac

echo
echo "Done. Next step, in YOUR OWN terminal (not the agent): run   colabx add main"
echo "It prints a Google link. Open it on any device, sign in, copy the code, paste it back."
