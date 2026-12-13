#!/usr/bin/env bash
# Cortex SessionStart hook: start fs_serve if it is not running, check cortex.local.toml and uv,
# print one status line. Runs in Git Bash on Windows and bash on Mac. Never fails the session.
root="${CLAUDE_PROJECT_DIR:-$PWD}"
port=8765
notes=()

if [ ! -f "$root/tools/fs_serve.py" ]; then
  echo "Cortex: not a Cortex folder (no tools/fs_serve.py); open the Cortex folder."
  exit 0
fi

if ! command -v uv >/dev/null 2>&1; then
  notes+=("uv missing: run /cortex:setup")
fi

if [ ! -f "$root/cortex.local.toml" ]; then
  notes+=("no cortex.local.toml: run /cortex:setup")
elif grep -Eq '^[[:space:]]*work_document[[:space:]]*=[[:space:]]*""' "$root/cortex.local.toml"; then
  notes+=("work_document empty: Claude will ask which Onshape document")
fi

up() { (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; }
if up; then
  serve="fs_serve up (:$port)"
elif command -v uv >/dev/null 2>&1; then
  (cd "$root" && nohup uv run python tools/fs_serve.py "$port" >/dev/null 2>&1 &)
  sleep 2
  if up; then serve="fs_serve started (:$port)"; else serve="fs_serve did not start"; notes+=("start it: uv run python tools/fs_serve.py"); fi
else
  serve="fs_serve not started"
fi

line="Cortex: $serve"
if [ ${#notes[@]} -gt 0 ]; then
  line="$line; $(IFS=';'; echo "${notes[*]}" | sed 's/;/; /g')"
else
  line="$line; settings and uv ok"
fi
echo "$line"
exit 0
