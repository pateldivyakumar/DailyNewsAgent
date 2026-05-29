"""
Email Sender
Sends the daily news report via Gmail SMTP.
"""
import logging
import smtplib
import ssl
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

logger = logging.getLogger(__name__)


def send_report_email(
    report_path: Path,
    sender_email: str,
    sender_password: str,
    recipient_email: str,
    article_counts: dict[str, int] | None = None,
) -> bool:
    """
    Send the daily news report as an email attachment via Gmail SMTP.

    Args:
        report_path: Path to the .docx report file
        sender_email: Gmail address to send from
        sender_password: Gmail App Password (NOT your regular password)
        recipient_email: Email address to send the report to
        article_counts: Optional dict of category -> article count for the email body

    Returns:
        True if email sent successfully, False otherwise
    """
    if not report_path.exists():
        logger.error(f"[!] Report file not found: {report_path}")
        return False

    today = datetime.now()
    date_str = today.strftime("%A, %B %d, %Y")
    filename = report_path.name

    # ── Build the email ──────────────────────────────────────
    msg = MIMEMultipart("mixed")
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = f"Daily News Briefing - {today.strftime('%b %d, %Y')} - Top 100 Global Stories"

    # Email body (HTML for nice formatting)
    body_html = _build_email_body(date_str, article_counts, filename)
    msg.attach(MIMEText(body_html, "html"))

    # Attach the .docx report
    try:
        with open(report_path, "rb") as f:
            attachment = MIMEBase("application", "octet-stream")
            attachment.set_payload(f.read())
            encoders.encode_base64(attachment)
            attachment.add_header(
                "Content-Disposition",
                f'attachment; filename="{filename}"',
            )
            msg.attach(attachment)
    except IOError as e:
        logger.error(f"[!] Failed to read report file: {e}")
        return False

    # ── Send via Gmail SMTP ──────────────────────────────────
    try:
        context = ssl.create_default_context()

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipient_email, msg.as_string())

        logger.info(f"[+] Email sent successfully to {recipient_email}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "[!] Gmail authentication failed!\n"
            "    Make sure you're using an App Password, NOT your regular password.\n"
            "    Generate one at: https://myaccount.google.com/apppasswords"
        )
        return False
    except smtplib.SMTPException as e:
        logger.error(f"[!] SMTP error: {e}")
        return False
    except Exception as e:
        logger.error(f"[!] Failed to send email: {e}")
        return False


def _build_email_body(date_str: str, article_counts: dict[str, int] | None, filename: str) -> str:
    """Build a nicely formatted HTML email body."""

    # Category rows for the summary table
    category_rows = ""
    total = 0
    if article_counts:
        icons = {
            "Technology": "&#128187;",        # laptop
            "Business": "&#128188;",          # briefcase
            "Financial Markets": "&#128200;", # chart
            "Politics": "&#127963;",          # classical building
        }
        for cat, count in article_counts.items():
            icon = icons.get(cat, "&#128240;")
            category_rows += f"""
            <tr>
                <td style="padding: 8px 16px; border-bottom: 1px solid #eee;">{icon} {cat}</td>
                <td style="padding: 8px 16px; border-bottom: 1px solid #eee; text-align: center; font-weight: bold;">{count}</td>
            </tr>"""
            total += count

    return f"""
    <div style="font-family: 'Segoe UI', Calibri, Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #333;">

        <!-- Header -->
        <div style="background: linear-gradient(135deg, #1a1a2e, #16213e); padding: 30px; border-radius: 12px 12px 0 0; text-align: center;">
            <h1 style="color: #fff; margin: 0; font-size: 24px;">&#128240; Daily Global News Briefing</h1>
            <p style="color: #a0a0cc; margin: 8px 0 0; font-size: 16px;">{date_str}</p>
        </div>

        <!-- Body -->
        <div style="background: #fff; padding: 24px; border: 1px solid #e0e0e0;">
            <p style="font-size: 15px; line-height: 1.6;">
                Good morning! Your daily news briefing is ready. Today's report covers
                <strong>{total if total else 100} top stories</strong> from around the world.
            </p>

            <!-- Summary Table -->
            {f'''
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0; background: #f8f9fa; border-radius: 8px; overflow: hidden;">
                <thead>
                    <tr style="background: #e8eaf6;">
                        <th style="padding: 10px 16px; text-align: left; font-size: 14px; color: #555;">Category</th>
                        <th style="padding: 10px 16px; text-align: center; font-size: 14px; color: #555;">Stories</th>
                    </tr>
                </thead>
                <tbody>
                    {category_rows}
                    <tr style="background: #e8eaf6;">
                        <td style="padding: 10px 16px; font-weight: bold;">Total</td>
                        <td style="padding: 10px 16px; text-align: center; font-weight: bold; color: #1a237e;">{total}</td>
                    </tr>
                </tbody>
            </table>
            ''' if article_counts else ''}

            <p style="font-size: 14px; color: #666; line-height: 1.5;">
                &#128206; The full report is attached as <strong>{filename}</strong>
            </p>
        </div>

        <!-- Footer -->
        <div style="background: #f5f5f5; padding: 16px; border-radius: 0 0 12px 12px; border: 1px solid #e0e0e0; border-top: none; text-align: center;">
            <p style="font-size: 12px; color: #999; margin: 0;">
                Generated automatically by Daily News Agent &#8226; Free &amp; Open Source
            </p>
        </div>
    </div>
    """
