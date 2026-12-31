# Ticket Booking System — Kubernetes + GitHub Actions

A runnable cinema ticket booking demo with:
- Responsive web UI and seat selection
- Flask REST API
- PostgreSQL persistence and unique-seat booking protection
- Docker image
- Kubernetes manifests (namespace, secret/config, PostgreSQL StatefulSet/PVC, API Deployment/Service, optional Ingress)
- GitHub Actions CI, tests, Trivy scan, GHCR image publishing, and optional Kubernetes deployment

## Architecture

Browser → Ingress / LoadBalancer → `ticket-booking` Service → 2+ API pods → PostgreSQL Service → PostgreSQL PVC

The API uses a database uniqueness constraint on `(show_id, seat)` so two concurrent requests cannot reserve the same seat.

## Run locally with Docker Compose

Requirements: Docker Desktop with Compose.

```bash
docker compose up --build
```

Open http://localhost:8000. The app seeds three demo shows and seats automatically.

API examples:

```bash
curl http://localhost:8000/api/shows
curl http://localhost:8000/api/shows/S0/seats
curl -i -X POST http://localhost:8000/api/bookings \
  -H "Content-Type: application/json" \
  -d '{"show_id":"S0","seat":"B7","customer":"asha"}'
```

A repeated booking for the same show/seat returns HTTP `409`.

## Run tests

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Tests use SQLite in-memory; local/Kubernetes runtime uses PostgreSQL.

## Kubernetes deployment

1. Build and publish an image, or use the GitHub Actions workflow.
2. Edit `k8s/03-api.yaml`: replace `ghcr.io/OWNER/ticket-booking:latest` with your image.
3. Create/update the database password secret (demo default is `change-me-now`; change it):
   ```bash
   kubectl apply -f k8s/00-namespace.yaml
   kubectl -n ticket-booking create secret generic ticket-booking-db \
     --from-literal=POSTGRES_PASSWORD='REPLACE_WITH_STRONG_PASSWORD' \
     --dry-run=client -o yaml | kubectl apply -f -
   ```
4. Apply manifests:
   ```bash
   kubectl apply -f k8s/01-postgres.yaml
   kubectl apply -f k8s/02-api-config.yaml
   kubectl apply -f k8s/03-api.yaml
   kubectl apply -f k8s/04-ingress.yaml
   kubectl -n ticket-booking rollout status deployment/ticket-booking
   kubectl -n ticket-booking get pods,svc,pvc
   ```
5. For local Docker Desktop, port-forward:
   ```bash
   kubectl -n ticket-booking port-forward svc/ticket-booking 8000:80
   ```
   Open http://localhost:8000.

The PostgreSQL manifest is a single-replica learning setup with a PVC. For production, use a managed HA database (for example Amazon RDS), backups, TLS, external secret management, network policies, resource sizing, and a proper ingress controller/certificate.

## GitHub Actions setup

Workflow: `.github/workflows/ci-cd.yml`

Required repository settings:
- `GHCR` publishing uses the built-in `GITHUB_TOKEN`; grant Actions `packages: write`.
- Set repository variable `K8S_DEPLOY` to `true` only when a self-hosted/accessible runner can reach your cluster API.
- Add repository secret `KUBE_CONFIG` containing the base64 output of your kubeconfig:
  ```bash
  # Linux/macOS
  base64 -w 0 ~/.kube/config
  # PowerShell
  [Convert]::ToBase64String([IO.File]::ReadAllBytes("$HOME\.kube\config"))
  ```
- Set repository variable `K8S_NAMESPACE` to `ticket-booking` (optional; this is the default).
- Edit the workflow image deployment line if you use a different registry/repository.

The workflow runs tests and Trivy on pushes/PRs. On pushes to `main`, it builds and pushes `ghcr.io/<owner>/ticket-booking:<sha>`. If `K8S_DEPLOY=true`, it updates the Kubernetes Deployment image and waits for rollout.

For an EKS cluster, prefer GitHub OIDC + AWS IAM role and EKS access entry over storing a long-lived kubeconfig. This sample uses kubeconfig only to keep it cluster-neutral.

## Project layout

```text
app/                  Flask app, templates, static assets
tests/                API tests
k8s/                  Kubernetes manifests
.github/workflows/    GitHub Actions pipeline
Dockerfile
docker-compose.yml
requirements.txt
```
