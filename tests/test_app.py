import os
import sys
import unittest
import tempfile
from urllib.parse import urlparse, parse_qs

# Override database location BEFORE importing database or app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import database

# Generate temporary isolated database
db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
db_path = db_file.name
db_file.close()

database.DATABASE_PATH = db_path
database.init_db()

# Now import the Flask app safely
from app import app

class TestFlaskApplication(unittest.TestCase):
    """
    Integration tests covering Flask routes, sessions, registrations,
    profile creation, vital evaluations, and reports.
    """
    @classmethod
    def tearDownClass(cls):
        # Remove temporary database
        if os.path.exists(db_path):
            try:
                os.remove(db_path)
            except OSError:
                pass

    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret'
        self.client = app.test_client()

        # Wipe tables between test runs to ensure independent validations
        conn = database.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reports;")
        cursor.execute("DELETE FROM risk_scores;")
        cursor.execute("DELETE FROM symptoms;")
        cursor.execute("DELETE FROM assessments;")
        cursor.execute("DELETE FROM patients;")
        cursor.execute("DELETE FROM users;")
        conn.commit()
        conn.close()

    def register_and_login(self, username, password, role="patient", email=None):
        """Helper to create a user and authenticate session."""
        email = email or f"{username}@test.com"
        # 1. Post Registration
        self.client.post('/login', data={
            'action': 'register',
            'username': username,
            'email': email,
            'password': password,
            'role': role
        }, follow_redirects=True)

        # 2. Post Login Authentication
        return self.client.post('/login', data={
            'action': 'login',
            'username': username,
            'password': password
        }, follow_redirects=True)

    def test_01_landing_page(self):
        """Test landing page renders and contains branding text."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"TRIAGEIQ", response.data)

    def test_02_login_page_renders(self):
        """Test login templates render form elements."""
        response = self.client.get('/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign In", response.data)

    def test_03_registration_and_login(self):
        """Test registration flow and redirect to dashboard on login."""
        response = self.register_and_login("pat1", "password123")
        self.assertEqual(response.status_code, 200)
        # Authenticated patient should land on the registration redirect or profile
        self.assertIn(b"Dashboard", response.data)

    def test_04_patient_profile_flow(self):
        """Test completing demographic patient setup forms."""
        self.register_and_login("pat2", "password123")
        
        # Complete patient registration details
        response = self.client.post('/new-assessment', data={
            'first_name': 'John',
            'last_name': 'Smith',
            'date_of_birth': '1990-05-15',
            'gender': 'male',
            'phone': '555-0999',
            'address': '789 Main St'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        # Should now be on the symptoms triage form
        self.assertIn(b"Symptom Triage Assessment", response.data)

    def test_05_assessment_submission(self):
        """Test submitting clinical symptoms/vitals and retrieving predictions."""
        self.register_and_login("pat3", "password123")
        
        # 1. Complete Demographic intake first
        self.client.post('/new-assessment', data={
            'first_name': 'Alice',
            'last_name': 'Wonder',
            'date_of_birth': '1988-11-20',
            'gender': 'female',
            'phone': '555-4321',
            'address': '12 Wonderland Rd'
        })

        # 2. Complete Symptom & Vital survey
        response = self.client.post('/assessment', data={
            'temperature': '101.5',
            'heart_rate': '95',
            'respiratory_rate': '18',
            'oxygen_saturation': '96',
            'blood_pressure': '130/85',
            'symptoms': 'fever',
            'severities': 'moderate',
            'durations': '48',
            'notes': 'Experiencing persistent high fevers'
        }, follow_redirects=False) # Capture redirection response

        # Should redirect to results page
        self.assertEqual(response.status_code, 302)
        parsed_url = urlparse(response.location)
        self.assertEqual(parsed_url.path, '/result')

    def test_06_report_download(self):
        """Test PDF report downloads."""
        self.register_and_login("pat4", "password123")
        
        # Complete intake
        self.client.post('/new-assessment', data={
            'first_name': 'Bob',
            'last_name': 'Builder',
            'date_of_birth': '1985-02-04',
            'gender': 'male',
            'phone': '555-1111',
            'address': '22 Construct Ave'
        })

        # Submit symptoms
        resp = self.client.post('/assessment', data={
            'temperature': '98.6',
            'heart_rate': '72',
            'respiratory_rate': '16',
            'oxygen_saturation': '99',
            'blood_pressure': '120/80',
            'symptoms': 'cough',
            'severities': 'mild',
            'durations': '24',
            'notes': 'Occasional dry cough'
        })
        
        # Query generated assessment ID from redirection parameter
        parsed = urlparse(resp.location)
        queries = parse_qs(parsed.query)
        assessment_id = queries['id'][0]

        # Try to download report
        report_resp = self.client.get(f'/report/{assessment_id}')
        self.assertEqual(report_resp.status_code, 200)
        self.assertIn('attachment', report_resp.headers.get('Content-Disposition', ''))

    def test_07_doctor_panel_restrictions(self):
        """Test patient/doctor authentication checks on clinical board pages."""
        # 1. Patient user should be denied access to Doctor panel and redirected
        self.register_and_login("pat5", "password123", role="patient")
        pat_response = self.client.get('/doctor', follow_redirects=True)
        self.assertIn(b"Clinical Dashboard", pat_response.data) # redirected back to patient dashboard

        # Logout patient
        self.client.get('/logout')

        # 2. Doctor user should access Doctor panel board page successfully
        self.register_and_login("doc1", "password123", role="doctor")
        doc_response = self.client.get('/doctor')
        self.assertEqual(doc_response.status_code, 200)
        self.assertIn(b"Clinical Staff Board", doc_response.data)

if __name__ == '__main__':
    unittest.main()
