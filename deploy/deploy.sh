#!/usr/bin/env bash
# Deploy the private GPU service and the web service to Cloud Run.
#   PROJECT=my-project ACCESS_CODE=... ./deploy/deploy.sh brain
#   PROJECT=my-project ACCESS_CODE=... ./deploy/deploy.sh web        (private)
#   PROJECT=my-project ACCESS_CODE=... PUBLIC=1 ./deploy/deploy.sh web
set -euo pipefail
cd "$(dirname "$0")/.."

PROJECT=${PROJECT:?set PROJECT to your Google Cloud project id}
# Images are built and stored in BUILD_REGION. Services run in REGION, which needs L4 quota.
REGION=${REGION:-europe-west4}
BUILD_REGION=${BUILD_REGION:-us-central1}
REPO="$BUILD_REGION-docker.pkg.dev/$PROJECT/ek-kadam"
SA="ek-kadam-web@$PROJECT.iam.gserviceaccount.com"

setup() {
  gcloud artifacts repositories describe ek-kadam --project "$PROJECT" --location "$BUILD_REGION" \
    >/dev/null 2>&1 || gcloud artifacts repositories create ek-kadam --project "$PROJECT" \
    --location "$BUILD_REGION" --repository-format docker
}

brain() {
  setup
  gcloud builds submit brain --project "$PROJECT" --region "$BUILD_REGION" --tag "$REPO/brain" \
    --machine-type e2-highcpu-8 --disk-size 100 --timeout 3600s
  # The models process untrusted photos and audio, so they run as an account with no roles.
  local brain_sa="ek-kadam-brain@$PROJECT.iam.gserviceaccount.com"
  gcloud iam service-accounts describe "$brain_sa" --project "$PROJECT" >/dev/null 2>&1 ||
    gcloud iam service-accounts create ek-kadam-brain --project "$PROJECT"
  # Max one instance and scale to zero keep the bill bounded. No public access.
  gcloud run deploy ek-kadam-brain --project "$PROJECT" --region "$REGION" \
    --service-account "$brain_sa" \
    --image "$REPO/brain" --gpu 1 --gpu-type nvidia-l4 --no-gpu-zonal-redundancy \
    --cpu 4 --memory 16Gi --no-cpu-throttling --min-instances 0 --max-instances 1 \
    --concurrency 4 --timeout 300 --no-allow-unauthenticated
}

web() {
  setup
  : "${ACCESS_CODE:?set ACCESS_CODE to a long random string}"
  gcloud iam service-accounts describe "$SA" --project "$PROJECT" >/dev/null 2>&1 ||
    gcloud iam service-accounts create ek-kadam-web --project "$PROJECT"
  gcloud run services add-iam-policy-binding ek-kadam-brain --project "$PROJECT" \
    --region "$REGION" --member "serviceAccount:$SA" --role roles/run.invoker >/dev/null
  BRAIN_URL=$(gcloud run services describe ek-kadam-brain --project "$PROJECT" \
    --region "$REGION" --format 'value(status.url)')
  gcloud builds submit . --project "$PROJECT" --region "$BUILD_REGION" --tag "$REPO/web"
  access=--no-allow-unauthenticated
  [ "${PUBLIC:-0}" = "1" ] && access=--allow-unauthenticated
  gcloud run deploy ek-kadam-web --project "$PROJECT" --region "$REGION" --image "$REPO/web" \
    --service-account "$SA" --cpu 1 --memory 1Gi --min-instances 0 --max-instances 1 \
    --set-env-vars "BRAIN_URL=$BRAIN_URL,ACCESS_CODE=$ACCESS_CODE,TRUST_PROXY=1" $access
}

"${1:?usage: deploy.sh brain|web}"
