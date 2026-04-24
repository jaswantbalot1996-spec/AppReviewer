import os
import json
import time
import requests
from typing import List, Dict, Any

import pandas as pd


def load_filtered_reviews(csv_path: str = "data/reviews_last8weeks.csv") -> List[str]:
    df = pd.read_csv(csv_path)

    # Accept several common column names produced by different scrapers
    preferred = ["review_text", "content", "text", "review"]
    col = None
    for c in preferred:
        if c in df.columns:
            col = c
            break

    if col is None:
        raise ValueError("CSV must contain a review text column (one of: review_text, content, text, review)")

    reviews = (
        df[col]
        .dropna()
        .astype(str)
        .str.strip()
    )
    reviews = reviews[reviews != ""]

    return reviews.tolist()


def chunk_list(items: List[str], chunk_size: int) -> List[List[str]]:
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


def strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
    return text


def extract_first_json_object(text: str) -> Dict[str, Any]:
    """
    Tries to parse:
    1. full text as JSON
    2. text after removing code fences
    3. first balanced JSON object found in text
    """
    original = text
    text = strip_code_fences(text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    if start == -1:
        raise ValueError(f"No JSON object found in response: {original[:500]}")

    depth = 0
    in_string = False
    escape = False

    for i in range(start, len(text)):
        ch = text[i]

        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError as e:
                        raise ValueError(
                            f"Found JSON-like object but failed to parse: {e}\n"
                            f"Candidate:\n{candidate[:1000]}"
                        ) from e

    raise ValueError(f"Could not extract a balanced JSON object from response: {original[:500]}")


def call_ollama_chat(system: str, user: str, model: str = None, timeout: int = 120) -> str:
    base_url = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    model = model or os.getenv("OLLAMA_MODEL", "llama3.2:latest")
    endpoint = f"{base_url}/api/generate"

    prompt = f"{system}\n\n{user}"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }

    try:
        r = requests.post(endpoint, json=payload, timeout=timeout)
    except Exception as e:
        raise RuntimeError(f"Failed to call Ollama at {endpoint}: {e}") from e

    if not r.ok:
        raise RuntimeError(f"Ollama returned HTTP {r.status_code}: {r.text}")

    try:
        data = r.json()
    except Exception as e:
        raise RuntimeError(f"Ollama returned non-JSON HTTP response: {r.text[:1000]}") from e

    if isinstance(data, dict) and "response" in data:
        return str(data["response"]).strip()

    raise RuntimeError(f"Unexpected Ollama response format: {json.dumps(data)[:1000]}")


PROMPT_SYSTEM = (
    "You are a strict JSON generator.\n"
    "Return exactly one valid JSON object.\n"
    "Do not include markdown.\n"
    "Do not include code fences.\n"
    "Do not include commentary, explanations, headings, or notes.\n"
    "Your entire response must be a single JSON object matching the requested schema."
)

PROMPT_USER_SCHEMA = (
    "Keep output concise. Analyze the following app reviews and return JSON in this exact format:\n"
    "{\n"
    '  "themes": [\n'
    "    {\n"
    '      "name": "string",\n'
    '      "description": "string",\n'
    '      "count": 0,\n'
    '      "quotes": ["string"],\n'
    '      "action_ideas": ["string"]\n'
    "    }\n"
    "  ],\n"
    '  "summary": "string"\n'
    "}\n\n"
    "Rules:\n"
    "- Maximum 5 themes\n"
    "- Keep theme names short\n"
    "- Avoid overlap\n"
    "- No PII\n"
    "- count must be the number of reviews in that theme within this chunk\n"
    "- quotes must contain up to 2 short representative user quotes from this chunk\n"
    "- action_ideas must contain up to 2 specific product action ideas for this chunk\n"
    "- summary must be one short sentence\n"
    "- Keep responses as short as possible while following the schema\n"
    "- Output exactly one JSON object and nothing else\n\n"
)


def analyze_reviews_with_llm(reviews: List[str], chunk_size: int = 15) -> Dict[str, Any]:
    chunks = chunk_list(reviews, chunk_size)
    aggregated = {
        "themes": {},
        "summary_notes": []
    }

    for i, chunk in enumerate(chunks, start=1):
        print(f"Analyzing chunk {i}/{len(chunks)}...")

        user_msg = PROMPT_USER_SCHEMA + "Reviews:\n" + "\n".join(
            f"- {review}" for review in chunk
        )

        try:
            raw = call_ollama_chat(PROMPT_SYSTEM, user_msg)
        except Exception as e:
            raise RuntimeError(f"LLM call failed on chunk {i}: {e}") from e

        try:
            parsed = extract_first_json_object(raw)
        except Exception as e:
            print(f"⚠️ Skipping chunk {i} due to JSON error")
            print(raw[:500])
            continue

        for t in parsed.get("themes", []):
            name = str(t.get("name", "")).strip()
            if not name:
                continue

            entry = aggregated["themes"].setdefault(
                name,
                {
                    "description": str(t.get("description", "")).strip(),
                    "count": 0,
                    "quotes": [],
                    "action_ideas": []
                }
            )

            if not entry["description"] and t.get("description"):
                entry["description"] = str(t.get("description")).strip()

            entry["count"] += int(t.get("count", 0) or 0)

            for q in t.get("quotes", []):
                q = str(q).strip()
                if q and q not in entry["quotes"] and len(entry["quotes"]) < 3:
                    entry["quotes"].append(q)

            for a in t.get("action_ideas", []):
                a = str(a).strip()
                if a and a not in entry["action_ideas"] and len(entry["action_ideas"]) < 5:
                    entry["action_ideas"].append(a)

        summary = str(parsed.get("summary", "")).strip()
        if summary:
            aggregated["summary_notes"].append(summary)

        time.sleep(0.3)

    themes_list = [
        {
            "name": name,
            "description": value["description"],
            "count": value["count"],
            "quotes": value["quotes"],
            "action_ideas": value["action_ideas"]
        }
        for name, value in aggregated["themes"].items()
    ]

    themes_list.sort(key=lambda x: x["count"], reverse=True)

    result = {
        "themes": themes_list[:5],
        "summary": " | ".join(aggregated["summary_notes"][:3])
    }
    return result


def main(save_path: str = "output/review_themes.json") -> None:
    reviews = load_filtered_reviews()

    if not reviews:
        print("No reviews found to analyze.")
        return

    print(f"Sending {len(reviews)} reviews to Ollama for analysis...")
    analysis = analyze_reviews_with_llm(reviews)

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)

    print(f"Analysis saved to {save_path}")


if __name__ == "__main__":
    main()