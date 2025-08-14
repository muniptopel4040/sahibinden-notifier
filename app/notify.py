import smtplib, ssl, requests
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from .config import GMAIL_USER, GMAIL_APP_PASSWORD, RECIPIENT_EMAILS, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

def send_email(subject: str, html_body: str):
    if not (GMAIL_USER and GMAIL_APP_PASSWORD and RECIPIENT_EMAILS):
        return False, "Missing Gmail config"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = ", ".join(RECIPIENT_EMAILS)
    part = MIMEText(html_body, "html", "utf-8")
    msg.attach(part)
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, RECIPIENT_EMAILS, msg.as_string())
    return True, "ok"

def send_telegram(message: str):
    if not (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID):
        return False, "Missing Telegram config"
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML", "disable_web_page_preview": True}
    r = requests.post(url, data=data, timeout=20)
    try:
        r.raise_for_status()
        return True, "ok"
    except Exception as e:
        return False, str(e)
