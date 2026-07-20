import json

# Expert System Rule Base
DISEASE_RULES = {
    "COVID-19 / Influenza": {
        "symptoms": ["fever", "cough", "fatigue", "sore throat", "loss of taste", "loss of smell", "body ache"],
        "speciality": "General Physician / Pulmonologist",
        "precautions": [
            "Isolate yourself from others immediately",
            "Monitor blood oxygen level (SpO2)",
            "Stay hydrated and rest",
            "Take antipyretics for fever if needed"
        ],
        "explanation": "Fever, dry cough, and acute fatigue are key indicators of viral respiratory infections like COVID-19 or Influenza."
    },
    "Common Cold": {
        "symptoms": ["runny nose", "sneezing", "sore throat", "mild cough", "nasal congestion"],
        "speciality": "General Physician",
        "precautions": [
            "Drink plenty of warm liquids",
            "Get sufficient rest",
            "Use saline nasal drops/sprays"
        ],
        "explanation": "Mild localized upper airway symptoms like sneezing, runny nose, and sore throat point towards a common cold rhinovirus infection."
    },
    "Cardiovascular Distress / Angina": {
        "symptoms": ["chest pain", "shortness of breath", "left arm pain", "sweating", "dizziness"],
        "speciality": "Cardiologist",
        "precautions": [
            "Cease all physical activity immediately",
            "Sit in a comfortable, upright position",
            "Call emergency medical services immediately if pain is severe or crushing"
        ],
        "explanation": "Chest pain radiating to the left arm coupled with breathlessness is a classic warning sign of cardiac distress requiring urgent care."
    },
    "Gastroenteritis / Food Poisoning": {
        "symptoms": ["abdominal pain", "nausea", "vomiting", "diarrhea", "stomach cramps"],
        "speciality": "Gastroenterologist",
        "precautions": [
            "Drink Oral Rehydration Salts (ORS) frequently",
            "Consume a bland diet (BRAT: Bananas, Rice, Applesauce, Toast)",
            "Avoid dairy, caffeine, and greasy foods"
        ],
        "explanation": "Gastrointestinal symptoms like vomiting and diarrhea accompanied by abdominal pain indicate acute bowel or stomach inflammation."
    },
    "Migraine / Tension Headache": {
        "symptoms": ["headache", "sensitivity to light", "sensitivity to sound", "nausea", "throbbing pain"],
        "speciality": "Neurologist",
        "precautions": [
            "Rest in a dark, quiet, well-ventilated room",
            "Apply a cold compress to your forehead or neck",
            "Avoid screens and bright lights"
        ],
        "explanation": "Throbbing unilateral headaches coupled with sensitivity to light (photophobia) and sound are signature migraine symptoms."
    },
    "Asthma / Acute Bronchitis": {
        "symptoms": ["shortness of breath", "wheezing", "cough", "chest tightness"],
        "speciality": "Pulmonologist",
        "precautions": [
            "Use your prescribed rescue inhaler immediately",
            "Avoid exposure to known allergens, cold air, or smoke",
            "Sit upright and try to maintain slow, deep breathing"
        ],
        "explanation": "Airway narrowing presenting as wheezing and shortness of breath indicates bronchospasm or lower airway irritation."
    },
    "Diabetes Mellitus Indicator": {
        "symptoms": ["excessive thirst", "frequent urination", "unexplained weight loss", "fatigue", "blurred vision"],
        "speciality": "Endocrinologist",
        "precautions": [
            "Schedule a fasting blood glucose test",
            "Limit high-glycemic carbohydrates and sugars",
            "Monitor daily hydration levels"
        ],
        "explanation": "Excessive thirst (polydipsia) and frequent urination (polyuria) are classic metabolic indicators of high blood sugar."
    }
}

def analyze_symptoms(symptoms):
    """
    Analyzes a list of symptoms and returns predicted diseases, confidence levels,
    explanations, precautions, and doctor specialties.
    
    symptoms: list of dicts: [{'symptom_name': str, 'severity': str, 'duration_hours': int}]
    Returns: dict of prediction results.
    """
    # Normalize input symptoms
    user_symptoms = []
    severity_map = {'mild': 1, 'moderate': 2, 'severe': 3}
    
    for s in symptoms:
        name = s.get('symptom_name', '').lower().strip()
        sev = s.get('severity', 'mild').lower().strip()
        dur = s.get('duration_hours', 24)
        user_symptoms.append({
            'name': name,
            'weight': severity_map.get(sev, 1),
            'duration': dur
        })
        
    predictions = []
    
    for disease, details in DISEASE_RULES.items():
        match_count = 0
        total_weight = 0
        
        for rule_symptom in details['symptoms']:
            # Check for substring matches (e.g. 'chest pain' matches 'mild chest pain')
            for us in user_symptoms:
                if rule_symptom in us['name'] or us['name'] in rule_symptom:
                    match_count += 1
                    total_weight += us['weight']
                    break
                    
        if match_count > 0:
            # Base confidence on matched symptoms ratio and their severity weight
            base_ratio = match_count / len(details['symptoms'])
            # Scale severity weight contribution (up to 40% of confidence score)
            weight_ratio = total_weight / (match_count * 3)
            confidence = (base_ratio * 0.6 + weight_ratio * 0.4) * 100
            
            # Clamp confidence to realistic ranges for rule-based systems
            confidence = min(95.0, max(15.0, round(confidence, 1)))
            
            predictions.append({
                "disease": disease,
                "confidence_score": confidence,
                "explanation": details["explanation"],
                "precautions": details["precautions"],
                "doctor_speciality": details["speciality"]
            })
            
    # Sort prediction arrays by confidence rating descending
    predictions = sorted(predictions, key=lambda x: x['confidence_score'], reverse=True)
    
    # Generic fallback if no specific rule matches
    if not predictions:
        predictions.append({
            "disease": "Undetermined Illness / General Malaise",
            "confidence_score": 25.0,
            "explanation": "Symptoms reported do not match specific disease profiles in the expert rules database.",
            "precautions": ["Rest, hydrate, and monitor your vitals.", "Consult a healthcare professional if symptoms worsen."],
            "doctor_speciality": "General Physician"
        })
        
    return {
        "predictions": predictions,
        "highest_risk_disease": predictions[0]["disease"],
        "highest_confidence": predictions[0]["confidence_score"]
    }

def analyze_symptoms_json(symptoms):
    """
    Wrapper function returning JSON formatted string.
    """
    return json.dumps(analyze_symptoms(symptoms))

def calculate_risk_score(symptoms):
    """
    Calculates overall clinical risk level. Required for app.py database flow.
    Returns: tuple (score_value, risk_level, risk_factors)
    """
    analysis = analyze_symptoms(symptoms)
    top_prediction = analysis["predictions"][0]
    confidence = top_prediction["confidence_score"]
    
    # Severe symptoms or critical red-flag terms elevate risk levels automatically
    red_flags = ["chest pain", "shortness of breath", "difficulty breathing", "severe abdominal pain", "vision loss"]
    has_red_flag = False
    factors = []
    
    for s in symptoms:
        name = s.get('symptom_name', '').lower()
        severity = s.get('severity', 'mild').lower()
        
        if any(flag in name for flag in red_flags):
            has_red_flag = True
            factors.append(f"Red flag symptom: {s.get('symptom_name')}")
        elif severity == 'severe':
            has_red_flag = True
            factors.append(f"Severe intensity symptom: {s.get('symptom_name')}")
            
    score_value = confidence
    if has_red_flag:
        # Emergency symptoms command high default risk rating
        score_value = max(score_value, 80.0)
        
    if score_value >= 70.0:
        risk_level = "high"
    elif score_value >= 35.0:
        risk_level = "medium"
    else:
        risk_level = "low"
        
    if not factors:
        factors.append(f"Likely indicator: {top_prediction['disease']}")
        
    return score_value, risk_level, factors
