#!/usr/bin/env bash
set -euo pipefail

API_URL=${API_URL:-http://localhost:8000}
API_KEY=${API_KEY:-} # optional

curl -s "${API_URL}/healthz"

echo -e "\n\nAnalyze example:"
curl -s -X POST "${API_URL}/analyze" \
  -H "Content-Type: application/json" \
  ${API_KEY:+-H "x-api-key: ${API_KEY}"} \
  -d '{"text": "John works at OpenAI in San Francisco. I love this!"}' | jq
