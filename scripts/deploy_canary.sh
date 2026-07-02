#!/usr/bin/env bash
set -euo pipefail

DEPLOYMENT_LABEL="app=backend"
NAMESPACE="olympus"
CANARY_NAME="backend-canary"
ORIGINAL_NAME="backend"
PROMETHEUS_URL="http://prometheus.olympus.svc.cluster.local:9090"

echo "Creating canary deployment with 10% traffic..."
kubectl -n ${NAMESPACE} apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${CANARY_NAME}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: backend
      track: canary
  template:
    metadata:
      labels:
        app: backend
        track: canary
    spec:
      containers:
      - name: backend
        image: tabiyid/olympus-backend:canary
        ports:
        - containerPort: 8000
        envFrom:
        - secretRef:
            name: olympus-secrets
---
apiVersion: v1
kind: Service
metadata:
  name: backend-canary
spec:
  selector:
    app: backend
    track: canary
  ports:
  - port: 8000
    targetPort: 8000
EOF

echo "Waiting 300s for metrics to stabilise..."
sleep 300

# Query Prometheus for error rate over last 5 minutes
ERROR_RATE=$(curl -sG "${PROMETHEUS_URL}/api/v1/query" \
  --data-urlencode 'query=rate(http_requests_total{status=~"5.."}[5m])' \
  | jq -r '.data.result[0].value[1] // "0"')

if (( $(echo "$ERROR_RATE > 0.01" | bc -l) )); then
  echo "ERROR: Error rate too high (${ERROR_RATE}). Rolling back."
  kubectl -n ${NAMESPACE} delete deployment ${CANARY_NAME} --ignore-not-found
  kubectl -n ${NAMESPACE} delete service backend-canary --ignore-not-found
  exit 1
fi

echo "Canary 10% healthy. Scaling to 50%..."
kubectl -n ${NAMESPACE} scale deployment ${CANARY_NAME} --replicas=2
# Adjust ingress/service weight to 50% (assumes Istio/Envoy, simplified here)
sleep 300

ERROR_RATE=$(curl -sG "${PROMETHEUS_URL}/api/v1/query" \
  --data-urlencode 'query=rate(http_requests_total{status=~"5.."}[5m])' \
  | jq -r '.data.result[0].value[1] // "0"')
if (( $(echo "$ERROR_RATE > 0.01" | bc -l) )); then
  echo "ERROR: Error rate too high at 50%. Rolling back."
  kubectl -n ${NAMESPACE} delete deployment ${CANARY_NAME} --ignore-not-found
  kubectl -n ${NAMESPACE} delete service backend-canary --ignore-not-found
  exit 1
fi

echo "Canary 50% healthy. Promoting to 100%..."
kubectl -n ${NAMESPACE} delete deployment ${ORIGINAL_NAME} --ignore-not-found
kubectl -n ${NAMESPACE} scale deployment ${CANARY_NAME} --replicas=3
# Rename canary to original
kubectl -n ${NAMESPACE} patch deployment ${CANARY_NAME} -p '{"metadata":{"name":"'${ORIGINAL_NAME}'"}}'
kubectl -n ${NAMESPACE} patch service backend-canary -p '{"metadata":{"name":"'${ORIGINAL_NAME}'"}}'

echo "Canary deployment successful. Original deployment replaced."
