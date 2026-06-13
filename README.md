# HireLens – AI-Powered Hiring Assistant

HireLens is an intelligent hiring platform that helps recruiters streamline candidate evaluation using automated resume parsing, ATS scoring, skill-gap analysis, and candidate ranking.

The platform enables recruiters to upload resumes, create job descriptions, evaluate candidates against role requirements, and identify the strongest matches through a modern dashboard.

---

## Features

### Resume Parsing

* Upload candidate resumes (PDF)
* Automatic extraction of:

  * Name
  * Email
  * Phone Number
  * Skills
  * Education
  * Experience

### Job Management

* Create and manage job descriptions
* Define required skills and role requirements
* Select an active job for candidate evaluation

### ATS Scoring Engine

* Evaluate candidates against job requirements
* Calculate compatibility scores
* Rank candidates based on match percentage

### Skill Gap Analysis

* Identify matched skills
* Highlight missing skills
* Generate actionable recruiter insights

### Candidate Intelligence Center

* Detailed candidate profiles
* ATS compatibility breakdown
* Skill match visualization
* Candidate ranking position
* Resume download support

### Recruiter Dashboard

* Candidate pipeline overview
* Top-ranked candidates table
* Highest ATS scorer tracking
* Average ATS score analytics
* Application status tracking

---

## Tech Stack

### Backend

* Python
* Flask
* SQLAlchemy
* SQLite

### Frontend

* HTML5
* CSS3
* Bootstrap
* Jinja2 Templates

### AI / Processing

* Resume Parsing
* ATS Compatibility Scoring
* Skill Matching Engine
* Candidate Ranking System

---

## Project Structure

```text
HireLens/
│
├── routes/
│   ├── candidate_routes.py
│   ├── dashboard_routes.py
│   └── job_routes.py
│
├── services/
│   ├── ats_service.py
│   └── resume_parser.py
│
├── templates/
│   ├── dashboard.html
│   ├── candidates.html
│   ├── candidate_detail.html
│   └── ...
│
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/
│
├── models/
├── instance/
├── app.py
└── requirements.txt
```

---

## Installation

### Clone Repository

```bash
git clone https://github.com/thoatejaswini03/HireLens.git
cd HireLens
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

Mac/Linux:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
python app.py
```

Application will start at:

```text
http://127.0.0.1:5000
```

---

## Workflow

### Step 1

Upload Candidate Resume

### Step 2

Create Job Description

### Step 3

Select Active Job

### Step 4

Generate ATS Scores

### Step 5

Analyze Skill Gaps

### Step 6

Review Candidate Rankings

### Step 7

Make Hiring Decisions

---

## Screenshots

Add screenshots here:

* Home Page
* Recruiter Dashboard
* Candidate Directory
* Candidate Intelligence Center
* ATS Ranking Table

---

## Future Enhancements

* Semantic Resume Matching
* LLM-Based Candidate Summaries
* Interview Question Generation
* Recruiter Copilot Assistant
* Email Automation
* Multi-Recruiter Support
* Cloud Deployment

---

## Learning Outcomes

Through this project I gained experience in:

* Full Stack Development
* Flask Application Architecture
* Database Design
* Resume Parsing Systems
* ATS Scoring Concepts
* Candidate Ranking Algorithms
* Dashboard Development
* UI/UX Design

---

## Author

**Tejaswini Thota**

GitHub: https://github.com/thotatejaswini03


