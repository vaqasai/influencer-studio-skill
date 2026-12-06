#!/usr/bin/env bash
# Install Google's Colab CLI (github.com/googlecolab/google-colab-cli) if it is missing.
# If `colab` is already installed, this script changes nothing.
# It does NOT log in: the student runs `colab sessions` in their own terminal.
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"

if command -v colab >/dev/null 2>&1; then
  echo "colab is already installed: nothing to do. Log in check: colab sessions"
  exit 0
fi
case "$(uname -s)" in
  Linux|Darwin) ;;
  *) echo "STOP: the Colab CLI supports Linux and macOS only. Use your cloud server."; exit 1 ;;
esac
command -v uv >/dev/null 2>&1 || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
uv tool install --with keyrings.alt google-colab-cli

# Server without a desktop: keep the login in a private file, or Colab asks to log in on every command.
if [ "$(uname -s)" = Linux ] && [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && [ ! -f "$HOME/.config/python_keyring/keyringrc.cfg" ]; then
  mkdir -p "$HOME/.config/python_keyring"
  printf '[backend]\ndefault-keyring=keyrings.alt.file.PlaintextKeyring\n' > "$HOME/.config/python_keyring/keyringrc.cfg"
fi
echo "Installed. Next, in YOUR OWN terminal: colab sessions"
