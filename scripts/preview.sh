#!/usr/bin/env bash
# 构建站点并在本机预览。默认 http://127.0.0.1:8000
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
python scripts/build.py

PORT="${PORT:-8000}"
echo "预览地址: http://127.0.0.1:${PORT}"
echo "按 Ctrl+C 结束"
exec python -m http.server "$PORT" --directory dist --bind 127.0.0.1
