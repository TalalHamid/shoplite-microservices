#!/usr/bin/env bash
# Install kubectl and Minikube if needed, start the cluster and give Jenkins access.
# Safe to run again, for example after the EC2 instance restarts.
set -euo pipefail
[ "$(id -u)" -ne 0 ] || { echo "Run this as ubuntu, without sudo."; exit 1; }
docker ps >/dev/null || { echo "This user cannot use Docker. Run: sudo usermod -aG docker \$USER, then log in again."; exit 1; }
export KUBECONFIG="$HOME/.kube/config"
mkdir -p "$HOME/.kube"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# K3s installs a "kubectl" link to itself, which Jenkins may not be able to use.
# Replace it with the normal kubectl. "sudo k3s kubectl" keeps working for K3s.
if [[ "$(readlink -f "$(command -v kubectl || echo none)")" == */k3s ]]; then
  sudo rm "$(command -v kubectl)"
  hash -r
fi
if ! command -v kubectl >/dev/null; then
  curl -fL -o "$TMP/kubectl" "https://dl.k8s.io/release/$(curl -fLs https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
  sudo install -m 755 "$TMP/kubectl" /usr/local/bin/kubectl
fi
if ! command -v minikube >/dev/null; then
  curl -fL -o "$TMP/minikube" https://github.com/kubernetes/minikube/releases/latest/download/minikube-linux-amd64
  sudo install -m 755 "$TMP/minikube" /usr/local/bin/minikube
fi

minikube start --driver=docker --cpus=2 --memory=4096 \
  --ports=0.0.0.0:30080:30080 --ports=0.0.0.0:30090:30090 --ports=0.0.0.0:30030:30030
minikube addons enable metrics-server

# Jenkins gets its own copy of the cluster login.
kubectl config view --minify --flatten > "$TMP/config"
sudo mkdir -p /var/lib/jenkins/.kube
sudo cp "$TMP/config" /var/lib/jenkins/.kube/config
sudo chown -R jenkins:jenkins /var/lib/jenkins/.kube
sudo chmod 600 /var/lib/jenkins/.kube/config

# Make kubectl use this cluster in new terminals too.
grep -qxF 'export KUBECONFIG=$HOME/.kube/config' "$HOME/.bashrc" || echo 'export KUBECONFIG=$HOME/.kube/config' >> "$HOME/.bashrc"

echo; echo "== Cluster"; kubectl get nodes -o wide
echo "== Published ports"; docker port minikube | grep -E '^30' || echo "Ports are missing: run 'minikube delete', then this script again."
echo "== Jenkins access"; sudo -u jenkins env KUBECONFIG=/var/lib/jenkins/.kube/config kubectl get nodes
