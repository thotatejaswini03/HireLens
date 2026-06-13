import os
import re
import pdfplumber

# Try loading spaCy model locally without downloading at runtime.
try:
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        nlp = None
        print("[WARNING] spaCy model 'en_core_web_sm' is not installed locally. Name extraction will use fallback heuristics.")
        print("To install manually: python -m spacy download en_core_web_sm")
except ImportError:
    nlp = None
    print("[WARNING] spaCy is not installed. Install it via pip to improve parsing results.")

# Expanded configurable skills list
SKILLS_DICTIONARY = [
    # Languages
    "Python", "Java", "C++", "C#", "C", "Go", "Rust", "Ruby", "PHP", "Swift", "Kotlin", "HTML", "CSS", "TypeScript", "JavaScript",
    # Web Frameworks & Libraries
    "Flask", "Django", "FastAPI", "React", "Angular", "Vue", "Node.js", "Express", "Spring Boot", "Bootstrap", "Tailwind CSS", "Streamlit",
    # Data Science & ML/AI
    "Pandas", "NumPy", "TensorFlow", "PyTorch", "Keras", "Scikit-learn", "OpenCV", "LangChain", "LLMs", "Generative AI",
    # Databases
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle", "SQL Server",
    # Cloud & DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Git", "GitHub", "GitLab", "CI/CD", "Jenkins", "Ansible", "Terraform", "Linux",
    # Other Technical Skills & Concepts
    "Data Structures", "Algorithms", "REST API", "Microservices", "Power BI", "Excel", "Tableau",
    "Machine Learning", "Deep Learning", "NLP", "Natural Language Processing", "Computer Vision", "Data Science", "Artificial Intelligence", "AI", "Data Analysis", "Agile", "Scrum"
]

def extract_text_from_pdf(pdf_path):
    """
    Extract raw text from a PDF resume using pdfplumber.
    """
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"[ERROR] Failed to extract text from PDF {pdf_path}: {e}")
    return text

def extract_name(text, filename=None):
    """
    Extract candidate name from the resume text using spaCy NER.
    Falls back to first line and filename parsing if spaCy model is unavailable or fails.
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Method 1: spaCy Named Entity Recognition (PERSON entity)
    if nlp is not None and lines:
        # Check first 10 lines of text (where the name usually is)
        top_text = "\n".join(lines[:10])
        doc = nlp(top_text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                name = ent.text.strip()
                # Validate name: length and ensure it does not contain typical headers
                if len(name.split()) >= 2 and len(name) < 50:
                    if not any(x in name.lower() for x in ["resume", "cv", "curriculum", "page", "portfolio", "summary"]):
                        return name

    # Method 2: Heuristic fallback - first line if it looks like a name
    if lines:
        first_line = lines[0]
        # Names are typically 2-3 words and don't contain symbols, digits, or common headers
        if (len(first_line.split()) >= 2 and 
            len(first_line) < 40 and 
            not any(char.isdigit() or char in "@:/\\" for char in first_line) and
            not any(x in first_line.lower() for x in ["resume", "cv", "curriculum", "page", "portfolio"])):
            return first_line

    # Method 3: Filename fallback
    if filename:
        base_name = os.path.splitext(os.path.basename(filename))[0]
        # Clean up delimiters
        clean_name = base_name.replace('_', ' ').replace('-', ' ').title()
        # Remove common resume search words
        clean_name = re.sub(r'\b(resume|cv|parsed|extracted)\b', '', clean_name, flags=re.IGNORECASE).strip()
        if len(clean_name.split()) >= 2:
            return clean_name
            
    return "Unknown Candidate"

def extract_email(text):
    """
    Extract email address using regex.
    """
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    match = re.search(email_pattern, text)
    return match.group(0) if match else None

def extract_phone(text):
    """
    Extract phone number using regex.
    Supports formats like +1 (555) 019-9082, 555-019-9082, +91 9999999999, etc.
    """
    phone_pattern = r'(\+?\d{1,3}[-.\s]??\(?\d{3}\)?[-.\s]??\d{3}[-.\s]??\d{4}|\(\d{3}\)\s*\d{3}[-.\s]??\d{4}|\b\d{10}\b)'
    match = re.search(phone_pattern, text)
    return match.group(0).strip() if match else None

def extract_skills(text):
    """
    Extract skills by matching keyword terms from SKILLS_DICTIONARY in the resume text.
    Uses case-insensitive re.search(pattern, text, re.IGNORECASE) for all matching.
    """
    extracted = []
    for skill in SKILLS_DICTIONARY:
        escaped_skill = re.escape(skill)
        # Handle word boundaries dynamically based on character types (special characters like C++ or .NET)
        if skill.endswith('+') or skill.endswith('#'):
            pattern = r'\b' + escaped_skill
        elif skill.startswith('.'):
            pattern = escaped_skill + r'\b'
        else:
            pattern = r'\b' + escaped_skill + r'\b'
            
        if re.search(pattern, text, re.IGNORECASE):
            extracted.append(skill)
    return extracted

def extract_education(text):
    """
    Extract education information from text.
    First tries to extract lines under an "Education" section header.
    Falls back to lines matching typical education keywords.
    """
    lines = [line.strip() for line in text.split('\n')]
    edu_section_started = False
    edu_lines = []
    
    section_headers = ["education", "academic", "qualifications", "academic background", "study", "degrees"]
    other_section_headers = ["experience", "employment", "work", "history", "skills", "projects", "certifications", "publications", "interests", "languages"]
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        line_lower = line_clean.lower()
        
        if edu_section_started:
            if any(line_lower.startswith(hdr) or line_lower == hdr for hdr in other_section_headers):
                break
            if len(edu_lines) >= 4:
                break
            edu_lines.append(line_clean)
        elif any(line_lower == hdr or line_lower.startswith(hdr + ":") or (len(line_lower) < 20 and hdr in line_lower) for hdr in section_headers):
            if not any(x in line_lower for x in ["my", "our", "their", "is", "was"]):
                edu_section_started = True
                
    if edu_lines:
        return "\n".join(edu_lines)
        
    # Heuristic fallback: check lines containing degree and university/college keywords
    fallback_lines = []
    edu_keywords = ["university", "college", "institute", "school", "bachelor", "master", "ph.d", "doctorate", "degree", "b.s", "m.s", "b.tech", "m.tech", "b.sc", "m.sc"]
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        line_lower = line_clean.lower()
        if any(re.search(r'\b' + re.escape(kw) + r'\b', line_lower) for kw in edu_keywords):
            if not any(x in line_lower for x in ["work", "experience", "employment", "job", "position", "role"]):
                fallback_lines.append(line_clean)
                if len(fallback_lines) >= 2:
                    break
    if fallback_lines:
        return ", ".join(fallback_lines)
        
    return None

def extract_experience(text):
    """
    Estimate years of experience by matching patterns like "5+ years of experience".
    Returns a float representing years, or 0.0 if not found.
    """
    experience_patterns = [
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:professional|work|industry|job)?\s*(?:experience|exp)\b',
        r'(?:experience|exp)[:\s\-]+(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)'
    ]
    
    for pattern in experience_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            try:
                values = [float(val) for val in matches]
                return max(values)
            except ValueError:
                pass
    return 0.0

class ParserService:
    @staticmethod
    def parse_resume(file_path):
        """
        Extract raw text from PDF and parse key candidate details.
        """
        text = extract_text_from_pdf(file_path)
        
        # If text extraction fails completely or is empty, return defaults/filename-based name
        if not text.strip():
            filename = os.path.basename(file_path)
            return {
                "name": extract_name("", filename),
                "email": "",
                "phone": "",
                "education": "",
                "experience_years": 0.0,
                "skills": []
            }
            
        name = extract_name(text, file_path)
        email = extract_email(text)
        phone = extract_phone(text)
        skills = extract_skills(text)
        education = extract_education(text)
        experience_years = extract_experience(text)
        
        return {
            "name": name,
            "email": email or "",
            "phone": phone or "",
            "education": education or "",
            "experience_years": experience_years,
            "skills": skills
        }
