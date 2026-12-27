#!/usr/bin/env bash
# Remove everything this project created. Images on Docker Hub are kept.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
echo "== Kubernetes application, autoscaler and storage"
kubectl delete namespace shoplite --ignore-not-found --timeout=180s
kubectl delete pv shoplite-postgres-pv --ignore-not-found --timeout=60s
docker exec minikube rm -rf /data/shoplite-postgres
echo "== Prometheus and Grafana"
kubectl delete namespace monitoring --ignore-not-found --timeout=180s
kubectl delete clusterrole,clusterrolebinding shoplite-prometheus shoplite-kube-state-metrics --ignore-not-found
echo "== Docker containers and local images"
REGISTRY="${REGISTRY:-none}" TAG="${TAG:-none}" docker compose -f docker-compose.test.yml down --volumes --remove-orphans
docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '(^|/)shoplite-(frontend|product-service|order-service|tests):' | xargs -r docker rmi -f
echo "== What is left"
kubectl get namespaces
docker images | grep shoplite || echo "No local ShopLite images"
