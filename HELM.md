# Helm Chart Documentation

Complete guide to the GRC Portal Helm chart including templating, configuration management, credential handling, and values.yaml options. This document covers production-grade Kubernetes deployment using Helm 3.

> **See Also**: For other deployment methods, refer to [README.md](README.md):
> - [Standalone Application Deployment](README.md#method-1-standalone-application)
> - [Docker Deployment](README.md#method-2-docker-deployment)
> - [Kubernetes with Helm Deployment](README.md#method-3-kubernetes-with-helm)

## Table of Contents

- [Quick Reference](#quick-reference)
- [Overview](#overview)
- [Chart Structure](#chart-structure)
- [Templating](#templating)
- [Values Configuration](#values-configuration)
- [Docker Image Management](#docker-image-management)
- [Credential Management](#credential-management)
- [Deployment Examples](#deployment-examples)
- [Advanced Features](#advanced-features)
- [Troubleshooting](#troubleshooting)

## Quick Reference

**First-time Helm deployment?**
```bash
# 1. Build Docker image
docker build -t grc-portal:latest .

# 2. Push to registry (minikube example)
minikube image load grc-portal:latest

# 3. Create namespace
kubectl create namespace grc-prod

# 4. Deploy with Helm
helm install grc-portal ./helm/grc-portal -n grc-prod

# 5. Verify
kubectl get all -n grc-prod
```

For detailed step-by-step instructions, see [README.md - Method 3: Kubernetes with Helm](README.md#method-3-kubernetes-with-helm).

## Overview

The GRC Portal Helm chart packages the complete 3-tier application stack for deployment to Kubernetes clusters. It includes:

- **Optional PostgreSQL StatefulSet**: Internal database (can be disabled for managed DB)
- **Flask Deployment**: Scalable REST API servers
- **ConfigMaps**: Application configuration and SQL initialization scripts
- **Secrets**: Sensitive credentials management
- **Services**: Network exposure for database and API
- **PersistentVolumeClaim**: Database persistence layer

### Chart Metadata

```yaml
apiVersion: v2
name: grc-portal
description: GRC Audit Portal - 3-tier microservices architecture
type: application
version: 1.0.0
appVersion: 1.0.0
```

## Chart Structure

```
helm/grc-portal/
├── Chart.yaml                      # Chart metadata
├── values.yaml                     # Default configuration values
├── templates/
│   ├── _helpers.tpl               # Template helpers and labels
│   ├── NOTES.txt                  # Post-deployment instructions
│   ├── configmap.yaml             # App configuration
│   ├── deployment.yaml            # Flask deployment (2 replicas)
│   ├── hpa.yaml                   # Horizontal Pod Autoscaler
│   ├── ingress.yaml               # Ingress configuration (optional)
│   ├── pdb.yaml                   # Pod Disruption Budget
│   ├── postgres-init-configmap.yaml  # Database SQL scripts
│   ├── postgres-statefulset.yaml  # PostgreSQL StatefulSet
│   ├── secret.yaml                # Credentials secrets
│   ├── service.yaml               # Kubernetes services
│   ├── serviceaccount.yaml        # RBAC service account
│   └── hpa.yaml                   # Auto-scaling policy
```

## Templating

### Template Functions and Helpers

The `_helpers.tpl` file provides reusable template functions:

```yaml
# Generate chart name
{{ include "grc-portal.name" . }}

# Generate full release name
{{ include "grc-portal.fullname" . }}

# Generate common labels
{{ include "grc-portal.labels" . }}

# Generate selector labels
{{ include "grc-portal.selectorLabels" . }}

# Generate chart version
{{ include "grc-portal.chart" . }}
```

### Common Templating Patterns

#### Environment Variables from ConfigMap
```yaml
env:
  - name: DB_HOST
    value: "{{ .Values.postgres.host }}"
  - name: DB_PORT
    value: "{{ .Values.postgres.port | quote }}"
  - name: DB_NAME
    value: "{{ .Values.postgres.database }}"
```

#### Secrets Reference
```yaml
env:
  - name: DB_USER
    value: "{{ .Values.postgres.username }}"
  - name: DB_PASS
    valueFrom:
      secretKeyRef:
        name: {{ include "grc-portal.dbSecretName" . }}
        key: {{ .Values.postgres.existingSecretPasswordKey }}
```

#### Resource Limits
```yaml
resources:
  requests:
    memory: {{ .Values.resources.requests.memory | quote }}
    cpu: {{ .Values.resources.requests.cpu | quote }}
  limits:
    memory: {{ .Values.resources.limits.memory | quote }}
    cpu: {{ .Values.resources.limits.cpu | quote }}
```

#### Volume Mounts
```yaml
volumeMounts:
  - name: postgres-storage
    mountPath: /var/lib/postgresql/data
volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: {{ .Values.postgres.persistence.size }}
```

### Conditional Templating

#### Enable/Disable Ingress
```yaml
{{ if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ include "grc-portal.fullname" . }}
spec:
  # ingress configuration
{{ end }}
```

#### Conditional HPA
```yaml
{{ if .Values.autoscaling.enabled }}
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {{ include "grc-portal.fullname" . }}
spec:
  minReplicas: {{ .Values.autoscaling.minReplicas }}
  maxReplicas: {{ .Values.autoscaling.maxReplicas }}
{{ end }}
```

## Values Configuration

### values.yaml Structure

The `values.yaml` file contains all deployment parameters. Below is the complete structure with explanations:

```yaml
# Global settings
namespace: grc-prod
replicaCount: 2

# Docker image configuration
image:
  repository: grc-portal
  pullPolicy: IfNotPresent
  tag: latest

# Service configuration
service:
  type: ClusterIP
  port: 80
  targetPort: 5400

# Flask application settings
flask:
  port: 5400
  env: production
  secretKey: ""

# App resource allocation
resources:
  requests:
    memory: "128Mi"
    cpu: "100m"
  limits:
    memory: "256Mi"
    cpu: "500m"

# PostgreSQL configuration
postgres:
  enabled: true
  host: postgres
  port: 5432
  database: grcdb
  username: grcuser
  password: grcpassword
  existingSecret: ""
  existingSecretPasswordKey: password
  existingSecretUsernameKey: ""
  image: postgres:16-alpine
  imagePullPolicy: IfNotPresent
  
  # Storage configuration
  persistence:
    size: 5Gi
    storageClassName: ""  # Use default storage class
  
  # Resource allocation
  resources:
    requests:
      memory: "256Mi"
      cpu: "250m"
    limits:
      memory: "512Mi"
      cpu: "500m"

# Liveness and readiness probes
livenessProbe:
  httpGet:
    path: /health
    port: 5400
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /health
    port: 5400
  initialDelaySeconds: 5
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3

# Horizontal Pod Autoscaler
autoscaling:
  enabled: false
  minReplicas: 2
  maxReplicas: 5
  targetCPUUtilizationPercentage: 80
  targetMemoryUtilizationPercentage: 80

# Ingress configuration (optional)
ingress:
  enabled: false
  className: "nginx"
  annotations: {}
  hosts:
    - host: grc.example.com
      paths:
        - path: /
          pathType: Prefix
  tls: []

targetMemoryUtilizationPercentage: 80

# Ingress configuration (optional)
ingress:
  enabled: false
  className: "nginx"
  annotations: {}
  hosts:
    - host: grc.example.com
      paths:
        - path: /
          pathType: Prefix
  tls: []

# Pod Disruption Budget
podDisruptionBudget:
  enabled: true
  minAvailable: 1

# Node affinity and pod affinity
affinity: {}

# Node selector
nodeSelector: {}

# Tolerations
tolerations: []
```

### Database Connectivity Profiles

Use one of these two profiles based on where PostgreSQL runs.

**Profile A: Internal PostgreSQL in cluster**
```yaml
postgres:
  enabled: true
  host: postgres
  port: 5432
  database: grcdb
  username: grcuser
  password: change-me
```

**Profile B: External managed PostgreSQL (AWS RDS / Azure Database for PostgreSQL / Cloud SQL)**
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

Create the external credentials secret in the same namespace:
```bash
kubectl create secret generic grc-db-credentials \
  --from-literal=username=app_user \
  --from-literal=password='<db-password>' \
  -n grc-prod
```

### Configuration Hierarchy

Values are applied in this order (later overrides earlier):

1. **Chart defaults** (values.yaml)
2. **Parent chart values** (if using umbrella chart)
3. **Values from `-f` flag** (helm install -f custom-values.yaml)
4. **Values from `--set`** (helm install --set key=value)

## Docker Image Management

### Building Docker Images

#### Local Development (Minikube)

```bash
# Build image directly in minikube
minikube image build -t grc-portal:latest .

# Or build locally and load into minikube
docker build -t grc-portal:latest .
minikube image load grc-portal:latest

# Verify image is loaded
minikube image ls | grep grc-portal
```

#### Production Registry (Docker Hub)

```bash
# Build image
docker build -t username/grc-portal:1.0.0 .

# Login to Docker Hub
docker login

# Push image
docker push username/grc-portal:1.0.0

# Update values.yaml
image:
  repository: username/grc-portal
  tag: "1.0.0"
  pullPolicy: IfNotPresent
```

#### Production Registry (AWS ECR)

```bash
# Create repository
aws ecr create-repository --repository-name grc-portal --region us-east-1

# Build and tag image
docker build -t grc-portal:1.0.0 .
docker tag grc-portal:1.0.0 123456789.dkr.ecr.us-east-1.amazonaws.com/grc-portal:1.0.0

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com

# Push image
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/grc-portal:1.0.0

# Update values.yaml
image:
  repository: 123456789.dkr.ecr.us-east-1.amazonaws.com/grc-portal
  tag: "1.0.0"
  pullPolicy: IfNotPresent
```

#### Production Registry (Azure Container Registry)

```bash
# Create registry
az acr create --resource-group mygroup --name myregistry --sku Basic

# Build and push
az acr build --registry myregistry --image grc-portal:1.0.0 .

# Update values.yaml
image:
  repository: myregistry.azurecr.io/grc-portal
  tag: "1.0.0"
  pullPolicy: IfNotPresent
```

### Image Pull Policies

```yaml
# IfNotPresent (default) - Use local image if exists, otherwise pull
imagePullPolicy: IfNotPresent

# Always - Always pull latest image (recommended for production)
imagePullPolicy: Always

# Never - Only use local image (development only)
imagePullPolicy: Never
```

### Image Pull Secrets (Private Registries)

If using private registries, create a secret:

```bash
kubectl create secret docker-registry regcred \
  --docker-server=<registry-server> \
  --docker-username=<username> \
  --docker-password=<password> \
  -n grc-prod
```

Update values.yaml:

```yaml
imagePullSecrets:
  - name: regcred
```

### Image Versioning Strategy

**Recommended naming convention**:
- `grc-portal:latest` - Development builds
- `grc-portal:1.0.0` - Release versions (immutable)
- `grc-portal:1.0` - Patch stream (tracks latest 1.0.x)
- `grc-portal:1` - Major stream (tracks latest 1.x.x)

**Helm deployment with versioning**:

```bash
# Pin to specific version
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --set image.tag="1.0.0"

# Update to new version
helm upgrade grc-portal ./helm/grc-portal \
  -n grc-prod \
  --set image.tag="1.1.0"
```

## Credential Management

### Secrets Structure

The `secret.yaml` template creates a Kubernetes Secret containing sensitive data:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: {{ include "grc-portal.fullname" . }}-credentials
  namespace: {{ .Values.namespace }}
type: Opaque
data:
  # Values are base64 encoded by Helm
  username: {{ .Values.postgres.username | b64enc | quote }}
  password: {{ .Values.postgres.password | b64enc | quote }}
  flask-secret-key: {{ .Values.flask.secretKey | b64enc | quote }}
```

### Managing Sensitive Data

#### Method 1: Using values.yaml (Development Only)

**WARNING**: Never commit secrets to version control!

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --set postgres.password=mypassword \
  --set flask.secretKey=mykey
```

#### Method 2: Using .helmignore (Secure)

Create a separate `secrets-values.yaml` file (not in repo):

```yaml
postgres:
  username: grcuser
  password: your-secure-password-here

flask:
  secretKey: your-secret-key-here
```

Deploy with:

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f helm/grc-portal/values.yaml \
  -f secrets-values.yaml  # Not in git!
```

Add to `.gitignore`:
```
secrets-values.yaml
.secrets/
```

#### Method 3: Using External Secret Management

For production, use external tools like:

**HashiCorp Vault**:
```yaml
# values-vault.yaml
vault:
  enabled: true
  role: grc-portal
  path: secret/data/grc-portal

postgres:
  password: !vault |
    $ANSIBLE_VAULT;1.1;AES256
    # encrypted value here
```

**AWS Secrets Manager**:
```yaml
postgres:
  password: arn:aws:secretsmanager:region:account:secret:grc-portal-password
```

**Azure Key Vault**:
```yaml
postgres:
  password: https://vault-name.vault.azure.net/secrets/grc-portal-password
```

### Credential Rotation

#### PostgreSQL Password

1. **Generate new password**:
```bash
NEW_PASS=$(openssl rand -base64 32)
echo $NEW_PASS
```

2. **Update secret**:
```bash
kubectl create secret generic grc-portal-db \
  --from-literal=password="$NEW_PASS" \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod
```

3. **Restart database pod**:
```bash
kubectl delete pod postgres-0 -n grc-prod
```

4. **Verify connection**:
```bash
kubectl logs postgres-0 -n grc-prod | tail -20
```

#### Flask Secret Key

```bash
kubectl set env deployment/grc-portal \
  SECRET_KEY="$(openssl rand -base64 32)" \
  -n grc-prod
```

### Accessing Secrets in Pods

**View secret values** (base64 decoded):
```bash
kubectl get secret grc-portal-db -n grc-prod \
  -o jsonpath='{.data.password}' | base64 -d
```

**Mount as file** in container:
```yaml
volumeMounts:
  - name: secrets
    mountPath: /etc/secrets
    readOnly: true
volumes:
  - name: secrets
    secret:
      secretName: grc-portal-db
```

## Deployment Examples

### Basic Deployment

```bash
# Install with default values
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --create-namespace
```

### Custom Resource Allocation

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --set resources.requests.memory=512Mi \
  --set resources.limits.memory=1Gi \
  --set postgres.persistence.size=10Gi
```

### Production Deployment

```bash
# Create production values file
cat > prod-values.yaml << 'EOF'
replicaCount: 3

flask:
  env: production

resources:
  requests:
    memory: 512Mi
    cpu: 250m
  limits:
    memory: 1Gi
    cpu: 500m

postgres:
  persistence:
    size: 20Gi
  resources:
    requests:
      memory: 512Mi
      cpu: 500m
    limits:
      memory: 1Gi
      cpu: 1000m

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: grc.company.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: grc-tls
      hosts:
        - grc.company.com
EOF

# Deploy
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --create-namespace \
  -f prod-values.yaml \
  -f secrets-values.yaml
```

### High Availability Deployment

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --create-namespace \
  --set replicaCount=5 \
  --set autoscaling.enabled=true \
  --set autoscaling.minReplicas=5 \
  --set autoscaling.maxReplicas=20 \
  --set podDisruptionBudget.enabled=true \
  --set podDisruptionBudget.minAvailable=3
```

### Development Deployment

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-dev \
  --create-namespace \
  --set replicaCount=1 \
  --set flask.debug=true \
  --set postgres.persistence.size=1Gi \
  --set autoscaling.enabled=false
```

## Advanced Features

### Helm Hooks

Hooks run at specific points in the Helm lifecycle:

```yaml
# Pre-install hook: Run before installation
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ include "grc-portal.fullname" . }}-pre-install
  annotations:
    "helm.sh/hook": pre-install
    "helm.sh/hook-weight": "0"
    "helm.sh/hook-delete-policy": before-hook-creation,hook-succeeded
spec:
  # Job definition
```

### Chart Dependencies

Include other charts as dependencies in `Chart.yaml`:

```yaml
dependencies:
  - name: postgresql
    version: "12.x.x"
    repository: https://charts.bitnami.com/bitnami
    condition: postgresql.enabled
```

Install dependencies:

```bash
helm dependency update ./helm/grc-portal
```

### Subcharts

Use this chart as a subchart in an umbrella chart:

```yaml
# parent-chart/Chart.yaml
dependencies:
  - name: grc-portal
    version: "1.0.0"
    repository: "file://../grc-portal"
```

### Development Deployment

```bash
helm install grc-portal ./helm/grc-portal \
  -n grc-dev \
  --create-namespace \
  --set replicaCount=1 \
  --set flask.debug=true \
  --set postgres.persistence.size=1Gi \
  --set autoscaling.enabled=false
```

## Troubleshooting

### Verify Template Rendering

```bash
# Dry-run to see what will be created
helm install grc-portal ./helm/grc-portal \
  -n grc-prod \
  --dry-run --debug

# Show only specific template
helm template grc-portal ./helm/grc-portal \
  -s templates/deployment.yaml
```

### Validate Chart

```bash
# Check for YAML errors
helm lint ./helm/grc-portal

# Validate against Kubernetes schema
helm install grc-portal ./helm/grc-portal \
  --dry-run \
  --validate
```

### Common Issues

#### "Persistent Volume Claim not bound"

**Problem**: StatefulSet stuck in Pending

**Solution**:
```bash
# Check PVC status
kubectl get pvc -n grc-prod

# If using minikube, ensure storage provisioner is running
minikube addons enable storage-provisioner
```

#### "Image not found"

**Problem**: ImagePullBackOff error

**Solution**:
```bash
# Verify image exists
docker images | grep grc-portal

# Load into minikube if needed
minikube image load grc-portal:latest

# Check imagePullPolicy in values.yaml
helm get values grc-portal -n grc-prod | grep -A5 image
```

#### "Database initialization failed"

**Problem**: PostgreSQL pod crashes during init

**Solution**:
```bash
# Check init script errors
kubectl logs postgres-0 -n grc-prod -c postgres

# Verify ConfigMap was created
kubectl get configmap -n grc-prod | grep init

# Check init script syntax
kubectl get configmap postgres-init-script -n grc-prod -o yaml
```

### Upgrade Chart

```bash
# Check available versions
helm search repo grc-portal

# Upgrade to new version
helm upgrade grc-portal ./helm/grc-portal \
  -n grc-prod \
  -f values.yaml

# Rollback if issues
helm rollback grc-portal 1 -n grc-prod

# Check upgrade history
helm history grc-portal -n grc-prod
```

## Best Practices

1. **Always use version control for values.yaml**: Track configuration changes
2. **Separate secrets from code**: Use external secret management for production
3. **Use namespaces**: Isolate environments (grc-prod, grc-stage, grc-dev)
4. **Set resource requests and limits**: Enable proper scheduling and protection
5. **Enable HPA for production**: Scale automatically based on demand
6. **Use Pod Disruption Budget**: Ensure availability during cluster maintenance
7. **Test chart rendering**: Always use `--dry-run` before deployment
8. **Document custom values**: Maintain a values guide for your organization
9. **Monitor helm releases**: Track versions and upgrade history
10. **Backup before upgrades**: Always have a rollback plan

## References

- [Helm Official Documentation](https://helm.sh/docs/)
- [Kubernetes Helm Best Practices](https://helm.sh/docs/chart_best_practices/)
- [Template Function Reference](https://helm.sh/docs/chart_template_guide/function_list/)
