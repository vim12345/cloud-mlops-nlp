#!/usr/bin/env bash
set -euo pipefail

python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt --index-url https://download.pytorch.org/whl/cpu

export UVICORN_WORKERS=${UVICORN_WORKERS:-1}
export API_KEY=${API_KEY:-} # optional

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
