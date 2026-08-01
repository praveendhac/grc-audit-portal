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

### Choose Your Deployment Method

The GRC Portal supports three deployment approaches:
- **[Standalone](#method-1-standalone-application)** - Local development or single-server deployment
- **[Docker](#method-2-docker-deployment)** - Containerized deployment with Docker Compose
- **[Kubernetes](#method-3-kubernetes-with-helm)** - Production-grade cluster deployment

Select the appropriate method based on your infrastructure and scalability requirements.

## Configuration

Configuration varies depending on your deployment method. Below are the configuration approaches for each method.

### Application Configuration

#### Environment Variables

Set these variables based on your deployment method:

**Standalone & Docker Deployment**:
```bash
# Database Connection
DB_HOST=localhost               # or remote host IP/hostname
DB_PORT=5432                    # PostgreSQL port
DB_NAME=grcdb                   # Database name
DB_USER=grcuser                 # Database user
DB_PASS=grcpassword             # Database password

# Flask Application
FLASK_ENV=production            # Set to 'development' for debug mode
PYTHONUNBUFFERED=1             # Enable real-time log output
SECRET_KEY=your-secret-key     # Session encryption key (generate with: openssl rand -hex 32)
```

**Kubernetes Deployment** (via values.yaml):
```yaml
flask:
  env: production
  secretKey: "" # leave empty to auto-generate

postgres:
  # Internal PostgreSQL (in-cluster)
  enabled: true
  host: postgres
  port: 5432
  database: grcdb
  username: grcuser
  password: grcpassword

  # External PostgreSQL (RDS/Azure/GCP/self-managed):
  # enabled: false
  # host: your-db-endpoint
  # port: 5432
  # database: grcdb
  # username: grcuser
  # existingSecret: grc-db-credentials
  # existingSecretPasswordKey: password
  # existingSecretUsernameKey: username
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

The GRC Portal can be deployed using three distinct methods, each suited for different operational environments and scalability requirements.

### Method 1: Standalone Application

**Use Case**: Development, testing, or small-scale single-server deployments.

#### Prerequisites

##### Required

- **Python 3.12+**
  - Check version: `python3 --version`
  - Install on macOS: `brew install python@3.12`
  - Install on Ubuntu/Debian: `sudo apt-get install python3.12 python3.12-venv`
  - Install on Windows: Download from [python.org](https://www.python.org)

- **PostgreSQL 12+ (local or remote)**
  - Check version: `psql --version`
  - Install on macOS: `brew install postgresql@16`
  - Install on Ubuntu/Debian: `sudo apt-get install postgresql postgresql-contrib`
  - Install on Windows: Download [PostgreSQL installer](https://www.postgresql.org/download/windows/)
  - Remote option: AWS RDS, Azure Database for PostgreSQL, or any managed PostgreSQL service

- **pip package manager**
  - Usually included with Python 3.12+
  - Check: `pip3 --version`
  - Update: `pip3 install --upgrade pip`

- **git** (for cloning repository)
  - Check: `git --version`
  - Install: `brew install git` (macOS) or `apt-get install git` (Linux)

- **Terminal/Shell**
  - bash, zsh, or PowerShell
  - Standard on macOS/Linux; included in Windows 10+

##### System Requirements

- **Disk Space**: Minimum 500MB (includes Python, PostgreSQL, and dependencies)
- **Memory**: Minimum 2GB RAM
- **Network**: Internet access for downloading dependencies

##### Optional

- **virtualenv** (alternative to venv): `pip3 install virtualenv`
- **psql client** (for direct database administration): Usually comes with PostgreSQL
- **Gunicorn** (for production): Will be installed in Step 1

##### Pre-Deployment Verification

Run these commands to verify all prerequisites are met:

```bash
# Check Python version
python3 --version  # Should be 3.12.0 or higher

# Check PostgreSQL is installed
psql --version     # Should be 12.x or higher

# Check pip
pip3 --version     # Should be 23.0 or higher

# Check git
git --version      # Should display git version

# Check PostgreSQL is running (macOS)
brew services list | grep postgresql

# Or check on Linux
sudo systemctl status postgresql
```

#### Step 1: Clone and Setup

```bash
# Clone repository
cd grc-audit-portal

# Create virtual environment
python3.12 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Step 2: Configure PostgreSQL

**Option A: Local PostgreSQL** (macOS with Homebrew)
```bash
# Install PostgreSQL
brew install postgresql@16

# Start PostgreSQL service
brew services start postgresql@16

# Create database and user
psql -U postgres <<EOF
CREATE DATABASE grcdb;
CREATE USER grcuser WITH PASSWORD 'grcpassword';
ALTER ROLE grcuser SET client_encoding TO 'utf8';
ALTER ROLE grcuser SET default_transaction_isolation TO 'read committed';
ALTER ROLE grcuser SET default_transaction_deferrable TO on;
ALTER ROLE grcuser SET default_transaction_read_committed TO off;
GRANT ALL PRIVILEGES ON DATABASE grcdb TO grcuser;
EOF
```

**Option B: Remote PostgreSQL**
```bash
# Update environment variables to point to remote host
export DB_HOST=your-postgres-host
export DB_PORT=5432
```

#### Step 3: Configure Environment Variables

```bash
# Database Connection
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=grcdb
export DB_USER=grcuser
export DB_PASS=grcpassword

# Flask Configuration
export FLASK_ENV=development  # Use 'production' for production deployments
export SECRET_KEY=your-secure-secret-key
export PYTHONUNBUFFERED=1
```

#### Step 4: Run the Application

```bash
# Start Flask development server
python app.py

# Application will be available at http://localhost:5400
# The application auto-creates tables on first startup
```

#### Step 5: Access and Verify

```bash
# In another terminal, verify health check
curl http://localhost:5400/health

# Open in browser
open http://localhost:5400
```

#### Production Deployment

For production standalone deployments, use a production WSGI server:

```bash
# Install production server
pip install gunicorn

# Start with Gunicorn (4 workers, listening on all interfaces)
gunicorn --bind 0.0.0.0:5400 --workers 4 --timeout 60 app:app
```

For process management, use systemd or supervisor to keep the application running across restarts:

**Systemd Service File** (`/etc/systemd/system/grc-portal.service`):
```ini
[Unit]
Description=GRC Portal Flask Application
After=network.target postgresql.service

[Service]
Type=notify
User=grcuser
WorkingDirectory=/opt/grc-portal
Environment="PATH=/opt/grc-portal/venv/bin"
Environment="DB_HOST=localhost"
Environment="DB_PORT=5432"
Environment="DB_NAME=grcdb"
Environment="DB_USER=grcuser"
Environment="DB_PASS=grcpassword"
Environment="FLASK_ENV=production"
ExecStart=/opt/grc-portal/venv/bin/gunicorn --bind 0.0.0.0:5400 --workers 4 app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Start the service:
```bash
sudo systemctl enable grc-portal
sudo systemctl start grc-portal
sudo systemctl status grc-portal
```

---

### Method 2: Docker Deployment

**Use Case**: Containerized deployments, local testing with services, easy environment parity.

#### Prerequisites

##### Required

- **Docker 20.10+**
  - Check version: `docker --version`
  - Install on macOS: [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop)
  - Install on Linux: `sudo apt-get install docker.io` (Ubuntu) or `sudo dnf install docker` (Fedora)
  - Install on Windows: [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop)
  - Verify installation: `docker ps` (should not show permission denied errors)
  - Start Docker daemon:
    - macOS: Docker Desktop application
    - Linux: `sudo systemctl start docker`
    - Windows: Docker Desktop starts automatically

- **git** (for cloning repository)
  - Check: `git --version`
  - Install: `brew install git` (macOS) or `apt-get install git` (Linux)

##### Optional (Recommended for convenience)

- **Docker Compose 2.0+** (for orchestrating multi-container setup)
  - Check: `docker-compose --version` or `docker compose version`
  - Already included in Docker Desktop for Mac/Windows
  - Install on Linux: `sudo apt-get install docker-compose`
  - Alternative: Use Docker CLI directly (see Method 2B steps)

- **curl or wget** (for testing endpoints)
  - Usually pre-installed on macOS/Linux
  - Install: `brew install curl` (macOS) or `apt-get install curl` (Linux)

##### System Requirements

- **Disk Space**: Minimum 5GB (PostgreSQL image ~100MB, Flask image ~300MB, plus volumes)
- **Memory**: Minimum 4GB RAM allocated to Docker
- **CPU**: Minimum 2 CPU cores
- **Network**: Internet access for downloading Docker images

##### Docker Configuration

Ensure Docker daemon is running:

```bash
# Check Docker daemon status
docker info

# Expected output should include:
# - Containers: X
# - Images: Y
# - Storage Driver: overlay2 (or similar)
```

##### Pre-Deployment Verification

Run these commands to verify all prerequisites are met:

```bash
# Check Docker version
docker --version        # Should be 20.10 or higher

# Check Docker daemon is running
docker ps               # Should list containers (may be empty)

# Check available Docker disk space
docker system df        # Should show space available

# Check Docker Compose (if using docker-compose approach)
docker-compose --version  # Optional but recommended

# Check git
git --version           # Should display git version

# Test Docker by running a simple container
docker run hello-world  # Should display "Hello from Docker!"
```

##### Troubleshooting Prerequisites

**Permission Denied Error on Linux**:
```bash
# Add your user to docker group
sudo usermod -aG docker $USER

# Apply new group membership (requires logout/login or run):
newgrp docker

# Verify:
docker ps
```

**Docker Daemon Not Running**:
```bash
# macOS: Open Docker Desktop from Applications
# Linux: sudo systemctl start docker
# Windows: Open Docker Desktop from Start menu
```

#### Step 1: Build Docker Image

```bash
cd grc-audit-portal

# Build image
docker build -t grc-portal:latest .

# Verify build
docker images | grep grc-portal
```

#### Step 2A: Run with Docker Compose (Recommended)

**Create `docker-compose.yml`** in the project root:

```yaml
version: '3.9'

services:
  postgres:
    image: postgres:16-alpine
    container_name: grc-postgres
    environment:
      POSTGRES_DB: grcdb
      POSTGRES_USER: grcuser
      POSTGRES_PASSWORD: grcpassword
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U grcuser -d grcdb"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - grc-network

  flask:
    image: grc-portal:latest
    container_name: grc-portal
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      DB_HOST: postgres
      DB_PORT: 5432
      DB_NAME: grcdb
      DB_USER: grcuser
      DB_PASS: grcpassword
      FLASK_ENV: production
      PYTHONUNBUFFERED: 1
      SECRET_KEY: your-secret-key-here
    ports:
      - "5400:5400"
    networks:
      - grc-network
    restart: unless-stopped

volumes:
  postgres_data:
    driver: local

networks:
  grc-network:
    driver: bridge
```

**Start the stack**:
```bash
# Start containers in background
docker-compose up -d

# View logs
docker-compose logs -f flask

# Wait for Flask to be ready (check health)
curl http://localhost:5400/health

# Open in browser
open http://localhost:5400
```

**Manage containers**:
```bash
# View running containers
docker-compose ps

# Stop all services
docker-compose stop

# Stop and remove containers
docker-compose down

# Remove containers and volumes (clears database)
docker-compose down -v

# Restart Flask service
docker-compose restart flask

# View database logs
docker-compose logs postgres
```

#### Step 2B: Run with Docker CLI Only

**Start PostgreSQL first**:
```bash
docker run --name grc-postgres \
  -e POSTGRES_DB=grcdb \
  -e POSTGRES_USER=grcuser \
  -e POSTGRES_PASSWORD=grcpassword \
  -p 5432:5432 \
  -d \
  postgres:16-alpine
```

**Wait for database to be ready**:
```bash
# Check health
docker exec grc-postgres pg_isready -U grcuser -d grcdb
```

**Start Flask application**:
```bash
docker run --name grc-portal \
  --link grc-postgres:postgres \
  -e DB_HOST=postgres \
  -e DB_PORT=5432 \
  -e DB_NAME=grcdb \
  -e DB_USER=grcuser \
  -e DB_PASS=grcpassword \
  -e FLASK_ENV=production \
  -p 5400:5400 \
  -d \
  grc-portal:latest
```

**Verify**:
```bash
# Check Flask logs
docker logs -f grc-portal

# Health check
curl http://localhost:5400/health
```

#### Step 3: Docker Container Management

**View all images and containers**:
```bash
docker ps -a
docker images
```

**Access container shell**:
```bash
# Flask container
docker exec -it grc-portal /bin/bash

# PostgreSQL container
docker exec -it grc-postgres psql -U grcuser -d grcdb
```

**View resource usage**:
```bash
docker stats
```

**Push to Registry** (Docker Hub, ECR, etc.):
```bash
# Tag image
docker tag grc-portal:latest your-registry/grc-portal:latest

# Login to registry
docker login your-registry

# Push image
docker push your-registry/grc-portal:latest
```

#### Step 4: Production Docker Deployment

**Push to private registry**:
```bash
# AWS ECR example
aws ecr create-repository --repository-name grc-portal --region us-east-1
docker tag grc-portal:latest 123456789.dkr.ecr.us-east-1.amazonaws.com/grc-portal:latest
aws ecr get-login-password | docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/grc-portal:latest
```

**Production docker-compose with security improvements**:
```yaml
version: '3.9'

services:
  postgres:
    image: postgres:16-alpine
    container_name: grc-postgres
    environment:
      POSTGRES_DB: grcdb
      POSTGRES_USER: grcuser
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets:
      - db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - grc-network
    restart: always
    security_opt:
      - no-new-privileges:true

  flask:
    image: grc-portal:latest
    container_name: grc-portal
    depends_on:
      - postgres
    environment:
      DB_HOST: postgres
      DB_PORT: 5432
      DB_NAME: grcdb
      DB_USER: grcuser
      DB_PASS: grcpassword
      FLASK_ENV: production
      SECRET_KEY: change-me
    ports:
      - "5400:5400"
    networks:
      - grc-network
    restart: always
    security_opt:
      - no-new-privileges:true

secrets:
  db_password:
    file: ./secrets/db_password.txt
  flask_secret_key:
    file: ./secrets/flask_secret_key.txt

volumes:
  postgres_data:

networks:
  grc-network:
```

---

### Method 3: Kubernetes with Helm

**Use Case**: Production-grade deployments, high availability, auto-scaling, and complex infrastructure.

#### Prerequisites

##### Required

- **Kubernetes Cluster 1.20+**
  - Check version: `kubectl version --client`
  - Options:
    - **Local Development**: minikube 1.20+
      - Install: `brew install minikube` (macOS) or [download](https://minikube.sigs.k8s.io/docs/start/)
      - Start: `minikube start --cpus=4 --memory=4096`
      - Verify: `minikube status`
    - **Cloud**: EKS (AWS), AKS (Azure), GKE (Google Cloud)
      - Already provisioned and running
      - Update kubeconfig: Follow cloud provider's CLI setup

- **kubectl CLI 1.20+**
  - Check version: `kubectl version --client --short`
  - Install on macOS: `brew install kubectl`
  - Install on Linux: `curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"`
  - Install on Windows: `choco install kubernetes-cli`
  - Verify cluster access: `kubectl cluster-info`

- **Helm 3.x**
  - Check version: `helm version`
  - Install on macOS: `brew install helm`
  - Install on Linux: `curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash`
  - Install on Windows: `choco install kubernetes-helm`
  - Verify: `helm repo list`

- **Docker 20.10+** (for building and pushing images)
  - Same as Method 2 prerequisites
  - Check: `docker --version`

- **git** (for cloning repository and Helm chart)
  - Check: `git --version`

##### Optional but Recommended

- **kubectl context configured**
  - View available contexts: `kubectl config get-contexts`
  - Set current context: `kubectl config use-context <context-name>`
  - For minikube: `kubectl config use-context minikube`

- **curl or kubectl port-forward** (for testing deployed application)
  - Testing: `curl http://localhost:8080/health`
  - Port forward: `kubectl port-forward svc/grc-portal 8080:80 -n grc-prod`

##### System Requirements

- **Disk Space**: Minimum 10GB
  - minikube VM: ~2GB
  - Docker images: ~500MB
  - Persistent volumes: ~5GB (configurable)

- **Memory**:
  - Minimum: 6GB total system RAM (with 4GB for minikube)
  - Recommended: 8GB+ for comfortable development

- **CPU Cores**:
  - Minimum: 2 cores
  - Recommended: 4+ cores for smooth operation

- **Network**: Internet access for pulling images and deploying

##### Cluster Requirements

- **PersistentVolume Support**: Enabled on cluster
  - Check on minikube: `minikube mount /tmp/kube-storage:/data/kube-storage`
  - Cloud clusters: Usually enabled by default

- **Storage Class**: Available for database persistence
  - Check: `kubectl get storageclass`
  - For minikube: Standard storage class pre-configured

- **RBAC**: Cluster role binding permissions
  - Verify: `kubectl get clusterrole` (should list roles)

- **Ingress Controller** (Optional, for external access)
  - Check: `kubectl get ingress -A`
  - Install on minikube: `minikube addons enable ingress`

#### Prerequisites Verification Checklist

Run these commands to verify all prerequisites are met:

```bash
# 1. Check Kubernetes cluster
kubectl cluster-info              # Should show API server and DNS
kubectl get nodes                 # Should list worker nodes

# 2. Check kubectl version
kubectl version --client --short  # Should be 1.20 or higher

# 3. Check Helm
helm version                      # Should display Helm version 3.x+

# 4. Check kubectl context
kubectl config current-context    # Should show your cluster context

# 5. Check available storage classes
kubectl get storageclass          # Should list storage options

# 6. Check available namespaces
kubectl get namespaces            # Should list kube-system, default, etc.

# 7. Check node resources
kubectl top nodes                 # Should show CPU and memory usage

# 8. Check for PersistentVolume support
kubectl get pv                    # May be empty initially

# 9. (For minikube only) Check minikube status
minikube status                   # Should show all components running

# 10. Verify Docker image can be built
docker build -t grc-portal:test . --dry-run
```

#### Prerequisites Checklist (Quick Reference)

- [ ] Kubernetes cluster 1.20+ (minikube, EKS, AKS, GKE)
- [ ] Helm 3.x installed and verified
- [ ] kubectl CLI 1.20+ installed and configured
- [ ] kubectl can access cluster (`kubectl cluster-info`)
- [ ] Docker 20.10+ installed (for building images)
- [ ] git installed (for cloning repo and Helm chart)
- [ ] PersistentVolume support enabled on cluster
- [ ] Sufficient cluster resources (minimum 2 CPU, 2Gi memory)
- [ ] Internet access for pulling container images
- [ ] Storage class available for database (`kubectl get storageclass`)
- [ ] RBAC permissions configured for your user account

#### Step 1: Prepare Docker Image

```bash
# Build and push to registry
docker build -t your-registry/grc-portal:1.0.0 .
docker push your-registry/grc-portal:1.0.0

# Or for local development with minikube:
minikube image build -t grc-portal:latest .
```

#### Step 2: Review Helm Chart Configuration

The Helm chart is located at `./helm/grc-portal/`. Key files:

- **`Chart.yaml`** - Chart metadata
- **`values.yaml`** - Default configuration values
- **`templates/`** - Kubernetes resource templates

**Important configuration in `values.yaml`**:
```yaml
image:
  repository: your-registry/grc-portal
  tag: "1.0.0"
  pullPolicy: IfNotPresent

replicaCount: 2  # Number of Flask pods

resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 250m
    memory: 256Mi

postgres:
  enabled: true
  host: postgres
  port: 5432
  database: grcdb
  username: grcuser
  password: grcpassword
  persistence:
    size: 10Gi

# For managed PostgreSQL (RDS/Azure/GCP), disable internal DB:
# postgres:
#   enabled: false
#   host: your-managed-db-endpoint
#   port: 5432
#   database: grcdb
#   username: app_user
#   existingSecret: grc-db-credentials
#   existingSecretPasswordKey: password
#   existingSecretUsernameKey: username

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: grc-portal.example.com
      paths:
        - path: /
          pathType: Prefix
```

See [HELM.md](HELM.md) for complete configuration options.

#### Step 3: Create Kubernetes Namespace

```bash
kubectl create namespace grc-prod
kubectl config set-context --current --namespace=grc-prod
```

#### Step 4: Create Kubernetes Secrets

**Create Flask secret (required if you do not set `flask.secretKey`)**:
```bash
kubectl create secret generic grc-portal-secret \
  --from-literal=secret-key=$(openssl rand -hex 32) \
  -n grc-prod
```

**Optional: Create external DB credentials secret** (use when `postgres.enabled=false` and `postgres.existingSecret` is set):
```bash
kubectl create secret generic grc-db-credentials \
  --from-literal=username=app_user \
  --from-literal=password='<db-password>' \
  -n grc-prod
```

Then set these values in your external values file:
```yaml
postgres:
  enabled: false
  host: your-db-endpoint
  port: 5432
  database: grcdb
  username: app_user
  existingSecret: grc-db-credentials
  existingSecretPasswordKey: password
  existingSecretUsernameKey: username
```

#### Step 5: Deploy Using Helm

**Dry run to verify configuration**:
```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f ./helm/grc-portal/values.yaml \
  --dry-run --debug
```

**Deploy the release**:
```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f ./helm/grc-portal/values.yaml
```

**Monitor deployment**:
```bash
# Watch pod creation
kubectl get pods -n grc-prod -w

# Check deployment status
kubectl get deployment -n grc-prod

# View pod logs
kubectl logs -f deployment/grc-portal -n grc-prod

# Describe pod for issues
kubectl describe pod <pod-name> -n grc-prod
```

#### Step 6: Access the Application

**Port forward (temporary access)**:
```bash
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod &
open http://localhost:9090
```

**Ingress (permanent access)**:
If ingress is enabled, the application is available at the ingress hostname:
```bash
# Get ingress details
kubectl get ingress -n grc-prod

# Update your /etc/hosts or DNS to point to ingress IP
kubectl get ingress -n grc-prod -o jsonpath='{.items[0].status.loadBalancer.ingress[0].ip}'
```

#### Step 7: Manage Helm Release

**List installed releases**:
```bash
helm list -n grc-prod
```

**Update deployment** (new image or configuration):
```bash
# Update values
helm upgrade grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f ./helm/grc-portal/values.yaml
```

**Rollback to previous version**:
```bash
helm rollback grc-portal 1 -n grc-prod
```

**Uninstall release**:
```bash
helm uninstall grc-portal -n grc-prod
```

#### Step 8: Verify Health

```bash
# Check application health
kubectl exec -it <flask-pod-name> -n grc-prod -- \
  curl http://localhost:5400/health

# View all resources created by Helm
kubectl get all -n grc-prod

# Check persistent volume claim
kubectl get pvc -n grc-prod

# Validate DB connectivity from one app pod
POD=$(kubectl get pod -n grc-prod -l app.kubernetes.io/name=grc-portal -o jsonpath='{.items[0].metadata.name}')
kubectl exec -it "$POD" -n grc-prod -- sh -c 'python - <<"PY"
import os
import psycopg2
conn = psycopg2.connect(
  host=os.environ["DB_HOST"],
  port=os.environ["DB_PORT"],
  dbname=os.environ["DB_NAME"],
  user=os.environ["DB_USER"],
  password=os.environ["DB_PASS"],
)
cur = conn.cursor()
cur.execute("select 1")
print(cur.fetchone())
conn.close()
PY'
```

#### Production Kubernetes Deployment Checklist

- [ ] Image pushed to production registry with versioning tags
- [ ] Helm values.yaml customized for production (replicas: 3+, resource limits)
- [ ] Database backup strategy configured
- [ ] Ingress hostname configured for production domain
- [ ] TLS/SSL certificates configured (via cert-manager)
- [ ] Network policies configured for pod-to-pod communication
- [ ] Monitoring and logging configured (Prometheus, ELK, Splunk)
- [ ] RBAC roles configured for least-privilege access
- [ ] Pod Disruption Budgets configured for high availability
- [ ] Horizontal Pod Autoscaler (HPA) configured for scaling

---

## Operation

This section covers operational tasks. Commands vary based on your deployment method.

### Health Checks

#### Standalone & Docker

```bash
# Standalone (local)
curl http://localhost:5400/health

# Docker container
docker exec grc-portal curl http://localhost:5400/health
```

#### Kubernetes

```bash
# Via pod
kubectl exec -it <pod-name> -n grc-prod -- curl http://localhost:5400/health

# Via service (from inside cluster)
kubectl exec -it <pod-name> -n grc-prod -- curl http://grc-portal:80/health
```

#### Liveness & Readiness Probes (Kubernetes)
- **Endpoint**: `/health`
- **Method**: GET
- **Response**: `{"status": "healthy", "database": "connected"}`
- **Liveness Interval**: 30 seconds
- **Readiness Interval**: 10 seconds
- **Failure Threshold**: 3 consecutive failures

### Scaling

#### Standalone & Docker
Scaling is not applicable for single-instance deployments. For high availability, use Docker Compose with multiple Flask services or migrate to Kubernetes.

#### Docker Compose
```bash
# Modify docker-compose.yml to add multiple Flask services or use container orchestration tools
# For now, you can run multiple containers manually:
docker run --name grc-portal-2 ... (repeat with different port)
```

#### Kubernetes
```bash
# Scale Flask replicas to 3
kubectl scale deployment/grc-portal --replicas=3 -n grc-prod

# Monitor scaling
kubectl get deployment grc-portal -n grc-prod -w

# View HPA status (if configured)
kubectl get hpa -n grc-prod
```

### Logging

#### Standalone

```bash
# Logs output to console by default
# Redirect to file for persistent logging:
python app.py > app.log 2>&1 &

# View logs
tail -f app.log
```

#### Docker & Docker Compose

```bash
# View recent logs
docker logs grc-portal --tail=50

# Follow logs (real-time)
docker logs -f grc-portal

# Docker Compose
docker-compose logs -f flask
docker-compose logs -f postgres
```

#### Kubernetes

```bash
# View recent logs (last 50 lines)
kubectl logs -n grc-prod -l app.kubernetes.io/name=grc-portal --tail=50

# Follow logs (real-time)
kubectl logs -f -n grc-prod -l app.kubernetes.io/name=grc-portal

# Logs from specific pod
kubectl logs -f <pod-name> -n grc-prod

# Previous pod logs (if crashed)
kubectl logs <pod-name> --previous -n grc-prod

# Database logs
kubectl logs postgres-0 -n grc-prod

# Stream logs from all pods
kubectl logs -f -n grc-prod -l app.kubernetes.io/name=grc-portal --all-containers=true
```

### Port Forwarding

#### Standalone
Application runs directly on localhost:5400

#### Docker
```bash
# Already exposed via docker-compose or docker run -p flag
curl http://localhost:5400
```

#### Kubernetes

```bash
# Flask API
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod
# Access: http://localhost:9090

# PostgreSQL (for debugging/admin access)
kubectl port-forward svc/postgres 5432:5432 -n grc-prod
# Connect: psql -h localhost -U grcuser -d grcdb
```

## Management

### Database Management

#### Standalone: Connect to Database

```bash
# Connect to local PostgreSQL
psql -h localhost -U grcuser -d grcdb

# Or with remote PostgreSQL
psql -h your-host -U grcuser -d grcdb
```

#### Docker: Connect to Database

```bash
# Via docker-compose
docker-compose exec postgres psql -U grcuser -d grcdb

# Via docker
docker exec -it grc-postgres psql -U grcuser -d grcdb
```

#### Kubernetes: Connect to Database

```bash
# Via kubectl
kubectl exec -it postgres-0 -n grc-prod -- psql -U grcuser -d grcdb

# Via port-forward
kubectl port-forward svc/postgres 5432:5432 -n grc-prod
psql -h localhost -U grcuser -d grcdb
```

#### Backup Database

**Standalone/Docker**:
```bash
# Export database
pg_dump -h localhost -U grcuser -d grcdb > backup.sql

# Restore from backup
psql -h localhost -U grcuser -d grcdb < backup.sql
```

**Kubernetes**:
```bash
# Export database
kubectl exec postgres-0 -n grc-prod -- pg_dump -U grcuser grcdb > backup.sql

# Restore from backup
kubectl exec -i postgres-0 -n grc-prod -- psql -U grcuser grcdb < backup.sql
```

#### View Database Size

```bash
# Standalone/Docker
psql -h localhost -U grcuser -d grcdb \
  -c "SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE datname='grcdb';"

# Kubernetes
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database WHERE datname='grcdb';"
```

### Application Management

#### Standalone: Restart Application

```bash
# Stop running process
pkill -f "python app.py"

# Restart
python app.py
```

With systemd:
```bash
sudo systemctl restart grc-portal
```

#### Docker: Restart Application

**Docker Compose**:
```bash
# Restart Flask service
docker-compose restart flask

# Restart entire stack
docker-compose restart
```

**Docker CLI**:
```bash
docker restart grc-portal
```

#### Kubernetes: Restart Application

```bash
# Delete pods to force restart (deployment recreates them)
kubectl delete pods -l app.kubernetes.io/name=grc-portal -n grc-prod

# Or restart deployment
kubectl rollout restart deployment/grc-portal -n grc-prod

# Monitor rollout
kubectl rollout status deployment/grc-portal -n grc-prod
```

#### Update Application Image

**Standalone**: Pull latest code and restart
```bash
git pull origin main
pip install -r requirements.txt
pkill -f "python app.py"
python app.py
```

**Docker Compose**:
```bash
# Rebuild image
docker-compose build

# Restart with new image
docker-compose up -d
```

**Kubernetes**:
```bash
# Build and push new image
docker build -t your-registry/grc-portal:1.0.1 .
docker push your-registry/grc-portal:1.0.1

# Update deployment
kubectl set image deployment/grc-portal \
  grc-portal=your-registry/grc-portal:1.0.1 \
  -n grc-prod

# Monitor rollout
kubectl rollout status deployment/grc-portal -n grc-prod

# Rollback if needed
kubectl rollout undo deployment/grc-portal -n grc-prod
```

#### View Resource Usage

**Standalone**: Use system tools
```bash
ps aux | grep python
top -p <pid>
```

**Docker**:
```bash
# View all containers
docker stats

# View specific container
docker stats grc-portal
```

**Kubernetes**:
```bash
# Pod resource usage
kubectl top pods -n grc-prod

# Node resource usage
kubectl top nodes

# Detailed resource requests/limits
kubectl describe pod <pod-name> -n grc-prod
```

### Credential Management

#### Update Database Password

**Standalone**:
```bash
# Connect to PostgreSQL
psql -h localhost -U postgres

# Update password
ALTER USER grcuser WITH PASSWORD 'newpassword';
\q

# Update environment variable
export DB_PASS=newpassword
```

**Docker Compose**: Update in docker-compose.yml and restart:
```bash
# Edit docker-compose.yml - change POSTGRES_PASSWORD
docker-compose restart postgres flask
```

**Kubernetes**:
```bash
# Update DB secret created by the chart (default name for release 'grc-portal')
kubectl create secret generic grc-portal-db \
  --from-literal=password=newpassword \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod

# Restart PostgreSQL pod
kubectl delete pod postgres-0 -n grc-prod

# Restart Flask pods
kubectl delete pods -l app.kubernetes.io/name=grc-portal -n grc-prod
```

#### Rotate Flask Secret Key

**Standalone**:
```bash
export SECRET_KEY=$(openssl rand -hex 32)
pkill -f "python app.py"
python app.py
```

**Docker Compose**:
```bash
# Update docker-compose.yml - change SECRET_KEY
docker-compose restart flask
```

**Kubernetes**:
```bash
kubectl set env deployment/grc-portal \
  SECRET_KEY=$(openssl rand -hex 32) \
  -n grc-prod
```

## REST API Reference

Complete REST API documentation for the GRC Portal. All endpoints return JSON responses.

### Authentication & Security

- **No Authentication**: Current version does not require authentication (suitable for internal networks)
- **All Endpoints**: Available on port 5400 (Flask) or exposed via Kubernetes service
- **Content-Type**: All requests expect `Content-Type: application/json` (except file uploads)
- **Error Responses**: All errors return standard JSON format with HTTP status codes

### Health Check

#### Liveness & Readiness Probe

```bash
GET /health
```

**Purpose**: Kubernetes liveness/readiness probe endpoint. Used for health checks in container orchestration.

**Response** (200 - Healthy):
```json
{
  "status": "healthy",
  "database": "connected"
}
```

**Response** (503 - Unhealthy):
```json
{
  "status": "unhealthy",
  "database": "disconnected",
  "error": "Connection refused"
}
```

---

### Environments API

Manage infrastructure environments (production, staging, etc.)

#### List All Environments

```bash
GET /api/environments
```

**Purpose**: Retrieve all configured environments across the organization.

**Response** (200):
```json
[
  {
    "id": 1,
    "env_id": "prod-mum1",
    "name": "Production - Mumbai",
    "region": "ap-south-1",
    "cluster": "eks-prod-mum1",
    "status": "active",
    "compliance_scope": "PCI-DSS, HIPAA",
    "created_at": "2026-07-13T10:00:00",
    "updated_at": "2026-07-13T10:00:00"
  }
]
```

#### Get Specific Environment

```bash
GET /api/environments/<env_id>
```

**Purpose**: Retrieve details for a specific environment by its ID.

**Parameters**:
- `env_id` (path): Unique environment identifier (e.g., prod-mum1)

**Response** (200): Single environment object

**Response** (404): `{"error": "Environment not found"}`

#### Create New Environment

```bash
POST /api/environments
Content-Type: application/json

{
  "env_id": "prod-mum1",
  "name": "Production - Mumbai",
  "region": "ap-south-1",
  "cluster": "eks-prod-mum1",
  "status": "active",
  "compliance_scope": "PCI-DSS, HIPAA"
}
```

**Purpose**: Register a new infrastructure environment.

**Request Fields**:
- `env_id` (string, required): Unique identifier for environment
- `name` (string, required): Human-readable environment name
- `region` (string, optional): Cloud region identifier
- `cluster` (string, optional): Kubernetes cluster name
- `status` (string, optional): Environment status (default: "active")
- `compliance_scope` (string, optional): Comma-separated compliance frameworks

**Response** (201): Created environment object

**Response** (400): `{"error": "Missing required fields"}`

---

### Risks API

Manage security risks and vulnerabilities across environments.

#### List All Risks

```bash
GET /api/risks
GET /api/risks?env_id=prod-mum1
GET /api/risks?severity=high
GET /api/risks?env_id=prod-mum1&severity=high
```

**Purpose**: Retrieve all risks with optional filtering by environment and severity.

**Query Parameters**:
- `env_id` (optional): Filter by environment ID
- `severity` (optional): Filter by severity level (low, medium, high)

**Response** (200): Array of risk objects

```json
[
  {
    "id": 1,
    "risk_id": "RISK-001",
    "env_id": "prod-mum1",
    "title": "Port 21/tcp (FTP) open",
    "severity": "high",
    "description": "FTP service exposed on port 21",
    "affected_resources": "10.0.1.5, 10.0.2.10",
    "recommendation": "Disable FTP and use SFTP instead",
    "created_at": "2026-07-13T10:00:00",
    "updated_at": "2026-07-13T10:00:00"
  }
]
```

#### Get Specific Risk

```bash
GET /api/risks/<risk_id>
```

**Purpose**: Retrieve detailed information about a specific risk.

**Parameters**:
- `risk_id` (path): Unique risk identifier

**Response** (200): Single risk object

**Response** (404): `{"error": "Risk not found"}`

#### Create New Risk

```bash
POST /api/risks
Content-Type: application/json

{
  "risk_id": "RISK-NEW-001",
  "env_id": "prod-mum1",
  "title": "Unpatched Vulnerability",
  "severity": "high",
  "description": "Critical security patch not applied",
  "affected_resources": "server-01, server-02",
  "recommendation": "Apply patch immediately",
  "risk_source": "vulnerability scan",
  "risk_category": "software",
  "risk_owner": "Rajesh Kumar",
  "mitigation_status": "in-progress"
}
```

**Purpose**: Create a new security risk record.

**Request Fields** (Mandatory):
- `risk_id` (string): Unique risk identifier
- `env_id` (string): Environment where risk exists
- `title` (string): Risk title/summary

**Request Fields** (Optional):
- `severity` (string): Risk severity (low, medium, high)
- `description` (string): Detailed risk description
- `affected_resources` (string): Comma-separated list of affected systems
- `recommendation` (string): Recommended mitigation steps
- `risk_source` (string): Source of risk identification
- `risk_category` (string): Risk category (e.g., software, infrastructure)
- `risk_owner` (string): Person responsible for risk
- `impact_rating` (string): Business impact rating
- `likelihood_rating` (string): Likelihood of occurrence
- `mitigation_status` (string): Current mitigation status
- `jira_ticket` (string): Related JIRA ticket ID

**Response** (201): Created risk object

**Response** (400/404): Error message

#### Delete Risk

```bash
DELETE /api/risks/<risk_id>
```

**Purpose**: Remove a risk record from the system.

**Parameters**:
- `risk_id` (path): Risk identifier to delete

**Response** (200): `{"message": "Risk deleted"}`

**Response** (404): `{"error": "Risk not found"}`

#### Upload Risks from CSV

```bash
POST /api/risks/upload-csv
Content-Type: multipart/form-data

file: @risks.csv
```

**Purpose**: Bulk import risks from a CSV file.

**CSV Format**:
```csv
risk_id,env_id,title,severity,description,affected_resources,recommendation
RISK-001,prod-mum1,Port 21 open,high,FTP exposed,10.0.1.5,Disable FTP
RISK-002,prod-mum1,SSL not enforced,medium,Mixed HTTP/HTTPS,api-server-01,Enable HSTS
```

**Mandatory Fields**: `risk_id`, `env_id`, `title`

**Response** (200):
```json
{
  "message": "CSV upload completed",
  "inserted": 2,
  "skipped": 0,
  "errors": []
}
```

---

### Customers (Vendors) API

Manage vendors and customer information.

#### List All Customers

```bash
GET /api/customers
GET /api/customers?env_id=prod-mum1
```

**Purpose**: Retrieve all customers/vendors with optional environment filtering.

**Query Parameters**:
- `env_id` (optional): Filter by environment ID

**Response** (200): Array of customer objects

```json
[
  {
    "id": 1,
    "customer_id": "CUST-001",
    "env_id": "prod-mum1",
    "name": "Acme Fintech",
    "tier": "enterprise",
    "business_unit": "payments",
    "contact_name": "Ravi Kumar",
    "contact_email": "ravi@acme.com",
    "status": "active",
    "tags": ["pci-scope", "high-priority"],
    "created_at": "2026-07-13T10:00:00",
    "updated_at": "2026-07-13T10:00:00"
  }
]
```

#### Get Specific Customer

```bash
GET /api/customers/<customer_id>
```

**Purpose**: Retrieve detailed information about a specific customer.

**Parameters**:
- `customer_id` (path): Customer identifier

**Response** (200): Single customer object

**Response** (404): `{"error": "Customer not found"}`

#### Create New Customer

```bash
POST /api/customers
Content-Type: application/json

{
  "customer_id": "CUST-NEW-001",
  "env_id": "prod-mum1",
  "name": "TechVendor Inc",
  "tier": "standard",
  "business_unit": "infrastructure",
  "contact_name": "John Smith",
  "contact_email": "john@techvendor.com",
  "status": "active",
  "tags": "monitoring, high-priority"
}
```

**Purpose**: Register a new customer/vendor.

**Request Fields** (Mandatory):
- `customer_id` (string): Unique customer identifier
- `env_id` (string): Associated environment
- `name` (string): Customer name

**Request Fields** (Optional):
- `tier` (string): Customer tier (enterprise, standard, startup)
- `business_unit` (string): Business unit
- `contact_name` (string): Primary contact name
- `contact_email` (string): Contact email address
- `status` (string): Customer status (default: "active")
- `tags` (string): Comma-separated tags

**Response** (201): Created customer object

**Response** (400/404): Error message

#### Delete Customer

```bash
DELETE /api/customers/<customer_id>
```

**Purpose**: Remove a customer record from the system.

**Parameters**:
- `customer_id` (path): Customer identifier to delete

**Response** (200): `{"message": "Customer deleted"}`

**Response** (404): `{"error": "Customer not found"}`

#### Upload Customers from CSV

```bash
POST /api/customers/upload-csv
Content-Type: multipart/form-data

file: @customers.csv
```

**Purpose**: Bulk import customers from a CSV file.

**CSV Format**:
```csv
customer_id,env_id,name,tier,business_unit,contact_name,contact_email,status,tags
CUST-001,prod-mum1,Acme Fintech,enterprise,payments,Ravi Kumar,ravi@acme.com,active,pci-scope|high-priority
CUST-002,prod-mum1,TechVendor Inc,standard,infrastructure,John Smith,john@techvendor.com,active,monitoring
```

**Mandatory Fields**: `customer_id`, `env_id`, `name`

**Response** (200):
```json
{
  "message": "CSV upload completed",
  "inserted": 2,
  "skipped": 0,
  "errors": []
}
```

---

### Team Members API

Manage security team members and organizational hierarchy.

#### List All Team Members

```bash
GET /api/team-members
```

**Purpose**: Retrieve all team members in the security organization.

**Response** (200): Array of team member objects

```json
[
  {
    "id": 1,
    "member_id": "TM-001",
    "name": "Rajesh Kumar",
    "role": "Chief Security Officer",
    "email": "rajesh.kumar@company.com",
    "department": "Security & Compliance",
    "reports_to": "Vikram Singh (CEO)",
    "status": "active",
    "created_at": "2026-07-13T10:00:00",
    "updated_at": "2026-07-13T10:00:00"
  }
]
```

#### Get Specific Team Member

```bash
GET /api/team-members/<member_id>
```

**Purpose**: Retrieve detailed information about a specific team member.

**Parameters**:
- `member_id` (path): Team member identifier (e.g., TM-001)

**Response** (200): Single team member object

**Response** (404): `{"error": "Team member not found"}`

#### Create New Team Member

```bash
POST /api/team-members
Content-Type: application/json

{
  "name": "Priya Singh",
  "role": "Risk Manager",
  "email": "priya@company.com",
  "department": "Security & Compliance",
  "reports_to": "Rajesh Kumar",
  "status": "active"
}
```

**Purpose**: Register a new team member (member_id auto-generated).

**Request Fields** (Mandatory):
- `name` (string): Team member name
- `role` (string): Job title/role

**Request Fields** (Optional):
- `email` (string): Email address
- `department` (string): Department name
- `reports_to` (string): Manager/supervisor name
- `status` (string): Status (default: "active")
- `member_id` (string): Optional - auto-generated as TM-001, TM-002, etc. if not provided

**Response** (201): Created team member object with auto-generated member_id

**Response** (400): Error message

#### Delete Team Member

```bash
DELETE /api/team-members/<member_id>
```

**Purpose**: Remove a team member record from the system.

**Parameters**:
- `member_id` (path): Team member identifier

**Response** (200): `{"message": "Team member deleted"}`

**Response** (404): `{"error": "Team member not found"}`

#### Upload Team Members from CSV

```bash
POST /api/team-members/upload-csv
Content-Type: multipart/form-data

file: @team_members.csv
```

**Purpose**: Bulk import team members from a CSV file (member_id auto-generated).

**CSV Format**:
```csv
name,role,email,department,reports_to,status
Rajesh Kumar,Chief Security Officer,rajesh@company.com,Security & Compliance,CEO,active
Priya Singh,Risk Manager,priya@company.com,Security & Compliance,Rajesh Kumar,active
Vikram Patel,Compliance Analyst,vikram@company.com,Compliance,Priya Singh,active
```

**Mandatory Fields**: `name`, `role`  
**Note**: `member_id` is auto-generated and should not be included in CSV

**Response** (200):
```json
{
  "message": "CSV upload completed",
  "inserted": 3,
  "skipped": 0,
  "errors": []
}
```

---

### Dashboard API

Analytics and summary endpoints.

#### Get Dashboard Summary

```bash
GET /api/dashboard/summary
```

**Purpose**: Retrieve overall dashboard metrics and statistics.

**Response** (200):
```json
{
  "total_environments": 3,
  "total_risks": 15,
  "total_customers": 12,
  "high_risks": 4,
  "risks_by_severity": {
    "high": 4,
    "medium": 7,
    "low": 4
  }
}
```

---

### Organization & Team Structure API

#### List Security Team (Backward Compatibility Alias)

```bash
GET /api/security-team
```

**Purpose**: Retrieve security team members (alias for /api/team-members).

**Response** (200): Array of team member objects

---

#### Get Organization Hierarchy

```bash
GET /api/organization-hierarchy
```

**Purpose**: Retrieve the complete organizational structure with reporting lines.

**Response** (200):
```json
{
  "Chief Executive Officer": {
    "Name": "Vikram Singh",
    "Email": "vikram.singh@company.com",
    "Chief Security Officer": {
      "Name": "Rajesh Kumar",
      "Email": "rajesh.kumar@company.com",
      "Security Manager": {
        "Name": "Priya Sharma",
        "Email": "priya.sharma@company.com"
      }
    }
  }
}
```

---

#### Get Organization Chart

```bash
GET /api/org-chart
```

**Purpose**: Retrieve dynamic organization chart for the security team (built from team members database).

**Response** (200):
```json
{
  "roots": [
    {
      "person": {
        "id": 1,
        "member_id": "TM-001",
        "name": "Rajesh Kumar",
        "role": "Chief Security Officer",
        "email": "rajesh@company.com",
        "department": "Security & Compliance",
        "status": "active"
      },
      "children": [
        {
          "person": {
            "id": 2,
            "member_id": "TM-002",
            "name": "Priya Singh",
            "role": "Risk Manager",
            "email": "priya@company.com",
            "department": "Security & Compliance",
            "status": "active"
          },
          "children": []
        }
      ]
    }
  ],
  "total_members": 5,
  "hierarchy_levels": 3
}
```

---

### Frontend

#### Serve Dashboard UI

```bash
GET /
```

**Purpose**: Serve the main dashboard web interface (index.html).

**Response** (200): HTML5 dashboard UI with embedded CSS and JavaScript

---

### Error Handling

All endpoints return consistent error responses:

**400 - Bad Request**:
```json
{
  "error": "Missing required fields: env_id, title"
}
```

**404 - Not Found**:
```json
{
  "error": "Environment not found"
}
```

**500 - Internal Server Error**:
```json
{
  "error": "Database connection failed"
}
```

**503 - Service Unavailable**:
```json
{
  "status": "unhealthy",
  "database": "disconnected"
}
```

---

### Example API Calls

For more complete documentation and all available API fields, see [DATABASE.md](DATABASE.md#data-models) for data model details.

## Troubleshooting

### Standalone Deployment Issues

#### Application Won't Start

```bash
# Check if port 5400 is already in use
lsof -i :5400

# Kill existing process
kill -9 <pid>

# Check Python installation
python3 --version
python3 -m venv --help

# Verify dependencies
pip list | grep -E "flask|sqlalchemy"

# Check database connectivity
psql -h $DB_HOST -U $DB_USER -d $DB_NAME -c "SELECT 1;"
```

#### Database Connection Error

```bash
# Verify PostgreSQL is running
brew services list | grep postgres

# Start PostgreSQL (macOS)
brew services start postgresql@16

# Check credentials
psql -h localhost -U grcuser -d grcdb

# Reset database if corrupted
dropdb -U postgres grcdb
createdb -U postgres grcdb
```

### Docker Deployment Issues

#### Containers Won't Start

```bash
# Check Docker status
docker ps -a

# View container logs
docker logs grc-portal
docker logs grc-postgres

# Inspect container
docker inspect grc-portal

# Check resource constraints
docker stats

# Rebuild images
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

#### Database Connection Fails in Docker

```bash
# Verify containers are running
docker-compose ps

# Check network connectivity
docker-compose exec flask ping postgres

# Verify environment variables
docker-compose exec flask env | grep DB_

# Test PostgreSQL directly
docker-compose exec postgres psql -U grcuser -d grcdb -c "SELECT 1;"

# Check database logs
docker-compose logs postgres --tail=50
```

#### Port Already in Use

```bash
# Check what's using port 5400 or 5432
lsof -i :5400
lsof -i :5432

# Kill the process
kill -9 <pid>

# Or change port in docker-compose.yml and restart
docker-compose restart
```

### Kubernetes Deployment Issues

#### Pod Not Starting

**Check pod status**:
```bash
kubectl describe pod <pod-name> -n grc-prod
```

**Common issues and solutions**:

**ImagePullBackOff**: Image not found in registry
```bash
# Verify image exists
docker images | grep grc-portal

# Push to registry
docker push your-registry/grc-portal:latest

# Check image pull policy in values.yaml
helm values grc-portal -n grc-prod | grep imagePullPolicy
```

**CrashLoopBackOff**: Pod crashes on startup
```bash
# Check pod logs
kubectl logs <pod-name> -n grc-prod
kubectl logs <pod-name> --previous -n grc-prod

# Check for resource limits
kubectl describe pod <pod-name> -n grc-prod | grep -A 5 "Limits\|Requests"
```

**Pending**: Waiting for resources
```bash
# Check node resources
kubectl top nodes
kubectl describe nodes

# Check PVC status
kubectl get pvc -n grc-prod

# Increase cluster resources or adjust resource requests in values.yaml
```

#### Database Connection Fails

**Check logs**:
```bash
kubectl logs <flask-pod-name> -n grc-prod | grep -i "database\|error"
```

**Verify credentials**:
```bash
kubectl get secret grc-portal-db -n grc-prod -o yaml
```

**Test connectivity**:
```bash
# From within cluster
kubectl run -it --rm psql-test --image=postgres:16-alpine -- \
  psql -h postgres -U grcuser -d grcdb -c "SELECT 1;"

# Check DNS resolution
kubectl exec -it <pod-name> -n grc-prod -- nslookup postgres

# Check network policies
kubectl get networkpolicies -n grc-prod
```

#### High Memory Usage

**Check memory stats**:
```bash
kubectl top pods -n grc-prod
kubectl describe pod <pod-name> -n grc-prod | grep Memory
```

**Solutions**:
- Increase container memory limit in values.yaml:
  ```yaml
  resources:
    limits:
      memory: 1Gi
  ```
- Reduce replica count temporarily
- Check for memory leaks in application logs
- Query slow queries consuming memory

#### Slow Database Queries

**Enable query logging**:
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER SYSTEM SET log_min_duration_statement = 1000;"

# Reload configuration
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "SELECT pg_reload_conf();"
```

**Check slow logs**:
```bash
kubectl logs postgres-0 -n grc-prod | grep "duration:"
```

**Optimize queries**:
```bash
# Connect to database and analyze query plans
kubectl exec -it postgres-0 -n grc-prod -- psql -U grcuser -d grcdb

# Run EXPLAIN on slow queries
EXPLAIN ANALYZE SELECT * FROM risks WHERE status = 'high';
```

#### API Timeouts

**Check Flask pod logs**:
```bash
kubectl logs -f <flask-pod> -n grc-prod
```

**Increase timeout**:
- In values.yaml, increase pod terminationGracePeriodSeconds
- In ingress configuration, increase request timeout:
  ```yaml
  nginx.ingress.kubernetes.io/proxy-connect-timeout: "600"
  nginx.ingress.kubernetes.io/proxy-send-timeout: "600"
  nginx.ingress.kubernetes.io/proxy-read-timeout: "600"
  ```

#### Helm Deployment Fails

```bash
# Verify chart syntax
helm lint ./helm/grc-portal

# Dry run with debug output
helm install grc-portal ./helm/grc-portal -n grc-prod --dry-run --debug

# Check Helm history
helm history grc-portal -n grc-prod

# Rollback to previous version
helm rollback grc-portal 1 -n grc-prod
```

### Common Issues Across All Deployments

#### Application Shows 404 or Won't Load

```bash
# Verify Flask is running
curl http://localhost:5400/health  # Standalone/Docker
kubectl port-forward svc/grc-portal 9090:80 -n grc-prod && curl http://localhost:9090/health  # Kubernetes

# Check Flask logs
tail -f app.log  # Standalone
docker logs grc-portal  # Docker
kubectl logs <pod-name> -n grc-prod  # Kubernetes

# Verify static files
ls -la static/  # Should see index.html, *.js, *.css
```

#### CORS or Authentication Errors

```bash
# Check browser console for detailed errors
# Verify API endpoint URLs in static/index.html
# Check Flask CORS configuration in app.py
# Verify SECRET_KEY is set in all environments
```

#### Data Not Persisting After Restart

**Standalone/Docker**: 
```bash
# Verify database persistence
psql -h localhost -U grcuser -d grcdb -c "SELECT COUNT(*) FROM risks;"
```

**Kubernetes**:
```bash
# Check PersistentVolume claim
kubectl get pvc -n grc-prod
kubectl describe pvc postgres-data -n grc-prod

# Verify volume is mounted
kubectl describe pod postgres-0 -n grc-prod | grep -A 5 "Mounts:"
```

### Getting Help

1. **Check application logs** for specific error messages
2. **Verify configuration** - all environment variables set correctly
3. **Test connectivity** - can components reach each other?
4. **Check resource constraints** - CPU, memory, disk space available?
5. **Review documentation** in [DATABASE.md](DATABASE.md) and [HELM.md](HELM.md)
6. **Enable debug logging** by setting FLASK_ENV=development

## Support and Resources

- **Database Schema**: See [DATABASE.md](DATABASE.md)
- **Helm Configuration**: See [HELM.md](HELM.md)
- **API Testing**: Use `curl` or Postman with examples in this README
- **Logs**: Use `kubectl logs` command with namespace and label filters

## License

Proprietary - All Rights Reserved
