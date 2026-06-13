from datetime import datetime, timezone
from models import db

class Job(db.Model):
    __tablename__ = 'jobs'
    
    id = db.Column(db.Integer, primary_key=True)
    job_title = db.Column(db.String(150), nullable=False)
    job_description = db.Column(db.Text, nullable=True)
    required_skills = db.Column(db.JSON, nullable=True, default=list) # JSON array of required skills
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationship to matches
    matches = db.relationship('Match', backref='job', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'job_title': self.job_title,
            'job_description': self.job_description,
            'required_skills': self.required_skills or [],
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
