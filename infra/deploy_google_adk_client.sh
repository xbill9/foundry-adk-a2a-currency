#!/bin/bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
: "${GCP_PROJECT:?Set GCP_PROJECT}"
: "${FOUNDRY_MASTER_A2A_ENDPOINT:?Set FOUNDRY_MASTER_A2A_ENDPOINT}"

REGION="${GCP_REGION:-us-central1}"
SERVICE="${ADK_CLIENT_SERVICE:-foundry-master-adk-client}"
AZURE_SECRET="${AZURE_CLIENT_SECRET_NAME:-azure-foundry-client-secret}"

gcloud secrets describe "$AZURE_SECRET" --project "$GCP_PROJECT" >/dev/null

gcloud run deploy "$SERVICE" \
  --project "$GCP_PROJECT" \
  --region "$REGION" \
  --source "$REPO_ROOT/google_adk_client" \
  --no-allow-unauthenticated \
  --min-instances=0 \
  --max-instances=2 \
  --memory=1Gi \
  --cpu=1 \
  --set-secrets "AZURE_CLIENT_SECRET=${AZURE_SECRET}:latest" \
  --set-env-vars "FOUNDRY_MASTER_A2A_ENDPOINT=${FOUNDRY_MASTER_A2A_ENDPOINT},AZURE_TENANT_ID=${AZURE_TENANT_ID:?Set AZURE_TENANT_ID},AZURE_CLIENT_ID=${AZURE_CLIENT_ID:?Set AZURE_CLIENT_ID}"
