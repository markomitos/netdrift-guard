# NetDrift Guard

Automated network configuration drift validator (VLANs, ACLs, and CIDR overlaps) packaged with **Docker** and **Helm**, provisioned locally with **Terraform** on **`kind`**, and gated by **GitHub Actions** CI/CD with **Bandit** and **Trivy** security scanning.

## Overview

In enterprise networking, intended device configurations live in Git while manual hotfixes and outages cause live devices to diverge. **NetDrift Guard** compares `desired/` vs. `live/` YAML configs and reports:

- **VLAN drift:** missing, unexpected, or renamed VLANs
- **ACL drift:** missing or unauthorized firewall rules
- **CIDR overlaps:** conflicting IP ranges using Python's `ipaddress` module

It can run either as a **CLI tool** (exiting `1` on drift for CI gates) or as a **containerized HTTP service** exposing Kubernetes probes (`/healthz`, `/readyz`) and `/drift`.

## Architecture

```text
netdrift-guard/
├── app/
│   ├── main.py            # Flask + Gunicorn service (/healthz, /readyz, /drift)
│   ├── validator.py       # Pure Python drift engine (VLANs, ACLs, CIDRs)
│   └── tests/
│       └── test_validator.py
├── configs/
│   ├── desired/           # Intended source-of-truth device configs
│   └── live/              # Simulated live configs with intentional drift
├── charts/
│   └── netdrift-guard/    # Helm chart (Deployment, Service, probes, resource limits)
├── infra/                 # Terraform (kubernetes + helm providers) for local kind
├── Dockerfile             # Slim Python 3.12 image, non-root user, Gunicorn
└── .github/workflows/
    └── ci.yml             # pytest, ruff, Bandit, helm lint, terraform validate, Trivy, kind smoke test
```


## Quick Start
1. Run unit tests & CLI locally
```bash
pip install -r requirements.txt pytest ruff bandit
pytest -v
python app/validator.py configs/desired configs/live
```

2. Build and deploy to a local kind cluster
```bash
docker build -t netdrift-guard:0.1.0 .
kind create cluster --name netdrift
kind load docker-image netdrift-guard:0.1.0 --name netdrift

helm lint charts/netdrift-guard
helm upgrade --install netdrift charts/netdrift-guard
```

3. Manage the namespace & Helm release with Terraform
If you previously installed with Helm directly, uninstall first so Terraform owns the release:
```bash
helm uninstall netdrift
cd infra
terraform init
terraform plan
terraform apply
```

4. Test the endpoints
kubectl port-forward -n netdrift svc/netdrift 8080:8080
```bash
curl http://localhost:8080/readyz
curl http://localhost:8080/drift
```
## CI/CD Pipeline
Every pull request and push to main runs three jobs in .github/workflows/ci.yml:
1. python-and-security: ruff check, bandit static security scan, and pytest.
2. iac-checks: helm lint, helm template, terraform fmt -check, terraform init -backend=false, and terraform validate.
3. container-and-kind: builds the Docker image, scans it with Trivy (HIGH/CRITICAL), deploys the Helm chart to an ephemeral kind cluster, and smoke-tests /readyz and /drift.
