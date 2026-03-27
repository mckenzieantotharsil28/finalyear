import re
import spacy
from PyPDF2 import PdfReader
import docx

# Load spaCy model (user might need to run: python -m spacy download en_core_web_sm)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("WARNING: 'en_core_web_sm' model not found. Some NLP features might be limited.")
    # Fallback to avoid breaking on import; in production, we should auto-download or fail gracefully
    nlp = spacy.blank("en")

def extract_text_from_pdf(pdf_path):
    """Extracts text from a given PDF file."""
    text = ""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            if page.extract_text():
                text += page.extract_text() + " "
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_text_from_docx(docx_path):
    """Extracts text from a given DOCX file."""
    text = ""
    try:
        doc = docx.Document(docx_path)
        for para in doc.paragraphs:
            text += para.text + " "
    except Exception as e:
        print(f"Error reading DOCX: {e}")
    return text

def extract_email(text):
    """Extracts email address using Regex."""
    email_regex = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    matches = re.findall(email_regex, text)
    return matches[0] if matches else None

def extract_phone(text):
    """Extracts phone number using Regex."""
    phone_regex = r'\+?\d{1,3}?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    matches = re.findall(phone_regex, text)
    return matches[0] if matches else None

def extract_name(text):
    """Extracts candidate name using spaCy NER."""
    # Since text can be messy, we limit the search size for NER to the first few hundred chars 
    # as names are usually at the top of resumes.
    top_text = text[:1000] 
    doc = nlp(top_text)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
    return None

def extract_skills(text):
    """Extracts skills based on keyword matching."""
    # In a real-world scenario, this list would be comprehensive or loaded from a DB/API.
    common_skills = [
        'python', 'java', 'sql', 'c++', 'machine learning', 'data science', 
        'flask', 'javascript', 'html', 'css', 'nlp', 'react', 'aws', 'docker', 
        'django', 'nodejs', 'express', 'git', 'linux'
    ]
    found_skills = []
    text_lower = text.lower()
    for skill in common_skills:
        # Check boundary words to avoid partial matches
        if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
            found_skills.append(skill.title())
    return ", ".join(found_skills) if found_skills else "No standard skills detected"

def parse_resume(file_path):
    """Main function to parse resume and return structured data dictionary."""
    if file_path.lower().endswith('.pdf'):
        text = extract_text_from_pdf(file_path)
    elif file_path.lower().endswith(('.docx', '.doc')):
        text = extract_text_from_docx(file_path)
    else:
        text = ""

    return {
        'name': extract_name(text),
        'email': extract_email(text),
        'phone': extract_phone(text),
        'skills': extract_skills(text),
        'education': "NLP Education extraction pending", 
        'experience': "NLP Experience extraction pending"
    }
