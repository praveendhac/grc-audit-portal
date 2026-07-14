import os
import sys
sys.path.insert(0, '/Users/praveen.da/REPOS-PD/grc-audit-portal')

from app import app, db

# Set environment variables for database connection
os.environ['DB_HOST'] = 'localhost'
os.environ['DB_PORT'] = '5432'
os.environ['DB_NAME'] = 'grcdb'
os.environ['DB_USER'] = 'grcuser'
os.environ['DB_PASS'] = 'grcpassword'

with app.app_context():
    print("Dropping all tables...")
    db.drop_all()
    print("Creating all tables with new schema...")
    db.create_all()
    print("Database migration completed successfully!")
