import os
import time
from flask import Flask, jsonify, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from models import db, Environment, Risk, Customer, TeamMember

# Create Flask app
app = Flask(__name__)

# ── Database configuration ────────────────────────────────────────────────────
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = os.environ.get('DB_PORT', 5432)
DB_NAME = os.environ.get('DB_NAME', 'grcdb')
DB_USER = os.environ.get('DB_USER', 'grcuser')
DB_PASS = os.environ.get('DB_PASS', 'grcpassword')

app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')

db.init_app(app)

# ── Database initialization helper ────────────────────────────────────────────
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

# ── Health check endpoint ─────────────────────────────────────────────────────
@app.route('/health', methods=['GET'])
def health():
    try:
        # Try a simple database query
        db.session.execute(db.text('SELECT 1'))
        db.session.close()
        return jsonify({'status': 'healthy', 'database': 'connected'}), 200
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'database': 'disconnected', 'error': str(e)[:100]}), 503

# ── Environments API ──────────────────────────────────────────────────────────
@app.route('/api/environments', methods=['GET'])
def get_environments():
    """Get all environments."""
    envs = Environment.query.all()
    return jsonify([e.to_dict() for e in envs]), 200

@app.route('/api/environments/<env_id>', methods=['GET'])
def get_environment(env_id):
    """Get a specific environment by env_id."""
    env = Environment.query.filter_by(env_id=env_id).first()
    if not env:
        return jsonify({'error': 'Environment not found'}), 404
    return jsonify(env.to_dict()), 200

@app.route('/api/environments', methods=['POST'])
def create_environment():
    """Create a new environment."""
    data = request.json
    try:
        env = Environment(
            env_id=data['env_id'],
            name=data['name'],
            region=data.get('region'),
            cluster=data.get('cluster'),
            status=data.get('status', 'active'),
            compliance_scope=','.join(data.get('compliance_scope', []))
        )
        db.session.add(env)
        db.session.commit()
        return jsonify(env.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# ── Risks API ─────────────────────────────────────────────────────────────────
@app.route('/api/risks', methods=['GET'])
def get_risks():
    """Get all risks, optionally filtered by env_id."""
    env_id = request.args.get('env_id')
    severity = request.args.get('severity')
    
    query = Risk.query
    if env_id:
        query = query.filter_by(env_id=env_id)
    if severity:
        query = query.filter_by(severity=severity)
    
    risks = query.all()
    return jsonify([r.to_dict() for r in risks]), 200

@app.route('/api/risks/<risk_id>', methods=['GET'])
def get_risk(risk_id):
    """Get a specific risk by risk_id."""
    risk = Risk.query.filter_by(risk_id=risk_id).first()
    if not risk:
        return jsonify({'error': 'Risk not found'}), 404
    return jsonify(risk.to_dict()), 200

@app.route('/api/risks', methods=['POST'])
def create_risk():
    """Create a new risk."""
    data = request.json
    try:
        env = Environment.query.filter_by(env_id=data['env_id']).first()
        if not env:
            return jsonify({'error': 'Environment not found'}), 404
        
        risk = Risk(
            risk_id=data['risk_id'],
            env_id=data['env_id'],
            title=data['title'],
            severity=data['severity'],
            description=data.get('description'),
            affected_resources=','.join(data.get('affected_resources', [])),
            recommendation=data.get('recommendation')
        )
        db.session.add(risk)
        db.session.commit()
        return jsonify(risk.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@app.route('/api/risks/<risk_id>', methods=['DELETE'])
def delete_risk(risk_id):
    """Delete a risk."""
    risk = Risk.query.filter_by(risk_id=risk_id).first()
    if not risk:
        return jsonify({'error': 'Risk not found'}), 404
    db.session.delete(risk)
    db.session.commit()
    return jsonify({'message': 'Risk deleted'}), 200

# ── Customers API ─────────────────────────────────────────────────────────────
@app.route('/api/customers', methods=['GET'])
def get_customers():
    """Get all customers, optionally filtered by env_id."""
    env_id = request.args.get('env_id')
    
    query = Customer.query
    if env_id:
        query = query.filter_by(env_id=env_id)
    
    customers = query.all()
    return jsonify([c.to_dict() for c in customers]), 200

@app.route('/api/customers/<customer_id>', methods=['GET'])
def get_customer(customer_id):
    """Get a specific customer by customer_id."""
    customer = Customer.query.filter_by(customer_id=customer_id).first()
    if not customer:
        return jsonify({'error': 'Customer not found'}), 404
    return jsonify(customer.to_dict()), 200

@app.route('/api/customers', methods=['POST'])
def create_customer():
    """Create a new customer."""
    data = request.json
    try:
        env = Environment.query.filter_by(env_id=data['env_id']).first()
        if not env:
            return jsonify({'error': 'Environment not found'}), 404
        
        customer = Customer(
            customer_id=data['customer_id'],
            env_id=data['env_id'],
            name=data['name'],
            tier=data.get('tier'),
            onboarded_date=data.get('onboarded_date'),
            business_unit=data.get('business_unit'),
            contact_name=data.get('contact_name'),
            contact_email=data.get('contact_email'),
            status=data.get('status', 'active'),
            tags=','.join(data.get('tags', []))
        )
        db.session.add(customer)
        db.session.commit()
        return jsonify(customer.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@app.route('/api/customers/<customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    """Delete a customer."""
    customer = Customer.query.filter_by(customer_id=customer_id).first()
    if not customer:
        return jsonify({'error': 'Customer not found'}), 404
    db.session.delete(customer)
    db.session.commit()
    return jsonify({'message': 'Customer deleted'}), 200

# ── Dashboard summary API ─────────────────────────────────────────────────────
@app.route('/api/dashboard/summary', methods=['GET'])
def dashboard_summary():
    """Get overall dashboard summary."""
    total_envs = Environment.query.count()
    total_risks = Risk.query.count()
    total_customers = Customer.query.count()
    high_risks = Risk.query.filter_by(severity='high').count()
    
    risk_by_severity = db.session.query(Risk.severity, db.func.count(Risk.id)).group_by(Risk.severity).all()
    
    return jsonify({
        'total_environments': total_envs,
        'total_risks': total_risks,
        'total_customers': total_customers,
        'high_risks': high_risks,
        'risks_by_severity': {severity: count for severity, count in risk_by_severity},
    }), 200

# ── Team Members API ──────────────────────────────────────────────────────────
@app.route('/api/team-members', methods=['GET'])
def get_team_members():
    """Get all team members."""
    members = TeamMember.query.all()
    return jsonify([m.to_dict() for m in members]), 200

@app.route('/api/team-members/<member_id>', methods=['GET'])
def get_team_member(member_id):
    """Get a specific team member by member_id."""
    member = TeamMember.query.filter_by(member_id=member_id).first()
    if not member:
        return jsonify({'error': 'Team member not found'}), 404
    return jsonify(member.to_dict()), 200

@app.route('/api/team-members', methods=['POST'])
def create_team_member():
    """Create a new team member."""
    data = request.json
    try:
        member = TeamMember(
            member_id=data['member_id'],
            name=data['name'],
            role=data['role'],
            email=data.get('email'),
            department=data.get('department'),
            reports_to=data.get('reports_to'),
            status=data.get('status', 'active')
        )
        db.session.add(member)
        db.session.commit()
        return jsonify(member.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@app.route('/api/team-members/<member_id>', methods=['DELETE'])
def delete_team_member(member_id):
    """Delete a team member."""
    member = TeamMember.query.filter_by(member_id=member_id).first()
    if not member:
        return jsonify({'error': 'Team member not found'}), 404
    db.session.delete(member)
    db.session.commit()
    return jsonify({'message': 'Team member deleted'}), 200

# ── Security Team API (for backward compatibility, uses team-members table) ────
@app.route('/api/security-team', methods=['GET'])
def get_security_team():
    """Get security team members (alias for team-members)."""
    members = TeamMember.query.all()
    return jsonify([m.to_dict() for m in members]), 200

# ── Organization Hierarchy API ─────────────────────────────────────────────────
@app.route('/api/organization-hierarchy', methods=['GET'])
def get_organization_hierarchy():
    """Get organization hierarchy."""
    # Mock organization hierarchy data
    hierarchy = {
        'Chief Executive Officer': {
            'Name': 'Vikram Singh',
            'Email': 'vikram.singh@company.com',
            'Chief Financial Officer': {
                'Name': 'Ananya Verma',
                'Email': 'ananya.verma@company.com',
                'Finance Manager': {
                    'Name': 'Rohit Gupta',
                    'Email': 'rohit.gupta@company.com'
                }
            },
            'Chief Security Officer': {
                'Name': 'Rajesh Kumar',
                'Email': 'rajesh.kumar@company.com',
                'Security Manager': {
                    'Name': 'Priya Sharma',
                    'Email': 'priya.sharma@company.com'
                },
                'Compliance Officer': {
                    'Name': 'Aditya Patel',
                    'Email': 'aditya.patel@company.com'
                }
            },
            'Chief Technology Officer': {
                'Name': 'Arjun Mehta',
                'Email': 'arjun.mehta@company.com',
                'Infrastructure Lead': {
                    'Name': 'Neha Singh',
                    'Email': 'neha.singh@company.com'
                },
                'DevOps Manager': {
                    'Name': 'Karthik Nair',
                    'Email': 'karthik.nair@company.com'
                }
            }
        }
    }
    return jsonify(hierarchy), 200

# ── Org Chart API ──────────────────────────────────────────────────────────────
@app.route('/api/org-chart', methods=['GET'])
def get_org_chart():
    """Get organization chart for security team."""
    # Mock org chart data with hierarchical structure
    org_chart = {
        'ceo': {
            'name': 'Vikram Singh',
            'role': 'Chief Executive Officer',
            'email': 'vikram.singh@company.com'
        },
        'directReports': [
            {
                'person': {
                    'name': 'Rajesh Kumar',
                    'role': 'Chief Security Officer',
                    'email': 'rajesh.kumar@company.com'
                },
                'children': [
                    {
                        'person': {
                            'name': 'Priya Sharma',
                            'role': 'Security Manager',
                            'email': 'priya.sharma@company.com'
                        },
                        'children': []
                    },
                    {
                        'person': {
                            'name': 'Aditya Patel',
                            'role': 'Compliance Officer',
                            'email': 'aditya.patel@company.com'
                        },
                        'children': []
                    },
                    {
                        'person': {
                            'name': 'Sanjana Desai',
                            'role': 'Security Architect',
                            'email': 'sanjana.desai@company.com'
                        },
                        'children': []
                    }
                ]
            },
            {
                'person': {
                    'name': 'Ananya Verma',
                    'role': 'Chief Financial Officer',
                    'email': 'ananya.verma@company.com'
                },
                'children': []
            },
            {
                'person': {
                    'name': 'Arjun Mehta',
                    'role': 'Chief Technology Officer',
                    'email': 'arjun.mehta@company.com'
                },
                'children': [
                    {
                        'person': {
                            'name': 'Neha Singh',
                            'role': 'Infrastructure Lead',
                            'email': 'neha.singh@company.com'
                        },
                        'children': []
                    },
                    {
                        'person': {
                            'name': 'Karthik Nair',
                            'role': 'DevOps Manager',
                            'email': 'karthik.nair@company.com'
                        },
                        'children': []
                    }
                ]
            }
        ]
    }
    return jsonify(org_chart), 200

# ── Static frontend (serves index.html) ────────────────────────────────────────
from flask import send_from_directory

@app.route('/', methods=['GET'])
def index():
    """Serve the frontend index.html."""
    return send_from_directory(app.static_folder, 'index.html')

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Try to initialize database with retries
    init_db_with_retry()
    
    debug = os.environ.get('FLASK_ENV', 'development') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=5400)
