from typing import List, Dict, Any, Optional

class SymptomChecker:
    """
    Symptom verification and categorization module for TRIAGEIQ.
    Manages client-reported symptoms, categorizes them, validates inputs against 
    a symptom knowledge base, and computes clinical symptom scores.
    """
    # Predefined clinical symptoms knowledge base
    DATABASE: Dict[str, Dict[str, Any]] = {
        "fever": {"category": "General", "severity": "medium", "base_score": 20},
        "cough": {"category": "Respiratory", "severity": "mild", "base_score": 10},
        "chest pain": {"category": "Cardiovascular", "severity": "severe", "base_score": 50},
        "headache": {"category": "Neurological", "severity": "mild", "base_score": 10},
        "dizziness": {"category": "Neurological", "severity": "medium", "base_score": 20},
        "vomiting": {"category": "Gastrointestinal", "severity": "medium", "base_score": 20},
        "fatigue": {"category": "General", "severity": "mild", "base_score": 10},
        "difficulty breathing": {"category": "Respiratory", "severity": "severe", "base_score": 50},
        "sore throat": {"category": "Respiratory", "severity": "mild", "base_score": 10},
        "stomach pain": {"category": "Gastrointestinal", "severity": "medium", "base_score": 20}
    }

    def __init__(self, patient_symptoms: Optional[List[Dict[str, Any]]] = None) -> None:
        """
        Initializes SymptomChecker with optional patient symptoms.
        """
        self._symptoms: Dict[str, Dict[str, Any]] = {}
        if patient_symptoms:
            for s in patient_symptoms:
                name = s.get("symptom_name")
                if name:
                    self.add_symptom(
                        symptom_name=name,
                        severity=s.get("severity"),
                        duration_hours=s.get("duration_hours", 24)
                    )

    def add_symptom(self, symptom_name: str, severity: Optional[str] = None, duration_hours: int = 24) -> bool:
        """
        Validates, de-duplicates, and adds a symptom to the checker.
        Returns True if added successfully, False otherwise.
        """
        norm_name = symptom_name.lower().strip()
        if not self.validate_symptom(norm_name):
            return False
            
        # Assign base severity if not defined or malformed
        if not severity:
            severity = self.get_symptom_severity(norm_name) or "mild"
        else:
            severity = severity.lower().strip()
            if severity not in {"mild", "moderate", "severe"}:
                severity = "mild"
                
        # Deduplication and insertion
        title_name = symptom_name.title().strip()
        self._symptoms[norm_name] = {
            "symptom_name": title_name,
            "severity": severity,
            "duration_hours": duration_hours,
            "category": self.categorize_symptom(norm_name)
        }
        return True

    def remove_symptom(self, symptom_name: str) -> bool:
        """
        Removes a symptom by name. Returns True if removed, False otherwise.
        """
        norm_name = symptom_name.lower().strip()
        if norm_name in self._symptoms:
            del self._symptoms[norm_name]
            return True
        return False

    def clear_symptoms(self) -> None:
        """
        Removes all stored symptoms.
        """
        self._symptoms.clear()

    def get_symptoms(self) -> List[Dict[str, Any]]:
        """
        Returns a list of all currently recorded symptoms.
        """
        return list(self._symptoms.values())

    @classmethod
    def validate_symptom(cls, symptom_name: str) -> bool:
        """
        Verifies if a symptom name exists in the predefined database.
        """
        norm_name = symptom_name.lower().strip()
        return norm_name in cls.DATABASE

    @classmethod
    def categorize_symptom(cls, symptom_name: str) -> Optional[str]:
        """
        Retrieves the medical category for a verified symptom name.
        """
        norm_name = symptom_name.lower().strip()
        if cls.validate_symptom(norm_name):
            return cls.DATABASE[norm_name]["category"]
        return None

    @classmethod
    def get_symptom_severity(cls, symptom_name: str) -> Optional[str]:
        """
        Retrieves the clinical severity level for a verified symptom name.
        """
        norm_name = symptom_name.lower().strip()
        if cls.validate_symptom(norm_name):
            return cls.DATABASE[norm_name]["severity"]
        return None

    @classmethod
    def search_symptoms(cls, query: str) -> List[str]:
        """
        Searches the symptom database matching a text query string.
        """
        norm_query = query.lower().strip()
        if not norm_query:
            return []
        return [
            name.title() for name in cls.DATABASE.keys()
            if norm_query in name
        ]

    def calculate_symptom_score(self) -> float:
        """
        Calculates cumulative triage score values based on symptom severity multipliers.
        """
        total_score = 0.0
        severity_multipliers = {
            "mild": 1.0,
            "moderate": 1.5,
            "severe": 2.5
        }
        
        for norm_name, details in self._symptoms.items():
            base = self.DATABASE[norm_name]["base_score"]
            multiplier = severity_multipliers.get(details["severity"], 1.0)
            total_score += base * multiplier
            
        return round(total_score, 1)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes SymptomChecker state into a dictionary.
        """
        return {
            "symptoms": self.get_symptoms(),
            "total_score": self.calculate_symptom_score(),
            "symptom_count": len(self._symptoms)
        }
