import os
import uuid
from flask import Blueprint, request, render_template, redirect, url_for, flash, current_app, jsonify, session, send_from_directory
from werkzeug.utils import secure_filename
from sqlalchemy.exc import SQLAlchemyError
from models import db
from models.candidate import Candidate
from models.job import Job
from models.match import Match
from services.ats_service import ATSService

candidate_bp = Blueprint('candidate', __name__)

ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@candidate_bp.route('/candidates', methods=['GET'])
def list_candidates():
    search_query = request.args.get('search', '').strip()
    active_job_id = session.get('active_job_id')
    active_job = None
    
    if active_job_id:
        active_job = Job.query.get(active_job_id)
        
    if active_job:
        # On-demand populate Match cache for all candidates for the active job
        all_candidates = Candidate.query.all()
        for candidate in all_candidates:
            ATSService.get_or_create_match(candidate, active_job)
            
        # Perform query joining the Match table to sort by ATS score
        if search_query:
            candidates = db.session.query(Candidate).join(
                Match, Match.candidate_id == Candidate.id
            ).filter(
                Match.job_id == active_job.id,
                Candidate.name.ilike(f'%{search_query}%')
            ).order_by(Match.match_score.desc(), Candidate.created_at.desc()).all()
        else:
            candidates = db.session.query(Candidate).join(
                Match, Match.candidate_id == Candidate.id
            ).filter(
                Match.job_id == active_job.id
            ).order_by(Match.match_score.desc(), Candidate.created_at.desc()).all()
    else:
        # Fallback query if no job is active (sort by created_at desc)
        if search_query:
            candidates = Candidate.query.filter(
                Candidate.name.ilike(f'%{search_query}%')
            ).order_by(Candidate.created_at.desc()).all()
        else:
            candidates = Candidate.query.order_by(Candidate.created_at.desc()).all()
            
    # Add ATS match score and rank mappings for the directory display
    candidate_scores = {}
    candidate_ranks = {}
    if active_job:
        # Get all matches for rank calculations
        all_matches = Match.query.filter_by(job_id=active_job.id).order_by(Match.match_score.desc()).all()
        match_ranks = {m.candidate_id: idx + 1 for idx, m in enumerate(all_matches)}
        
        for candidate in candidates:
            match = Match.query.filter_by(candidate_id=candidate.id, job_id=active_job.id).first()
            if match:
                candidate_scores[candidate.id] = int(match.match_score)
                candidate_ranks[candidate.id] = match_ranks.get(candidate.id)
                
    return render_template(
        'candidates.html', 
        candidates=candidates, 
        search_query=search_query,
        candidate_scores=candidate_scores,
        candidate_ranks=candidate_ranks
    )

@candidate_bp.route('/candidates/<int:candidate_id>', methods=['GET'])
def candidate_detail(candidate_id):
    """
    Renders detailed information and ATS match gap analysis for a single candidate.
    """
    candidate = Candidate.query.get_or_404(candidate_id)
    active_job_id = session.get('active_job_id')
    active_job = None
    
    if active_job_id:
        active_job = Job.query.get(active_job_id)
        
    match_details = None
    rank = None
    total_evaluated = 0
    
    if active_job:
        # Retrieve score and details dynamically using the ATS Service
        match_details = ATSService.calculate_ats_score_details(candidate, active_job)
        
        # Keep Candidate.ats_score consistent with active job evaluation
        match = ATSService.get_or_create_match(candidate, active_job)
        if candidate.ats_score != match.match_score:
            candidate.ats_score = match.match_score
            db.session.commit()
            
        # Determine exact ranking position
        all_matches = Match.query.filter_by(job_id=active_job.id).order_by(Match.match_score.desc()).all()
        total_evaluated = len(all_matches)
        for idx, m in enumerate(all_matches):
            if m.candidate_id == candidate.id:
                rank = idx + 1
                break
            
    return render_template(
        'candidate_detail.html',
        candidate=candidate,
        active_job=active_job,
        match_details=match_details,
        rank=rank,
        total_evaluated=total_evaluated
    )

@candidate_bp.route('/candidates/<int:candidate_id>/resume', methods=['GET'])
def download_resume(candidate_id):
    """
    Serves the candidate's PDF resume file from disk.
    """
    candidate = Candidate.query.get_or_404(candidate_id)
    if not candidate.resume_path or not os.path.exists(candidate.resume_path):
        flash("Resume file was not found on disk.", "danger")
        return redirect(request.referrer or url_for('candidate.list_candidates'))
        
    directory = os.path.dirname(candidate.resume_path)
    filename = os.path.basename(candidate.resume_path)
    return send_from_directory(directory, filename, as_attachment=True)

@candidate_bp.route('/candidates/parse', methods=['POST'])
def parse_resume_ajax():
    if 'resume' not in request.files:
        return jsonify({"status": "error", "message": "No file uploaded."}), 400
        
    file = request.files['resume']
    if file.filename == '':
        return jsonify({"status": "error", "message": "No file selected."}), 400
        
    if not allowed_file(file.filename):
        return jsonify({"status": "error", "message": "Only PDF resumes are supported."}), 400
        
    file.seek(0, os.SEEK_END)
    file_length = file.tell()
    file.seek(0)
    
    if file_length > MAX_FILE_SIZE:
        return jsonify({"status": "error", "message": "File exceeds maximum size of 10 MB."}), 400
        
    unique_prefix = uuid.uuid4().hex[:8]
    safe_filename = secure_filename(file.filename)
    filename = f"{unique_prefix}_{safe_filename}"
    
    os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    
    try:
        file.save(file_path)
    except Exception as e:
        return jsonify({"status": "error", "message": f"Failed to save file: {str(e)}"}), 500
        
    try:
        from services.parser_service import ParserService
        parsed_data = ParserService.parse_resume(file_path)
        
        is_low_confidence = not parsed_data.get('email') or parsed_data.get('name') == "Unknown Candidate"
        
        status = "warning" if is_low_confidence else "success"
        message = (
            "Resume parsed, but some critical details (like Name or Email) could not be extracted automatically. Please verify fields."
            if is_low_confidence else "Resume parsed successfully!"
        )
        
        return jsonify({
            "status": status,
            "message": message,
            "data": parsed_data,
            "temp_filename": filename
        })
    except Exception as e:
        return jsonify({
            "status": "warning",
            "message": f"Parsing failed: {str(e)}. You can still complete the profile manually.",
            "data": {
                "name": "",
                "email": "",
                "phone": "",
                "education": "",
                "experience_years": 0.0,
                "skills": []
            },
            "temp_filename": filename
        })

@candidate_bp.route('/candidates/upload', methods=['GET', 'POST'])
def upload_resume():
    if request.method == 'POST':
        file = request.files.get('resume')
        temp_filename = request.form.get('temp_filename', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        experience_raw = request.form.get('experience_years', '').strip()
        skills_raw = request.form.get('skills', '').strip()
        education = request.form.get('education', '').strip()
        status = request.form.get('status', 'Applied')
        
        # Form Validations
        if not name:
            flash('Candidate Name is required.', 'danger')
            return render_template('upload_resume.html')
        if not email:
            flash('Candidate Email is required.', 'danger')
            return render_template('upload_resume.html')
            
        try:
            experience_years = float(experience_raw) if experience_raw else 0.0
        except ValueError:
            flash('Experience years must be a valid number.', 'danger')
            return render_template('upload_resume.html')
            
        skills = [s.strip() for s in skills_raw.split(',') if s.strip()] if skills_raw else []
        
        existing_candidate = Candidate.query.filter_by(email=email).first()
        if existing_candidate:
            flash(f'A candidate with email {email} already exists.', 'warning')
            return render_template('upload_resume.html')
            
        file_path = None
        
        if file and file.filename != '':
            if not allowed_file(file.filename):
                flash('Upload failed. Only PDF files (.pdf) are allowed.', 'danger')
                return render_template('upload_resume.html')
                
            file.seek(0, os.SEEK_END)
            file_length = file.tell()
            file.seek(0)
            
            if file_length > MAX_FILE_SIZE:
                flash('Upload failed. Maximum file size is 10 MB.', 'danger')
                return render_template('upload_resume.html')
                
            unique_prefix = uuid.uuid4().hex[:8]
            safe_filename = secure_filename(file.filename)
            filename = f"{unique_prefix}_{safe_filename}"
            
            os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            try:
                file.save(file_path)
            except Exception:
                flash('Failed to save uploaded resume file to disk.', 'danger')
                return render_template('upload_resume.html')
        elif temp_filename:
            safe_temp_filename = secure_filename(temp_filename)
            candidate_path = os.path.join(current_app.config['UPLOAD_FOLDER'], safe_temp_filename)
            if os.path.exists(candidate_path):
                file_path = candidate_path
                
        new_candidate = Candidate(
            name=name,
            email=email,
            phone=phone,
            education=education,
            experience_years=experience_years,
            skills=skills,
            resume_path=file_path,
            status=status,
            ats_score=0.0
        )
        
        try:
            db.session.add(new_candidate)
            db.session.commit()
            
            # Cache score for active job immediately if set
            active_job_id = session.get('active_job_id')
            if active_job_id:
                active_job = Job.query.get(active_job_id)
                if active_job:
                    match = ATSService.get_or_create_match(new_candidate, active_job)
                    new_candidate.ats_score = match.match_score
                    db.session.commit()
                    
            flash(f'Candidate profile for {name} has been successfully created!', 'success')
            return redirect(url_for('candidate.list_candidates'))
        except SQLAlchemyError as db_err:
            db.session.rollback()
            if file_path and os.path.exists(file_path) and not temp_filename:
                os.remove(file_path)
            flash(f'Database error: Could not save candidate profile. Details: {str(db_err)}', 'danger')
            return render_template('upload_resume.html')
            
    return render_template('upload_resume.html')

@candidate_bp.route('/candidates/<int:candidate_id>/status', methods=['POST'])
def update_status(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    new_status = request.form.get('status')
    valid_statuses = {'Applied', 'Shortlisted', 'Interviewed', 'Selected', 'Rejected'}
    
    if new_status in valid_statuses:
        try:
            candidate.status = new_status
            db.session.commit()
            flash(f"Updated status for {candidate.name} to {new_status}.", "success")
        except SQLAlchemyError as db_err:
            db.session.rollback()
            flash(f"Database error: Could not update candidate status. Details: {str(db_err)}", "danger")
    else:
        flash("Invalid status value provided.", "danger")
        
    return redirect(request.referrer or url_for('candidate.list_candidates'))
