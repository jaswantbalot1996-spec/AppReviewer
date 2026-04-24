import os
from scripts.theme_extractor import main as extractor_main
from scripts.generate_weekly_report import generate_report
from scripts.generate_email import generate_email, send_via_env
from scripts.filter_reviews import fetch_playstore


os.environ.setdefault("OLLAMA_URL", "http://127.0.0.1:11435")
os.environ.setdefault("OLLAMA_MODEL", "llama3.2:latest")


def main():
    # 1) Filter or fetch reviews and save to data/reviews_last8weeks.csv
    # For UI-triggered runs we use the existing CSV. Uncomment below if you want strict CSV validation.
    print("1) Preparing reviews (filtering or fetching from Play Store)...")
    if os.getenv("FETCH_PLAYSTORE", "0") in ("1", "true", "yes"):
        app_id = os.getenv("PLAYSTORE_APP_ID", "com.nextbillion.groww")
        count = int(os.getenv("PLAYSTORE_COUNT", "5000"))
        weeks = int(os.getenv("FETCH_WEEKS", "8"))
        save_excel = os.getenv("SAVE_EXCEL", "0") in ("1", "true", "yes")
        df = fetch_playstore(app_id=app_id, count=count, weeks=weeks, save_excel=save_excel)
        out_path = "data/reviews_last8weeks.csv"
        print(f"Fetched and saved {len(df)} reviews to {out_path}")
    else:
        raise RuntimeError("CSV-based filtering helper removed. Set FETCH_PLAYSTORE=1 to fetch reviews from Google Play or restore a CSV filtering helper.")

    # 2) Run theme extraction (writes output/review_themes.json)
    print("2) Running theme extraction...")
    extractor_main(save_path="output/review_themes.json")

    # 3) Generate weekly report (calls Ollama to rewrite/format)
    print("3) Generating weekly report...")
    import json

    with open("output/review_themes.json", "r", encoding="utf-8") as f:
        themes = json.load(f)

    report_md = generate_report(themes)
    os.makedirs("output", exist_ok=True)
    weekly_out = os.getenv("WEEKLY_OUT", "output/weekly_note.md")
    with open(weekly_out, "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"Weekly report saved to {weekly_out}")

    # 4) Generate email body and optionally send (reads SEND_EMAIL env)
    print("4) Preparing email...")
    email_body = generate_email(report_md)
    print(email_body)

    # If user set SEND_EMAIL=1 in environment, send via env credentials
    email_sent = False
    email_to = None
    send_email_env = os.getenv("SEND_EMAIL", "0")
    recipient_env = os.getenv("RECIPIENT")
    smtp_user_env = os.getenv("SMTP_USER")
    print(f"DEBUG: SEND_EMAIL={send_email_env}, RECIPIENT={recipient_env}, SMTP_USER={'[set]' if smtp_user_env else '[missing]'}")
    if send_email_env == "1":
        print("Sending email via SMTP (using env credentials)...")
        try:
            send_via_env(report_md)
            email_sent = True
        except Exception as e:
            # Log the error to stderr and continue; return will include the error
            import sys
            print(f"Error sending email: {e}", file=sys.stderr)
            email_sent = False
        email_to = recipient_env

    # Return a structured result for programmatic callers (UI/server integrations)
    try:
        return {
            "ok": True,
            "weekly_out": weekly_out,
            "email_sent": bool(email_sent),
            "email_to": email_to,
        }
    except Exception:
        return {"ok": True}


if __name__ == "__main__":
    main()
