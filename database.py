import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

# Path configuration
DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'database', 'triage.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), 'database', 'schema.sql')

def get_db_connection():
    """Establish and return a connection to the SQLite database with Foreign Key support."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Automatically initialize the SQLite database using schema.sql if database is uninitialized."""
    # Ensure database directory exists
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # Check if critical table 'users' exists to detect if schema needs to be loaded
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
        schema_exists = cursor.fetchone()
        
        if not schema_exists:
            if os.path.exists(SCHEMA_PATH):
                with open(SCHEMA_PATH, 'r') as f:
                    schema_sql = f.read()
                conn.executescript(schema_sql)
                conn.commit()
            else:
                raise FileNotFoundError(f"Schema file not found at: {SCHEMA_PATH}")
    finally:
        conn.close()

# Auto-initialize the database schema
init_db()

def create_user(username, email, password, role):
    """
    Create a new user with hashed password.
    Returns: user_id (int) if successful, None if username/email already exists.
    """
    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (username, email, password_hash, role)
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def login_user(username, password):
    """
    Authenticate a user.
    Returns: sqlite3.Row user details if successful, None if verification fails.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        if user and check_password_hash(user['password_hash'], password):
            return user
        return None
    finally:
        conn.close()

def add_patient(user_id, first_name, last_name, date_of_birth, gender, phone=None, address=None):
    """
    Add a new patient.
    Returns: patient_id (int) if successful, None if user_id uniqueness fails.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO patients (user_id, first_name, last_name, date_of_birth, gender, phone, address) 
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, first_name, last_name, date_of_birth, gender, phone, address)
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_patient(patient_id):
    """
    Fetch a patient profile by patient_id.
    Returns: sqlite3.Row of patient data, or None if not found.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT p.*, u.username, u.email 
               FROM patients p 
               LEFT JOIN users u ON p.user_id = u.id 
               WHERE p.id = ?""",
            (patient_id,)
        )
        return cursor.fetchone()
    finally:
        conn.close()

def save_assessment(patient_id, triage_level, notes=None, doctor_id=None, symptoms=None, risk_score=None):
    """
    Save a patient triage assessment including symptoms and risk scores.
    Transactions are handled atomically.
    - symptoms: list of dicts: [{'symptom_name': 'cough', 'severity': 'mild', 'duration_hours': 24}, ...]
    - risk_score: dict: {'score_value': 85.0, 'risk_level': 'high', 'risk_factors': 'elderly, fever'}
    Returns: assessment_id (int) if successful.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # Save main assessment record
        cursor.execute(
            """INSERT INTO assessments (patient_id, triage_level, notes, doctor_id) 
               VALUES (?, ?, ?, ?)""",
            (patient_id, triage_level, notes, doctor_id)
        )
        assessment_id = cursor.lastrowid
        
        # Save symptoms if provided
        if symptoms:
            for s in symptoms:
                cursor.execute(
                    """INSERT INTO symptoms (assessment_id, symptom_name, severity, duration_hours) 
                       VALUES (?, ?, ?, ?)""",
                    (assessment_id, s.get('symptom_name'), s.get('severity'), s.get('duration_hours'))
                )
                
        # Save risk score if provided
        if risk_score:
            cursor.execute(
                """INSERT INTO risk_scores (assessment_id, score_value, risk_level, risk_factors) 
                   VALUES (?, ?, ?, ?)""",
                (assessment_id, risk_score.get('score_value'), risk_score.get('risk_level'), risk_score.get('risk_factors'))
            )
            
        conn.commit()
        return assessment_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_assessment(assessment_id):
    """
    Retrieve full assessment data (including symptoms, risk score, and reports).
    Returns: dict of assessment details or None.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Main assessment info
        cursor.execute(
            """SELECT a.*, p.first_name, p.last_name, p.date_of_birth, p.gender, 
                      rs.score_value, rs.risk_level, rs.risk_factors 
               FROM assessments a
               JOIN patients p ON a.patient_id = p.id
               LEFT JOIN risk_scores rs ON a.id = rs.assessment_id
               WHERE a.id = ?""",
            (assessment_id,)
        )
        assessment = cursor.fetchone()
        
        if not assessment:
            return None
            
        assessment_dict = dict(assessment)
        
        # Associated Symptoms
        cursor.execute(
            "SELECT symptom_name, severity, duration_hours FROM symptoms WHERE assessment_id = ?",
            (assessment_id,)
        )
        assessment_dict['symptoms'] = [dict(row) for row in cursor.fetchall()]
        
        # Associated Reports
        cursor.execute(
            "SELECT id, report_type, file_path, created_at FROM reports WHERE assessment_id = ?",
            (assessment_id,)
        )
        assessment_dict['reports'] = [dict(row) for row in cursor.fetchall()]
        
        return assessment_dict
    finally:
        conn.close()

def save_report(assessment_id, report_type, file_path):
    """
    Save a clinical report path.
    Returns: report_id (int) if successful.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO reports (assessment_id, report_type, file_path) 
               VALUES (?, ?, ?)""",
            (assessment_id, report_type, file_path)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def search_patient(query):
    """
    Search patients by name, phone, or linked user email.
    Returns: list of sqlite3.Row patient matches.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        search_term = f"%{query}%"
        cursor.execute(
            """SELECT p.*, u.username, u.email 
               FROM patients p 
               LEFT JOIN users u ON p.user_id = u.id 
               WHERE p.first_name LIKE ? 
                  OR p.last_name LIKE ? 
                  OR p.phone LIKE ? 
                  OR u.email LIKE ?""",
            (search_term, search_term, search_term, search_term)
        )
        return cursor.fetchall()
    finally:
        conn.close()

def delete_patient(patient_id):
    """
    Delete a patient record. Cascades to assessments, symptoms, risk scores, and reports.
    Returns: True if patient deleted, False otherwise.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()

def update_patient(patient_id, **kwargs):
    """
    Dynamically update patient profile parameters.
    Returns: True if updated successfully, False if fields invalid or patient not found.
    """
    valid_fields = {'first_name', 'last_name', 'date_of_birth', 'gender', 'phone', 'address'}
    update_data = {k: v for k, v in kwargs.items() if k in valid_fields}
    
    if not update_data:
        return False
        
    set_clause = ", ".join([f"{field} = ?" for field in update_data.keys()])
    params = list(update_data.values())
    params.append(patient_id)
    
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"UPDATE patients SET {set_clause} WHERE id = ?",
            params
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()
