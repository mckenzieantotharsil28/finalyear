import os
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from models import db, Candidate, OTP
from utils.nlp_utils import parse_resume
from utils.otp_utils import generate_otp, send_email_otp, send_sms_otp
from utils.ranking import calculate_score
from flask_mail import Mail
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Configurations
app.config['SECRET_KEY'] = 'supersecretkey_dev'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resume_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload configs
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Mail configs
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'mock@test.com')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'superpass')

mail = Mail(app)
db.init_app(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Ensure database tables are created
with app.app_context():
    db.create_all()

@app.route('/', methods=['GET', 'POST'])
def upload_resume():
    """Route to handle resume upload and initial processing."""
    if request.method == 'POST':
        if 'resume' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        
        file = request.files['resume']
        if file.filename == '':
            flash('No selected file', 'warning')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Module 1: Extract Data via NLP
            parsed_data = parse_resume(filepath)
            
            if not parsed_data['email']:
                flash('Could not extract email from resume. Email is required for OTP authentication.', 'danger')
                # Remove file if parsing failed critically
                os.remove(filepath)
                return redirect(request.url)

            # Check for duplicates based on email
            existing_candidate = Candidate.query.filter_by(email=parsed_data['email']).first()
            
            # Module 4: Ranking System
            required_skills = "Python, Flask, NLP, HTML, CSS, JavaScript"
            score = calculate_score(parsed_data['skills'], required_skills)
            
            if existing_candidate:
                # Update existing candidate instead of blocking
                existing_candidate.name = parsed_data['name']
                existing_candidate.phone = parsed_data['phone']
                existing_candidate.skills = parsed_data['skills']
                existing_candidate.score = score
                existing_candidate.is_verified = False # Reset verification
                existing_candidate.resume_path = filepath
                db.session.commit()
                candidate_target = existing_candidate
                flash('Existing profile updated. Please verify your new OTPs.', 'info')
            else:
                # Save New Candidate to DB
                new_candidate = Candidate(
                    name=parsed_data['name'],
                    email=parsed_data['email'],
                    phone=parsed_data['phone'],
                    skills=parsed_data['skills'],
                    education=parsed_data['education'],
                    experience=parsed_data['experience'],
                    score=score,
                    resume_path=filepath
                )
                db.session.add(new_candidate)
                db.session.commit()
                candidate_target = new_candidate
                
            # Basic Authenticity check
            if not parsed_data['name'] or not parsed_data['phone']:
                flash('Warning: Could not extract Name or Phone perfectly. Data might be incomplete.', 'warning')
            
            # Generate and Send OTPs (Module 2)
            email_otp = generate_otp()
            sms_otp = generate_otp()
            
            new_otp_record = OTP(candidate_id=candidate_target.id, email_otp=email_otp, sms_otp=sms_otp)
            db.session.add(new_otp_record)
            db.session.commit()
            
            send_email_otp(mail, candidate_target.email, email_otp)
            if candidate_target.phone:
                send_sms_otp(candidate_target.phone, sms_otp)
                
            flash('Resume processed! Please verify your Email and Phone via the OTPs sent.', 'success')
            return redirect(url_for('verify_otp', candidate_id=candidate_target.id))
            
    return render_template('upload.html')

@app.route('/verify/<int:candidate_id>', methods=['GET', 'POST'])
def verify_otp(candidate_id):
    """Route to handle dual-channel OTP verification."""
    candidate = Candidate.query.get_or_404(candidate_id)
    otp_record = OTP.query.filter_by(candidate_id=candidate.id).order_by(OTP.id.desc()).first()
    
    if request.method == 'POST':
        input_email_otp = request.form.get('email_otp', '').strip()
        input_sms_otp = request.form.get('sms_otp', '').strip()
        
        # Verify both OTPs before proceeding
        if input_email_otp == otp_record.email_otp and input_sms_otp == otp_record.sms_otp:
            candidate.is_verified = True
            db.session.commit()
            flash('Verification successful! Your profile is securely added to the system.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid OTPs provided. Please try again.', 'danger')
            
    return render_template('verify.html', candidate=candidate)

@app.route('/dashboard')
def dashboard():
    """Admin Dashboard showing validated and ranked candidates."""
    search = request.args.get('search')
    if search:
        # Filter options
        candidates = Candidate.query.filter(
            Candidate.skills.contains(search) | Candidate.name.contains(search)
        ).order_by(Candidate.score.desc()).all()
    else:
        # Rank by score descending and show display all
        candidates = Candidate.query.order_by(Candidate.score.desc()).all()
        
    return render_template('dashboard.html', candidates=candidates)

if __name__ == '__main__':
    # Start the server (ensure debug=True for dev)
    print("Starting AI Resume Verification Server...")
    app.run(host='0.0.0.0', port=5000, debug=True)
