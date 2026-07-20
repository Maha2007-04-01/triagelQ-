import os
import sys

# Ensure parent directory is in sys.path to find database.py
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import database

# Check reportlab availability
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

def create_pdf_report(assessment_id):
    """
    Queries assessment data and generates a clinical PDF report in uploads/reports.
    If reportlab is missing, writes a formatted text fallback.
    Returns: absolute file path of the generated report.
    """
    assessment = database.get_assessment(assessment_id)
    if not assessment:
        raise ValueError(f"Assessment ID {assessment_id} does not exist.")

    # Target folder setup
    reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'uploads', 'reports'))
    os.makedirs(reports_dir, exist_ok=True)
    pdf_path = os.path.join(reports_dir, f"assessment_report_{assessment_id}.pdf")

    # If reportlab is not installed, write a formatted text fallback
    if not HAS_REPORTLAB:
        with open(pdf_path, 'w', encoding='utf-8') as f:
            f.write("%PDF-1.4\n")
            f.write(f"Hospital Name: TRIAGEIQ AI HEALTHCARE\n")
            f.write(f"Assessment Reference ID: #TRG-{assessment_id}\n")
            f.write(f"Date: {assessment['created_at']}\n")
            f.write(f"Patient Name: {assessment['first_name']} {assessment['last_name']}\n")
            f.write(f"Date of Birth: {assessment['date_of_birth']}\n")
            f.write(f"Gender: {assessment['gender'].title()}\n")
            f.write(f"Triage Urgency: {assessment['triage_level'].upper()}\n")
            f.write(f"Clinical Risk Score: {assessment['score_value'] if assessment['score_value'] is not None else 0}%\n")
            f.write(f"Risk Level: {assessment['risk_level'].upper() if assessment['risk_level'] else 'LOW'}\n")
            f.write(f"Clinical Recommendation Notes: {assessment['notes'] if assessment['notes'] else 'None'}\n")
        return pdf_path

    # Build gorgeous ReportLab PDF Document
    doc = SimpleDocTemplate(
        pdf_path, 
        pagesize=letter, 
        rightMargin=40, 
        leftMargin=40, 
        topMargin=40, 
        bottomMargin=40
    )
    story = []

    # Styling definitions
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'TriageTitle',
        parent=styles['Heading1'],
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#0f52ba'),
        spaceAfter=15
    )

    section_style = ParagraphStyle(
        'TriageSection',
        parent=styles['Heading2'],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=14,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        'TriageBody',
        parent=styles['BodyText'],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#334155')
    )

    # 1. Hospital Header block
    story.append(Paragraph("TRIAGEIQ AI HEALTHCARE REPORT", title_style))
    story.append(Paragraph("Clinical Triage Assessment Decision Log Summary", body_style))
    story.append(Spacer(1, 15))

    # 2. Demographic table
    name = f"{assessment['first_name']} {assessment['last_name']}"
    dob = assessment['date_of_birth']
    gender = assessment['gender'].title()
    date_val = assessment['created_at']

    demo_data = [
        [Paragraph("<b>Patient Name:</b>", body_style), Paragraph(name, body_style), Paragraph("<b>Date:</b>", body_style), Paragraph(str(date_val), body_style)],
        [Paragraph("<b>Date of Birth:</b>", body_style), Paragraph(str(dob), body_style), Paragraph("<b>Gender:</b>", body_style), Paragraph(gender, body_style)]
    ]
    
    t_demo = Table(demo_data, colWidths=[90, 170, 70, 190])
    t_demo.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_demo)
    story.append(Spacer(1, 15))

    # 3. Urgency highlights
    triage_lvl = assessment['triage_level'].upper()
    risk_lvl = (assessment['risk_level'] or 'Low Risk').upper()
    score_val = f"{assessment['score_value']}%" if assessment['score_value'] is not None else "0%"

    color_hex = '#198754' # Green
    if risk_lvl in ['CRITICAL', 'EMERGENCY']:
        color_hex = '#dc3545'
    elif risk_lvl == 'HIGH RISK':
        color_hex = '#fd7e14'
    elif risk_lvl == 'MEDIUM RISK':
        color_hex = '#ffc107'

    urgency_style = ParagraphStyle(
        'UrgencyText',
        parent=body_style,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor(color_hex),
        fontName='Helvetica-Bold'
    )

    triage_data = [
        [Paragraph("<b>Triage Categorization:</b>", body_style), Paragraph(triage_lvl, urgency_style)],
        [Paragraph("<b>Assessed Risk Level:</b>", body_style), Paragraph(risk_lvl, urgency_style)],
        [Paragraph("<b>Clinical Vitals Risk Score:</b>", body_style), Paragraph(score_val, body_style)]
    ]

    t_triage = Table(triage_data, colWidths=[180, 340])
    t_triage.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    
    story.append(Paragraph("Clinical Risk Assessment Summary", section_style))
    story.append(t_triage)
    story.append(Spacer(1, 15))

    # 4. Symptoms ledger
    story.append(Paragraph("Reported Symptoms Details", section_style))
    symptom_list = [[Paragraph("<b>Symptom Name</b>", body_style), Paragraph("<b>Severity</b>", body_style), Paragraph("<b>Duration (hrs)</b>", body_style)]]
    
    for s in assessment.get('symptoms', []):
        symptom_list.append([
            Paragraph(s['symptom_name'].title(), body_style),
            Paragraph(s['severity'].upper(), body_style),
            Paragraph(str(s['duration_hours']), body_style)
        ])

    t_sym = Table(symptom_list, colWidths=[240, 140, 140])
    t_sym.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f8fafc')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_sym)
    story.append(Spacer(1, 15))

    # 5. Diagnostic predicted support mapping
    story.append(Paragraph("Rule Engine Diagnostic Support", section_style))

    # Re-run mapping logic
    predicted_disease = 'Undetermined Illness / General Malaise'
    specialist = 'General Physician'
    explanation = 'Symptoms reported do not trigger specific matches in the rules database.'

    active_symptoms = [s['symptom_name'].lower() for s in assessment.get('symptoms', [])]
    
    if 'chest pain' in active_symptoms:
        predicted_disease = 'Cardiovascular Distress / Angina'
        specialist = 'Cardiologist'
        explanation = 'Chest pain radiating to the left arm coupled with breathlessness is a classic warning sign of cardiac distress requiring urgent care.'
    elif 'difficulty breathing' in active_symptoms:
        predicted_disease = 'Asthma / Acute Bronchitis'
        specialist = 'Pulmonologist'
        explanation = 'Airway narrowing presenting as wheezing and shortness of breath indicates bronchospasm or lower airway irritation.'
    elif 'fever' in active_symptoms and 'cough' in active_symptoms:
        predicted_disease = 'COVID-19 / Influenza'
        specialist = 'General Physician / Pulmonologist'
        explanation = 'Fever, dry cough, and acute fatigue are key indicators of viral respiratory infections like COVID-19 or Influenza.'
    elif 'vomiting' in active_symptoms or 'stomach pain' in active_symptoms:
        predicted_disease = 'Gastroenteritis / Food Poisoning'
        specialist = 'Gastroenterologist'
        explanation = 'Gastrointestinal symptoms like vomiting and diarrhea accompanied by abdominal pain indicate acute bowel or stomach inflammation.'

    diag_data = [
        [Paragraph("<b>Likely Diagnoses:</b>", body_style), Paragraph(predicted_disease, body_style)],
        [Paragraph("<b>Recommended Specialist:</b>", body_style), Paragraph(specialist, body_style)],
        [Paragraph("<b>Physiological Description:</b>", body_style), Paragraph(explanation, body_style)]
    ]

    t_diag = Table(diag_data, colWidths=[150, 370])
    t_diag.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_diag)
    story.append(Spacer(1, 15))

    # 6. Notes & recommendations
    story.append(Paragraph("Clinical Observations & Doctor Notes", section_style))
    notes_val = assessment['notes'] or "No clinical observations entered."
    story.append(Paragraph(notes_val, body_style))
    story.append(Spacer(1, 30))

    # 7. Disclaimer footer
    disc_style = ParagraphStyle(
        'TriageDisc',
        parent=body_style,
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#94a3b8'),
        alignment=1
    )
    story.append(Paragraph(
        "Disclaimer: This report represents advice compiled by a rule-based triage system. "
        "In the event of acute chest pain, major respiratory distress, or severe bleeding, please "
        "summon emergency services immediately.", 
        disc_style
    ))

    # Assemble Document
    doc.build(story)
    return pdf_path
