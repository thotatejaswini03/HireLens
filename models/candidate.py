from datetime import datetime, timezone
from models import db

class Candidate(db.Model):
    __tablename__ = 'candidates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(50), nullable=True)
    education = db.Column(db.Text, nullable=True)
    experience_years = db.Column(db.Float, default=0.0, nullable=False)
    skills = db.Column(db.JSON, nullable=True, default=list) # JSON array of skills
    resume_path = db.Column(db.String(255), nullable=True)
    ats_score = db.Column(db.Float, default=0.0, nullable=False)
    status = db.Column(db.String(50), default='Applied', nullable=False) # 'Applied', 'Shortlisted', 'Interviewed', 'Selected', 'Rejected'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationship to matches
    matches = db.relationship('Match', backref='candidate', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'education': self.education,
            'experience_years': self.experience_years,
            'skills': self.skills or [],
            'resume_path': self.resume_path,
            'ats_score': self.ats_score,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
