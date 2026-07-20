from typing import List, Dict, Any, Optional

class RiskCalculator:
    """
    Clinical risk calculator for TRIAGEIQ.
    Evaluates patient demographics, symptoms, and vital signs to compute
    triage levels and operational waiting recommendations.
    """
    def __init__(
        self,
        age: int,
        temperature: Optional[float],
        heart_rate: Optional[int],
        blood_pressure: Optional[str],
        oxygen_saturation: Optional[int],
        symptoms: List[Any],
        chronic_diseases: Optional[List[str]] = None,
        pregnancy_status: bool = False
    ) -> None:
        # Validate inputs
        if age < 0:
            raise ValueError("Age must be non-negative")
            
        self.age: int = age
        self.temperature: Optional[float] = temperature
        self.heart_rate: Optional[int] = heart_rate
        self.blood_pressure: Optional[str] = blood_pressure
        self.oxygen_saturation: Optional[int] = oxygen_saturation
        self.symptoms: List[Any] = symptoms
        self.chronic_diseases: List[str] = chronic_diseases if chronic_diseases is not None else []
        self.pregnancy_status: bool = pregnancy_status
        
        # Core evaluations triggered during instantiation
        self.score: float = self.calculate_score()
        self.level: str = self.calculate_level()
        self.priority: int = self.get_priority()
        self.waiting_time: str = self.get_waiting_time()
        self.color_code: str = self.get_color()
        self.emergency_flag: bool = self.level == "Critical"
        self.recommendation: str = self.generate_recommendation()

    def calculate_score(self) -> float:
        """
        Calculates a numeric risk score (0.0 to 100.0) based on clinical criteria.
        Derived from clinical Early Warning System standards.
        """
        points = 0.0
        
        # 1. Oxygen Saturation (SpO2)
        if self.oxygen_saturation is not None:
            if self.oxygen_saturation < 90:
                points += 6.0
            elif self.oxygen_saturation < 93:
                points += 4.0
            elif self.oxygen_saturation < 95:
                points += 2.0
                
        # 2. Temperature
        if self.temperature is not None:
            temp_f = self.temperature if self.temperature > 50 else (self.temperature * 9/5 + 32)
            if temp_f <= 95.0 or temp_f >= 104.0:
                points += 5.0
            elif temp_f <= 96.8 or temp_f >= 102.2:
                points += 3.0
            elif temp_f >= 100.4:
                points += 1.5
                
        # 3. Pulse (Heart Rate)
        if self.heart_rate is not None:
            if self.heart_rate < 40 or self.heart_rate > 130:
                points += 5.0
            elif self.heart_rate < 50 or self.heart_rate > 110:
                points += 3.0
            elif self.heart_rate > 90:
                points += 1.5
                
        # 4. Blood Pressure (Systolic)
        systolic = None
        if self.blood_pressure and '/' in self.blood_pressure:
            try:
                systolic = float(self.blood_pressure.split('/')[0].strip())
            except ValueError:
                pass
        elif isinstance(self.blood_pressure, (int, float)):
            systolic = float(self.blood_pressure)
            
        if systolic is not None:
            if systolic < 80 or systolic >= 200:
                points += 5.0
            elif systolic < 90 or systolic >= 160:
                points += 3.0
            elif systolic < 100 or systolic >= 140:
                points += 1.5
                
        # 5. Age modification
        if self.age >= 75:
            points += 2.0
        elif self.age < 1:  # Pediatric vulnerability
            points += 2.0
        elif self.age >= 60:
            points += 1.0
            
        # 6. Pregnancy status
        if self.pregnancy_status:
            points += 1.5
            if self.temperature is not None:
                temp_f = self.temperature if self.temperature > 50 else (self.temperature * 9/5 + 32)
                if temp_f >= 100.4:
                    points += 3.0
                    
        # 7. Chronic comorbidities
        if self.chronic_diseases:
            points += min(3.0, len(self.chronic_diseases) * 1.0)
            
        # 8. Symptoms intensity assessment
        severe_count = 0
        moderate_count = 0
        for s in self.symptoms:
            severity = ""
            if isinstance(s, dict):
                severity = s.get("severity", "mild").lower()
            elif isinstance(s, str):
                if "severe" in s.lower():
                    severity = "severe"
                elif "moderate" in s.lower():
                    severity = "moderate"
                    
            if severity == "severe":
                severe_count += 1
            elif severity == "moderate":
                moderate_count += 1
                
        points += (severe_count * 4.0) + (moderate_count * 2.0)
        
        # Scale to 0-100% (assumes max points ceiling around 25)
        raw_percentage = (points / 25.0) * 100.0
        return min(100.0, round(raw_percentage, 1))

    def calculate_level(self) -> str:
        """
        Determines the clinical triage risk classification level.
        Critical clinical signs trigger an automatic override to "Critical".
        """
        # Critical vitals override evaluation
        temp_f = None
        if self.temperature is not None:
            temp_f = self.temperature if self.temperature > 50 else (self.temperature * 9/5 + 32)
            
        systolic = None
        if self.blood_pressure and '/' in self.blood_pressure:
            try:
                systolic = float(self.blood_pressure.split('/')[0].strip())
            except ValueError:
                pass
                
        is_unstable = (
            (self.oxygen_saturation is not None and self.oxygen_saturation < 90) or
            (self.heart_rate is not None and (self.heart_rate < 40 or self.heart_rate > 130)) or
            (systolic is not None and (systolic < 80 or systolic >= 200)) or
            (temp_f is not None and (temp_f >= 104.0 or temp_f < 95.0))
        )
        
        if self.score >= 75.0 or is_unstable:
            return "Critical"
        elif self.score >= 50.0:
            return "High Risk"
        elif self.score >= 25.0:
            return "Medium Risk"
        else:
            return "Low Risk"

    def get_priority(self) -> int:
        """
        Returns triage priority integer (1 for Critical, 4 for Low Risk).
        """
        priorities = {
            "Critical": 1,
            "High Risk": 2,
            "Medium Risk": 3,
            "Low Risk": 4
        }
        return priorities.get(self.level, 4)

    def get_waiting_time(self) -> str:
        """
        Returns clinical waiting recommendations based on triage classification.
        """
        waiting_times = {
            "Critical": "Immediate assessment required",
            "High Risk": "Assessment within 10-15 minutes",
            "Medium Risk": "Assessment within 60 minutes",
            "Low Risk": "Assessment within 120-180 minutes"
        }
        return waiting_times.get(self.level, "Assessment within 120-180 minutes")

    def get_color(self) -> str:
        """
        Returns standard clinical color codes.
        """
        colors = {
            "Critical": "Red",
            "High Risk": "Orange",
            "Medium Risk": "Yellow",
            "Low Risk": "Green"
        }
        return colors.get(self.level, "Green")

    def generate_recommendation(self) -> str:
        """
        Generates clinical immediate patient action instructions.
        """
        recommendations = {
            "Critical": "IMMEDIATE DANGER: Contact emergency medical services (911/112) or seek critical care instantly. Do not delay.",
            "High Risk": "Proceed to the nearest urgent care or emergency room immediately. Have someone accompany or drive you.",
            "Medium Risk": "Arrange a consultation with a primary care practitioner today, or check in at a local walk-in health clinic.",
            "Low Risk": "Supportive self-care (hydration, rest, fever reduction). Contact a physician if symptoms do not improve in 48-72 hours."
        }
        return recommendations.get(self.level, recommendations["Low Risk"])

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes RiskCalculator metrics and classifications.
        """
        return {
            "numeric_score": self.score,
            "risk_level": self.level,
            "priority": self.priority,
            "waiting_time": self.waiting_time,
            "emergency_flag": self.emergency_flag,
            "color_code": self.color_code,
            "recommendation": self.recommendation
        }
