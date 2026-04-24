def generate_email(report_text):
    return f"""Subject: Weekly App Review Pulse

Hi Team,

Here’s the weekly snapshot of user feedback from app reviews:

{report_text}

Thanks,
[Your Name]
"""


if __name__ == "__main__":
    import os, sys

    report_path = "output/weekly_note.md"
    if not os.path.exists(report_path):
        print(f"Error: report file not found at {report_path}", file=sys.stderr)
        sys.exit(1)

    with open(report_path, "r", encoding="utf-8") as rf:
        report_text = rf.read()

    email = generate_email(report_text)
    print(email)
    # Optionally send the email if SEND_EMAIL=1. Credentials must be provided via
    # environment variables in the current shell: SMTP_HOST, SMTP_PORT, SMTP_USER,
    # SMTP_PASS, SMTP_USE_TLS (true/false). This avoids hard-coding secrets.
    # sending is handled by `send_via_env` when needed


def send_via_env(report_text: str) -> None:
    import os, sys

    smtp_host = os.getenv("SMTP_HOST") or "smtp.example.com"
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")
    from_addr = os.getenv("FROM_ADDR", "noreply@example.com")
    recipient = os.getenv("RECIPIENT", "jaswantbalot1996@gmail.com")

    try:
        import smtplib
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["From"] = from_addr
        msg["To"] = recipient
        msg["Subject"] = "Weekly App Review Pulse"
        msg.set_content(report_text)

        server = smtplib.SMTP(smtp_host, smtp_port, timeout=30)
        if use_tls:
            server.starttls()
        if smtp_user and smtp_pass:
            server.login(smtp_user, smtp_pass)

        server.send_message(msg)
        server.quit()
        print(f"Email sent to {recipient}")
    except Exception as e:
        print(f"Error sending email: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    # allow the module to still behave as a script
    send_flag = os.getenv("SEND_EMAIL", "0")
    if send_flag == "1":
        try:
            send_via_env(report_text)
        except Exception:
            sys.exit(1)