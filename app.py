import os
import yaml
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-me"  # replace before any real deployment

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "environments.yaml")
RISKS_DIR = os.path.join(os.path.dirname(__file__), "data", "risks")
CUSTOMERS_DIR = os.path.join(os.path.dirname(__file__), "data", "customers")
SECURITY_TEAM_FILE = os.path.join(os.path.dirname(__file__), "data", "security_team.yaml")

STATUS_CHOICES = ["active", "suspended", "offboarded"]
TIER_CHOICES = ["enterprise", "standard", "trial"]


# ---------- data access helpers ----------

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"environments": []}
    with open(DATA_FILE, "r") as f:
        data = yaml.safe_load(f) or {"environments": []}
    data.setdefault("environments", [])
    return data


def save_data(data):
    with open(DATA_FILE, "w") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)


def load_risks(env_id):
    """Load risks for a specific environment"""
    risk_file = os.path.join(RISKS_DIR, f"{env_id}.yaml")
    if not os.path.exists(risk_file):
        return []
    with open(risk_file, "r") as f:
        data = yaml.safe_load(f) or {"risks": []}
    return data.get("risks", [])


def save_risks(env_id, risks):
    """Save risks for a specific environment"""
    risk_file = os.path.join(RISKS_DIR, f"{env_id}.yaml")
    os.makedirs(RISKS_DIR, exist_ok=True)
    data = {"risks": risks}
    with open(risk_file, "w") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)


def load_security_team():
    """Load security team hierarchy and teams list"""
    if not os.path.exists(SECURITY_TEAM_FILE):
        return {"hierarchy": None, "teams": []}
    with open(SECURITY_TEAM_FILE, "r") as f:
        data = yaml.safe_load(f) or {}
    return {"hierarchy": data.get("hierarchy"), "teams": data.get("teams", [])}


def load_customers(env_id):
    """Load customers for a specific environment"""
    customer_file = os.path.join(CUSTOMERS_DIR, f"{env_id}.yaml")
    if not os.path.exists(customer_file):
        return []
    with open(customer_file, "r") as f:
        data = yaml.safe_load(f) or {"customers": []}
    return data.get("customers", [])


def save_customers(env_id, customers):
    """Save customers for a specific environment"""
    customer_file = os.path.join(CUSTOMERS_DIR, f"{env_id}.yaml")
    os.makedirs(CUSTOMERS_DIR, exist_ok=True)
    data = {"customers": customers}
    with open(customer_file, "w") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)


def find_environment(data, env_id):
    for env in data["environments"]:
        if env["env_id"] == env_id:
            return env
    return None


def find_customer(env, customer_id):
    for c in env.get("customers", []):
        if c["customer_id"] == customer_id:
            return c
    return None


def slugify(text):
    return "-".join(text.strip().lower().split())


# ---------- dashboard ----------
# ---------- dashboard ----------

@app.route("/dashboard")
@app.route("/home")
def dashboard():
    """New dashboard with sidebar navigation"""
    data = load_data()
    envs = data["environments"]
    
    # Load customers and risks from separate files for each environment
    all_risks = []
    for env in envs:
        env_id = env["env_id"]
        env["customers"] = load_customers(env_id)
        env["risks"] = load_risks(env_id)
        all_risks.extend(env["risks"])
    
    total_customers = sum(len(e.get("customers", [])) for e in envs)
    active_count = sum(1 for e in envs if e.get("status") == "active")
    
    # Calculate risk metrics from all environments
    high_risk_count = sum(1 for r in all_risks if r.get("severity") == "high")
    medium_risk_count = sum(1 for r in all_risks if r.get("severity") == "medium")
    low_risk_count = sum(1 for r in all_risks if r.get("severity") == "low")

    security_team = load_security_team()

    stats = {
        "env_count": len(envs),
        "customer_count": total_customers,
        "active_envs": active_count,
    }
    
    return render_template(
        "home.html",
        environments=envs,
        stats=stats,
        total_customers=total_customers,
        active_count=active_count,
        high_risk_count=high_risk_count,
        medium_risk_count=medium_risk_count,
        low_risk_count=low_risk_count,
        team_hierarchy=security_team["hierarchy"],
        teams=security_team["teams"]
    )


@app.route("/")
def index():
    """Redirect to dashboard"""
    return redirect(url_for("dashboard"))


# ---------- environment CRUD ----------

@app.route("/environments/new", methods=["GET", "POST"])
def new_environment():
    if request.method == "POST":
        data = load_data()
        env_id = request.form["env_id"].strip() or slugify(request.form["name"])
        if find_environment(data, env_id):
            flash(f"Environment id '{env_id}' already exists.", "error")
            return redirect(url_for("new_environment"))
        env = {
            "env_id": env_id,
            "name": request.form["name"].strip(),
            "region": request.form["region"].strip(),
            "cluster": request.form["cluster"].strip(),
            "status": request.form["status"],
            "compliance_scope": [s.strip() for s in request.form.get("compliance_scope", "").split(",") if s.strip()],
            "created_at": str(date.today()),
            "customers": [],
        }
        data["environments"].append(env)
        save_data(data)
        flash(f"Environment '{env['name']}' created.", "success")
        return redirect(url_for("index"))
    return render_template("environment_form.html", env=None, status_choices=STATUS_CHOICES)


@app.route("/environments/<env_id>")
def view_environment(env_id):
    data = load_data()
    env = find_environment(data, env_id)
    if not env:
        flash("Environment not found.", "error")
        return redirect(url_for("index"))
    # Load customers from separate file
    env["customers"] = load_customers(env_id)
    return render_template("environment.html", env=env, tier_choices=TIER_CHOICES)


@app.route("/environments/<env_id>/edit", methods=["GET", "POST"])
def edit_environment(env_id):
    data = load_data()
    env = find_environment(data, env_id)
    if not env:
        flash("Environment not found.", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        env["name"] = request.form["name"].strip()
        env["region"] = request.form["region"].strip()
        env["cluster"] = request.form["cluster"].strip()
        env["status"] = request.form["status"]
        env["compliance_scope"] = [s.strip() for s in request.form.get("compliance_scope", "").split(",") if s.strip()]
        save_data(data)
        flash(f"Environment '{env['name']}' updated.", "success")
        return redirect(url_for("view_environment", env_id=env_id))
    return render_template("environment_form.html", env=env, status_choices=STATUS_CHOICES)


@app.route("/environments/<env_id>/delete", methods=["POST"])
def delete_environment(env_id):
    data = load_data()
    env = find_environment(data, env_id)
    if env:
        data["environments"] = [e for e in data["environments"] if e["env_id"] != env_id]
        save_data(data)
        flash(f"Environment '{env['name']}' deleted.", "success")
    return redirect(url_for("index"))


# ---------- customer CRUD (nested under environment) ----------

@app.route("/environments/<env_id>/customers/new", methods=["GET", "POST"])
def new_customer(env_id):
    data = load_data()
    env = find_environment(data, env_id)
    if not env:
        flash("Environment not found.", "error")
        return redirect(url_for("index"))
    
    # Load customers from separate file
    customers = load_customers(env_id)
    env["customers"] = customers
    
    if request.method == "POST":
        customer_id = request.form["customer_id"].strip()
        if find_customer(env, customer_id):
            flash(f"Customer id '{customer_id}' already exists in this environment.", "error")
            return redirect(url_for("new_customer", env_id=env_id))
        customer = {
            "customer_id": customer_id,
            "name": request.form["name"].strip(),
            "tier": request.form["tier"],
            "onboarded_date": request.form.get("onboarded_date") or str(date.today()),
            "business_unit": request.form["business_unit"].strip(),
            "contact_name": request.form["contact_name"].strip(),
            "contact_email": request.form["contact_email"].strip(),
            "status": request.form["status"],
            "tags": [t.strip() for t in request.form.get("tags", "").split(",") if t.strip()],
        }
        customers.append(customer)
        save_customers(env_id, customers)
        flash(f"Customer '{customer['name']}' added to {env['name']}.", "success")
        return redirect(url_for("view_environment", env_id=env_id))
    return render_template("customer_form.html", env=env, customer=None,
                            tier_choices=TIER_CHOICES, status_choices=STATUS_CHOICES)


@app.route("/environments/<env_id>/customers/<customer_id>/edit", methods=["GET", "POST"])
def edit_customer(env_id, customer_id):
    data = load_data()
    env = find_environment(data, env_id)
    if not env:
        flash("Environment not found.", "error")
        return redirect(url_for("index"))
    
    # Load customers from separate file
    customers = load_customers(env_id)
    env["customers"] = customers
    
    customer = find_customer(env, customer_id)
    if not customer:
        flash("Customer not found.", "error")
        return redirect(url_for("view_environment", env_id=env_id))
    if request.method == "POST":
        customer["name"] = request.form["name"].strip()
        customer["tier"] = request.form["tier"]
        customer["onboarded_date"] = request.form.get("onboarded_date") or customer["onboarded_date"]
        customer["business_unit"] = request.form["business_unit"].strip()
        customer["contact_name"] = request.form["contact_name"].strip()
        customer["contact_email"] = request.form["contact_email"].strip()
        customer["status"] = request.form["status"]
        customer["tags"] = [t.strip() for t in request.form.get("tags", "").split(",") if t.strip()]
        save_customers(env_id, customers)
        flash(f"Customer '{customer['name']}' updated.", "success")
        return redirect(url_for("view_environment", env_id=env_id))
    return render_template("customer_form.html", env=env, customer=customer,
                            tier_choices=TIER_CHOICES, status_choices=STATUS_CHOICES)


@app.route("/environments/<env_id>/customers/<customer_id>/delete", methods=["POST"])
def delete_customer(env_id, customer_id):
    customers = load_customers(env_id)
    customer = None
    for c in customers:
        if c["customer_id"] == customer_id:
            customer = c
            break
    
    if customer:
        customers = [c for c in customers if c["customer_id"] != customer_id]
        save_customers(env_id, customers)
        flash(f"Customer '{customer['name']}' removed.", "success")
    
    return redirect(url_for("view_environment", env_id=env_id))


# ---------- global customer search ----------

@app.route("/customers")
def all_customers():
    data = load_data()
    query = request.args.get("q", "").strip().lower()
    rows = []
    for env in data["environments"]:
        # Load customers from separate file
        env_customers = load_customers(env["env_id"])
        for c in env_customers:
            if query and query not in c["name"].lower() and query not in c["customer_id"].lower():
                continue
            rows.append({"env_id": env["env_id"], "env_name": env["name"], **c})
    return render_template("customers.html", rows=rows, query=request.args.get("q", ""))


if __name__ == "__main__":
    debug = os.environ.get("FLASK_ENV", "development") != "production"
    app.run(debug=debug, host="0.0.0.0", port=5400)
