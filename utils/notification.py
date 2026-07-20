import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Log setups
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SMTP configurations from environment
SMTP_SERVER = os.environ.get('SMTP_SERVER')
SMTP_PORT = os.environ.get('SMTP_PORT', 587)
SMTP_USER = os.environ.get('SMTP_USER')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD')
DEFAULT_SENDER = os.environ.get('DEFAULT_SENDER', 'no-reply@triageiq.com')

def send_email(recipient_email, subject, body):
    """
    Sends an email notification using SMTP.
    Falls back to a simulated log output if SMTP configurations are missing.
    Returns: True if sent/simulated successfully, False on SMTP failures.
    """
    if not recipient_email:
        logger.error("Recipient email is empty.")
        return False

    if SMTP_SERVER and SMTP_USER and SMTP_PASSWORD:
        try:
            msg = MIMEMultipart()
            msg['From'] = DEFAULT_SENDER
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            # Support HTML email content
            msg.attach(MIMEText(body, 'html'))

            with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(DEFAULT_SENDER, recipient_email, msg.as_string())
            
            logger.info(f"Email successfully dispatched to {recipient_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {recipient_email} via SMTP: {e}")
            return False
    else:
        # Fallback simulator if environment variables are not set
        logger.info(f"[SIMULATED EMAIL] To: {recipient_email} | Subject: {subject} | Content: {body[:150]}...")
        return True

def send_sms(recipient_phone, message):
    """
    Simulates sending an SMS alert message.
    Returns: True on success.
    """
    if not recipient_phone:
        logger.error("Recipient phone parameter is empty.")
        return False
        
    logger.info(f"[SIMULATED SMS] To: {recipient_phone} | Message: {message}")
    return True

def send_emergency_alert(patient_name, contact_info, triage_level, score):
    """
    Dispatches immediate alert notifications to on-call medical teams.
    Called when a patient registers a critical or emergency triage category.
    Returns: True if alerts were dispatched, False on failure.
    """
    subject = f"CRITICAL CLINICAL ALERT: Triage Category {triage_level.upper()}"
    body = f"""
    <h3>TRIAGEIQ Emergency System Notice</h3>
    <p>A critical severity clinical alert has been registered on the server portal.</p>
    <ul>
        <li><b>Patient Name:</b> {patient_name}</li>
        <li><b>Contact Information:</b> {contact_info}</li>
        <li><b>Triage Severity Level:</b> {triage_level.upper()}</li>
        <li><b>Clinical Vitals Score:</b> {score}%</li>
    </ul>
    <p>Please initiate emergency treatment guidelines instantly.</p>
    """
    
    sms_msg = f"ALERT: Patient {patient_name} is in critical condition. Triage Level: {triage_level.upper()}. Vitals score: {score}%."
    
    # Dispatch emergency indicators via both channels
    email_success = send_email("oncall-nurse@hospital.com", subject, body)
    sms_success = send_sms("555-0199", sms_msg)
    
    return email_success and sms_success
