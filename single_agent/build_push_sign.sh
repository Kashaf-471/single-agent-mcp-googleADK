#!/usr/bin/env bash
# Build -> push to Artifact Registry -> sign with cosign (Sigstore keyless).
#
# Prereqs (install locally, not run here):
#   - gcloud CLI, authenticated: gcloud auth login
#   - cosign: https://docs.sigstore.dev/cosign/system_config/installation/
#   - An Artifact Registry Docker repo already created:
#       gcloud artifacts repositories create REPO_NAME \
#         --repository-format=docker --location=REGION
#
# Keyless signing uses your Google/GitHub identity via Sigstore's public
# Fulcio CA + Rekor transparency log -- no private key to manage or leak.
# If your org requires a self-managed key instead, see the KMS variant
# commented at the bottom.

set -euo pipefail

PROJECT_ID="${PROJECT_ID:?set PROJECT_ID, e.g. export PROJECT_ID=project-ba05b9f2-6a2e-4c01-b75}"
REGION="${REGION:-us-central1}"
REPO_NAME="${REPO_NAME:-adk-judge-app}"
IMAGE_NAME="${IMAGE_NAME:-agent-judge}"
TAG="${TAG:-$(git rev-parse --short HEAD 2>/dev/null || date +%s)}"

IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE_NAME}:${TAG}"

echo "== Authenticating Docker to Artifact Registry =="
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

echo "== Building image: ${IMAGE_URI} =="
docker build -t "${IMAGE_URI}" .

echo "== Pushing image =="
docker push "${IMAGE_URI}"

echo "== Signing with cosign (keyless) =="
# Requires COSIGN_EXPERIMENTAL=1 on older cosign versions; recent versions
# (>=2.x) do keyless by default when no --key flag is passed.
cosign sign --yes "${IMAGE_URI}"

echo "== Verifying the signature =="
cosign verify "${IMAGE_URI}" \
  --certificate-identity-regexp ".*" \
  --certificate-oidc-issuer-regexp ".*"

echo "Done: ${IMAGE_URI}"

# --- KMS-backed signing variant (self-managed key, e.g. org policy requires it) ---
# gcloud kms keyrings create signing-keyring --location=${REGION}
# gcloud kms keys create image-signing-key --keyring=signing-keyring \
#   --location=${REGION} --purpose=asymmetric-signing \
#   --default-algorithm=ec-sign-p256-sha256
# cosign sign --key gcpkms://projects/${PROJECT_ID}/locations/${REGION}/keyRings/signing-keyring/cryptoKeys/image-signing-key \
#   "${IMAGE_URI}"
#
# To ENFORCE that only signed images can run (rather than just signing them),
# pair this with Binary Authorization:
#   https://cloud.google.com/binary-authorization/docs/overview
