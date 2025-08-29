#!/usr/bin/env bash
set -euo pipefail

: "${ACR_NAME:?Set ACR_NAME}"
IMAGE_NAME=${IMAGE_NAME:-content-moderation-api}
TAG=${TAG:-v1}

ACR_LOGIN_SERVER="${ACR_NAME}.azurecr.io"

docker tag ${IMAGE_NAME}:${TAG} ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${TAG}

az acr login --name "${ACR_NAME}"
docker push ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${TAG}

echo "Pushed image to: ${ACR_LOGIN_SERVER}/${IMAGE_NAME}:${TAG}"
