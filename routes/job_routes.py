from flask import Blueprint, request, render_template, redirect, url_for, flash
from models import db
from models.job import Job

job_bp = Blueprint('job', __name__)

@job_bp.route('/jobs/upload', methods=['GET', 'POST'])
def upload_job():
    if request.method == 'POST':
        job_title = request.form.get('job_title')
        job_description = request.form.get('job_description')
        required_skills_raw = request.form.get('required_skills')  # Comma separated
        
        if not job_title:
            flash('Job Title is required.', 'danger')
            return render_template('upload_job.html')
            
        required_skills = [s.strip() for s in required_skills_raw.split(',') if s.strip()] if required_skills_raw else []
        
        new_job = Job(
            job_title=job_title,
            job_description=job_description,
            required_skills=required_skills
        )
        
        db.session.add(new_job)
        db.session.commit()
        
        flash(f'Job description for "{job_title}" saved successfully!', 'success')
        return redirect(url_for('dashboard.view_dashboard'))
        
    return render_template('upload_job.html')
