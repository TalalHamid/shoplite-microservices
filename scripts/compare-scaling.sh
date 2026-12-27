#!/usr/bin/env bash
# The same load on 1 fixed pod, then with autoscaling switched on.
set -euo pipefail
cd "$(dirname "$0")/.."
restore() { kubectl apply -f k8s/60-hpa.yaml; }
trap restore EXIT
echo "== 1. Autoscaling off, product-service fixed at 1 pod"
kubectl -n shoplite delete hpa product-service --ignore-not-found
kubectl -n shoplite scale deployment/product-service --replicas=1
kubectl -n shoplite rollout status deployment/product-service --timeout=180s
sleep 20
bash scripts/load-test.sh high before-scaling 120
echo "== 2. Autoscaling on: 3 minutes of load so that it can scale"
restore
bash scripts/load-test.sh high warm-up 180
kubectl -n shoplite get hpa,pods
echo "== 3. The same load again, now on the scaled service"
bash scripts/load-test.sh high after-scaling 120
kubectl -n shoplite get hpa
python3 scripts/show-results.py before-scaling after-scaling
