#!/usr/bin/env bash
# Cortex SessionStart hook. Prints where the Cortex code is (CORTEX=...). In a work folder (one
# holding cortex.local.toml) it also writes ./cx, the launcher that runs Cortex's Python from here
# (the plugin's folder changes with each update, so it is rewritten every session), and prints one
# status line. Git Bash on Windows, bash on Mac. Never fails.
code="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
work="${CLAUDE_PROJECT_DIR:-$PWD}"
# developing in a Cortex checkout: its own code, not the installed plugin
[ -f "$work/cortex/paths.py" ] && code="$work"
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
export CORTEX_WORK="\$here"
[ "\$here" = "\$code" ] || export UV_PROJECT_ENVIRONMENT="\$here/.venv"
exec uv run --project "\$code" --extra concept "\$@"
EOF
chmod +x "$work/cx" 2>/dev/null

if ! command -v uv >/dev/null 2>&1; then
  echo "Cortex: uv missing; run /cortex:setup."
  exit 0
fi

echo "Cortex: work folder $work; run docs commands as ./cx (uv run python ... -> ./cx python ...)"
exit 0
