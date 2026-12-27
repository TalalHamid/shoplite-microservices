# ShopLite

A small online shop made of three microservices, with a Jenkins pipeline that tests it and deploys it to Kubernetes.

| Part | Port | Job |
|---|---|---|
| frontend | 5000 (NodePort 30080) | Web pages |
| product-service | 5001 | Products, stock and recommendations |
| order-service | 5002 | Orders; reserves stock in product-service |
| PostgreSQL | 5432 | Stores products and orders |

- `services/`: source code, unit tests and Dockerfiles
- `functional-tests/`: Selenium tests
- `k8s/`: Deployments, Services, PV, PVC and HPA
- `monitoring/`: Prometheus and Grafana
- `loadtest/`: Locust workload
- `scripts/`: cluster setup, deployment, experiments and cleanup
- `Jenkinsfile`: the pipeline

CSC336 Lab Project by Talal Hamid (FA23-BSE-108).
