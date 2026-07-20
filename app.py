import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
import database

app = Flask(__name__)
# Load key from environment or fallback to a default secure key
app.secret_key = os.environ.get('SECRET_KEY', 'triageiq_super_secret_dev_key')

def login_required(f):
    """Decorator to require user session login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    """Decorator to restrict access based on user role ('patient' or 'doctor')."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get('role') != role:
                flash('Unauthorized access.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def process_triage(symptoms):
    """
    Evaluates symptoms to determine triage level, risk score, risk level, and risk factors.
    Delegates to triage_engine / ai_engine, with robust rule-based fallbacks.
    """
    try:
        from triage_engine import calculate_triage_level
        triage_level = calculate_triage_level(symptoms)
    except (ImportError, AttributeError):
        # Fallback triage rules based on severity
        has_severe = any(s['severity'] == 'severe' for s in symptoms)
        has_moderate = any(s['severity'] == 'moderate' for s in symptoms)
        if has_severe:
            triage_level = 'urgent'
        elif has_moderate:
            triage_level = 'semi-urgent'
        else:
            triage_level = 'non-urgent'
            
    try:
        from ai_engine import calculate_risk_score
        risk_score_val, risk_level, risk_factors = calculate_risk_score(symptoms)
    except (ImportError, AttributeError):
        # Fallback risk scoring rules
        severe_count = sum(1 for s in symptoms if s['severity'] == 'severe')
        moderate_count = sum(1 for s in symptoms if s['severity'] == 'moderate')
        
        score = min(100.0, severe_count * 35.0 + moderate_count * 15.0 + len(symptoms) * 5.0)
        
        if score >= 70.0:
            risk_level = 'high'
        elif score >= 35.0:
            risk_level = 'medium'
        else:
            risk_level = 'low'
            
        factors = []
        for s in symptoms:
            if s['severity'] == 'severe':
                factors.append(f"Severe {s['symptom_name']}")
        if not factors:
            factors.append("General symptom presentation")
            
        risk_score_val = score
        risk_factors = factors
        
    return triage_level, risk_score_val, risk_level, risk_factors

def generate_pdf_report(assessment_id):
    """
    Generates a PDF report file path for an assessment.
    Delegates to utils.pdf_report, with local text-file fallback generation.
    """
    try:
        from utils.pdf_report import create_pdf_report
        return create_pdf_report(assessment_id)
    except (ImportError, AttributeError):
        # Write dummy text-based PDF fallback in local storage
        reports_dir = os.path.join(os.path.dirname(__file__), 'uploads', 'reports')
        if not os.path.exists(reports_dir):
            os.makedirs(reports_dir)
            
        report_path = os.path.join(reports_dir, f"assessment_report_{assessment_id}.pdf")
        with open(report_path, 'w') as f:
            f.write(f"%PDF-1.4\n% Mock Triage Report PDF Content\nAssessment ID: {assessment_id}\n")
        return report_path

@app.route('/')
def index():
    """Homepage route."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login and user registration route."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'register':
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            role = request.form.get('role', 'patient')
            
            if not username or not email or not password:
                flash('All registration fields are required.', 'danger')
                return render_template('login.html')
                
            user_id = database.create_user(username, email, password, role)
            if user_id:
                flash('Registration successful! Please log in.', 'success')
            else:
                flash('Username or email already exists.', 'danger')
                
        elif action == 'login':
            username = request.form.get('username')
            password = request.form.get('password')
            
            user = database.login_user(username, password)
            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                
                flash(f'Welcome back, {user["username"]}!', 'success')
                if user['role'] == 'doctor':
                    return redirect(url_for('doctor'))
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid credentials. Please try again.', 'danger')
                
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Clears user session and logs out."""
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard showing medical history and status summary."""
    if session.get('role') == 'doctor':
        return redirect(url_for('doctor'))
        
    conn = database.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM patients WHERE user_id = ?", (session['user_id'],))
        patient = cursor.fetchone()
        
        if not patient:
            flash('Please complete your medical registration first.', 'info')
            return redirect(url_for('new_assessment'))
            
        patient_id = patient['id']
        patient_info = database.get_patient(patient_id)
        
        cursor.execute(
            """SELECT a.id, a.triage_level, a.created_at, rs.score_value, rs.risk_level 
               FROM assessments a
               LEFT JOIN risk_scores rs ON a.id = rs.assessment_id
               WHERE a.patient_id = ? 
               ORDER BY a.created_at DESC""", 
            (patient_id,)
        )
        assessments = cursor.fetchall()
        return render_template('dashboard.html', patient=patient_info, assessments=assessments, history_view=False)
    finally:
        conn.close()

@app.route('/new-assessment', methods=['GET', 'POST'])
@login_required
def new_assessment():
    """First-time patient intake / registration form."""
    if session.get('role') == 'doctor':
        flash('Medical staff cannot set up patient intake profiles.', 'warning')
        return redirect(url_for('doctor'))
        
    conn = database.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM patients WHERE user_id = ?", (session['user_id'],))
        patient = cursor.fetchone()
    finally:
        conn.close()
        
    if patient:
        # Profile exists, redirect user directly to assessment checklist
        return redirect(url_for('assessment'))
        
    if request.method == 'POST':
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        date_of_birth = request.form.get('date_of_birth')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if not first_name or not last_name or not date_of_birth or not gender:
            flash('All profile elements must be completed.', 'danger')
            return render_template('assessment.html', mode='profile')
            
        patient_id = database.add_patient(
            user_id=session['user_id'],
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            gender=gender,
            phone=phone,
            address=address
        )
        if patient_id:
            flash('Registration complete. Start triage assessment.', 'success')
            return redirect(url_for('assessment'))
        else:
            flash('Error setting up patient profile.', 'danger')
            
    return render_template('assessment.html', mode='profile')

@app.route('/assessment', methods=['GET', 'POST'])
@login_required
def assessment():
    """Triage assessment questions and symptoms checklist."""
    if session.get('role') == 'doctor':
        flash('Medical staff cannot take triage assessments.', 'warning')
        return redirect(url_for('doctor'))
        
    conn = database.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM patients WHERE user_id = ?", (session['user_id'],))
        patient = cursor.fetchone()
    finally:
        conn.close()
        
    if not patient:
        return redirect(url_for('new_assessment'))
        
    patient_id = patient['id']
    
    if request.method == 'POST':
        symptoms_list = request.form.getlist('symptoms')
        severities_list = request.form.getlist('severities')
        durations_list = request.form.getlist('durations')
        notes = request.form.get('notes')
        
        # Build structured symptom dicts
        symptoms_data = []
        for i in range(len(symptoms_list)):
            if symptoms_list[i].strip():
                severity = severities_list[i] if i < len(severities_list) else 'mild'
                try:
                    duration = int(durations_list[i]) if i < len(durations_list) else 24
                except ValueError:
                    duration = 24
                symptoms_data.append({
                    'symptom_name': symptoms_list[i].strip(),
                    'severity': severity,
                    'duration_hours': duration
                })
                
        if not symptoms_data:
            flash('Please specify at least one health symptom.', 'danger')
            return render_template('assessment.html', mode='symptoms')
            
        # Process and evaluate triage levels
        triage_level, risk_score_val, risk_level, risk_factors = process_triage(symptoms_data)
        
        risk_score = {
            'score_value': risk_score_val,
            'risk_level': risk_level,
            'risk_factors': ", ".join(risk_factors)
        }
        
        try:
            assessment_id = database.save_assessment(
                patient_id=patient_id,
                triage_level=triage_level,
                notes=notes,
                symptoms=symptoms_data,
                risk_score=risk_score
            )
            
            # Auto-generate clinical PDF report
            report_path = generate_pdf_report(assessment_id)
            if report_path:
                database.save_report(assessment_id, 'pdf_report', report_path)
                
            return redirect(url_for('result', id=assessment_id))
        except Exception as e:
            flash(f'Failed to store triage session: {str(e)}', 'danger')
            
    return render_template('assessment.html', mode='symptoms')

@app.route('/result')
@login_required
def result():
    """Triage assessment result summary."""
    assessment_id = request.args.get('id')
    if not assessment_id:
        flash('Missing triage ID parameters.', 'danger')
        return redirect(url_for('dashboard'))
        
    assessment = database.get_assessment(assessment_id)
    if not assessment:
        flash('Specified triage assessment records not found.', 'danger')
        return redirect(url_for('dashboard'))
        
    # User authorization verification
    if session.get('role') != 'doctor':
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM patients WHERE user_id = ?", (session['user_id'],))
            patient = cursor.fetchone()
        finally:
            conn.close()
            
        if not patient or assessment['patient_id'] != patient['id']:
            flash('Access authorization denied.', 'danger')
            return redirect(url_for('dashboard'))
            
    return render_template('result.html', assessment=assessment)

@app.route('/history')
@login_required
def history():
    """Assessment historical record view."""
    if session.get('role') == 'doctor':
        flash('Medical staff does not hold a personal history ledger.', 'warning')
        return redirect(url_for('doctor'))
        
    conn = database.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM patients WHERE user_id = ?", (session['user_id'],))
        patient = cursor.fetchone()
        
        if not patient:
            return redirect(url_for('new_assessment'))
            
        cursor.execute(
            """SELECT a.id, a.triage_level, a.created_at, rs.score_value, rs.risk_level 
               FROM assessments a
               LEFT JOIN risk_scores rs ON a.id = rs.assessment_id
               WHERE a.patient_id = ? 
               ORDER BY a.created_at DESC""", 
            (patient['id'],)
        )
        assessments = cursor.fetchall()
        return render_template('dashboard.html', assessments=assessments, history_view=True)
    finally:
        conn.close()

@app.route('/report/<id>')
@login_required
def report(id):
    """Retrieve and download PDF report for assessments."""
    try:
        report_id = int(id)
    except ValueError:
        flash('Invalid report reference format.', 'danger')
        return redirect(url_for('dashboard'))
        
    conn = database.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reports WHERE id = ?", (report_id,))
        report_rec = cursor.fetchone()
    finally:
        conn.close()
        
    if not report_rec:
        flash('Report reference records not found.', 'danger')
        return redirect(url_for('dashboard'))
        
    file_path = report_rec['file_path']
    if not os.path.exists(file_path):
        flash('Local file representation missing from server storage.', 'danger')
        return redirect(url_for('dashboard'))
        
    return send_file(file_path, as_attachment=True)

@app.route('/doctor')
@login_required
@role_required('doctor')
def doctor():
    """Doctor dashboard displaying all patient records and triage summaries."""
    query = request.args.get('search', '').strip()
    
    conn = database.get_db_connection()
    try:
        if query:
            patients = database.search_patient(query)
        else:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT p.*, u.username, u.email 
                   FROM patients p 
                   LEFT JOIN users u ON p.user_id = u.id"""
            )
            patients = cursor.fetchall()
            
        cursor = conn.cursor()
        cursor.execute(
            """SELECT a.id, a.triage_level, a.created_at, p.first_name, p.last_name, 
                      rs.score_value, rs.risk_level
               FROM assessments a
               JOIN patients p ON a.patient_id = p.id
               LEFT JOIN risk_scores rs ON a.id = rs.assessment_id
               ORDER BY a.created_at DESC"""
        )
        recent_assessments = cursor.fetchall()
    finally:
        conn.close()
        
    return render_template(
        'doctor.html', 
        patients=patients, 
        recent_assessments=recent_assessments, 
        search_query=query
    )

if __name__ == '__main__':
    # Default Flask execution config
    app.run(debug=True, host='0.0.0.0', port=5000)
