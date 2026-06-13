import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models import db
from models.match import Match
from services.parser_service import extract_text_from_pdf
from services.ats_service import ATSService

def get_candidate_resume_text(candidate):
    """
    Extracts text from PDF resume, or falls back to combining candidate metadata.
    """
    if candidate.resume_path and os.path.exists(candidate.resume_path):
        text = extract_text_from_pdf(candidate.resume_path)
        if text.strip():
            return text
            
    # Fallback representation of candidate profile
    skills_str = ", ".join(candidate.skills or [])
    return f"Candidate Name: {candidate.name}\nEducation: {candidate.education or ''}\nSkills: {skills_str}\nExperience: {candidate.experience_years} years"

def get_job_description_text(job):
    """
    Combines job title, description, and required skills for semantic vectorization.
    """
    skills_str = ", ".join(job.required_skills or [])
    return f"Job Title: {job.job_title}\nDescription: {job.job_description or ''}\nRequired Skills: {skills_str}"

def calculate_semantic_score(candidate_text, job_text):
    """
    Computes semantic cosine similarity score using TF-IDF.
    """
    if not candidate_text.strip() or not job_text.strip():
        return 0.0
        
    try:
        vectorizer = TfidfVectorizer(stop_words='english')
        tfidf = vectorizer.fit_transform([candidate_text, job_text])
        sim = cosine_similarity(tfidf[0:1], tfidf[1:2])
        score = float(sim[0][0]) * 100.0
        return round(score, 1)
    except Exception as e:
        print(f"[ERROR] TF-IDF semantic calculation failed: {e}")
        return 0.0

class MatcherService:
    @staticmethod
    def calculate_composite_score(candidate, job):
        """
        Calculates ATS Score, Semantic Match Score, and Final Composite Score.
        Final Score = (ATS Score * 0.6) + (Semantic Score * 0.4)
        """
        # 1. Compute ATS Match Details (60% Weight)
        ats_details = ATSService.calculate_ats_score_details(candidate, job)
        ats_score = ats_details["ats_score"]
        
        # 2. Compute TF-IDF Semantic Match Score (40% Weight)
        candidate_text = get_candidate_resume_text(candidate)
        job_text = get_job_description_text(job)
        semantic_score = calculate_semantic_score(candidate_text, job_text)
        
        # 3. Weighted Final Composite Score
        final_score = (ats_score * 0.6) + (semantic_score * 0.4)
        composite_score = round(final_score, 1)
        
        return {
            "ats_score": ats_score,
            "semantic_score": semantic_score,
            "composite_score": composite_score,
            "matched_skills": ats_details["matched_skills"],
            "missing_skills": ats_details["missing_skills"],
            "skill_match_percentage": ats_details["skill_match_percentage"],
            "experience_match_percentage": ats_details["experience_match_percentage"],
            "education_match_percentage": ats_details["education_match_percentage"],
            "recommendations": ats_details["recommendations"]
        }

    @staticmethod
    def get_or_create_match(candidate, job):
        """
        Retrieve Match cache record (stores composite_score in match_score),
        or calculate on demand and save to cache.
        """
        match = Match.query.filter_by(candidate_id=candidate.id, job_id=job.id).first()
        
        if not match:
            res = MatcherService.calculate_composite_score(candidate, job)
            match = Match(
                candidate_id=candidate.id,
                job_id=job.id,
                match_score=float(res["composite_score"]),
                missing_skills=res["missing_skills"]
            )
            db.session.add(match)
            db.session.commit()
            
        return match
