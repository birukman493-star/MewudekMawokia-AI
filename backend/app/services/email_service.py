import os
import smtplib
from email.message import EmailMessage


def email_configured() -> bool:
    return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_FROM"))


def send_password_reset(to_email: str, reset_link: str, full_name: str) -> None:
    body = (
        f"Hello {full_name},\n\n"
        "We received a request to reset your SafeMotion AI password.\n"
        "Open this link to choose a new password. It is valid for 30 minutes:\n\n"
        f"{reset_link}\n\n"
        "If you did not request this, you can ignore this email.\n"
    )

    if not email_configured():
        # No email server is set up yet, so the link is printed in the server window
        print(f"\n[email not configured] Password reset link for {to_email}:\n{reset_link}\n")
        return

    message = EmailMessage()
    message["Subject"] = "SafeMotion AI password reset"
    message["From"] = os.getenv("SMTP_FROM")
    message["To"] = to_email
    message.set_content(body)

    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(os.getenv("SMTP_HOST"), port, timeout=15) as server:
        server.starttls()
        user = os.getenv("SMTP_USER")
        if user:
            server.login(user, os.getenv("SMTP_PASSWORD", ""))
        server.send_message(message)