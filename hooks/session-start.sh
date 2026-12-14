#!/usr/bin/env bash
# Cortex SessionStart hook. Prints where the Cortex code is (CORTEX=...). In a work folder (one
# holding cortex.local.toml) it also writes ./cx, the launcher that runs Cortex's Python from here
# (the plugin's folder changes with each update, so it is rewritten every session), starts fs_serve
# if it is not running, and prints one status line. Git Bash on Windows, bash on Mac. Never fails.
code="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
work="${CLAUDE_PROJECT_DIR:-$PWD}"
# developing in a Cortex checkout: its own code, not the installed plugin
[ -f "$work/cortex/paths.py" ] && code="$work"
port=8765
echo "CORTEX=$code"

if [ ! -f "$work/cortex.local.toml" ]; then
  echo "Cortex: this folder isn't a Cortex work folder yet; run /cortex:setup to make it one."
  exit 0
fi

cat > "$work/cx" <<EOF
#!/usr/bin/env bash
# Written by the Cortex startup hook each session. Runs a docs command from this work folder:
# 'uv run python -m cortex.concept ...' in the docs is './cx python -m cortex.concept ...' here.
code="$code"
here="\$(cd "\$(dirname "\$0")" && pwd)"
args=(); for a in "\$@"; do case "\$a" in tools/*|featurescript/*.fs) [ -e "\$a" ] && args+=("\$a") || args+=("\$code/\$a");; *) args+=("\$a");; esac; done
export CORTEX_WORK="\$here"
[ "\$here" = "\$code" ] || export UV_PROJECT_ENVIRONMENT="\$here/.venv"
exec uv run --project "\$code" --extra concept "\${args[@]}"
EOF
chmod +x "$work/cx" 2>/dev/null

if ! command -v uv >/dev/null 2>&1; then
  echo "Cortex: uv missing; run /cortex:setup."
  exit 0
fi

notes=()
if grep -Eq '^[[:space:]]*work_document[[:space:]]*=[[:space:]]*""' "$work/cortex.local.toml"; then
  notes+=("work_document empty: ask which Onshape document before touching Onshape")
fi

up() { (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; }
if up; then
  serve="fs_serve up (:$port)"
else
  (cd "$work" && nohup ./cx python tools/fs_serve.py "$port" >/dev/null 2>&1 &)
  for _ in 1 2 3 4 5 6 7 8 9 10; do sleep 1; up && break; done
  if up; then serve="fs_serve started (:$port)"; else
    serve="fs_serve not up yet"
    notes+=("first run after an update can take a minute; else run ./cx python tools/fs_serve.py")
  fi
fi

line="Cortex: $serve; work folder $work; run docs commands as ./cx (uv run python ... -> ./cx python ...)"
for n in "${notes[@]}"; do line="$line; $n"; done
echo "$line"
exit 0
