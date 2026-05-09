#!/usr/bin/env bash
# ============================================================
#  Smart-Event Organizer Agent — GCP Resource Setup Script
#  Usage: ./setup.sh [PROJECT_ID] [REGION]
# ============================================================
set -euo pipefail

PROJECT_ID="${1:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${2:-us-central1}"

if [[ -z "$PROJECT_ID" ]]; then
  echo "❌ No GCP project ID found. Run: gcloud config set project YOUR_PROJECT_ID"
  exit 1
fi

echo "======================================================"
echo "🚀 Smart-Event Organizer Agent — GCP Setup"
echo "   Project : $PROJECT_ID"
echo "   Region  : $REGION"
echo "======================================================"

# ── 1. Enable APIs ──────────────────────────────────────────
echo ""
echo "🔧 [1/8] Enabling required GCP APIs..."
gcloud services enable \
  aiplatform.googleapis.com \
  firestore.googleapis.com \
  pubsub.googleapis.com \
  cloudfunctions.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  --project="$PROJECT_ID"
echo "   ✅ APIs enabled"

# ── 2. Firestore ─────────────────────────────────────────────
echo ""
echo "🔥 [2/8] Setting up Firestore..."
gcloud firestore databases create \
  --location="$REGION" \
  --project="$PROJECT_ID" \
  2>/dev/null || echo "   ℹ️  Firestore already exists — skipping"

echo "   Creating Firestore collections (via index creation)..."
gcloud firestore indexes composite create \
  --collection-group=pipeline_runs \
  --field-config=field-path=started_at,order=DESCENDING \
  --project="$PROJECT_ID" \
  2>/dev/null || true
echo "   ✅ Firestore ready"

# ── 3. Pub/Sub Topics ────────────────────────────────────────
echo ""
echo "📨 [3/8] Creating Pub/Sub topics..."
TOPICS=(
  "research-started"
  "research-done"
  "plan-done"
  "content-done"
  "send-invites"
  "pipeline-complete"
)
for TOPIC in "${TOPICS[@]}"; do
  gcloud pubsub topics create "$TOPIC" --project="$PROJECT_ID" 2>/dev/null \
    && echo "   ✅ Created topic: $TOPIC" \
    || echo "   ℹ️  Topic already exists: $TOPIC"
done

# ── 4. Pub/Sub Subscriptions ─────────────────────────────────
echo ""
echo "📬 [4/8] Creating Pub/Sub subscriptions..."
declare -A SUBS=(
  ["research-done-sub"]="research-done"
  ["plan-done-sub"]="plan-done"
  ["content-done-sub"]="content-done"
  ["invites-sub"]="send-invites"
)
for SUB in "${!SUBS[@]}"; do
  TOPIC="${SUBS[$SUB]}"
  gcloud pubsub subscriptions create "$SUB" \
    --topic="$TOPIC" \
    --project="$PROJECT_ID" \
    2>/dev/null && echo "   ✅ Created subscription: $SUB" || echo "   ℹ️  Subscription exists: $SUB"
done

# ── 5. Service Account ───────────────────────────────────────
echo ""
echo "🔑 [5/8] Setting up service account..."
SA_NAME="smart-event-agent"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud iam service-accounts create "$SA_NAME" \
  --display-name="Smart-Event Agent SA" \
  --project="$PROJECT_ID" \
  2>/dev/null || echo "   ℹ️  Service account already exists"

# Grant required roles
ROLES=(
  "roles/aiplatform.user"
  "roles/datastore.user"
  "roles/pubsub.publisher"
  "roles/pubsub.subscriber"
  "roles/run.invoker"
  "roles/secretmanager.secretAccessor"
)
for ROLE in "${ROLES[@]}"; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="$ROLE" \
    --quiet 2>/dev/null || true
done
echo "   ✅ Service account configured: $SA_EMAIL"

# ── 6. Build & Deploy to Cloud Run ───────────────────────────
echo ""
echo "🐳 [6/8] Building Docker image and deploying to Cloud Run..."
IMAGE_NAME="gcr.io/${PROJECT_ID}/smart-event-agent:latest"

# Build with Cloud Build
gcloud builds submit . \
  --tag="$IMAGE_NAME" \
  --project="$PROJECT_ID" \
  --timeout=600

# Deploy to Cloud Run
gcloud run deploy smart-event-agent \
  --image="$IMAGE_NAME" \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --service-account="$SA_EMAIL" \
  --env-vars-file=.env \
  --allow-unauthenticated \
  --memory=2Gi \
  --cpu=2 \
  --timeout=600 \
  --max-instances=5

SERVICE_URL=$(gcloud run services describe smart-event-agent \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --format="value(status.url)")

echo "   ✅ Cloud Run deployed: $SERVICE_URL"

# ── 7. Update frontend API_BASE ──────────────────────────────
echo ""
echo "🌐 [7/8] Updating frontend API endpoint..."
sed -i "s|http://localhost:8000|${SERVICE_URL}|g" frontend/app.js
echo "   ✅ Frontend updated to: $SERVICE_URL"

# ── 8. Verification ──────────────────────────────────────────
echo ""
echo "🧪 [8/8] Running end-to-end verification..."
echo "   Triggering test pipeline: budget=5000, city=Tunis..."

JOB_RESPONSE=$(curl -s -X POST "${SERVICE_URL}/run" \
  -H "Content-Type: application/json" \
  -d '{"budget": 5000, "city": "Tunis"}')

JOB_ID=$(echo "$JOB_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['job_id'])" 2>/dev/null || echo "")

if [[ -n "$JOB_ID" ]]; then
  echo "   ✅ Job queued: $JOB_ID"
  echo "   Waiting 30s for pipeline to complete..."
  sleep 30

  STATUS=$(curl -s "${SERVICE_URL}/status/${JOB_ID}" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])" 2>/dev/null || echo "unknown")
  echo "   Pipeline status: $STATUS"

  if [[ "$STATUS" == "completed" ]]; then
    echo "   ✅ End-to-end test PASSED"
  else
    echo "   ⚠️  Pipeline still running (check logs at: gcloud run logs read --service=smart-event-agent --region=$REGION)"
  fi
else
  echo "   ⚠️  Could not parse job ID — check service logs"
fi

echo ""
echo "======================================================"
echo "🎉 Setup Complete!"
echo ""
echo "  🌐 API URL    : $SERVICE_URL"
echo "  📚 API Docs   : ${SERVICE_URL}/docs"
echo "  🔥 Firestore  : https://console.firebase.google.com/project/${PROJECT_ID}/firestore"
echo "  📨 Pub/Sub    : https://console.cloud.google.com/cloudpubsub/topic/list?project=${PROJECT_ID}"
echo "  🏃 Cloud Run  : https://console.cloud.google.com/run?project=${PROJECT_ID}"
echo ""
echo "  To serve the frontend locally:"
echo "    cd frontend && python3 -m http.server 3000"
echo "======================================================"
