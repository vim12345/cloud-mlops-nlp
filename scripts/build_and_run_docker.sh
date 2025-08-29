#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME=${IMAGE_NAME:-content-moderation-api}
TAG=${TAG:-v1}

docker build -t ${IMAGE_NAME}:${TAG} .
docker run --rm -p 8000:80 ${IMAGE_NAME}:${TAG}
