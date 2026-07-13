from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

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
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
