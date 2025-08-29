# Cloud-Native MLOps for Production NLP

An end-to-end, containerized, and cloud-deployed NLP microservice: **Smart Content Moderator & Sentiment Analyzer**.

**Stack:** FastAPI • Hugging Face Transformers • Docker • Azure Container Registry (ACR) • Azure Container Instances (ACI) / Azure App Service • GitHub Actions

---

## Features

- **/analyze** API accepts text and returns:
  - **Sentiment** (Positive/Neutral/Negative with scores) — `cardiffnlp/twitter-roberta-base-sentiment-latest`
  - **Content Moderation flags** (toxicity, threat, insult, etc.) — `unitary/unbiased-toxic-roberta`
  - **Named Entities** (People/Organizations/Locations) — `dslim/bert-base-NER`
- **Production-ready design**: lazy model loader, request validation, API key auth (optional), JSON logs.
- **Caching**: Redis (optional) or in-memory with TTL.
- **Observability**: optional Azure Application Insights integration.
- **Containerized** with a slim image and CPU-only PyTorch wheels.
- **Deployable** to ACI or App Service. Includes GitHub Actions to build & push the image to ACR.
- **Demo UI** under `web/` for quick manual testing.
- **Tests** with API health check and monkeypatched inference for fast CI.

---

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|push main| GH[GitHub Actions]
    GH -->|docker build & push| ACR[(Azure Container Registry)]
    ACR --> ACI[Azure Container Instances]
    ACR --> AS[Azure App Service]
    User -->|HTTP| API[FastAPI Container]
    subgraph Container
      API -->|Transformers| Models[Sentiment/Moderation/NER]
      API --> Cache[(Redis/In-Memory)]
      API --> Telemetry[(Azure Monitor)]
    end
```

---

## Local Development

### 1) Run without Docker

```bash
./scripts/run_local.sh
# open http://localhost:8000/docs
```

> Optional: set `API_KEY` to enforce header auth.

### 2) Run with Docker

```bash
./scripts/build_and_run_docker.sh
# open http://localhost:8000/docs
```

### 3) Run with Docker Compose (API + Redis)

```bash
docker-compose up --build
# API at http://localhost:8000
```

---

## API Usage

`POST /analyze`

**Request:**

```json
{"text": "I hate you John! Meet me at OpenAI HQ in San Francisco, or else."}
```

**Response (example):**

```json
{
  "sentiment": {"label": "Negative", "scores": {"positive": 0.01, "neutral": 0.10, "negative": 0.89}},
  "moderation": {"flags": {"toxic": true, "threat": true, "insult": true}, "raw": [...]},
  "entities": [{"text": "John", "type": "PER", "start": 10, "end": 14, "confidence": 0.99}, ...],
  "meta": {"request_id": "abc123", "latency_ms": 123, "model_versions": {...}}
}
```

---

## Azure Deployment

### Prereqs

- Azure CLI (`az`), Docker, and a resource group.
- An **ACR** (Azure Container Registry) name (e.g., `myacr`).
- Optional GitHub Secrets: `AZURE_CREDENTIALS` (JSON), `ACR_NAME`.

### Steps (CLI)

```bash
# 1) Build & push image
IMAGE_NAME=content-moderation-api TAG=v1
docker build -t $IMAGE_NAME:$TAG .
az acr login --name $ACR_NAME
docker tag $IMAGE_NAME:$TAG $ACR_NAME.azurecr.io/$IMAGE_NAME:$TAG
docker push $ACR_NAME.azurecr.io/$IMAGE_NAME:$TAG

# 2) Deploy to ACI (simple)
RESOURCE_GROUP=rg-mlops ACR_NAME=$ACR_NAME API_KEY=changeme \
./scripts/deploy_aci.sh

# or 3) Deploy to App Service (more features)
RESOURCE_GROUP=rg-mlops ACR_NAME=$ACR_NAME API_KEY=changeme \
APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>" \
./scripts/deploy_appservice.sh
```

Record the **public URL** printed by the script and test:

```bash
curl -X POST "https://<your-url>/analyze" \
  -H "Content-Type: application/json" \
  -H "x-api-key: changeme" \
  -d '{"text":"John works at OpenAI in San Francisco. I love this!"}'
```

---

## CI/CD (GitHub Actions)

A workflow builds the Docker image on each push to `main` and pushes to ACR. Provide the following repository secrets:

- `AZURE_CREDENTIALS`: output of `az ad sp create-for-rbac --name "gh-sp" --sdk-auth --role contributor --scopes /subscriptions/<sub-id>`
- `ACR_NAME`: your ACR name (e.g., `myacr`).

---

## Configuration

Environment variables:

| Variable | Default | Description |
|---|---|---|
| `API_KEY` | *(unset)* | If set, requests must include `x-api-key: <key>` header. |
| `SENTIMENT_MODEL` | `cardiffnlp/twitter-roberta-base-sentiment-latest` | HF model ID. |
| `MODERATION_MODEL` | `unitary/unbiased-toxic-roberta` | HF model ID. |
| `NER_MODEL` | `dslim/bert-base-NER` | HF model ID. |
| `HF_CACHE_DIR` | *(unset)* | Path for model cache inside the container. |
| `MODERATION_THRESHOLD` | `0.5` | Score threshold for moderation flags. |
| `MAX_TEXT_LENGTH` | `5000` | Basic request guardrail. |
| `LOG_LEVEL` | `INFO` | Log verbosity. |
| `ENABLE_REDIS` | `false` | Enable Redis caching. |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis DSN. |
| `CACHE_TTL_SECONDS` | `600` | Cache TTL. |
| `CORS_ORIGINS` | `*` | Comma-separated origins for CORS. |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | *(unset)* | App Insights connection string for telemetry. |

---

## Notes & Enhancements

- **Scaling**: Migrate to AKS with HPA; add a message queue (e.g., Event Hubs/Kafka) for spikes.
- **Monitoring**: Azure Monitor & App Insights already supported via env var.
- **Security**: Bring your own JWT auth, rate limiting (API Management / NGINX), WAF.
- **Models**: Swap in distilled/quantized variants for latency and memory improvements.


## JWT Authentication

- Set `JWT_SECRET` to enable JWT verification (Authorization: `Bearer <token>`).
- Generate a demo token:
  ```bash
  JWT_SECRET=your-secret python scripts/mint_jwt.py
  ```
- Optional: `JWT_ALGORITHM` (default HS256), `JWT_ISSUER`, `JWT_AUDIENCE`.

## Rate Limiting

- Controlled by `RATE_LIMIT` (default `100/minute`), powered by **SlowAPI**.
- You can override per-deployment, e.g. `RATE_LIMIT=1000/hour`.

## Finance Model Swap

- Sentiment uses **FinBERT**: `ProsusAI/finbert` (finance domain).
- Moderation stays `unitary/unbiased-toxic-roberta` (override via env var if desired).
- NER stays `dslim/bert-base-NER` (generic; swap to a financial NER if needed).
