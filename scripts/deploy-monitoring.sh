#!/usr/bin/env bash
# Needs GRAFANA_PASSWORD. Installs Prometheus, kube-state-metrics and Grafana.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf .rendered/monitoring; mkdir -p .rendered/monitoring
HASH=$(cat monitoring/* | sha256sum | cut -c1-16)
for file in monitoring/*.yaml; do sed "s|__CONFIG_HASH__|$HASH|g" "$file" > ".rendered/$file"; done
kubectl apply -f .rendered/monitoring/00-namespace-rbac.yaml
apply() { kubectl -n monitoring create "$@" --dry-run=client -o yaml | kubectl apply -f -; }
apply configmap prometheus-config --from-file=monitoring/prometheus.yml
apply configmap grafana-dashboards --from-file=monitoring/dashboard.json
apply secret generic grafana-admin --from-literal=password="$GRAFANA_PASSWORD"
kubectl apply -f .rendered/monitoring/
for name in kube-state-metrics prometheus grafana; do
  kubectl -n monitoring rollout status "deployment/$name" --timeout=300s
done
