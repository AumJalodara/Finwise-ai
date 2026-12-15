import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings
from app.core.logging import logger

class EmailService:
    @staticmethod
    def send_password_reset_email(to_email: str, reset_url: str) -> bool:
        """
        Sends a password reset email using configured SMTP parameters.
        If SMTP is unconfigured (dev/test environment), logs safely without exposing secrets.
        """
        subject = f"[{settings.PROJECT_NAME}] Password Reset Request"
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
                <h2>Password Reset Request</h2>
                <p>Hello,</p>
                <p>You requested a password reset for your FinWise AI account. Click the link below to set a new password:</p>
                <p>
                    <a href="{reset_url}" style="background-color: #7C5CFF; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                        Reset Password
                    </a>
                </p>
                <p>This link will expire in {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes.</p>
                <p>If you did not request this, please ignore this email.</p>
                <br>
                <p>Best regards,<br>FinWise AI Team</p>
            </body>
        </html>
        """

        if not settings.SMTP_HOST or not settings.SMTP_USER:
            logger.warning("Password reset mail unavailable (SMTP unconfigured)")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.EMAILS_FROM_EMAIL
            msg["To"] = to_email

            part = MIMEText(html_content, "html")
            msg.attach(part)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.EMAILS_FROM_EMAIL, [to_email], msg.as_string())

            logger.info("Password reset message accepted by SMTP")
            return True
        except Exception as e:
            logger.error("Password reset delivery failed (%s)", type(e).__name__)
            return False
