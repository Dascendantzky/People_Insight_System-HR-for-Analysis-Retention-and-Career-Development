#!/bin/sh
set -eu

project_dir=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
output_dir=$(mktemp -d "${TMPDIR:-/tmp}/people-insights-vercel.XXXXXX")
mkdir -p "$output_dir/public/static"

cd "$project_dir"
cp people_insights_app.py cost_benefit_simulator.py attrition_model.joblib beranda.html panduan.html "$output_dir/"
cp PindahKarir.html "$output_dir/public/jalur-karier.html"
cp static/theme.css static/motion.js static/hr-networking.webp "$output_dir/public/static/"
python3 - "$output_dir" <<'PY'
import json
import sys
from pathlib import Path

dependencies = [
    line for line in Path("requirements.txt").read_text().splitlines()
    if line and not line.startswith(("gunicorn==", "#"))
]
manifest = f"""
[project]
name = "people-insights"
version = "0.1.0"
requires-python = "==3.12.*"
dependencies = {json.dumps(dependencies)}

[tool.uv]
# CatBoost graphing is unused by the inference and SHAP routes.
override-dependencies = [
  "matplotlib; python_version < '0'",
  "plotly; python_version < '0'",
]
"""
Path(sys.argv[1], "pyproject.toml").write_text(manifest.lstrip())
PY

cat > "$output_dir/app.py" <<'PY'
from people_insights_app import app
PY
printf '3.12\n' > "$output_dir/.python-version"
cat > "$output_dir/vercel.json" <<'JSON'
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "flask",
  "rewrites": [
    { "source": "/jalur-karier", "destination": "/jalur-karier.html" }
  ]
}
JSON
printf '%s\n' "$output_dir"
