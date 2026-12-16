#!/usr/bin/env bash
set -u

echo "=== ENVIRONMENT ==="
uname -a
bash --version | head -n 1

echo "=== CH 1: RESOLUTION & EXIT CODES ==="
type -a bash
command -v grep
set -o pipefail
false | true
echo "pipefail_rc=$?"
set +o pipefail

bash -c 'nonexistent_cmd_xyz' 2>/dev/null || echo "missing_cmd_rc=$?"

echo "=== CH 2: /proc & PROCESS CHECK ==="
ps -eo pid,ppid,stat,comm | head -n 6
tr '\0' ' ' < /proc/$$/cmdline; echo

echo "=== CH 3: STAT & DF INODES ==="
tmpf=$(mktemp)
stat -c '%i %a %h %U:%G %n' "$tmpf"
rm -f -- "$tmpf"
df -ih | head -n 5

echo "=== CH 4: REDIRECTION ORDER ==="
out=$(bash -c 'echo OUT; echo ERR >&2' 2>&1 >/dev/null)
echo "captured_stderr_only=$out"

echo "=== CH 5: SOCKETS & DNS ==="
ss -tulpn | head -n 6 || true
getent ahosts example.com | head -n 2 || true

echo "=== VERIFICATION COMPLETE ==="
