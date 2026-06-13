from datetime import datetime, timezone
from models import db

class Match(db.Model):
    __tablename__ = 'matches'
    
    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    match_score = db.Column(db.Float, default=0.0, nullable=False)
    missing_skills = db.Column(db.JSON, nullable=True, default=list) # JSON array of missing skill strings
    rank = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'job_id': self.job_id,
            'match_score': self.match_score,
            'missing_skills': self.missing_skills or [],
            'rank': self.rank,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
