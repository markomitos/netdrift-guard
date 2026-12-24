# netdrift-guard
Automated network config drift validator (VLANs, ACLs, CIDRs) packaged with Helm, provisioned locally with Terraform + kind, and gated by GitHub Actions security CI.

# Setup

# 1. Build image and load into your local kind cluster
docker build -t netdrift-guard:0.1.0 .
kind create cluster --name netdrift
kind load docker-image netdrift-guard:0.1.0 --name netdrift

# 2. Deploy with Helm
helm lint charts/netdrift-guard
helm upgrade --install netdrift charts/netdrift-guard

# 3. Verify pods and test endpoints
kubectl get pods
kubectl port-forward svc/netdrift 8080:8080
# In another terminal:
curl http://localhost:8080/readyz
curl http://localhost:8080/drift
