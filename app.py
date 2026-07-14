import os
import time
import csv
import io
import yaml
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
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

# Track initialization to avoid duplicate runs
_db_initialized = False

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

# ── Seed data loading from YAML files ─────────────────────────────────────────
def load_seed_data():
    """Load initial seed data from YAML files, skipping existing records."""
    try:
        print("✓ Starting seed data load...")
        loaded_count = 0
        skipped_count = 0
        
        data_dir = os.path.join(os.path.dirname(__file__), 'data')
        
        # Load environments first
        env_file = os.path.join(data_dir, 'environments.yaml')
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                env_data = yaml.safe_load(f) or {}
                for env in env_data.get('environments', []):
                    try:
                        existing = Environment.query.filter_by(env_id=env['env_id']).first()
                        if not existing:
                            new_env = Environment(
                                env_id=env.get('env_id'),
                                name=env.get('name'),
                                region=env.get('region'),
                                cluster=env.get('cluster'),
                                status=env.get('status', 'active'),
                                compliance_scope=','.join(env.get('compliance_scope', []))
                            )
                            db.session.add(new_env)
                            loaded_count += 1
                            print(f"  ✓ Loaded environment: {env.get('env_id')}")
                        else:
                            skipped_count += 1
                    except Exception as e:
                        print(f"  ✗ Error loading environment {env.get('env_id')}: {str(e)[:50]}")
        
        # Load customers for each environment
        customers_dir = os.path.join(data_dir, 'customers')
        if os.path.exists(customers_dir):
            for env_file in os.listdir(customers_dir):
                if env_file.endswith('.yaml'):
                    env_id = env_file.replace('.yaml', '')
                    with open(os.path.join(customers_dir, env_file), 'r') as f:
                        customer_data = yaml.safe_load(f) or {}
                        for customer in customer_data.get('customers', []):
                            try:
                                existing = Customer.query.filter_by(customer_id=customer['customer_id']).first()
                                if not existing:
                                    new_customer = Customer(
                                        customer_id=customer.get('customer_id'),
                                        env_id=env_id,
                                        name=customer.get('name'),
                                        tier=customer.get('tier'),
                                        onboarded_date=customer.get('onboarded_date'),
                                        business_unit=customer.get('business_unit'),
                                        contact_name=customer.get('contact_name'),
                                        contact_email=customer.get('contact_email'),
                                        status=customer.get('status', 'active'),
                                        tags=','.join(customer.get('tags', []))
                                    )
                                    db.session.add(new_customer)
                                    loaded_count += 1
                                    print(f"  ✓ Loaded vendor: {customer.get('customer_id')}")
                                else:
                                    skipped_count += 1
                            except Exception as e:
                                print(f"  ✗ Error loading vendor {customer.get('customer_id')}: {str(e)[:50]}")
        
        # COMMIT CUSTOMERS & ENVIRONMENTS FIRST before attempting risks
        if loaded_count > 0:
            db.session.commit()
            print(f"✓ Committed {loaded_count} records (environments + vendors)")
        
        # Load risks for each environment (errors won't affect committed data)
        risks_dir = os.path.join(data_dir, 'risks')
        risk_loaded = 0
        if os.path.exists(risks_dir):
            for risk_file in os.listdir(risks_dir):
                if risk_file.endswith('.yaml'):
                    env_id = risk_file.replace('.yaml', '')
                    with open(os.path.join(risks_dir, risk_file), 'r') as f:
                        risk_data = yaml.safe_load(f) or {}
                        for risk in risk_data.get('risks', []):
                            try:
                                existing = Risk.query.filter_by(risk_id=risk.get('id')).first()
                                if not existing:
                                    new_risk = Risk(
                                        risk_id=risk.get('id'),
                                        env_id=env_id,
                                        title=risk.get('title'),
                                        severity=risk.get('severity'),
                                        description=risk.get('description'),
                                        affected_resources=','.join(risk.get('affected_resources', [])),
                                        recommendation=risk.get('recommendation')
                                    )
                                    db.session.add(new_risk)
                                    risk_loaded += 1
                                    print(f"  ✓ Loaded risk: {risk.get('id')}")
                            except Exception as e:
                                print(f"  ✗ Error loading risk {risk.get('id')}: {str(e)[:50]}")
                                db.session.rollback()  # Rollback failed transaction
        
        if risk_loaded > 0:
            db.session.commit()
            print(f"✓ Committed {risk_loaded} risks")
        
        final_count = loaded_count + risk_loaded
        if final_count > 0:
            print(f"✓ Seed data loaded: {final_count} new records total")
        else:
            print(f"✓ Seed data already present: {skipped_count} records")
        return True
    except Exception as e:
        print(f"✗ Error loading seed data: {str(e)[:100]}")
        db.session.rollback()
        return False

# ── Initialization on app startup ─────────────────────────────────────────────
@app.before_request
def initialize_app():
    """Initialize database and load seed data on first request."""
    global _db_initialized
    if not _db_initialized:
        init_db_with_retry()
        load_seed_data()
        _db_initialized = True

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
        # Handle compliance_scope as either string or list
        scope_value = data.get('compliance_scope', [])
        if isinstance(scope_value, str):
            compliance_scope = scope_value
        else:
            compliance_scope = ','.join(scope_value) if scope_value else ''
        
        env = Environment(
            env_id=data['env_id'],
            name=data['name'],
            region=data.get('region'),
            cluster=data.get('cluster'),
            status=data.get('status', 'active'),
            compliance_scope=compliance_scope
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
        
        # Parse dates if provided
        risk_identified_date = None
        risk_mitigated_date = None
        
        if data.get('risk_identified_date'):
            try:
                risk_identified_date = datetime.strptime(data['risk_identified_date'], '%Y-%m-%d').date()
            except:
                pass
        
        if data.get('risk_mitigated_date'):
            try:
                risk_mitigated_date = datetime.strptime(data['risk_mitigated_date'], '%Y-%m-%d').date()
            except:
                pass
        
        risk = Risk(
            risk_id=data['risk_id'],
            env_id=data['env_id'],
            title=data['title'],
            severity=data['severity'],
            description=data.get('description'),
            affected_resources=','.join(data.get('affected_resources', [])) if isinstance(data.get('affected_resources'), list) else data.get('affected_resources'),
            recommendation=data.get('recommendation'),
            risk_source=data.get('risk_source'),
            risk_to=data.get('risk_to'),
            risk_category=data.get('risk_category'),
            service_application=data.get('service_application'),
            organization_unit=data.get('organization_unit'),
            impact_rating=data.get('impact_rating'),
            likelihood_rating=data.get('likelihood_rating'),
            inherent_rating=data.get('inherent_rating'),
            risk_owner=data.get('risk_owner'),
            treatment_mitigation_plan=data.get('treatment_mitigation_plan'),
            treatment_owner=data.get('treatment_owner'),
            risk_mitigation_strategy=data.get('risk_mitigation_strategy'),
            risk_identified_date=risk_identified_date,
            risk_mitigated_date=risk_mitigated_date,
            mitigation_status=data.get('mitigation_status'),
            residual_risk=data.get('residual_risk'),
            jira_ticket=data.get('jira_ticket')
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
        # Auto-generate member_id if not provided
        member_id = data.get('member_id')
        if not member_id:
            # Generate member_id as TM-XXX where XXX is auto-incremented
            last_member = TeamMember.query.order_by(TeamMember.member_id.desc()).first()
            if last_member and last_member.member_id.startswith('TM-'):
                try:
                    last_num = int(last_member.member_id.split('-')[1])
                    member_id = f'TM-{last_num + 1:03d}'
                except (IndexError, ValueError):
                    member_id = 'TM-001'
            else:
                member_id = 'TM-001'
        
        member = TeamMember(
            member_id=member_id,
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

# ── CSV Upload APIs ────────────────────────────────────────────────────────────

def validate_csv_file(file_content, expected_fields, mandatory_fields=None):
    """Validate CSV content has required fields.
    
    Args:
        file_content: CSV file content as string
        expected_fields: List of all expected field names
        mandatory_fields: List of fields that must be present (if None, uses expected_fields)
    """
    try:
        reader = csv.DictReader(io.StringIO(file_content))
        
        if not reader.fieldnames:
            return False, "CSV file is empty or has no headers"
        
        # Normalize header names
        csv_headers = [f.lower().strip() for f in reader.fieldnames]
        
        # If mandatory fields not specified, use expected fields
        if mandatory_fields is None:
            mandatory_fields = expected_fields
        
        # Check if all mandatory fields exist in CSV (case-insensitive)
        missing_fields = []
        for mandatory in mandatory_fields:
            if mandatory.lower() not in csv_headers:
                missing_fields.append(mandatory)
        
        if missing_fields:
            return False, f"CSV is missing mandatory fields: {', '.join(missing_fields)}"
        
        # Check if at least one expected field exists
        found_fields = [f for f in reader.fieldnames if f.lower().strip() in [e.lower() for e in expected_fields]]
        if not found_fields:
            return False, f"CSV must contain at least one of these fields: {', '.join(expected_fields)}"
        
        return True, found_fields
    except Exception as e:
        return False, f"Error reading CSV: {str(e)}"

def parse_date(date_str):
    """Parse date string to date object."""
    if not date_str or not date_str.strip():
        return None
    
    formats = ['%Y-%m-%d', '%Y/%m/%d', '%d-%m-%Y', '%d/%m/%Y', '%m-%d-%Y', '%m/%d/%Y']
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except:
            continue
    return None

@app.route('/api/risks/upload-csv', methods=['POST'])
def upload_risks_csv():
    """Upload risks from CSV file."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'File must be CSV format'}), 400
        
        # Read file content into memory
        try:
            file_content = file.read().decode('utf-8')
        except:
            return jsonify({'error': 'Invalid file encoding. Use UTF-8.'}), 400
        
        # Expected fields for risks
        expected_fields = ['risk_id', 'env_id', 'title', 'severity', 'description', 
                          'affected_resources', 'recommendation', 'risk_source', 'risk_to',
                          'risk_category', 'service_application', 'organization_unit',
                          'impact_rating', 'likelihood_rating', 'inherent_rating', 'risk_owner',
                          'treatment_mitigation_plan', 'treatment_owner', 'risk_mitigation_strategy',
                          'risk_identified_date', 'risk_mitigated_date', 'mitigation_status',
                          'residual_risk', 'jira_ticket']
        
        # Mandatory fields that must be in CSV header
        mandatory_fields = ['risk_id', 'env_id', 'title']
        
        # Validate CSV - check for mandatory fields
        is_valid, msg = validate_csv_file(file_content, expected_fields, mandatory_fields)
        if not is_valid:
            return jsonify({'error': msg}), 400
        
        # Parse CSV
        reader = csv.DictReader(io.StringIO(file_content))
        
        inserted = 0
        skipped = 0
        errors = []
        
        for row_idx, row in enumerate(reader, start=2):
            try:
                # Skip empty rows
                if not any(row.values()):
                    continue
                
                # Extract relevant fields (case-insensitive)
                risk_data = {}
                for field in expected_fields:
                    for csv_field in row.keys():
                        if csv_field.lower().strip() == field.lower():
                            risk_data[field] = row[csv_field]
                            break
                
                # Validate required fields
                if not risk_data.get('risk_id') or not risk_data.get('env_id') or not risk_data.get('title'):
                    errors.append(f"Row {row_idx}: Missing required fields (risk_id, env_id, title)")
                    skipped += 1
                    continue
                
                # Verify environment exists
                env = Environment.query.filter_by(env_id=risk_data['env_id']).first()
                if not env:
                    errors.append(f"Row {row_idx}: Environment '{risk_data['env_id']}' not found")
                    skipped += 1
                    continue
                
                # Check if risk already exists
                existing = Risk.query.filter_by(risk_id=risk_data['risk_id']).first()
                if existing:
                    errors.append(f"Row {row_idx}: Risk '{risk_data['risk_id']}' already exists")
                    skipped += 1
                    continue
                
                # Parse dates
                risk_identified_date = parse_date(risk_data.get('risk_identified_date', ''))
                risk_mitigated_date = parse_date(risk_data.get('risk_mitigated_date', ''))
                
                # Create risk object
                risk = Risk(
                    risk_id=risk_data['risk_id'],
                    env_id=risk_data['env_id'],
                    title=risk_data['title'],
                    severity=risk_data.get('severity', 'medium'),
                    description=risk_data.get('description'),
                    affected_resources=risk_data.get('service_application') or risk_data.get('affected_resources'),
                    recommendation=risk_data.get('recommendation'),
                    risk_source=risk_data.get('risk_source'),
                    risk_to=risk_data.get('risk_to'),
                    risk_category=risk_data.get('risk_category'),
                    service_application=risk_data.get('service_application'),
                    organization_unit=risk_data.get('organization_unit'),
                    impact_rating=risk_data.get('impact_rating'),
                    likelihood_rating=risk_data.get('likelihood_rating'),
                    inherent_rating=risk_data.get('inherent_rating'),
                    risk_owner=risk_data.get('risk_owner'),
                    treatment_mitigation_plan=risk_data.get('treatment_mitigation_plan'),
                    treatment_owner=risk_data.get('treatment_owner'),
                    risk_mitigation_strategy=risk_data.get('risk_mitigation_strategy'),
                    risk_identified_date=risk_identified_date,
                    risk_mitigated_date=risk_mitigated_date,
                    mitigation_status=risk_data.get('mitigation_status'),
                    residual_risk=risk_data.get('residual_risk'),
                    jira_ticket=risk_data.get('jira_ticket')
                )
                
                db.session.add(risk)
                db.session.commit()
                inserted += 1
            except Exception as e:
                db.session.rollback()
                errors.append(f"Row {row_idx}: {str(e)[:100]}")
                skipped += 1
        
        return jsonify({
            'message': 'CSV upload completed',
            'inserted': inserted,
            'skipped': skipped,
            'errors': errors[:10]  # Return first 10 errors
        }), 200
    except Exception as e:
        return jsonify({'error': f"Upload failed: {str(e)[:100]}"}), 400

@app.route('/api/customers/upload-csv', methods=['POST'])
def upload_vendors_csv():
    """Upload vendors (customers) from CSV file."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'File must be CSV format'}), 400
        
        # Read file content into memory
        try:
            file_content = file.read().decode('utf-8')
        except:
            return jsonify({'error': 'Invalid file encoding. Use UTF-8.'}), 400
        
        # Expected fields for vendors/customers
        expected_fields = ['customer_id', 'env_id', 'name', 'tier', 'onboarded_date',
                          'business_unit', 'contact_name', 'contact_email', 'status', 'tags']
        
        # Mandatory fields that must be in CSV header
        mandatory_fields = ['customer_id', 'env_id', 'name']
        
        # Validate CSV - check for mandatory fields
        is_valid, msg = validate_csv_file(file_content, expected_fields, mandatory_fields)
        if not is_valid:
            return jsonify({'error': msg}), 400
        
        # Parse CSV
        reader = csv.DictReader(io.StringIO(file_content))
        
        inserted = 0
        skipped = 0
        errors = []
        
        for row_idx, row in enumerate(reader, start=2):
            try:
                # Skip empty rows
                if not any(row.values()):
                    continue
                
                # Extract relevant fields (case-insensitive)
                vendor_data = {}
                for field in expected_fields:
                    for csv_field in row.keys():
                        if csv_field.lower().strip() == field.lower():
                            vendor_data[field] = row[csv_field]
                            break
                
                # Validate required fields
                if not vendor_data.get('customer_id') or not vendor_data.get('env_id') or not vendor_data.get('name'):
                    errors.append(f"Row {row_idx}: Missing required fields (customer_id, env_id, name)")
                    skipped += 1
                    continue
                
                # Verify environment exists
                env = Environment.query.filter_by(env_id=vendor_data['env_id']).first()
                if not env:
                    errors.append(f"Row {row_idx}: Environment '{vendor_data['env_id']}' not found")
                    skipped += 1
                    continue
                
                # Check if vendor already exists
                existing = Customer.query.filter_by(customer_id=vendor_data['customer_id']).first()
                if existing:
                    errors.append(f"Row {row_idx}: Vendor '{vendor_data['customer_id']}' already exists")
                    skipped += 1
                    continue
                
                # Parse date
                onboarded_date = parse_date(vendor_data.get('onboarded_date', ''))
                
                # Create vendor object
                vendor = Customer(
                    customer_id=vendor_data['customer_id'],
                    env_id=vendor_data['env_id'],
                    name=vendor_data['name'],
                    tier=vendor_data.get('tier'),
                    onboarded_date=onboarded_date,
                    business_unit=vendor_data.get('business_unit'),
                    contact_name=vendor_data.get('contact_name'),
                    contact_email=vendor_data.get('contact_email'),
                    status=vendor_data.get('status', 'active'),
                    tags=vendor_data.get('tags')
                )
                
                db.session.add(vendor)
                db.session.commit()
                inserted += 1
            except Exception as e:
                db.session.rollback()
                errors.append(f"Row {row_idx}: {str(e)[:100]}")
                skipped += 1
        
        return jsonify({
            'message': 'CSV upload completed',
            'inserted': inserted,
            'skipped': skipped,
            'errors': errors[:10]  # Return first 10 errors
        }), 200
    except Exception as e:
        return jsonify({'error': f"Upload failed: {str(e)[:100]}"}), 400

@app.route('/api/team-members/upload-csv', methods=['POST'])
def upload_members_csv():
    """Upload team members from CSV file."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'File must be CSV format'}), 400
        
        # Read file content into memory
        try:
            file_content = file.read().decode('utf-8')
        except:
            return jsonify({'error': 'Invalid file encoding. Use UTF-8.'}), 400
        
        # Expected fields for team members
        expected_fields = ['member_id', 'name', 'role', 'email', 'department', 'reports_to', 'status']
        
        # Mandatory fields that must be in CSV header (member_id is optional and auto-generated)
        mandatory_fields = ['name', 'role']
        
        # Validate CSV - check for mandatory fields
        is_valid, msg = validate_csv_file(file_content, expected_fields, mandatory_fields)
        if not is_valid:
            return jsonify({'error': msg}), 400
        
        # Parse CSV
        reader = csv.DictReader(io.StringIO(file_content))
        
        inserted = 0
        skipped = 0
        errors = []
        
        for row_idx, row in enumerate(reader, start=2):
            try:
                # Skip empty rows
                if not any(row.values()):
                    continue
                
                # Extract relevant fields (case-insensitive)
                member_data = {}
                for field in expected_fields:
                    for csv_field in row.keys():
                        if csv_field.lower().strip() == field.lower():
                            member_data[field] = row[csv_field]
                            break
                
                # Validate required fields (member_id is optional and auto-generated)
                if not member_data.get('name') or not member_data.get('role'):
                    errors.append(f"Row {row_idx}: Missing required fields (name, role)")
                    skipped += 1
                    continue
                
                # Check if member already exists (only if member_id is provided)
                if member_data.get('member_id'):
                    existing = TeamMember.query.filter_by(member_id=member_data['member_id']).first()
                    if existing:
                        errors.append(f"Row {row_idx}: Member '{member_data['member_id']}' already exists")
                        skipped += 1
                        continue
                else:
                    # Auto-generate member_id if not provided
                    last_member = TeamMember.query.order_by(TeamMember.member_id.desc()).first()
                    if last_member and last_member.member_id.startswith('TM-'):
                        try:
                            last_num = int(last_member.member_id.split('-')[1])
                            member_data['member_id'] = f'TM-{last_num + 1:03d}'
                        except (IndexError, ValueError):
                            member_data['member_id'] = 'TM-001'
                    else:
                        member_data['member_id'] = 'TM-001'
                
                # Create member object
                member = TeamMember(
                    member_id=member_data['member_id'],
                    name=member_data['name'],
                    role=member_data['role'],
                    email=member_data.get('email'),
                    department=member_data.get('department'),
                    reports_to=member_data.get('reports_to'),
                    status=member_data.get('status', 'active')
                )
                
                db.session.add(member)
                db.session.commit()
                inserted += 1
            except Exception as e:
                db.session.rollback()
                errors.append(f"Row {row_idx}: {str(e)[:100]}")
                skipped += 1
        
        return jsonify({
            'message': 'CSV upload completed',
            'inserted': inserted,
            'skipped': skipped,
            'errors': errors[:10]  # Return first 10 errors
        }), 200
    except Exception as e:
        return jsonify({'error': f"Upload failed: {str(e)[:100]}"}), 400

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
    """Get organization chart for security team - dynamically built from team members."""
    try:
        # Get all team members
        members = TeamMember.query.all()
        
        if not members:
            return jsonify({'status': 'empty', 'message': 'No team members found'}), 200
        
        # Build a lookup map for members by name
        member_map = {}
        for member in members:
            member_map[member.name] = {
                'id': member.id,
                'member_id': member.member_id,
                'name': member.name,
                'role': member.role,
                'email': member.email or '',
                'department': member.department or '',
                'reports_to': member.reports_to,
                'status': member.status or 'active'
            }
        
        # Find root members (those with no reports_to or reports_to not in member list)
        root_members = []
        child_map = {}  # Map of parent -> children
        
        for member in members:
            if not member.reports_to or member.reports_to not in member_map:
                root_members.append(member)
            else:
                # Track children for each parent
                parent = member.reports_to
                if parent not in child_map:
                    child_map[parent] = []
                child_map[parent].append(member)
        
        # Recursive function to build hierarchy
        def build_org_node(member):
            node = {
                'person': {
                    'id': member.id,
                    'member_id': member.member_id,
                    'name': member.name,
                    'role': member.role,
                    'email': member.email or '',
                    'department': member.department or '',
                    'status': member.status or 'active'
                },
                'children': []
            }
            
            # Add children for this member
            if member.name in child_map:
                for child in child_map[member.name]:
                    node['children'].append(build_org_node(child))
            
            return node
        
        # Build the hierarchy starting from root members
        org_chart = {
            'roots': [build_org_node(member) for member in root_members],
            'total_members': len(members),
            'hierarchy_levels': calculate_depth(root_members, child_map)
        }
        
        return jsonify(org_chart), 200
    except Exception as e:
        return jsonify({'error': f'Failed to build org chart: {str(e)[:100]}'}), 500

def calculate_depth(members, child_map, depth=1):
    """Calculate the maximum depth of the org hierarchy."""
    max_depth = depth
    for member in members:
        if member.name in child_map:
            child_depth = calculate_depth(child_map[member.name], child_map, depth + 1)
            max_depth = max(max_depth, child_depth)
    return max_depth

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
    
    # Load seed data from YAML files with proper app context
    with app.app_context():
        load_seed_data()
    
    debug = os.environ.get('FLASK_ENV', 'development') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=5400)
