from typing import List, Dict, Any, Optional

class DiseasePredictor:
    """
    Rule-based disease prediction expert system for TRIAGEIQ.
    Evaluates client symptoms and vital signs (temperature, heart rate, oxygen saturation, age)
    to identify candidate diseases, confidence levels, explanations, and medical specialties.
    """
    # Predefined clinical profiles of target diseases
    DISEASE_PROFILES: Dict[str, Dict[str, Any]] = {
        "Common Cold": {
            "symptoms": ["cough", "sore throat", "runny nose", "congestion", "sneezing", "fatigue"],
            "expects_fever": False,
            "expects_low_spo2": False,
            "expects_high_hr": False,
            "speciality": "General Physician",
            "explanation": "Presents as mild airway congestion and sore throat, typically resolving without high fever or cardiorespiratory distress.",
            "age_modifiers": []
        },
        "Influenza": {
            "symptoms": ["fever", "cough", "fatigue", "body ache", "sore throat", "headache", "chills"],
            "expects_fever": True,
            "expects_low_spo2": False,
            "expects_high_hr": True,
            "speciality": "General Physician",
            "explanation": "Characterized by rapid onset of severe systemic muscle aches, chills, and high fever coupled with respiratory symptoms.",
            "age_modifiers": ["geriatric", "pediatric"]
        },
        "COVID-19": {
            "symptoms": ["fever", "cough", "fatigue", "loss of taste", "loss of smell", "sore throat", "difficulty breathing", "body ache"],
            "expects_fever": True,
            "expects_low_spo2": True,
            "expects_high_hr": True,
            "speciality": "General Physician / Pulmonologist",
            "explanation": "Viral respiratory syndrome marked by classic symptoms combined with characteristic taste/smell sensory impairment.",
            "age_modifiers": ["geriatric"]
        },
        "Pneumonia": {
            "symptoms": ["cough", "difficulty breathing", "chest pain", "fever", "fatigue", "chills"],
            "expects_fever": True,
            "expects_low_spo2": True,
            "expects_high_hr": True,
            "speciality": "Pulmonologist",
            "explanation": "Lower pulmonary infection causing cellular inflammation in the alveoli, lowering oxygen transfer capacity (SpO2) and causing chest wall pain.",
            "age_modifiers": ["geriatric", "pediatric"]
        },
        "Asthma": {
            "symptoms": ["wheezing", "difficulty breathing", "cough", "chest tightness"],
            "expects_fever": False,
            "expects_low_spo2": True,
            "expects_high_hr": True,
            "speciality": "Pulmonologist / Allergist",
            "explanation": "Airway hyper-responsiveness resulting in bronchial spasms, expiratory wheezing, and dyspnea, usually without pyrexia.",
            "age_modifiers": ["pediatric"]
        },
        "Migraine": {
            "symptoms": ["headache", "nausea", "sensitivity to light", "sensitivity to sound", "dizziness"],
            "expects_fever": False,
            "expects_low_spo2": False,
            "expects_high_hr": False,
            "speciality": "Neurologist",
            "explanation": "Primary neurological pain syndrome characterized by throbbing headaches and severe light/sound hypersensitivity.",
            "age_modifiers": []
        },
        "Food Poisoning": {
            "symptoms": ["vomiting", "stomach pain", "diarrhea", "nausea", "fever", "fatigue"],
            "expects_fever": True,
            "expects_low_spo2": False,
            "expects_high_hr": True,
            "speciality": "Gastroenterologist",
            "explanation": "Acute gastrointestinal irritation from ingestion of pathogens, causing sudden vomiting, cramps, and diarrhea.",
            "age_modifiers": ["geriatric", "pediatric"]
        },
        "Hypertension": {
            "symptoms": ["headache", "dizziness", "chest pain", "fatigue"],
            "expects_fever": False,
            "expects_low_spo2": False,
            "expects_high_hr": False,
            "speciality": "Cardiologist",
            "explanation": "Circulatory strain from persistently elevated arterial pressure, manifesting as occipital headaches or chest tightness.",
            "age_modifiers": ["geriatric"]
        },
        "Diabetes Risk": {
            "symptoms": ["fatigue", "dizziness", "headache", "excessive thirst", "frequent urination"],
            "expects_fever": False,
            "expects_low_spo2": False,
            "expects_high_hr": False,
            "speciality": "Endocrinologist",
            "explanation": "Metabolic disorder leading to hyperglycemia and chronic fluid loss (polyuria), prompting excessive thirst (polydipsia).",
            "age_modifiers": ["geriatric"]
        },
        "Dengue": {
            "symptoms": ["fever", "body ache", "headache", "vomiting", "fatigue", "joint pain"],
            "expects_fever": True,
            "expects_low_spo2": False,
            "expects_high_hr": True,
            "speciality": "Infectious Disease Specialist",
            "explanation": "Arboviral illness presenting with acute high fever, severe retro-orbital pain, and debilitating joint/bone pain.",
            "age_modifiers": []
        },
        "Malaria": {
            "symptoms": ["fever", "chills", "fatigue", "headache", "vomiting", "body ache"],
            "expects_fever": True,
            "expects_low_spo2": False,
            "expects_high_hr": True,
            "speciality": "Infectious Disease Specialist",
            "explanation": "Protozoan infection causing paroxysms of severe rigors, cycles of spiking fevers, and sweat intervals.",
            "age_modifiers": ["geriatric", "pediatric"]
        }
    }

    def __init__(
        self,
        symptoms: List[Dict[str, Any]],
        temperature: Optional[float] = None,
        age: Optional[int] = None,
        heart_rate: Optional[int] = None,
        oxygen_saturation: Optional[int] = None
    ) -> None:
        self.symptoms: List[Dict[str, Any]] = symptoms
        self.temperature: Optional[float] = temperature
        self.age: Optional[int] = age
        self.heart_rate: Optional[int] = heart_rate
        self.oxygen_saturation: Optional[int] = oxygen_saturation
        self.predictions: List[Dict[str, Any]] = []

    def predict(self) -> List[Dict[str, Any]]:
        """
        Runs the rule-based prediction engine.
        Returns a sorted list of predictions descending by confidence.
        """
        self.predictions = []
        
        # Standardize symptom inputs
        normalized_symptoms = []
        for s in self.symptoms:
            if isinstance(s, dict):
                normalized_symptoms.append(s.get("symptom_name", "").lower().strip())
            elif isinstance(s, str):
                normalized_symptoms.append(s.lower().strip())
                
        for disease, profile in self.DISEASE_PROFILES.items():
            matched = []
            for s_rule in profile["symptoms"]:
                for us in normalized_symptoms:
                    if s_rule in us or us in s_rule:
                        matched.append(s_rule.title())
                        break
                        
            if matched:
                confidence = self.calculate_confidence(profile, matched)
                self.predictions.append({
                    "predicted_disease": disease,
                    "confidence_score": confidence,
                    "matched_symptoms": matched,
                    "explanation": self.explain_prediction(disease),
                    "doctor_speciality": self.suggest_specialist(disease)
                })
                
        self.predictions = sorted(self.predictions, key=lambda x: x["confidence_score"], reverse=True)
        
        # Generic fallback
        if not self.predictions:
            self.predictions.append({
                "predicted_disease": "Undetermined Viral Illness",
                "confidence_score": 15.0,
                "matched_symptoms": [],
                "explanation": "No disease rule match detected in the expert base system.",
                "doctor_speciality": "General Physician"
            })
            
        return self.predictions

    def calculate_confidence(self, profile: Dict[str, Any], matched_symptoms: List[str]) -> float:
        """
        Calculates confidence index utilizing matching symptom ratios and vital signs correctness.
        """
        if not profile["symptoms"]:
            return 0.0
            
        symptom_ratio = len(matched_symptoms) / len(profile["symptoms"])
        
        # Vitals verification score
        vitals_score = 0.0
        vitals_count = 0
        
        # Body Temperature
        if self.temperature is not None:
            vitals_count += 1
            temp_f = self.temperature if self.temperature > 50 else (self.temperature * 9/5 + 32)
            expects_fever = profile.get("expects_fever", False)
            if expects_fever:
                if temp_f >= 100.4:
                    vitals_score += 1.0
                elif temp_f >= 99.5:
                    vitals_score += 0.5
            else:
                if temp_f < 99.5:
                    vitals_score += 1.0
                elif temp_f >= 100.4:
                    vitals_score -= 0.5
                    
        # Oxygen Saturation (SpO2)
        if self.oxygen_saturation is not None:
            vitals_count += 1
            expects_low_spo2 = profile.get("expects_low_spo2", False)
            if expects_low_spo2:
                if self.oxygen_saturation < 93:
                    vitals_score += 1.0
                elif self.oxygen_saturation < 95:
                    vitals_score += 0.5
            else:
                if self.oxygen_saturation >= 95:
                    vitals_score += 1.0
                else:
                    vitals_score -= 0.5
                    
        # Heart Rate
        if self.heart_rate is not None:
            vitals_count += 1
            expects_high_hr = profile.get("expects_high_hr", False)
            if expects_high_hr:
                if self.heart_rate > 100:
                    vitals_score += 1.0
                elif self.heart_rate > 90:
                    vitals_score += 0.5
            else:
                if 60 <= self.heart_rate <= 100:
                    vitals_score += 1.0
                    
        vitals_ratio = (vitals_score / vitals_count) if vitals_count > 0 else 1.0
        vitals_ratio = max(0.0, vitals_ratio)
        
        # Weights: 70% Symptoms, 30% Vitals
        confidence = (symptom_ratio * 0.7 + vitals_ratio * 0.3) * 100
        
        # Demographics Adjustments
        if self.age is not None:
            age_rules = profile.get("age_modifiers", [])
            if self.age >= 65 and "geriatric" in age_rules:
                confidence += 5.0
            elif self.age < 12 and "pediatric" in age_rules:
                confidence += 5.0
                
        return min(95.0, max(10.0, round(confidence, 1)))

    def explain_prediction(self, disease_name: str) -> str:
        """
        Retrieves clinical logic explanation for the disease prediction.
        """
        profile = self.DISEASE_PROFILES.get(disease_name)
        if profile:
            return profile["explanation"]
        return "Symptoms correspond with clinical indicators for this diagnosis."

    def suggest_specialist(self, disease_name: str) -> str:
        """
        Returns the medical specialist recommendation for a predicted disease.
        """
        profile = self.DISEASE_PROFILES.get(disease_name)
        if profile:
            return profile["speciality"]
        return "General Physician"

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts DiseasePredictor inputs and predictions into a serialized format.
        """
        return {
            "inputs": {
                "symptoms": self.symptoms,
                "temperature": self.temperature,
                "age": self.age,
                "heart_rate": self.heart_rate,
                "oxygen_saturation": self.oxygen_saturation
            },
            "predictions": self.predictions
        }
