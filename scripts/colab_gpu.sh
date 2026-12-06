#!/usr/bin/env bash
# Agent helper: start a Colab GPU, trying each logged-in account until one works.
# Accounts: the normal login (plain `colab`), then every ~/.colab-acct*/ folder
# (used as `HOME=~/.colab-acctN colab ...`).
# Usage: colab_gpu.sh [SESSION] [GPU]      defaults: studio T4
# Prints the command prefix to use for this session, e.g.  USE: HOME=/home/me/.colab-acct2 colab
sess="${1:-studio}"; gpu="${2:-T4}"
homes=("$HOME"); for d in "$HOME"/.colab-acct*/; do [ -d "$d" ] && homes+=("${d%/}"); done
for h in "${homes[@]}"; do
  label="$([ "$h" = "$HOME" ] && echo "colab" || echo "HOME=$h colab")"
  if HOME="$h" colab status -s "$sess" </dev/null >/dev/null 2>&1; then echo "USE: $label   (session '$sess' already running)"; exit 0; fi
  echo "Trying: $label new -s $sess --gpu $gpu"
  out="$(HOME="$h" colab new -s "$sess" --gpu "$gpu" </dev/null 2>&1)"; rc=$?
  echo "$out" | tail -3
  [ $rc -eq 0 ] && { echo "USE: $label"; exit 0; }
  grep -qiE "authoriz" <<<"$out" && echo "  (this account is not logged in: run   ${label} sessions   in your own terminal)"
done
echo "No account could get a $gpu now. Wait (limits usually reset within a day) or log in another account."
exit 4
