import os
import re
from models import db
from models.match import Match

EDUCATION_KEYWORDS = ["B.Tech", "B.E.", "B.Sc", "M.Tech", "M.E.", "M.Sc", "MBA", "PhD"]

EDUCATION_RANKS = {
    "PhD": 5,
    "M.Tech": 4, "M.E.": 4, "M.Sc": 4, "MBA": 4,
    "B.Tech": 3, "B.E.": 3, "B.Sc": 3
}

def extract_minimum_experience(job_description):
    """
    Scan job description text for minimum experience using regular expressions.
    Returns float (e.g. 5.0).
    """
    if not job_description:
        return 0.0
    
    # Match patterns like: "5+ years", "5 years of experience", "minimum of 3 years", "requires 2 years"
    patterns = [
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:professional|work|industry|job)?\s*(?:experience|exp)\b',
        r'minimum\s*(?:of)?\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)',
        r'requires?\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)',
        r'(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\s*(?:required|needed)'
    ]
    for pattern in patterns:
        matches = re.findall(pattern, job_description, re.IGNORECASE)
        if matches:
            try:
                return max(float(val) for val in matches)
            except ValueError:
                pass
    return 0.0

def detect_education_levels(text):
    """
    Scan text to find education keywords (B.Tech, B.E., B.Sc, M.Tech, M.E., M.Sc, MBA, PhD).
    """
    if not text:
        return []
    levels = []
    patterns = {
        "B.Tech": r'\bb\.?tech\b',
        "B.E.": r'\bb\.?e\.?\b',
        "B.Sc": r'\bb\.?sc\b',
        "M.Tech": r'\bm\.?tech\b',
        "M.E.": r'\bm\.?e\.?\b',
        "M.Sc": r'\bm\.?sc\b',
        "MBA": r'\bm\.?b\.?a\b',
        "PhD": r'\bph\.?d\b'
    }
    for level, pattern in patterns.items():
        if re.search(pattern, text, re.IGNORECASE):
            levels.append(level)
    return levels

def calculate_education_score(candidate_edu_text, job_desc_text):
    """
    Calculates education match score based on rank comparisons.
    """
    job_levels = detect_education_levels(job_desc_text)
    candidate_levels = detect_education_levels(candidate_edu_text)
    
    if not job_levels:
        return 100.0 # No requirement specified
        
    if not candidate_edu_text:
        return 0.0
        
    # If there is an exact match for any required education
    if any(lvl in job_levels for lvl in candidate_levels):
        return 100.0
        
    # Compare highest ranks
    def get_highest_rank(levels):
        ranks = [EDUCATION_RANKS.get(lvl, 0) for lvl in levels]
        return max(ranks) if ranks else 0
        
    job_highest = get_highest_rank(job_levels)
    candidate_highest = get_highest_rank(candidate_levels)
    
    if job_highest == 0:
        return 100.0 # No rankable level in job description requirements
        
    if candidate_highest >= job_highest:
        return 100.0
    elif candidate_highest > 0:
        return (candidate_highest / job_highest) * 100.0
    else:
        # Fallback if candidate has education text but no keywords matched
        return 50.0 if candidate_edu_text.strip() else 0.0

class ATSService:
    @staticmethod
    def calculate_ats_score_details(candidate, job):
        """
        Calculates detail metrics for Candidate against a Job.
        Returns:
        {
            "ats_score": int,
            "matched_skills": list,
            "missing_skills": list,
            "skill_match_percentage": float,
            "experience_match_percentage": float,
            "education_match_percentage": float,
            "recommendations": list,
            "required_experience": float
        }
        """
        # 1. Skills Score (50%)
        candidate_skills = candidate.skills or []
        required_skills = job.required_skills or []
        
        c_skills_lower = set(str(s).strip().lower() for s in candidate_skills if s)
        r_skills_original = [str(s).strip() for s in required_skills if s]
        
        matched_skills = []
        missing_skills = []
        
        for req_skill in r_skills_original:
            if req_skill.lower() in c_skills_lower:
                matched_skills.append(req_skill)
            else:
                missing_skills.append(req_skill)
                
        if not r_skills_original:
            skill_match_pct = 100.0
        else:
            skill_match_pct = (len(matched_skills) / len(r_skills_original)) * 100.0
            
        # 2. Experience Score (30%)
        required_exp = extract_minimum_experience(job.job_description)
        candidate_exp = candidate.experience_years or 0.0
        
        if required_exp <= 0:
            exp_match_pct = 100.0
        else:
            if candidate_exp >= required_exp:
                exp_match_pct = 100.0
            else:
                exp_match_pct = (candidate_exp / required_exp) * 100.0
                
        # 3. Education Score (20%)
        edu_match_pct = calculate_education_score(candidate.education, job.job_description)
        
        # Calculate overall weighted score
        final_score = (skill_match_pct * 0.50) + (exp_match_pct * 0.30) + (edu_match_pct * 0.20)
        ats_score = int(round(final_score))
        
        # Generate Recommendations
        recommendations = []
        if missing_skills:
            recommendations.append(f"Consider training or certifying in missing skills: {', '.join(missing_skills[:5])}.")
        if required_exp > 0 and candidate_exp < required_exp:
            diff = round(required_exp - candidate_exp, 1)
            recommendations.append(f"Requires {required_exp} years of experience, candidate has {candidate_exp} years (short by {diff} years). Suggest supporting candidate with strong mentorship.")
        
        job_levels = detect_education_levels(job.job_description)
        candidate_levels = detect_education_levels(candidate.education)
        if job_levels and not any(lvl in job_levels for lvl in candidate_levels):
            recommendations.append(f"Verify if candidate's education covers required academic standards ({', '.join(job_levels)}).")
            
        if not recommendations:
            recommendations.append("Candidate matches all core requirements. Highly recommended for screening call.")
            
        return {
            "ats_score": ats_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "skill_match_percentage": round(skill_match_pct, 1),
            "experience_match_percentage": round(exp_match_pct, 1),
            "education_match_percentage": round(edu_match_pct, 1),
            "recommendations": recommendations,
            "required_experience": required_exp
        }

    @staticmethod
    def get_or_create_match(candidate, job):
        """
        Retrieve cached Match record, or calculate and cache on demand.
        """
        match = Match.query.filter_by(candidate_id=candidate.id, job_id=job.id).first()
        
        if not match:
            # Compute score
            res = ATSService.calculate_ats_score_details(candidate, job)
            match = Match(
                candidate_id=candidate.id,
                job_id=job.id,
                match_score=float(res["ats_score"]),
                missing_skills=res["missing_skills"]
            )
            db.session.add(match)
            db.session.commit()
            
        return match
