#!/bin/bash
# Deploy the full live cross-cloud loop:
#   1. Gemini key -> GCP Secret Manager
#   2. adk_agent (A2A v1.0 + colocated MCP rate server) -> Cloud Run
#   3. Foundry hosted coordinator redeploy pointed at the Cloud Run endpoint
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${GCP_PROJECT:?Set GCP_PROJECT to the target Google Cloud project ID}"
REGION="${GCP_REGION:-us-central1}"
SERVICE="${CURRENCY_A2A_SERVICE:-currency-adk-a2a}"
GEMINI_SECRET="${GEMINI_SECRET_NAME:-gemini-api-key}"
GEMINI_KEY_FILE="${GEMINI_KEY_FILE:-}"

echo "=== 1/3 Gemini key -> Secret Manager ==="
if ! gcloud secrets describe "$GEMINI_SECRET" --project "$GCP_PROJECT" >/dev/null 2>&1; then
  if [[ -z "$GEMINI_KEY_FILE" ]]; then
    echo "GEMINI_SECRET_NAME does not exist; set GEMINI_KEY_FILE to create it." >&2
    exit 2
  fi
  gcloud secrets create "$GEMINI_SECRET" --project "$GCP_PROJECT" \
    --replication-policy=automatic --data-file="$GEMINI_KEY_FILE"
fi
COMPUTE_SA="$(gcloud projects describe "$GCP_PROJECT" --format='value(projectNumber)')-compute@developer.gserviceaccount.com"
gcloud secrets add-iam-policy-binding "$GEMINI_SECRET" --project "$GCP_PROJECT" \
  --member="serviceAccount:${COMPUTE_SA}" --role=roles/secretmanager.secretAccessor >/dev/null

echo "=== 2/3 ADK agent -> Cloud Run ==="
gcloud run deploy "$SERVICE" \
  --project "$GCP_PROJECT" --region "$REGION" \
  --source "$REPO_ROOT/adk_agent" \
  --allow-unauthenticated \
  --min-instances=0 --max-instances=2 --memory=1Gi --cpu=1 \
  --set-secrets "GOOGLE_API_KEY=${GEMINI_SECRET}:latest" \
  --set-env-vars "MCP_SERVER_URL=http://127.0.0.1:8081/mcp,GENAI_MODEL=gemini-2.5-flash,GOOGLE_GENAI_USE_VERTEXAI=false"
A2A_URL="$(gcloud run services describe "$SERVICE" --project "$GCP_PROJECT" --region "$REGION" --format='value(status.url)')"
gcloud run services update "$SERVICE" \
  --project "$GCP_PROJECT" --region "$REGION" \
  --update-env-vars "A2A_PUBLIC_URL=${A2A_URL}" >/dev/null
echo "Cloud Run A2A endpoint: $A2A_URL"
curl -sf "$A2A_URL/health" && echo " <- health OK"

echo "=== 3/3 Foundry coordinator redeploy ==="
cd "$REPO_ROOT"
azd env set CURRENCY_A2A_ENDPOINT "$A2A_URL" -e foundry-adk-a2a-currency-dev
azd env set CURRENCY_RATE_PROVIDER frankfurter -e foundry-adk-a2a-currency-dev
azd env set CURRENCY_RATE_TRANSPORT mcp-stdio -e foundry-adk-a2a-currency-dev
azd env set CURRENCY_TIMEOUT_SECONDS 120 -e foundry-adk-a2a-currency-dev
azd deploy foundry-adk-a2a-currency -e foundry-adk-a2a-currency-dev

echo "=== Done. Both halves deployed. ==="
