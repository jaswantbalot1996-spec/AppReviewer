import os
import requests
import json

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")


def generate_report(theme_json, model: str = None, timeout: int = 120):
    model = model or DEFAULT_MODEL
    prompt = f"""
You are a product insights analyst.

Given the following JSON of app review themes, generate a concise weekly product report.

Instructions:
1. Select ONLY the top 3 themes based on count
2. Merge overlapping or duplicate themes (e.g., crashes + stability)
3. Choose the 3 most impactful user quotes (short, specific, no PII)
4. Rewrite 3 action ideas:
   - Must be specific and actionable
   - Avoid generic phrases like "improve performance"
5. Generate a report under 250 words with:
   - Top 3 themes (with 1-line explanation each)
   - 3 user quotes
   - 3 action ideas
   - 1 key takeaway

Tone:
- Crisp
- Product-focused
- Executive-friendly

Return ONLY clean Markdown.

Here is the input JSON:
{json.dumps(theme_json, indent=2)}
"""

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }

    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
    except Exception as e:
        raise RuntimeError(f"Failed to reach Ollama at {OLLAMA_URL}: {e}") from e

    # Helpful debug when Ollama returns unexpected formats
    status = r.status_code
    text = r.text
    try:
        data = r.json()
    except Exception:
        raise RuntimeError(f"Ollama returned non-JSON response (status {status}): {text[:2000]}")

    if not r.ok:
        # bubble up server error message when available
        err = data.get("error") or data.get("message") or text
        raise RuntimeError(f"Ollama error (status {status}): {err}")

    # Ollama typically returns a dict with a 'response' key; handle variations
    if isinstance(data, dict):
        if "response" in data:
            return str(data["response"]).strip()
        # streaming mode or other formats may nest the text
        if "results" in data:
            # try to extract first non-empty 'response'
            for item in data.get("results", []):
                if isinstance(item, dict) and "response" in item:
                    return str(item["response"]).strip()
    # fallback: return raw text
    return text


if __name__ == "__main__":
    # read input file (default to themes.json for backward compatibility)
    input_file = os.getenv("THEMES_FILE", "themes.json")
    if not os.path.exists(input_file) and os.path.exists("output/review_themes.json"):
        input_file = "output/review_themes.json"

    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    report = generate_report(data)

    os.makedirs("output", exist_ok=True)
    out_path = os.getenv("WEEKLY_OUT", "output/weekly_note.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)

    print(report)