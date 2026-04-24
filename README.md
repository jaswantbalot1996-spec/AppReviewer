Frontend integration guide
=========================

Overview
--------
This frontend provides a polished single-screen interface to run the weekly review workflow and deliver a short product report to stakeholders.

Files
-----
- `index.html` — main page and UI copy
- `styles.css` — polished, responsive styles
- `app.js` — button wiring, loading, toast notifications, and diagnostics

How it works
------------
The UI sends a POST to a combined endpoint `/api/run_weekly` (on the dev server or your backend). That endpoint should run the pipeline that:

1. Extracts themes from the last 8 weeks of reviews (reads `data/reviews_last8weeks.csv`)
2. Generates a concise weekly report (`output/weekly_note.md`)
3. Optionally sends an email to stakeholders (controlled with env vars)

The dev server included in `scripts/ui_dev_server.py` runs the pipeline directly (useful for local testing). For production, expose an authenticated endpoint in your app that invokes the same pipeline (or schedules it asynchronously).

How to re-run for a new week
----------------------------
Follow these steps to rerun the weekly flow and deliver the report:

1. Prepare the input reviews
     - If you already have `data/reviews_last8weeks.csv` updated with the latest 8 weeks of reviews, skip this step.
     - To fetch from Play Store, run the fetch helper (requires `google-play-scraper`):

         ```powershell
         $env:FETCH_PLAYSTORE='1'
         python run.py
         ```

         Or call `scripts/filter_reviews.fetch_playstore(...)` with desired parameters.

2. Ensure LLM is available (Ollama or mock)
     - For local testing you can run the mock Ollama server included in `scripts/mock_ollama.py`:

         ```powershell
         python -c "from scripts import mock_ollama; mock_ollama.run(port=11435)"
         ```

     - If you use a real Ollama or LLM service, set `OLLAMA_URL` and `OLLAMA_MODEL` env vars appropriately.

3. (Optional) Enable email sending
     - Set SMTP and email env vars in the same shell you will run the dev server from:

         ```powershell
         $env:SEND_EMAIL='1'
         $env:RECIPIENT='team@yourcompany.com'
         $env:SMTP_HOST='smtp.gmail.com'
         $env:SMTP_PORT='587'
         $env:SMTP_USE_TLS='true'
         $env:SMTP_USER='your.email@gmail.com'
         $env:SMTP_PASS='(app-password)'
         $env:FROM_ADDR='your.email@gmail.com'
         ```

     - Important: start the dev server (or your app) from the same shell so the process inherits these env vars.

4. Start the frontend dev server (serves UI and endpoints)

     ```powershell
     python -c "from scripts.ui_dev_server import run; run(port=5506)"
     ```

5. Open UI and run
     - Visit `http://127.0.0.1:5506/index.html` in your browser
     - Click "Run Weekly Review"
     - The dev-server terminal prints progress. On success you will get JSON with `email_sent: true` and a `download_url` for the report.

6. Retrieve outputs
     - Report: `output/weekly_note.md`
     - Themes JSON: `output/review_themes.json`

Troubleshooting
---------------
- If the UI reports `email_sent: false`, verify the dev-server terminal shows the correct `SEND_EMAIL`, `RECIPIENT`, and `SMTP_USER` values — the server process needs to be started from the shell that set those env vars.
- If theme extraction fails with LLM errors, ensure the Ollama mock or your LLM is running and `OLLAMA_URL` points to it.
- Use the UI "Diagnose Server Env" button to see which SMTP env vars the server process can access (masked).

Theme legend
------------
Each run produces `output/review_themes.json` with the following schema and semantics:

```json
{
    "themes": [
        {
            "name": "string",         // short theme label (e.g., "Crashes")
            "description": "string", // one-line explanation of the theme
            "count": 0,                // number of reviews matching this theme in the chunk(s)
            "quotes": ["string"],    // up to 2 representative user quotes
            "action_ideas": ["string"]// up to 2 actionable product ideas
        }
    ],
    "summary": "string"           // one short sentence summarizing the chunk
}
```

- `name`: short, non-overlapping label used for quick scanning and sorting.
- `description`: concise explanation of user problem / sentiment.
- `count`: integer indicating how many reviews in the analyzed set match this theme (used for prioritization).
- `quotes`: short user excerpts used in reports or Slack messages.
- `action_ideas`: concrete suggestions for product or support follow-up.
- `summary`: short sentence suitable for the email subject or executive snapshot.

Recommended cadence & usage
---------------------------
- Run weekly for an executive pulse and to keep product/growth aligned.
- Use top 3 themes and action ideas in the weekly email to stakeholders.
- Keep `count` and `quotes` for triage and support handoffs.

Next steps I can help with
-------------------------
- Add a Flask blueprint exposing `/api/run_weekly` for production usage (with auth).
- Convert the run into an asynchronous job with a `/api/job_status` endpoint.
- Improve the theme -> CSV pipeline or add additional exports (CSV/Excel).

If you want one of those, tell me which and I will scaffold it.
