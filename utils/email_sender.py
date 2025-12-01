"""
NexSupply Email Service
- Handles sending emails for notifications, confirmations, and reports.
- Uses smtplib for SMTP email sending.
- Includes robust error handling and logging.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from email.utils import formataddr, make_msgid
from email.encoders import encode_base64
import streamlit as st

# Configure logger
logger = logging.getLogger(__name__)

def send_email(to_email, subject, body, is_html=False):
    """
    Sends an email using the configured SMTP server with robust UTF-8 encoding.
    
    Args:
        to_email (str): Recipient email address.
        subject (str): Email subject.
        body (str): Email body content.
        is_html (bool): Whether the body is HTML. Defaults to False.
        
    Returns:
        bool: True if sent successfully, False otherwise.
    """
    # Check if email secrets are configured
    if 'email' not in st.secrets:
        logger.warning("Email secrets not found. Skipping email send.")
        return False

    try:
        smtp_server = st.secrets["email"]["smtp_server"]
        smtp_port = int(st.secrets["email"]["smtp_port"])
        sender_email = st.secrets["email"]["sender_email"]
        sender_password = st.secrets["email"]["sender_password"]
    except KeyError as e:
        logger.warning(f"Email configuration missing: {e}")
        return False

    try:
        # Ensure all strings are properly encoded
        to_email = str(to_email).strip()
        subject = str(subject)
        body = str(body)
        
        # Create message with explicit UTF-8 encoding
        msg = MIMEMultipart('alternative')
        msg['Message-ID'] = make_msgid()
        
        # From header with UTF-8 encoding
        try:
            msg['From'] = formataddr(('NexSupply', sender_email))
        except Exception:
            msg['From'] = sender_email
        
        # To header
        msg['To'] = to_email
        
        # Subject with UTF-8 encoding (handle special characters)
        try:
            msg['Subject'] = Header(subject, 'utf-8')
        except Exception:
            # Fallback: encode to ASCII-safe format
            msg['Subject'] = subject.encode('ascii', 'ignore').decode('ascii')
        
        # Body with explicit UTF-8 encoding
        try:
            body_part = MIMEText(body, 'html' if is_html else 'plain', 'utf-8')
            msg.attach(body_part)
        except Exception as e:
            logger.error(f"Failed to encode email body: {e}")
            # Fallback: try with ASCII-safe encoding
            body_safe = body.encode('ascii', 'ignore').decode('ascii')
            body_part = MIMEText(body_safe, 'html' if is_html else 'plain', 'utf-8')
            msg.attach(body_part)
        
        # Send email using sendmail (more reliable than send_message)
        with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as server:
            server.set_debuglevel(0)  # Set to 1 for debug
            server.starttls()
            server.login(sender_email, sender_password)
            
            # Use sendmail instead of send_message for better encoding control
            from_addr = sender_email
            to_addrs = [to_email]
            email_string = msg.as_string()
            
            server.sendmail(from_addr, to_addrs, email_string)
        
        logger.info(f"Email sent successfully to {to_email}")
        return True
        
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending email to {to_email}: {e}")
        return False
    except UnicodeEncodeError as e:
        logger.error(f"Encoding error sending email to {to_email}: {e}")
        # Try fallback with ASCII-safe encoding
        try:
            return _send_email_fallback(to_email, subject, body, is_html, smtp_server, smtp_port, sender_email, sender_password)
        except Exception as fallback_error:
            logger.error(f"Fallback email send also failed: {fallback_error}")
            return False
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}", exc_info=True)
        return False


def _send_email_fallback(to_email, subject, body, is_html, smtp_server, smtp_port, sender_email, sender_password):
    """Fallback method with ASCII-safe encoding."""
    try:
        # Convert to ASCII-safe
        subject_safe = subject.encode('ascii', 'ignore').decode('ascii')
        body_safe = body.encode('ascii', 'ignore').decode('ascii')
        
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject_safe
        msg.attach(MIMEText(body_safe, 'html' if is_html else 'plain', 'utf-8'))
        
        with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, [to_email], msg.as_string())
        
        logger.info(f"Email sent successfully (fallback) to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Fallback email send failed: {e}")
        return False

def send_admin_notification(product, client_email, note, analysis_summary):
    """
    Sends a notification email to the admin about a new sample request.
    """
    if 'email' not in st.secrets or 'admin_email' not in st.secrets['email']:
        logger.warning("Admin email not configured.")
        return False
        
    admin_email = st.secrets["email"]["admin_email"]
    subject = f"📦 [NEW ORDER] Sample Request: {product}"
    
    body = f"""
    <h3>New Sample Request Received</h3>
    <ul>
        <li><strong>Product:</strong> {product}</li>
        <li><strong>Client Email:</strong> {client_email}</li>
        <li><strong>Note:</strong> {note}</li>
    </ul>
    <hr>
    <h4>Analysis Snapshot</h4>
    <p>{analysis_summary}</p>
    """
    
    return send_email(admin_email, subject, body, is_html=True)

def send_user_confirmation(to_email, product_name):
    """
    Sends a confirmation email to the user.
    """
    subject = f"[NexSupply] Your Sourcing Request is Received 📦"
    
    body = f"""
    <div style="font-family: sans-serif; color: #333;">
        <h2>Request Received! 🚀</h2>
        <p>Hello,</p>
        <p>Thank you for using NexSupply. We have successfully received your sourcing request for <strong>{product_name}</strong>.</p>
        <p>Our team is currently reviewing your request and will contact you within <strong>24 hours</strong> with the next steps.</p>
        <br>
        <p>Best regards,</p>
        <p><strong>The NexSupply Team</strong></p>
        <hr>
        <p style="font-size: 12px; color: #888;">This is an automated message. Please do not reply directly to this email.</p>
    </div>
    """
    
    return send_email(to_email, subject, body, is_html=True)