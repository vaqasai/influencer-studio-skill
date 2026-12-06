#!/usr/bin/env bash
# Agent helper: log a Google account in to the Colab CLI without the student typing commands.
#   colab_login.sh status            which accounts are already logged in
#   colab_login.sh start [N]         prints the Google login link (N = 2, 3, ... for an extra account)
#   colab_login.sh finish CODE [N]   sends the code the student copied from Google, then checks the login
# Account 1 is the normal login (plain `colab`). Account N uses HOME=~/.colab-acctN.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
REAL_HOME="$HOME"

acct_home() { [ -z "${1:-}" ] || [ "$1" = 1 ] && echo "$REAL_HOME" || echo "$REAL_HOME/.colab-acct$1"; }
logged_in() { HOME="$1" timeout 60 colab sessions </dev/null >/dev/null 2>&1; }

cmd="${1:-status}"
case "$cmd" in
  status)
    for h in "$REAL_HOME" "$REAL_HOME"/.colab-acct*/; do
      [ -d "$h" ] || continue; h="${h%/}"
      n=1; [ "$h" != "$REAL_HOME" ] && n="${h##*.colab-acct}"
      logged_in "$h" && echo "account $n: logged in" || echo "account $n: NOT logged in"
    done ;;
  start)
    h="$(acct_home "${2:-}")"
    if [ "$h" != "$REAL_HOME" ]; then
      mkdir -p "$h" && chmod 700 "$h"
      k="$REAL_HOME/.config/python_keyring/keyringrc.cfg"
      [ -f "$k" ] && mkdir -p "$h/.config/python_keyring" && cp -n "$k" "$h/.config/python_keyring/"
    fi
    logged_in "$h" && { echo "Already logged in. Nothing to do."; exit 0; }
    st="/tmp/colab-login-$(id -u)-${2:-1}"
    [ -f "$st/holder" ] && kill "$(cat "$st/holder")" 2>/dev/null
    rm -rf "$st"; mkdir -m 700 "$st"; mkfifo "$st/in"
    # colab waits for the code on the pipe; a sleeping writer keeps the pipe open for 15 min.
    nohup sleep 900 > "$st/in" 2>/dev/null & echo $! > "$st/holder"
    nohup bash -c 'HOME="$1" colab sessions < "$2/in" > "$2/out" 2>&1; echo $? > "$2/rc"' _ "$h" "$st" >/dev/null 2>&1 &
    for _ in $(seq 60); do
      url="$(grep -Eo 'https://accounts\.google\.com/[^ ]+' "$st/out" 2>/dev/null | head -1)"
      [ -n "$url" ] && break; sleep 1
    done
    [ -n "$url" ] || { echo "No login link appeared. Last lines:"; tail -5 "$st/out"; exit 1; }
    echo "LOGIN LINK (valid ~15 min):"
    echo "$url"
    echo "Student: open it, sign in, allow, copy the code Google shows, and send it to the agent." ;;
  finish)
    code="${2:?usage: colab_login.sh finish CODE [N]}"; h="$(acct_home "${3:-}")"
    st="/tmp/colab-login-$(id -u)-${3:-1}"
    [ -p "$st/in" ] || { echo "No login waiting. Run: colab_login.sh start ${3:-}"; exit 1; }
    printf '%s\n' "$code" > "$st/in"
    for _ in $(seq 60); do [ -f "$st/rc" ] && break; sleep 1; done
    kill "$(cat "$st/holder")" 2>/dev/null
    if [ "$(cat "$st/rc" 2>/dev/null)" = 0 ] && logged_in "$h"; then
      rm -rf "$st"; echo "Logged in: account ${3:-1}."
    else
      echo "Login failed. Last lines:"; grep -v -i "token" "$st/out" | tail -4; rm -rf "$st"
      echo "Run start again for a new link (codes work once and expire fast)."; exit 1
    fi ;;
  *) sed -n '2,6p' "$0"; exit 2 ;;
esac
