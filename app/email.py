import smtplib
import os

def send_welcome_email(to_email: str, user_name: str, book_title: str):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")

    sender = "Library <no-reply@library.com>"
    subject = "Congratulazioni per il tuo ordine!"
    body = f"""\
Subject: {subject}
To: {to_email}
From: {sender}

Ciao {user_name},
Hai ordinato con successo il libro: '{book_title}'.
Buona lettura!
"""

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, password)
            server.sendmail(sender, to_email, body.encode("utf-8"))
        print(f"✅ Email inviata a {to_email}")
        return True
    except Exception as e:
        print(f"Errore invio email: {e}")
        return False