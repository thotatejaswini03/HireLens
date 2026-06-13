import os
from flask import Flask
from config import Config
from models import db

# Import models to ensure they are registered with SQLAlchemy for db.create_all()
from models.candidate import Candidate
from models.job import Job
from models.match import Match

# Import blueprints
from routes.dashboard_routes import dashboard_bp
from routes.candidate_routes import candidate_bp
from routes.job_routes import job_bp

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize SQLAlchemy
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(candidate_bp)
    app.register_blueprint(job_bp)

    # Register context processor for global job selector
    @app.context_processor
    def inject_jobs():
        from models.job import Job
        from flask import session
        try:
            jobs = Job.query.order_by(Job.job_title.asc()).all()
        except Exception:
            jobs = []
        active_job_id = session.get('active_job_id')
        active_job = None
        if active_job_id:
            try:
                active_job = Job.query.get(active_job_id)
                if not active_job:
                    session.pop('active_job_id', None)
            except Exception:
                session.pop('active_job_id', None)
        return dict(all_jobs=jobs, active_job=active_job)

    # Ensure the upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Auto-initialize database tables (PostgreSQL or local SQLite)
    with app.app_context():
        try:
            db.create_all()
            print("Database initialized successfully.")
        except Exception as e:
            print(f"Database initialization warning: {e}")
            print("Ensure your DATABASE_URL is correct or check the logs.")

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
