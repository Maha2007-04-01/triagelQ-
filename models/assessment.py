import json
from datetime import datetime
from typing import List, Dict, Any, Optional

class Assessment:
    """
    Represents a patient clinical triage assessment in the TRIAGEIQ system.
    """
    def __init__(
        self,
        assessment_id: Optional[int],
        patient_id: int,
        symptoms: List[Dict[str, Any]],
        age: int,
        gender: str,
        temperature: Optional[float] = None,
        heart_rate: Optional[int] = None,
        respiratory_rate: Optional[int] = None,
        oxygen_saturation: Optional[int] = None,
        blood_pressure: Optional[str] = None,
        chronic_diseases: Optional[List[str]] = None,
        allergies: Optional[List[str]] = None,
        pregnancy_status: bool = False,
        ai_prediction: Optional[str] = None,
        risk_level: Optional[str] = None,
        confidence_score: Optional[float] = None,
        doctor_speciality: Optional[str] = None,
        recommendation: Optional[str] = None,
        created_at: Optional[datetime] = None
    ) -> None:
        # Input Validation
        if not isinstance(patient_id, int):
            raise TypeError("patient_id must be an integer")
        if not isinstance(symptoms, list):
            raise TypeError("symptoms must be a list of symptom descriptions")
        if not isinstance(age, int) or age < 0:
            raise ValueError("age must be a non-negative integer")
        
        valid_genders = {'male', 'female', 'other'}
        if gender.lower() not in valid_genders:
            raise ValueError("gender must be 'male', 'female', or 'other'")
            
        self.assessment_id: Optional[int] = assessment_id
        self.patient_id: int = patient_id
        self.symptoms: List[Dict[str, Any]] = symptoms
        self.age: int = age
        self.gender: str = gender.lower()
        self.temperature: Optional[float] = temperature
        self.heart_rate: Optional[int] = heart_rate
        self.respiratory_rate: Optional[int] = respiratory_rate
        self.oxygen_saturation: Optional[int] = oxygen_saturation
        self.blood_pressure: Optional[str] = blood_pressure
        self.chronic_diseases: List[str] = chronic_diseases if chronic_diseases is not None else []
        self.allergies: List[str] = allergies if allergies is not None else []
        self.pregnancy_status: bool = pregnancy_status
        self.ai_prediction: Optional[str] = ai_prediction
        self.risk_level: Optional[str] = risk_level
        self.confidence_score: Optional[float] = confidence_score
        self.doctor_speciality: Optional[str] = doctor_speciality
        self.recommendation: Optional[str] = recommendation
        self.created_at: datetime = created_at if created_at is not None else datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the Assessment object into a dictionary representation.
        """
        return {
            "assessment_id": self.assessment_id,
            "patient_id": self.patient_id,
            "symptoms": self.symptoms,
            "age": self.age,
            "gender": self.gender,
            "temperature": self.temperature,
            "heart_rate": self.heart_rate,
            "respiratory_rate": self.respiratory_rate,
            "oxygen_saturation": self.oxygen_saturation,
            "blood_pressure": self.blood_pressure,
            "chronic_diseases": self.chronic_diseases,
            "allergies": self.allergies,
            "pregnancy_status": self.pregnancy_status,
            "ai_prediction": self.ai_prediction,
            "risk_level": self.risk_level,
            "confidence_score": self.confidence_score,
            "doctor_speciality": self.doctor_speciality,
            "recommendation": self.recommendation,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Assessment':
        """
        Creates an Assessment instance from a dictionary.
        """
        created_at_str = data.get("created_at")
        created_at = None
        if created_at_str:
            try:
                created_at = datetime.fromisoformat(created_at_str)
            except ValueError:
                try:
                    created_at = datetime.strptime(created_at_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    created_at = datetime.now()
                    
        # Parse symptoms if stored as JSON string or parsed row data
        symptoms = data.get("symptoms", [])
        if isinstance(symptoms, str):
            try:
                symptoms = json.loads(symptoms)
            except json.JSONDecodeError:
                symptoms = []
                
        # Parse chronic diseases if stored as string/JSON in DB
        chronic = data.get("chronic_diseases", [])
        if isinstance(chronic, str):
            try:
                chronic = json.loads(chronic)
            except json.JSONDecodeError:
                chronic = [c.strip() for c in chronic.split(',') if c.strip()]
                
        # Parse allergies if stored as string/JSON in DB
        allergies = data.get("allergies", [])
        if isinstance(allergies, str):
            try:
                allergies = json.loads(allergies)
            except json.JSONDecodeError:
                allergies = [a.strip() for a in allergies.split(',') if a.strip()]

        return cls(
            assessment_id=data.get("assessment_id") or data.get("id"),
            patient_id=int(data.get("patient_id", 0)),
            symptoms=symptoms,
            age=int(data.get("age", 0)),
            gender=data.get("gender", "other"),
            temperature=float(data["temperature"]) if data.get("temperature") is not None else None,
            heart_rate=int(data["heart_rate"]) if data.get("heart_rate") is not None else None,
            respiratory_rate=int(data["respiratory_rate"]) if data.get("respiratory_rate") is not None else None,
            oxygen_saturation=int(data["oxygen_saturation"]) if data.get("oxygen_saturation") is not None else None,
            blood_pressure=data.get("blood_pressure"),
            chronic_diseases=chronic,
            allergies=allergies,
            pregnancy_status=bool(data.get("pregnancy_status", False)),
            ai_prediction=data.get("ai_prediction") or data.get("triage_level"),
            risk_level=data.get("risk_level"),
            confidence_score=float(data["confidence_score"]) if data.get("confidence_score") is not None else None,
            doctor_speciality=data.get("doctor_speciality"),
            recommendation=data.get("recommendation") or data.get("notes"),
            created_at=created_at
        )

    def __str__(self) -> str:
        return (
            f"Assessment(ID: {self.assessment_id}, Patient ID: {self.patient_id}, "
            f"Risk: {self.risk_level}, Triage Level: {self.ai_prediction}, Time: {self.created_at})"
        )
