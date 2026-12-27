#!/usr/bin/env bash
# Needs REGISTRY, TAG and DB_PASSWORD. Applies the k8s/ files with this build's images.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf .rendered/k8s; mkdir -p .rendered/k8s
for file in k8s/*.yaml; do
  sed -e "s|__REGISTRY__|$REGISTRY|g" -e "s|__TAG__|$TAG|g" "$file" > ".rendered/$file"
done
kubectl apply -f .rendered/k8s/00-namespace.yaml
# Keep the session key between releases, so that users are not affected by an update.
KEY=$(kubectl -n shoplite get secret shoplite-secrets -o jsonpath='{.data.session-key}' --ignore-not-found | base64 -d)
[ -n "$KEY" ] || KEY=$(openssl rand -hex 32)
kubectl -n shoplite create secret generic shoplite-secrets --from-literal=db-password="$DB_PASSWORD" \
  --from-literal=session-key="$KEY" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f .rendered/k8s/
for name in postgres product-service order-service frontend; do
  kubectl -n shoplite rollout status "deployment/$name" --timeout=300s
done
