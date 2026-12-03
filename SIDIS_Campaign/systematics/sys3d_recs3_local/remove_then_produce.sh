#!/bin/bash
set -u
out="$1"
rcfile="$2"
shift 2
rm -f "$out"
set +e
"$@"
rc=$?
mkdir -p "$(dirname "$rcfile")"
echo "$rc" > "$rcfile"
exit "$rc"
