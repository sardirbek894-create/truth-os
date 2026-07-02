#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="olympus"
SECRET_NAME="olympus-secrets"

echo "Creating namespace ${NAMESPACE}..."
kubectl create namespace ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -

# Generate random secrets
POSTGRES_USER="olympus"
POSTGRES_PASSWORD=$(openssl rand -base64 32)
JWT_SECRET=$(openssl rand -hex 32)
API_KEY_SALT=$(openssl rand -hex 16)
AUDIT_KEY=$(openssl rand -base64 32)

echo "Creating secret ${SECRET_NAME} in namespace ${NAMESPACE}..."
kubectl -n ${NAMESPACE} create secret generic ${SECRET_NAME} \
  --from-literal=POSTGRES_USER="${POSTGRES_USER}" \
  --from-literal=POSTGRES_PASSWORD="${POSTGRES_PASSWORD}" \
  --from-literal=JWT_SECRET="${JWT_SECRET}" \
  --from-literal=API_KEY_SALT="${API_KEY_SALT}" \
  --from-literal=AUDIT_KEY="${AUDIT_KEY}" \
  --dry-run=client -o yaml | kubectl apply -f -

echo "Secret creation complete. Summary:"
echo "  Namespace:        ${NAMESPACE}"
echo "  Secret Name:      ${SECRET_NAME}"
echo "  POSTGRES_USER:    ${POSTGRES_USER}"
echo "  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:0:8}..."
echo "  JWT_SECRET:       ${JWT_SECRET:0:8}..."
echo "  API_KEY_SALT:     ${API_KEY_SALT:0:8}..."
echo "  AUDIT_KEY:        ${AUDIT_KEY:0:8}..."
