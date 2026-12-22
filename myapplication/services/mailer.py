import smtplib
from email.message import EmailMessage
from flask import current_app
from extensions import db
from models import EmailLog


def send_auto_email(recipient: str, subject: str, body: str) -> bool:
    recipient = (recipient or "").strip()
    if not recipient:
        return False

    log = EmailLog(recipient=recipient, subject=subject, status="Queued")
    db.session.add(log)

    if not current_app.config.get("MAIL_ENABLED"):
        log.status = "Skipped (MAIL_ENABLED=false)"
        db.session.commit()
        return False

    server_host = current_app.config.get("MAIL_SERVER", "")
    port = int(current_app.config.get("MAIL_PORT", 587))
    use_tls = bool(current_app.config.get("MAIL_USE_TLS", True))
    username = current_app.config.get("MAIL_USERNAME", "")
    password = current_app.config.get("MAIL_PASSWORD", "")
    sender = current_app.config.get("MAIL_DEFAULT_SENDER") or username

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(server_host, port, timeout=15) as smtp:
            if use_tls:
                smtp.starttls()
            if username and password:
                smtp.login(username, password)
            smtp.send_message(msg)
        log.status = "Sent"
        db.session.commit()
        return True
    except Exception as exc:
        log.status = "Failed"
        log.error_message = str(exc)[:1000]
        db.session.commit()
        return False