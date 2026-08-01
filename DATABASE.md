# Database Documentation

Complete reference for the GRC Portal database including schema design, credentials, connectivity, APIs, and authentication mechanisms.

> **See Also**: For deployment methods and application setup, refer to [README.md](README.md):
> - [Standalone Application](README.md#method-1-standalone-application)
> - [Docker Deployment](README.md#method-2-docker-deployment)
> - [Kubernetes with Helm](README.md#method-3-kubernetes-with-helm)
> - [Database Management](README.md#management)

## Table of Contents

- [Overview](#overview)
- [Database Architecture](#database-architecture)
- [Schema Design](#schema-design)
- [Credential Management](#credential-management)
- [Application Connectivity](#application-connectivity)
- [Data Models](#data-models)
- [API Reference](#api-reference)
- [CSV Data Import](#csv-data-import)
- [Query Examples](#query-examples)
- [Performance Tuning](#performance-tuning)
- [Backup and Recovery](#backup-and-recovery)
- [Troubleshooting](#troubleshooting)

## Overview

The GRC Portal uses PostgreSQL 16 as its primary data store. In Kubernetes, you can run PostgreSQL in two supported modes:

- **Internal mode**: Chart-managed PostgreSQL StatefulSet (`postgres.enabled=true`)
- **External mode**: Managed or shared PostgreSQL endpoint (`postgres.enabled=false`) such as AWS RDS, Azure Database for PostgreSQL, or Google Cloud SQL

### Key Characteristics

| Attribute | Value |
|-----------|-------|
| **Database Type** | PostgreSQL |
| **Version** | 16 (Alpine) |
| **Deployment Type** | Internal StatefulSet or external managed service |
| **Storage** | PersistentVolumeClaim (5Gi default) |
| **Replication** | Single instance (can be scaled manually) |
| **Backup** | Manual pg_dump via kubectl |
| **Connection Pool** | SQLAlchemy with default pool settings |

### Kubernetes Connectivity Modes

**Internal PostgreSQL**
```yaml
postgres:
  enabled: true
  host: postgres
  port: 5432
  database: grcdb
  username: grcuser
```

**External PostgreSQL (RDS/Azure/GCP/self-managed)**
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

## Database Architecture

### Deployment Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Kubernetes Cluster                      │
│                                                           │
│  ┌──────────────────────────────────────────────────┐   │
│  │             PostgreSQL StatefulSet                │   │
│  │  ┌──────────────────────────────────────────┐   │   │
│  │  │        postgres-0 Pod                     │   │   │
│  │  │  ┌─────────────────────────────────────┐ │   │   │
│  │  │  │   PostgreSQL 16 (Alpine)            │ │   │   │
│  │  │  │   Port: 5432                        │ │   │   │
│  │  │  │   Data: /var/lib/postgresql/data    │ │   │   │
│  │  │  └─────────────────────────────────────┘ │   │   │
│  │  └──────────────────────────────────────────┘   │   │
│  │                                                  │   │
│  │  Volume: postgres-storage-postgres-0 (5Gi)     │   │
│  └──────────────────────────────────────────────────┘   │
│                          ↑                               │
│                     Port 5432                           │
│                          ↓                               │
│  ┌──────────────────────────────────────────────────┐   │
│  │         Flask Deployment (2 replicas)            │   │
│  │  ┌──────────────────────────────────────────┐   │   │
│  │  │  grc-portal-<id> Pod 1                   │   │   │
│  │  │  Flask + SQLAlchemy (psycopg2-binary)    │   │   │
│  │  └──────────────────────────────────────────┘   │   │
│  │  ┌──────────────────────────────────────────┐   │   │
│  │  │  grc-portal-<id> Pod 2                   │   │   │
│  │  │  Flask + SQLAlchemy (psycopg2-binary)    │   │   │
│  │  └──────────────────────────────────────────┘   │   │
│  └──────────────────────────────────────────────────┘   │
│                                                           │
│  Service: postgres (Headless, ClusterIP: None)          │
│  Service: grc-portal (LoadBalancer/ClusterIP)           │
└─────────────────────────────────────────────────────────┘
```

### Database Initialization Flow

```
1. Kubernetes creates postgres-0 StatefulSet pod
   ↓
2. PostgreSQL starts and initializes system catalogs
   ↓
3. InitContainer mounts ConfigMap with SQL scripts
   ↓
4. postgres_initdb runs SQL scripts from ConfigMap:
   - CREATE TABLE statements
   - CREATE INDEX statements
   - INSERT seed data with ON CONFLICT
   ↓
5. Database ready for connections
   ↓
6. Flask pods start and connect via init_db_with_retry()
   - 10 retry attempts
   - 2-second exponential backoff
   - Selects 1 to verify connectivity
   ↓
7. Application fully operational
```

## Schema Design

### Database Schema Overview

```
grcdb
├── environments
│   ├── id (PK)
│   ├── env_id (UNIQUE)
│   ├── name
│   ├── region
│   ├── cluster
│   ├── status
│   ├── compliance_scope (TEXT)
│   ├── created_at
│   └── updated_at
│
├── risks
│   ├── id (PK)
│   ├── risk_id (UNIQUE)
│   ├── env_id (FK → environments.env_id)
│   ├── title
│   ├── severity
│   ├── description
│   ├── affected_resources (TEXT)
│   ├── recommendation
│   ├── created_at
│   └── updated_at
│
├── customers
│   ├── id (PK)
│   ├── customer_id (UNIQUE)
│   ├── env_id (FK → environments.env_id)
│   ├── name
│   ├── tier
│   ├── onboarded_date
│   ├── business_unit
│   ├── contact_name
│   ├── contact_email
│   ├── status
│   ├── tags (TEXT)
│   ├── created_at
│   └── updated_at
│
└── team_members
    ├── id (PK)
    ├── member_id (UNIQUE)
    ├── name
    ├── role
    ├── email
    ├── department
    ├── reports_to
    ├── status
    ├── created_at
    └── updated_at
```

### SQL Schema Definitions

#### Environments Table

```sql
CREATE TABLE IF NOT EXISTS environments (
  id SERIAL PRIMARY KEY,
  env_id VARCHAR(50) UNIQUE NOT NULL,
  name VARCHAR(255) NOT NULL,
  region VARCHAR(100),
  cluster VARCHAR(255),
  status VARCHAR(50) DEFAULT 'active',
  compliance_scope TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_environments_env_id ON environments(env_id);
CREATE INDEX idx_environments_status ON environments(status);
```

#### Risks Table

```sql
CREATE TABLE IF NOT EXISTS risks (
  id SERIAL PRIMARY KEY,
  risk_id VARCHAR(50) UNIQUE NOT NULL,
  env_id VARCHAR(50) NOT NULL REFERENCES environments(env_id) ON DELETE CASCADE,
  title VARCHAR(255) NOT NULL,
  severity VARCHAR(50) NOT NULL,
  description TEXT,
  affected_resources TEXT,
  recommendation TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_risks_env_id ON risks(env_id);
CREATE INDEX idx_risks_severity ON risks(severity);
CREATE INDEX idx_risks_risk_id ON risks(risk_id);
```

#### Customers Table

```sql
CREATE TABLE IF NOT EXISTS customers (
  id SERIAL PRIMARY KEY,
  customer_id VARCHAR(50) UNIQUE NOT NULL,
  env_id VARCHAR(50) NOT NULL REFERENCES environments(env_id) ON DELETE CASCADE,
  name VARCHAR(255) NOT NULL,
  tier VARCHAR(50),
  onboarded_date DATE,
  business_unit VARCHAR(100),
  contact_name VARCHAR(255),
  contact_email VARCHAR(255),
  status VARCHAR(50) DEFAULT 'active',
  tags TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_customers_env_id ON customers(env_id);
CREATE INDEX idx_customers_status ON customers(status);
CREATE INDEX idx_customers_customer_id ON customers(customer_id);
```

#### Team Members Table

```sql
CREATE TABLE IF NOT EXISTS team_members (
  id SERIAL PRIMARY KEY,
  member_id VARCHAR(50) UNIQUE NOT NULL,
  name VARCHAR(255) NOT NULL,
  role VARCHAR(255) NOT NULL,
  email VARCHAR(255),
  department VARCHAR(100),
  reports_to VARCHAR(255),
  status VARCHAR(50) DEFAULT 'active',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_team_members_member_id ON team_members(member_id);
CREATE INDEX idx_team_members_status ON team_members(status);
```

## Credential Management

### Default Credentials

| Credential | Default Value | Location |
|-----------|---------------|----------|
| **DB User** | grcuser | Environment variable `DB_USER` |
| **DB Password** | grcpassword | Kubernetes Secret `grc-portal-db` (default release name) |
| **DB Name** | grcdb | Environment variable `DB_NAME` |
| **DB Host** | postgres | Environment variable `DB_HOST` |
| **DB Port** | 5432 | Environment variable `DB_PORT` |

### Credential Storage Locations

#### Kubernetes Secrets

```bash
# View secret metadata
kubectl get secret grc-portal-db -n grc-prod

# View secret values (base64 encoded)
kubectl get secret grc-portal-db -n grc-prod -o yaml

# Decode password
kubectl get secret grc-portal-db -n grc-prod \
  -o jsonpath='{.data.password}' | base64 -d
```

#### Environment Variables

Secrets are injected as environment variables in Flask deployment:

```yaml
env:
  - name: DB_USER
    value: "grcuser"
  - name: DB_PASS
    valueFrom:
      secretKeyRef:
        name: grc-portal-db
        key: password
```

### Changing Credentials

#### Change PostgreSQL Password

1. **Create new secret**:
```bash
NEW_PASSWORD="$(openssl rand -base64 32)"
kubectl create secret generic grc-portal-db \
  --from-literal=password="$NEW_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod
```

2. **Update PostgreSQL password**:
```bash
kubectl exec -it postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER USER grcuser WITH PASSWORD '$NEW_PASSWORD';"
```

3. **Restart Flask pods** (they pick up new secret):
```bash
kubectl delete pods -l app.kubernetes.io/name=grc-portal -n grc-prod
```

4. **Verify connection**:
```bash
kubectl logs -f deployment/grc-portal -n grc-prod | grep -i "database"
```

#### Change Database User

1. **Create new user in PostgreSQL**:
```bash
kubectl exec -it postgres-0 -n grc-prod -- psql -U postgres -d grcdb << 'EOF'
CREATE USER newuser WITH PASSWORD 'newpassword';
GRANT ALL PRIVILEGES ON DATABASE grcdb TO newuser;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO newuser;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO newuser;
EOF
```

2. **Update Kubernetes secret**:
```bash
kubectl create secret generic grc-portal-db \
  --from-literal=username=newuser \
  --from-literal=password=newpassword \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod
```

3. **Restart Flask pods**:
```bash
kubectl delete pods -l app.kubernetes.io/name=grc-portal -n grc-prod
```

## Application Connectivity

### Connection String Format

PostgreSQL connection string used by Flask:

```
postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}
```

Example:
```
postgresql://grcuser:grcpassword@postgres:5432/grcdb
```

### SQLAlchemy Configuration

In `app.py`:

```python
app.config['SQLALCHEMY_DATABASE_URI'] = \
  f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
```

### Connection Retry Logic

The application implements exponential backoff for database connections:

```python
def init_db_with_retry(max_retries=10, wait_time=2):
    """Try to initialize database with retries."""
    for attempt in range(max_retries):
        try:
            with app.app_context():
                db.create_all()
            print(f"✓ Database initialized successfully")
            return True
        except Exception as e:
            print(f"✗ DB attempt {attempt + 1}/{max_retries} failed: {str(e)[:100]}")
            if attempt < max_retries - 1:
                time.sleep(wait_time)
            else:
                print(f"✗ Failed to initialize database after {max_retries} attempts")
                return False
    return False
```

### Testing Connectivity

#### From Flask Pod

```bash
# Check environment variables
kubectl exec -it <flask-pod> -n grc-prod -- env | grep DB_

# Test psql connection
kubectl exec -it <flask-pod> -n grc-prod -- \
  psql postgresql://$DB_USER:$DB_PASS@$DB_HOST:$DB_PORT/$DB_NAME \
  -c "SELECT 1;"
```

#### From kubectl

```bash
# Run psql test pod
kubectl run -it --rm psql-test \
  --image=postgres:16-alpine \
  --restart=Never \
  -n grc-prod -- \
  psql postgresql://grcuser:grcpassword@postgres:5432/grcdb -c "SELECT 1;"
```

#### Via Port-Forward

```bash
# Port forward database
kubectl port-forward svc/postgres 5432:5432 -n grc-prod &

# Connect locally
psql postgresql://grcuser:grcpassword@localhost:5432/grcdb
```

## Connectivity from Different Deployment Methods

### Standalone Deployment

**Connection Example**:
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=grcdb
export DB_USER=grcuser
export DB_PASS=grcpassword

# Test connection
psql postgresql://$DB_USER:$DB_PASS@$DB_HOST:$DB_PORT/$DB_NAME -c "SELECT 1;"
```

**With Remote PostgreSQL**:
```bash
export DB_HOST=postgres.example.com
export DB_PORT=5432
export DB_NAME=grcdb
export DB_USER=grcuser
export DB_PASS=grcpassword

# Flask will connect using these variables
python app.py
```

### Docker Deployment

**Docker Compose Service Name** (internal):
```bash
# From Flask container, connect to postgres service
DB_HOST=postgres  # Service name defined in docker-compose.yml
DB_PORT=5432
DB_NAME=grcdb
```

**Host Machine Connection**:
```bash
# Connect to exposed port on host machine
psql postgresql://grcuser:grcpassword@localhost:5432/grcdb

# Or via Docker
docker exec -it grc-postgres psql -U grcuser -d grcdb -c "SELECT 1;"
```

### Kubernetes Deployment

**Pod-to-Pod Connection** (internal):
```bash
# From Flask pod, connect to postgres service
DB_HOST=postgres         # Kubernetes service DNS name
DB_PORT=5432
DB_NAME=grcdb

# Or fully qualified
DB_HOST=postgres.grc-prod.svc.cluster.local
```

**Managed PostgreSQL Connection** (external):
```bash
DB_HOST=mydb.abc123.ap-south-1.rds.amazonaws.com  # or Azure/GCP endpoint
DB_PORT=5432
DB_NAME=grcdb
DB_USER=app_user
```

**External Connection** (via port-forward):
```bash
# Port forward from host
kubectl port-forward svc/postgres 5432:5432 -n grc-prod &

# Connect from host machine
psql postgresql://grcuser:grcpassword@localhost:5432/grcdb
```

**Verify from Flask Pod**:
```bash
kubectl exec -it <flask-pod> -n grc-prod -- \
  psql postgresql://grcuser:grcpassword@postgres:5432/grcdb -c "SELECT 1;"
```

## Data Models

### Environment Model

**Python Class**:
```python
class Environment(db.Model):
    __tablename__ = 'environments'
    
    id = db.Column(db.Integer, primary_key=True)
    env_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    region = db.Column(db.String(100))
    cluster = db.Column(db.String(255))
    status = db.Column(db.String(50), default='active')
    compliance_scope = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    risks = db.relationship('Risk', backref='environment', lazy=True, cascade='all, delete-orphan')
    customers = db.relationship('Customer', backref='environment', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'env_id': self.env_id,
            'name': self.name,
            'region': self.region,
            'cluster': self.cluster,
            'status': self.status,
            'compliance_scope': self.compliance_scope.split(',') if self.compliance_scope else [],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
```

**JSON Representation**:
```json
{
  "id": 1,
  "env_id": "prod-mum1",
  "name": "Production - Mumbai",
  "region": "ap-south-1",
  "cluster": "eks-prod-mum1",
  "status": "active",
  "compliance_scope": ["PCI-DSS", "ISO27001"],
  "created_at": "2026-07-13T10:00:00.000000",
  "updated_at": "2026-07-13T10:00:00.000000"
}
```

### Risk Model

**Python Class**:
```python
class Risk(db.Model):
    __tablename__ = 'risks'
    
    id = db.Column(db.Integer, primary_key=True)
    risk_id = db.Column(db.String(50), unique=True, nullable=False)
    env_id = db.Column(db.String(50), db.ForeignKey('environments.env_id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    severity = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    affected_resources = db.Column(db.Text)
    recommendation = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'risk_id': self.risk_id,
            'env_id': self.env_id,
            'title': self.title,
            'severity': self.severity,
            'description': self.description,
            'affected_resources': self.affected_resources.split(',') if self.affected_resources else [],
            'recommendation': self.recommendation,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
```

### Customer Model

**Python Class**:
```python
class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(50), unique=True, nullable=False)
    env_id = db.Column(db.String(50), db.ForeignKey('environments.env_id'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    tier = db.Column(db.String(50))
    onboarded_date = db.Column(db.Date)
    business_unit = db.Column(db.String(100))
    contact_name = db.Column(db.String(255))
    contact_email = db.Column(db.String(255))
    status = db.Column(db.String(50), default='active')
    tags = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'customer_id': self.customer_id,
            'env_id': self.env_id,
            'name': self.name,
            'tier': self.tier,
            'onboarded_date': self.onboarded_date.isoformat() if self.onboarded_date else None,
            'business_unit': self.business_unit,
            'contact_name': self.contact_name,
            'contact_email': self.contact_email,
            'status': self.status,
            'tags': self.tags.split(',') if self.tags else [],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
```

### TeamMember Model

**Python Class**:
```python
class TeamMember(db.Model):
    __tablename__ = 'team_members'
    
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255))
    department = db.Column(db.String(100))
    reports_to = db.Column(db.String(255))
    status = db.Column(db.String(50), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'member_id': self.member_id,
            'name': self.name,
            'role': self.role,
            'email': self.email,
            'department': self.department,
            'reports_to': self.reports_to,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
```

## API Reference

### Environments API

#### List Environments
```
GET /api/environments
```

**Response**:
```json
[
  {
    "id": 1,
    "env_id": "prod-mum1",
    "name": "Production - Mumbai",
    "region": "ap-south-1",
    "cluster": "eks-prod-mum1",
    "status": "active",
    "compliance_scope": ["PCI-DSS", "ISO27001"],
    "created_at": "2026-07-13T10:00:00.000000",
    "updated_at": "2026-07-13T10:00:00.000000"
  }
]
```

#### Get Environment
```
GET /api/environments/<env_id>
```

**Response**: Single environment object (see above)

#### Create Environment
```
POST /api/environments
Content-Type: application/json

{
  "env_id": "prod-mum1",
  "name": "Production - Mumbai",
  "region": "ap-south-1",
  "cluster": "eks-prod-mum1",
  "status": "active",
  "compliance_scope": ["PCI-DSS", "ISO27001"]
}
```

### Risks API

#### List Risks
```
GET /api/risks?env_id=prod-mum1&severity=high
```

**Query Parameters**:
- `env_id` (optional): Filter by environment
- `severity` (optional): Filter by severity (low, medium, high)

#### Create Risk
```
POST /api/risks
Content-Type: application/json

{
  "risk_id": "RISK-001",
  "env_id": "prod-mum1",
  "title": "Port 21/tcp (FTP) open",
  "severity": "high",
  "description": "FTP service exposed on port 21",
  "affected_resources": ["10.0.1.5", "10.0.2.10"],
  "recommendation": "Disable FTP and use SFTP instead"
}
```

#### Delete Risk
```
DELETE /api/risks/<risk_id>
```

**Response**: `{"message": "Risk deleted"}`

### Customers API

#### List Customers
```
GET /api/customers?env_id=prod-mum1
```

#### Create Customer
```
POST /api/customers
Content-Type: application/json

{
  "customer_id": "CUST-1001",
  "env_id": "prod-mum1",
  "name": "Acme Fintech Pvt Ltd",
  "tier": "enterprise",
  "business_unit": "payments",
  "contact_name": "Ravi Kumar",
  "contact_email": "ravi.kumar@acmefintech.com",
  "status": "active",
  "tags": ["pci-in-scope", "high-priority"]
}
```

#### Delete Customer
```
DELETE /api/customers/<customer_id>
```

### Team Members API

#### List Team Members
```
GET /api/team-members
```

#### Create Team Member
```
POST /api/team-members
Content-Type: application/json

{
  "member_id": "SEC-001",
  "name": "Rajesh Kumar",
  "role": "Chief Security Officer",
  "email": "rajesh.kumar@company.com",
  "department": "Security & Compliance",
  "reports_to": "Vikram Singh (CEO)",
  "status": "active"
}
```

#### Delete Team Member
```
DELETE /api/team-members/<member_id>
```

## CSV Data Import

### Bulk Data Upload

The GRC Portal supports bulk data import via CSV files for all entity types. Each CSV file must include specific mandatory fields.

### Environments CSV

**Mandatory Fields**: `env_id`, `name`  
**Optional Fields**: `region`, `cluster`, `status`, `compliance_scope`

**Example CSV** (`environments.csv`):
```csv
env_id,name,region,cluster,status,compliance_scope
prod-mum1,Production - Mumbai,ap-south-1,eks-prod-mum1,active,PCI-DSS,HIPAA
staging-mum1,Staging - Mumbai,ap-south-1,eks-staging-mum1,active,PCI-DSS
dev-mum1,Development - Mumbai,ap-south-1,minikube-dev,active,none
```

**Upload via API**:
```bash
curl -X POST http://localhost:5400/api/environments/upload-csv \
  -F "file=@environments.csv"
```

### Risks CSV

**Mandatory Fields**: `risk_id`, `env_id`, `title`, `severity`  
**Optional Fields**: `description`, `affected_resources`, `recommendation`, `mitigation_status`, `impact_rating`, `likelihood_rating`

**Example CSV** (`risks.csv`):
```csv
risk_id,env_id,title,severity,description,affected_resources,recommendation
RISK-001,prod-mum1,Port 21/tcp (FTP) open,high,FTP service exposed,10.0.1.5|10.0.2.10,Disable FTP and use SFTP
RISK-002,prod-mum1,SSL/TLS not enforced,medium,Mixed HTTP/HTTPS traffic,api-server-01|api-server-02,Enable HSTS headers
RISK-003,staging-mum1,Debug mode enabled,low,Flask debug=True in staging,staging-web-01,Set debug=False in production
```

**Upload via API**:
```bash
curl -X POST http://localhost:5400/api/risks/upload-csv \
  -F "file=@risks.csv"
```

### Customers (Vendors) CSV

**Mandatory Fields**: `customer_id`, `env_id`, `name`  
**Optional Fields**: `tier`, `onboarded_date`, `business_unit`, `contact_name`, `contact_email`, `status`, `tags`

**Example CSV** (`customers.csv`):
```csv
customer_id,env_id,name,tier,business_unit,contact_name,contact_email,status,tags
CUST-001,prod-mum1,Acme Fintech,enterprise,payments,Ravi Kumar,ravi@acme.com,active,pci-scope|high-priority
CUST-002,prod-mum1,TechVendor Inc,standard,infrastructure,John Smith,john@techvendor.com,active,monitoring
CUST-003,staging-mum1,StartupXYZ,startup,analytics,Sarah Chen,sarah@startupxyz.com,active,new-client
```

**Upload via API**:
```bash
curl -X POST http://localhost:5400/api/customers/upload-csv \
  -F "file=@customers.csv"
```

### Team Members CSV

**Mandatory Fields**: `name`, `role`  
**Optional Fields**: `email`, `department`, `reports_to`, `status`  
**Auto-Generated**: `member_id` (e.g., TM-001, TM-002) - Do not include in CSV

**Example CSV** (`team_members.csv`):
```csv
name,role,email,department,reports_to,status
Rajesh Kumar,Chief Security Officer,rajesh@company.com,Security & Compliance,CEO,active
Priya Singh,Risk Manager,priya@company.com,Security & Compliance,Rajesh Kumar,active
Vikram Patel,Compliance Analyst,vikram@company.com,Compliance,Priya Singh,active
```

**Upload via API**:
```bash
curl -X POST http://localhost:5400/api/team-members/upload-csv \
  -F "file=@team_members.csv"
```

### CSV Upload Response

**Success Response** (201 Created):
```json
{
  "message": "Successfully uploaded 3 risks",
  "created": 3,
  "failed": 0,
  "errors": []
}
```

**Error Response** (400 Bad Request):
```json
{
  "error": "Missing mandatory fields",
  "required_fields": ["risk_id", "env_id", "title", "severity"],
  "details": "Row 2: Missing field 'severity'"
}
```

### CSV Best Practices

1. **Encoding**: Use UTF-8 encoding for CSV files
2. **Delimiters**: Use comma (,) as field separator
3. **Quotes**: Wrap fields containing commas with quotes: `"New York, NY"`
4. **Dates**: Use YYYY-MM-DD format for date fields
5. **Lists**: Use pipe (|) separator for multi-value fields: `pci|hipaa|sox`
6. **Testing**: Start with small test data before bulk import
7. **Backup**: Always backup database before bulk import

### Useful SQL Queries

#### Count Risks by Severity
```sql
SELECT severity, COUNT(*) as count
FROM risks
GROUP BY severity
ORDER BY count DESC;
```

#### Find High Risks in Specific Environment
```sql
SELECT risk_id, title, affected_resources, recommendation
FROM risks
WHERE env_id = 'prod-mum1' AND severity = 'high'
ORDER BY created_at DESC;
```

#### List Customers by Tier
```sql
SELECT customer_id, name, tier, business_unit, status
FROM customers
WHERE tier = 'enterprise'
ORDER BY onboarded_date DESC;
```

#### Team Hierarchy
```sql
SELECT member_id, name, role, reports_to
FROM team_members
WHERE status = 'active'
ORDER BY reports_to, name;
```

#### Database Statistics
```sql
SELECT 
  (SELECT COUNT(*) FROM environments) as total_environments,
  (SELECT COUNT(*) FROM risks) as total_risks,
  (SELECT COUNT(*) FROM customers) as total_customers,
  (SELECT COUNT(*) FROM team_members) as total_team_members;
```

## Performance Tuning

### Index Analysis

```sql
-- Show all indexes
SELECT tablename, indexname
FROM pg_indexes
WHERE schemaname = 'public';

-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

### Query Optimization

#### Enable Query Logging
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb << 'EOF'
ALTER SYSTEM SET log_min_duration_statement = 1000;  -- Log queries > 1 second
SELECT pg_reload_conf();
EOF
```

#### Check Slow Queries
```bash
kubectl logs postgres-0 -n grc-prod | grep "duration:" | sort -t: -k2 -rn | head -10
```

### Table Maintenance

#### Analyze Table Statistics
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ANALYZE environments, risks, customers, team_members;"
```

#### Vacuum Tables
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "VACUUM ANALYZE;"
```

## Backup and Recovery

### Backup Database

#### Full Backup
```bash
kubectl exec postgres-0 -n grc-prod -- \
  pg_dump -U grcuser grcdb > grcdb-backup-$(date +%Y%m%d-%H%M%S).sql
```

#### Backup with Compression
```bash
kubectl exec postgres-0 -n grc-prod -- \
  pg_dump -U grcuser -F c grcdb > grcdb-backup-$(date +%Y%m%d-%H%M%S).dump
```

### Restore Database

#### From SQL Dump
```bash
kubectl exec -i postgres-0 -n grc-prod -- \
  psql -U grcuser grcdb < grcdb-backup-20260713-100000.sql
```

#### From Compressed Dump
```bash
kubectl exec -i postgres-0 -n grc-prod -- \
  pg_restore -U grcuser -d grcdb < grcdb-backup-20260713-100000.dump
```

### Point-in-Time Recovery (PITR)

Requires WAL archival configuration (advanced setup).

```sql
-- Restore to specific timestamp
SELECT pg_wal_replay_pause();
-- ... wait for recovery ...
SELECT pg_wal_replay_resume();
```

## Disaster Recovery

### Total Database Loss Scenario

1. **Delete StatefulSet** (keeping PVC):
```bash
kubectl delete statefulset postgres -n grc-prod
```

2. **Create new StatefulSet** (references same PVC):
```bash
kubectl apply -f postgres-statefulset.yaml -n grc-prod
```

3. **Verify data recovered**:
```bash
kubectl logs postgres-0 -n grc-prod | tail -20
```

### Lost Credentials Scenario

1. **Create new password**:
```bash
NEW_PASS=$(openssl rand -base64 32)
```

2. **Update in PostgreSQL**:
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER USER grcuser WITH PASSWORD '$NEW_PASS';"
```

3. **Update Kubernetes secret**:
```bash
kubectl create secret generic grc-portal-db \
  --from-literal=username=grcuser \
  --from-literal=password="$NEW_PASS" \
  --dry-run=client -o yaml | kubectl apply -f - -n grc-prod
```

4. **Restart application**:
```bash
kubectl rollout restart deployment/grc-portal -n grc-prod
```

## Troubleshooting

### Connection Issues

#### "Could not connect to database" Error

**Symptoms**: Flask pod logs show database connection errors

**Troubleshooting Steps**:

1. **Verify environment variables**:
```bash
# Standalone
env | grep DB_

# Docker
docker exec grc-portal env | grep DB_

# Kubernetes
kubectl exec -it <pod> -n grc-prod -- env | grep DB_
```

2. **Test database connectivity directly**:
```bash
# Standalone/Docker
psql postgresql://$DB_USER:$DB_PASS@$DB_HOST:$DB_PORT/$DB_NAME -c "SELECT 1;"

# Kubernetes
kubectl run -it --rm psql-test \
  --image=postgres:16-alpine \
  --restart=Never \
  -- psql postgresql://grcuser:grcpassword@postgres:5432/grcdb -c "SELECT 1;"
```

3. **Check database status**:
```bash
# Kubernetes
kubectl get pod postgres-0 -n grc-prod
kubectl logs postgres-0 -n grc-prod | tail -20
```

4. **Verify credentials are correct**:
```bash
# Kubernetes
kubectl get secret grc-portal-db -n grc-prod -o jsonpath='{.data.password}' | base64 -d
```

### CSV Upload Failures

#### "Invalid CSV Format" Error

**Troubleshooting**:
1. Check CSV header matches required fields
2. Verify field values are properly quoted
3. Check for correct delimiter (comma, not tab or semicolon)
4. Validate encoding is UTF-8

**Debug**:
```bash
# Check first 5 lines of CSV
head -5 your-file.csv

# Verify delimiter
file your-file.csv

# Check for special characters
hexdump -C your-file.csv | head -20
```

#### "Foreign Key Constraint Failed" Error

**Symptoms**: CSV upload fails with foreign key error

**Causes**:
- `env_id` in risks or customers doesn't exist in environments table
- `reports_to` value in team members doesn't match an existing name

**Solution**:
1. Import environments first, then risks and customers
2. Verify env_id values exist: 
```sql
SELECT env_id FROM environments;
```

### Query Performance Issues

#### Slow Query Diagnosis

```bash
# Enable query logging (queries > 1 second)
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER SYSTEM SET log_min_duration_statement = 1000; SELECT pg_reload_conf();"

# Check slow logs
kubectl logs postgres-0 -n grc-prod | grep "duration:"

# Disable after debugging
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "ALTER SYSTEM SET log_min_duration_statement = -1; SELECT pg_reload_conf();"
```

#### Identify Missing Indexes

```bash
# Query to find potentially missing indexes
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(relname) DESC;
```

### Backup and Recovery Issues

#### "pg_dump: server version mismatch" Error

**Solution**: Use matching PostgreSQL client version
```bash
# Find PostgreSQL version
kubectl exec postgres-0 -n grc-prod -- postgres --version

# Use Docker image with matching version for backup
docker run --rm -v /path/to/backups:/backups postgres:16-alpine \
  pg_dump -h <host> -U grcuser grcdb > backup.sql
```

#### Restore Fails with "Database is being accessed"

**Solution**: Terminate other connections
```bash
kubectl exec postgres-0 -n grc-prod -- psql -U grcuser -d grcdb \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'grcdb' AND pid <> pg_backend_pid();"

# Then restore
kubectl exec -i postgres-0 -n grc-prod -- \
  psql -U grcuser grcdb < backup.sql
```

### Data Integrity Issues

#### Orphaned Foreign Key Records

**Find orphaned risks**:
```sql
SELECT r.* FROM risks r 
WHERE r.env_id NOT IN (SELECT env_id FROM environments);
```

**Clean up orphaned records**:
```sql
DELETE FROM risks WHERE env_id NOT IN (SELECT env_id FROM environments);
DELETE FROM customers WHERE env_id NOT IN (SELECT env_id FROM environments);
```

#### Duplicate Records

**Find duplicates**:
```sql
SELECT env_id, COUNT(*) FROM environments GROUP BY env_id HAVING COUNT(*) > 1;
SELECT customer_id, COUNT(*) FROM customers GROUP BY customer_id HAVING COUNT(*) > 1;
```

**Remove duplicates** (keep oldest):
```sql
DELETE FROM environments WHERE id NOT IN 
  (SELECT MIN(id) FROM environments GROUP BY env_id);
```

## References

- [PostgreSQL 16 Documentation](https://www.postgresql.org/docs/16/)
- [SQLAlchemy ORM Reference](https://docs.sqlalchemy.org/en/20/)
- [psycopg2 Documentation](https://www.psycopg.org/psycopg2/docs/)
