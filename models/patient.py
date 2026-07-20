import json
from datetime import datetime

class Patient:
    """
    Represents a patient profile in the TRIAGEIQ system.
    """
    def __init__(
        self, 
        patient_id, 
        name, 
        age, 
        gender, 
        blood_group=None, 
        phone=None, 
        address=None, 
        medical_history=None
    ):
        self.patient_id = patient_id
        self.name = name
        self.age = age
        self.gender = gender
        self.blood_group = blood_group
        self.phone = phone
        self.address = address
        
        # Standardize medical history parsing (accepts JSON string, list, or comma-separated values)
        if isinstance(medical_history, str):
            try:
                self.medical_history = json.loads(medical_history)
            except json.JSONDecodeError:
                self.medical_history = [h.strip() for h in medical_history.split(',') if h.strip()]
        else:
            self.medical_history = medical_history if medical_history is not None else []

    def to_dict(self):
        """
        Converts the Patient object into a JSON-serializable dictionary representation.
        """
        return {
            "patient_id": self.patient_id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "blood_group": self.blood_group,
            "phone": self.phone,
            "address": self.address,
            "medical_history": self.medical_history
        }

    @classmethod
    def from_dict(cls, data):
        """
        Factory method to instantiate a Patient object from a dictionary or database row representation.
        """
        if not data:
            return None
            
        # Parse names: support combined 'name' or separate 'first_name' / 'last_name' from SQLite schema
        name = data.get("name")
        if not name and ("first_name" in data or "last_name" in data):
            name = f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
            
        # Calculate age if only date_of_birth is present in the database row
        age = data.get("age")
        if age is None and "date_of_birth" in data:
            try:
                dob = datetime.strptime(data["date_of_birth"], "%Y-%m-%d")
                today = datetime.today()
                age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            except Exception:
                age = None
                
        return cls(
            patient_id=data.get("patient_id") or data.get("id"),
            name=name,
            age=age,
            gender=data.get("gender"),
            blood_group=data.get("blood_group"),
            phone=data.get("phone"),
            address=data.get("address"),
            medical_history=data.get("medical_history") or data.get("risk_factors")
        )
