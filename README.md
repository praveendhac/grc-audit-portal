# GRC Audit Portal

A production-ready 3-tier microservices-based Governance, Risk, and Compliance (GRC) Portal with PostgreSQL database, Flask REST APIs, and responsive dark-themed frontend.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Operation](#operation)
- [Management](#management)
- [API Documentation](#api-documentation)
- [Troubleshooting](#troubleshooting)

## Overview

The GRC Portal is a comprehensive security and compliance management system designed for multi-environment infrastructure auditing. It provides:

- **Dashboard Analytics**: Real-time security metrics and risk aggregation
- **Risk Management**: Create, track, and manage security risks across environments
- **Vendor Management**: Track customers and vendors with compliance status
- **Team Management**: Organize security teams with reporting hierarchies
- **Organization Chart**: Visual representation of team structure
- **Multi-Environment Support**: Manage multiple production/staging environments simultaneously

## Architecture

### 3-Tier Stack

1. **Data Tier**: PostgreSQL 16 (Alpine) running as Kubernetes StatefulSet
2. **API Tier**: Flask 3.0.3 REST API with SQLAlchemy ORM (2 replicas)
3. **Presentation Tier**: Static HTML5/CSS3/JavaScript frontend served via Flask

### Key Technologies

| Component | Version | Purpose |
|-----------|---------|---------|
| PostgreSQL | 16-Alpine | Relational database with persistent storage |
| Flask | 3.0.3 | Lightweight REST API framework |
| SQLAlchemy | 3.1.1 | ORM for database operations |
| Kubernetes | 1.x+ | Container orchestration |
| Helm | 3.x | Kubernetes package manager |
| Docker | Latest | Container runtime |

## Quick Start

### Prerequisites

- Kubernetes 1.20+
- Helm 3.x
- kubectl CLI configured
- Docker (for local development)
- Python 3.12+

### Local Development

1. **Clone and setup**:
```bash
cd grc-audit-portal
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. **Environment variables**:
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=grcdb
export DB_USER=grcuser
export DB_PASS=grcpassword
export FLASK_ENV=development
```

3. **Start Flask (local PostgreSQL required)**:
```bash
python app.py
# Server starts on http://localhost:5400
```

### Kubernetes Deployment

1. **Deploy using Helm**:
```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --create-namespace \
  -f ./helm/grc-portal/values.yaml
```

2. **Access the application**:
```bash
# Port forward to local machine
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod

# Open browser
open http://localhost:9090
```

## Configuration

### Application Configuration

#### Environment Variables

Set these variables in your Kubernetes deployment or local environment:

```bash
# Database Connection
DB_HOST=postgres               # PostgreSQL service hostname
DB_PORT=5432                   # PostgreSQL port
DB_NAME=grcdb                  # Database name
DB_USER=grcuser                # Database user
DB_PASS=grcpassword            # Database password (use Kubernetes secrets in production)

# Flask Application
FLASK_ENV=production           # Set to 'development' for debug mode
PYTHONUNBUFFERED=1            # Enable real-time log output
SECRET_KEY=your-secret-key    # Session encryption key (set in secrets)
```

#### Connection Retry Configuration

The application automatically retries database connections with exponential backoff:
- **Max Retries**: 10 attempts
- **Wait Time**: 2 seconds initial, exponential backoff
- **Trigger**: Startup phase when Flask starts

This ensures the application starts successfully even if the database pod hasn't fully initialized.

### Database Configuration

See [DATABASE.md](DATABASE.md) for detailed schema, credential management, and connectivity information.

### Helm Configuration

See [HELM.md](HELM.md) for Helm chart templating, credential management, and values.yaml options.

## Deployment

### Prerequisites Checklist

- [ ] Kubernetes cluster (minikube, EKS, AKS, GKE)
- [ ] Helm 3 installed
- [ ] kubectl configured with correct context
- [ ] Docker image built and available (`grc-portal:latest`)
- [ ] PostgreSQL PersistentVolumeClaim support enabled
- [ ] Namespace created (`kubectl create namespace grc-prod`)

### Step-by-Step Deployment

1. **Build Docker Image**:
```bash
cd grc-audit-portal
docker build -t grc-portal:latest .
```

2. **Verify Image** (minikube only):
```bash
# Load image into minikube
minikube image load grc-portal:latest
```

3. **Create Kubernetes Namespace**:
```bash
kubectl create namespace grc-prod
```

4. **Deploy Using Helm**:
```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f ./helm/grc-portal/values.yaml
```

5. **Verify Deployment**:
```bash
# Check all resources
kubectl get all -n grc-prod

# Watch pod startup
kubectl logs -f deployment/grc-portal-<revision> -n grc-prod

# Check database initialization
kubectl logs postgres-0 -n grc-prod | tail -20
```

6. **Access Application**:
```bash
# Port forward
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod &

# Open in browser
open http://localhost:9090
```

### Undeployment

```bash
# Remove Helm release
helm uninstall grc-portal -n grc-prod

# Delete namespace (deletes all resources)
kubectl delete namespace grc-prod
```

## Operation

### Health Checks

#### Liveness Probe
- **Endpoint**: `/health`
- **Method**: GET
- **Response**: `{"status": "healthy", "database": "connected"}`
- **Interval**: 30 seconds
- **Failure Threshold**: 3 consecutive failures

#### Readiness Probe
- **Endpoint**: `/health`
- **Method**: GET
- **Success Threshold**: 1 successful check
- **Startup Check**: Immediate after pod starts

### Scaling

#### Scale Flask Replicas
```bash
kubectl scale deployment/grc-portal --replicas=3 -n grc-prod
```

#### Monitor Scaling
```bash
kubectl get deployment grc-portal -n grc-prod -w
```

### Logging

#### View Recent Logs
```bash
# Last 50 lines
kubectl logs -n grc-prod -l app.kubernetes.io/name=grc-portal --tail=50

# All logs from last 10 minutes
kubectl logs -n grc-prod -l app.kubernetes.io/name=grc-portal --since=10m
```

#### Follow Logs (Real-time)
```bash
kubectl logs -f -n grc-prod -l app.kubernetes.io/name=grc-portal
```

#### Database Logs
```bash
kubectl logs postgres-0 -n grc-prod
```

### Port Forwarding

#### Flask API
```bash
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod
# Access: http://localhost:9090
```

#### PostgreSQL (for debugging)
```bash
kubectl port-forward svc/postgres 5432:5432 -n grc-prod
# Connect: psql -h localhost -U grcuser -d grcdb
```

## Management

### Database Management

#### Connect to Database
```bash
# Via kubectl
kubectl exec -it postgres-0 -n grc-prod -- psql -U grcuser -d grcdb

# Via port-forward
psql -h localhost -U grcuser -d grcdb
```

#### Backup Database
```bash
# Export all data
kubectl exec postgres-0 -n grc-prod -- pg_dump -U grcuser grcdb > backup.sql

# Restore from backup
kubectl exec -i postgres-0 -n grc-prod -- psql -U grcuser grcdb < backup.sql
```

#### View Database Size
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE datname='grcdb';"
```

### Application Management

#### Restart Application
```bash
# Delete pods to force restart
kubectl delete pods -l app.kubernetes.io/name=grc-portal -n grc-prod

# Deployment controller automatically recreates them
kubectl get pods -n grc-prod -w
```

#### Update Application Image
```bash
# Build new image
docker build -t grc-portal:latest .

# Update deployment
kubectl set image deployment/grc-portal \
  grc-portal=grc-portal:latest \
  -n grc-prod

# Monitor rollout
kubectl rollout status deployment/grc-portal -n grc-prod
```

#### View Resource Usage
```bash
# Pod resource usage
kubectl top pods -n grc-prod

# Node resource usage
kubectl top nodes
```

### Credential Management

#### Update Database Password
1. Update secret:
```bash
kubectl create secret generic postgres-credentials \
  --from-literal=password=newpassword \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod
```

2. Restart PostgreSQL pod:
```bash
kubectl delete pod postgres-0 -n grc-prod
```

3. Verify connection works

#### Rotate Flask Secret Key
```bash
kubectl set env deployment/grc-portal SECRET_KEY="new-secret-key" -n grc-prod
```

## API Documentation

### Core Endpoints

#### Health Check
```bash
GET /health
# Response: {"status": "healthy", "database": "connected"}
```

#### Environments
```bash
GET    /api/environments              # List all
POST   /api/environments              # Create new
GET    /api/environments/<env_id>     # Get specific
```

#### Risks
```bash
GET    /api/risks                     # List all (supports ?env_id=, ?severity=)
POST   /api/risks                     # Create new
GET    /api/risks/<risk_id>           # Get specific
DELETE /api/risks/<risk_id>           # Delete
```

#### Customers
```bash
GET    /api/customers                 # List all (supports ?env_id=)
POST   /api/customers                 # Create new
GET    /api/customers/<customer_id>   # Get specific
DELETE /api/customers/<customer_id>   # Delete
```

#### Team Members
```bash
GET    /api/team-members              # List all
POST   /api/team-members              # Create new
GET    /api/team-members/<member_id>  # Get specific
DELETE /api/team-members/<member_id>  # Delete
```

#### Dashboard Summary
```bash
GET /api/dashboard/summary
# Response: {
#   "total_environments": 3,
#   "total_risks": 4,
#   "total_customers": 4,
#   "high_risks": 3,
#   "risks_by_severity": {"high": 3, "medium": 1}
# }
```

### Example API Calls

#### Create a Risk
```bash
curl -X POST http://localhost:9090/api/risks \
  -H "Content-Type: application/json" \
  -d '{
    "risk_id": "RISK-NEW-001",
    "env_id": "prod-mum1",
    "title": "Unpatched Vulnerability",
    "severity": "high",
    "description": "Critical security patch not applied",
    "affected_resources": ["server-01", "server-02"],
    "recommendation": "Apply patch immediately"
  }'
```

#### Create a Customer
```bash
curl -X POST http://localhost:9090/api/customers \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "CUST-NEW-001",
    "env_id": "prod-mum1",
    "name": "Acme Corporation",
    "tier": "enterprise",
    "business_unit": "finance",
    "contact_name": "John Doe",
    "contact_email": "john@acme.com",
    "status": "active"
  }'
```

#### Delete a Risk
```bash
curl -X DELETE http://localhost:9090/api/risks/RISK-001
# Response: {"message": "Risk deleted"}
```

See [DATABASE.md](DATABASE.md) for complete API request/response schemas and field specifications.

## Troubleshooting

### Pod Not Starting

**Check pod status**:
```bash
kubectl describe pod <pod-name> -n grc-prod
```

**Common issues**:
- Image not found: `minikube image load grc-portal:latest`
- Insufficient resources: Check node capacity with `kubectl top nodes`
- Database not ready: Wait 30 seconds and check `kubectl logs postgres-0 -n grc-prod`

### Database Connection Fails

**Check logs**:
```bash
kubectl logs <flask-pod-name> -n grc-prod | grep -i "database\|error"
```

**Verify credentials**:
```bash
kubectl get secret postgres-credentials -n grc-prod -o yaml
```

**Test connectivity**:
```bash
kubectl run -it --rm psql-test --image=postgres:16-alpine -- \
  psql -h postgres -U grcuser -d grcdb -c "SELECT 1;"
```

### High Memory Usage

**Check memory stats**:
```bash
kubectl top pods -n grc-prod
```

**Solutions**:
- Increase container memory limit in values.yaml
- Reduce replica count
- Check for memory leaks in logs

### Slow Database Queries

**Enable query logging**:
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER SYSTEM SET log_min_duration_statement = 1000;"
```

**Check slow logs**:
```bash
kubectl logs postgres-0 -n grc-prod | grep "duration:"
```

### API Timeouts

**Check Flask pod logs**:
```bash
kubectl logs -f <flask-pod> -n grc-prod
```

**Increase timeout in ingress** (if using ingress):
Update HELM.md ingress configuration section.

## Support and Resources

- **Database Schema**: See [DATABASE.md](DATABASE.md)
- **Helm Configuration**: See [HELM.md](HELM.md)
- **API Testing**: Use `curl` or Postman with examples in this README
- **Logs**: Use `kubectl logs` command with namespace and label filters

## License

Proprietary - All Rights Reserved
