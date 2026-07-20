def evaluate_triage(
    symptoms, 
    age=None, 
    temperature=None, 
    heart_rate=None, 
    spo2=None, 
    blood_pressure=None, 
    pregnancy=False, 
    chronic_diseases=None
):
    """
    Core clinical evaluation engine for patient triage.
    Determines triage classification and risk urgency using vital signs, symptoms,
    age, pregnancy status, and chronic comorbidities.
    
    Inputs:
    - symptoms: list of dicts (e.g. [{'symptom_name': 'fever', 'severity': 'mild'}]) or list of strings
    - age: age in years (int/float)
    - temperature: body temperature (float, supports F or C)
    - heart_rate: pulse rate in beats per minute (int)
    - spo2: blood oxygen saturation percentage (int/float)
    - blood_pressure: systolic/diastolic representation as string (e.g. "120/80") or systolic value (int)
    - pregnancy: boolean indicating current pregnancy status
    - chronic_diseases: list of strings (e.g. ['Diabetes', 'Asthma'])
    
    Returns:
    Dict containing:
    - risk_level: str ("Low Risk", "Medium Risk", "High Risk", "Emergency")
    - color: str ("Green", "Yellow", "Orange", "Red")
    - priority: int (1 for emergency, 4 for low)
    - waiting_time: str (waiting guidance)
    - immediate_advice: str (clinical direction)
    """
    if chronic_diseases is None:
        chronic_diseases = []
        
    # Standardize symptom entries and intensities
    normalized_symptoms = []
    has_severe_symptom = False
    has_moderate_symptom = False
    
    for s in symptoms:
        if isinstance(s, dict):
            name = s.get('symptom_name', '').lower()
            severity = s.get('severity', 'mild').lower()
            if severity == 'severe':
                has_severe_symptom = True
            elif severity == 'moderate':
                has_moderate_symptom = True
            normalized_symptoms.append(name)
        elif isinstance(s, str):
            normalized_symptoms.append(s.lower())
            
    # Red-flag clinical markers
    emergency_symptom_keywords = ["chest pain", "difficulty breathing", "loss of consciousness", "anaphylaxis", "severe shortness of breath"]
    high_risk_symptom_keywords = ["abdominal pain", "severe headache", "dizziness", "wheezing"]
    
    has_emergency_symptom = any(any(kw in sym for kw in emergency_symptom_keywords) for sym in normalized_symptoms)
    has_high_risk_symptom = any(any(kw in sym for kw in high_risk_symptom_keywords) for sym in normalized_symptoms)
    
    # Parse blood pressure input
    sys, dia = None, None
    if isinstance(blood_pressure, str):
        if '/' in blood_pressure:
            try:
                parts = blood_pressure.split('/')
                sys = float(parts[0].strip())
                dia = float(parts[1].strip())
            except ValueError:
                pass
    elif isinstance(blood_pressure, (int, float)):
        sys = float(blood_pressure)
        
    # ----------------------------------------------------
    # Category 1: Emergency (Priority Red)
    # ----------------------------------------------------
    is_emergency = False
    emergency_reasons = []
    
    if spo2 is not None and spo2 < 90:
        is_emergency = True
        emergency_reasons.append(f"Critical oxygen saturation (SpO2): {spo2}%")
        
    if heart_rate is not None and (heart_rate < 40 or heart_rate > 130):
        is_emergency = True
        emergency_reasons.append(f"Unstable pulse rate: {heart_rate} bpm")
        
    if sys is not None and (sys < 80 or sys > 200):
        is_emergency = True
        emergency_reasons.append(f"Critical blood pressure: {blood_pressure}")
        
    if temperature is not None:
        # Detect C vs F temperature metrics
        is_fahrenheit = temperature > 50
        temp_f = temperature if is_fahrenheit else (temperature * 9/5 + 32)
        if temp_f > 104.0 or temp_f < 95.0:
            is_emergency = True
            emergency_reasons.append(f"Extreme body temperature: {temperature}°{'F' if is_fahrenheit else 'C'}")
            
    if has_emergency_symptom and has_severe_symptom:
        is_emergency = True
        emergency_reasons.append("Severe high-risk symptoms (e.g., chest pain/respiratory arrest)")
        
    if is_emergency:
        return {
            "risk_level": "Emergency",
            "color": "Red",
            "priority": 1,
            "waiting_time": "Immediate (0 minutes)",
            "immediate_advice": f"IMMEDIATE ACTION REQUIRED: Call emergency services (911/112) or go to the nearest emergency department immediately. Reason(s): {', '.join(emergency_reasons)}."
        }
        
    # ----------------------------------------------------
    # Category 2: High Risk (Priority Orange)
    # ----------------------------------------------------
    is_high_risk = False
    high_risk_reasons = []
    
    if spo2 is not None and (90 <= spo2 <= 94):
        is_high_risk = True
        high_risk_reasons.append(f"Low oxygen saturation (SpO2): {spo2}%")
        
    if heart_rate is not None and ((40 <= heart_rate <= 50) or (110 <= heart_rate <= 130)):
        is_high_risk = True
        high_risk_reasons.append(f"Irregular pulse rate: {heart_rate} bpm")
        
    if sys is not None and (80 <= sys <= 90):
        is_high_risk = True
        high_risk_reasons.append(f"Hypotensive readings: {sys} mmHg systolic")
    if dia is not None and dia > 110:
        is_high_risk = True
        high_risk_reasons.append(f"Severe hypertensive diastolic reading: {dia} mmHg")
        
    if age is not None:
        if age > 75 and has_severe_symptom:
            is_high_risk = True
            high_risk_reasons.append("Geriatric patient presenting severe clinical indications")
        if age < 0.25 and temperature is not None: # under 3 months
            is_fahrenheit = temperature > 50
            temp_f = temperature if is_fahrenheit else (temperature * 9/5 + 32)
            if temp_f >= 100.4:
                is_high_risk = True
                high_risk_reasons.append("Infant under 3 months presenting with high fever")
                
    if pregnancy and (has_severe_symptom or (temperature is not None and (temperature > 100.4 if temperature > 50 else temperature > 38.0))):
        is_high_risk = True
        high_risk_reasons.append("Obstetric patient showing systemic illness symptoms")
        
    if has_high_risk_symptom and has_severe_symptom:
        is_high_risk = True
        high_risk_reasons.append("Acute severe visceral pain / neurological signs")
        
    if is_high_risk:
        return {
            "risk_level": "High Risk",
            "color": "Orange",
            "priority": 2,
            "waiting_time": "Within 10-15 minutes",
            "immediate_advice": f"URGENT ATTENTION ADVISED: Proceed to an urgent care clinic or emergency facility. Have someone transport you. Reason(s): {', '.join(high_risk_reasons)}."
        }
        
    # ----------------------------------------------------
    # Category 3: Medium Risk (Priority Yellow)
    # ----------------------------------------------------
    is_medium_risk = False
    medium_risk_reasons = []
    
    if heart_rate is not None and (90 <= heart_rate < 110):
        is_medium_risk = True
        medium_risk_reasons.append(f"Mildly elevated heart rate: {heart_rate} bpm")
        
    if temperature is not None:
        is_fahrenheit = temperature > 50
        temp_f = temperature if is_fahrenheit else (temperature * 9/5 + 32)
        if 100.4 <= temp_f <= 102.2:
            is_medium_risk = True
            medium_risk_reasons.append(f"Moderate pyrexia (fever): {temperature}°{'F' if is_fahrenheit else 'C'}")
            
    if chronic_diseases and (has_moderate_symptom or has_severe_symptom):
        is_medium_risk = True
        medium_risk_reasons.append(f"Patient with chronic comorbidities ({', '.join(chronic_diseases)}) displaying active symptoms")
        
    if has_moderate_symptom:
        is_medium_risk = True
        medium_risk_reasons.append("Moderate pain or physical discomfort")
        
    if is_medium_risk:
        return {
            "risk_level": "Medium Risk",
            "color": "Yellow",
            "priority": 3,
            "waiting_time": "Within 60 minutes",
            "immediate_advice": f"ATTENTION RECOMMENDED: Arrange an appointment with a primary care physician today, or check in at a walk-in health clinic. Reason(s): {', '.join(medium_risk_reasons)}."
        }
        
    # ----------------------------------------------------
    # Category 4: Low Risk (Priority Green)
    # ----------------------------------------------------
    return {
        "risk_level": "Low Risk",
        "color": "Green",
        "priority": 4,
        "waiting_time": "Within 120-180 minutes",
        "immediate_advice": "SELF-CARE RECOMMENDED: Stay rested and hydrated. Treat minor symptoms at home with supportive care. Seek general practitioner guidance if symptoms worsen or do not resolve within 48 to 72 hours."
    }

def calculate_triage_level(symptoms, **kwargs):
    """
    Compatibility wrapper matching SQLite database assessment level check constraints.
    Maps: Low Risk -> 'non-urgent', Medium Risk -> 'urgent', High Risk -> 'emergent', Emergency -> 'resuscitation'
    """
    res = evaluate_triage(symptoms, **kwargs)
    mapping = {
        "Low Risk": "non-urgent",
        "Medium Risk": "urgent",
        "High Risk": "emergent",
        "Emergency": "resuscitation"
    }
    return mapping.get(res["risk_level"], "non-urgent")
