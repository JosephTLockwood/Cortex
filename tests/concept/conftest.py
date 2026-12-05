"""The concept tests need the optional dependencies (uv sync --extra concept); without them they are skipped."""
import importlib.util

collect_ignore_glob = [] if all(importlib.util.find_spec(m) for m in ("numpy", "yaml", "open3d")) else ["test_*.py"]
