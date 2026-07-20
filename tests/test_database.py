import os
import sys
import unittest
import tempfile
import sqlite3

# Adjust path context to find database module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import database

class TestDatabaseModule(unittest.TestCase):
    """
    Unit tests for TRIAGEIQ database operations.
    Runs assertions inside isolated temporary SQLite databases.
    """
    @classmethod
    def setUpClass(cls):
        # Create a temporary SQLite database file
        cls.db_file = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        cls.db_path = cls.db_file.name
        cls.db_file.close()

        # Redirect database module path target to our isolated temp db
        database.DATABASE_PATH = cls.db_path
        # Trigger schema setups
        database.init_db()

    @classmethod
    def tearDownClass(cls):
        # Remove isolated database file on completion
        if os.path.exists(cls.db_path):
            try:
                os.remove(cls.db_path)
            except OSError:
                pass

    def test_01_db_connection(self):
        """Test database connection initialization and foreign key pragma setups."""
        conn = database.get_db_connection()
        self.assertIsInstance(conn, sqlite3.Connection)
        
        # Verify foreign keys pragma active status
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys;")
        fk_status = cursor.fetchone()[0]
        self.assertEqual(fk_status, 1)
        conn.close()

    def test_02_insert_operations(self):
        """Test user registration, patient profiles, and assessment insertions."""
        # 1. Create User
        user_id = database.create_user("testpat", "testpat@clinic.com", "secure123", "patient")
        self.assertIsNotNone(user_id)
        
        # Verify integrity constraint triggers on duplicate usernames
        dup_user = database.create_user("testpat", "other@clinic.com", "secure123", "patient")
        self.assertIsNone(dup_user)

        # 2. Insert Patient Profile
        patient_id = database.add_patient(
            user_id=user_id,
            first_name="Jane",
            last_name="Doe",
            date_of_birth="1995-08-12",
            gender="female",
            phone="555-8910",
            address="456 Clinical Ln"
        )
        self.assertIsNotNone(patient_id)

        # 3. Save Triage Assessment
        symptoms_dummy = [{'symptom_name': 'fever', 'severity': 'moderate', 'duration_hours': 12}]
        risk_score_dummy = {'score_value': 35.0, 'risk_level': 'medium', 'risk_factors': 'fever'}
        
        assessment_id = database.save_assessment(
            patient_id=patient_id,
            triage_level="urgent",
            notes="Requires clinic follow up",
            symptoms=symptoms_dummy,
            risk_score=risk_score_dummy
        )
        self.assertIsNotNone(assessment_id)

        # Retrieve and verify assessment structure details
        retrieved = database.get_assessment(assessment_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved['first_name'], "Jane")
        self.assertEqual(retrieved['score_value'], 35.0)
        self.assertEqual(len(retrieved['symptoms']), 1)

    def test_03_search_operations(self):
        """Test patient directory query searches."""
        # Query matching records
        results = database.search_patient("Jane")
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]['last_name'], "Doe")

        # Query non-matching strings
        empty_results = database.search_patient("NonExistentName")
        self.assertEqual(len(empty_results), 0)

    def test_04_update_operations(self):
        """Test updates on patient attributes."""
        # Find matches to extract IDs
        patient = database.search_patient("Jane")[0]
        p_id = patient['id']

        # Run update
        updated = database.update_patient(p_id, first_name="Janey", phone="555-0000")
        self.assertTrue(updated)

        # Verify attributes changed
        patient_refreshed = database.get_patient(p_id)
        self.assertEqual(patient_refreshed['first_name'], "Janey")
        self.assertEqual(patient_refreshed['phone'], "555-0000")

    def test_05_delete_operations(self):
        """Test cascade deletions on patient profiles."""
        patient = database.search_patient("Janey")[0]
        p_id = patient['id']

        # Verify active assessments exist before deletion
        conn = database.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM assessments WHERE patient_id = ?", (p_id,))
        count_before = cursor.fetchone()[0]
        self.assertGreater(count_before, 0)

        # Execute delete
        deleted = database.delete_patient(p_id)
        self.assertTrue(deleted)

        # Verify patient record no longer exists
        self.assertIsNone(database.get_patient(p_id))

        # Verify cascade triggered on assessments table
        cursor.execute("SELECT count(*) FROM assessments WHERE patient_id = ?", (p_id,))
        count_after = cursor.fetchone()[0]
        self.assertEqual(count_after, 0)
        conn.close()

if __name__ == '__main__':
    unittest.main()
