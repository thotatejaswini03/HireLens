from flask import Blueprint, render_template, session, redirect, url_for, flash, request
from models import db
from models.candidate import Candidate
from models.job import Job
from models.match import Match
from services.ats_service import ATSService
import sqlalchemy as sa

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    return render_template('index.html')

@dashboard_bp.route('/set-active-job/<int:job_id>', methods=['GET', 'POST'])
def set_active_job(job_id):
    """
    Sets the active job in session. No bulk database updates are performed here.
    Scores will be computed and cached on demand.
    """
    if job_id == 0:
        session.pop('active_job_id', None)
        flash("Cleared active job selection.", "info")
    else:
        job = Job.query.get_or_404(job_id)
        session['active_job_id'] = job.id
        flash(f"Selected '{job.job_title}' as the active job for candidate evaluation.", "success")
        
    return redirect(request.referrer or url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/jobs/refresh-scores', methods=['GET', 'POST'])
def refresh_scores():
    """
    Explicitly forces recalculation of ATS scores for all candidates against the active job.
    """
    active_job_id = session.get('active_job_id')
    if not active_job_id:
        flash("Cannot refresh scores: No active job selected.", "warning")
        return redirect(url_for('dashboard.view_dashboard'))
        
    job = Job.query.get_or_404(active_job_id)
    candidates = Candidate.query.all()
    
    # Invalidate existing matches for this job
    Match.query.filter_by(job_id=job.id).delete()
    db.session.commit()
    
    # Recalculate and cache all using ATSService
    refreshed_count = 0
    for candidate in candidates:
        ATSService.get_or_create_match(candidate, job)
        refreshed_count += 1
        
    flash(f"Recalculated ATS scores for {refreshed_count} candidates against '{job.job_title}'.", "success")
    return redirect(request.referrer or url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/dashboard')
def view_dashboard():
    # Overview counts
    total_candidates = Candidate.query.count()
    total_jobs = Job.query.count()
    
    # 5 Recent Candidates
    recent_candidates = Candidate.query.order_by(Candidate.created_at.desc()).limit(5).all()
    
    # Candidate status counts (Group By query)
    status_counts_raw = db.session.query(
        Candidate.status, sa.func.count(Candidate.id)
    ).group_by(Candidate.status).all()
    
    status_counts = {
        'Applied': 0,
        'Shortlisted': 0,
        'Interviewed': 0,
        'Selected': 0,
        'Rejected': 0
    }
    for status, count in status_counts_raw:
        if status in status_counts:
            status_counts[status] = count
            
    # ATS Analytics
    active_job_id = session.get('active_job_id')
    average_ats = 0.0
    highest_candidate = None
    highest_candidate_score = 0
    top_ranked = []
    total_evaluated = 0
    
    if active_job_id:
        active_job = Job.query.get(active_job_id)
        if active_job:
            # Ensure Match cache exists for all candidates for this active job
            all_candidates = Candidate.query.all()
            for candidate in all_candidates:
                ATSService.get_or_create_match(candidate, active_job)
                
            # Query Average ATS Score
            average_ats = db.session.query(sa.func.avg(Match.match_score)).filter_by(job_id=active_job.id).scalar() or 0.0
            average_ats = round(average_ats, 1)
            
            # Query Top 10 Candidates sorted by ATS score desc
            matches = Match.query.filter_by(job_id=active_job.id).order_by(Match.match_score.desc()).limit(10).all()
            total_evaluated = len(all_candidates)
            
            for idx, match in enumerate(matches):
                candidate = Candidate.query.get(match.candidate_id)
                if candidate:
                    top_ranked.append({
                        "rank": idx + 1,
                        "candidate": candidate,
                        "score": int(match.match_score)
                    })
            
            # Highest Score Candidate
            highest_match = Match.query.filter_by(job_id=active_job.id).order_by(Match.match_score.desc()).first()
            if highest_match:
                highest_candidate = Candidate.query.get(highest_match.candidate_id)
                highest_candidate_score = int(highest_match.match_score)
        else:
            session.pop('active_job_id', None)
            
    return render_template(
        'dashboard.html',
        total_candidates=total_candidates,
        total_jobs=total_jobs,
        recent_candidates=recent_candidates,
        status_counts=status_counts,
        average_ats=average_ats,
        highest_candidate=highest_candidate,
        highest_candidate_score=highest_candidate_score,
        top_ranked=top_ranked,
        total_evaluated=total_evaluated
    )
