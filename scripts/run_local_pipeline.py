"""Run a local pipeline using the existing CSV and a mock Ollama server.

This script will:
- Load reviews from data/reviews_last8weeks.csv
- Run theme extraction (calls mocked Ollama)
- Generate weekly report (calls mocked Ollama)
- Save outputs under output/

It will NOT send email.
"""
import os
import json
from scripts.theme_extractor import analyze_reviews_with_llm, load_filtered_reviews
from scripts.generate_weekly_report import generate_report


def main():
    os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434/api/generate')
    reviews = load_filtered_reviews('data/reviews_last8weeks.csv')
    print(f'Loaded {len(reviews)} reviews')

    analysis = analyze_reviews_with_llm(reviews, chunk_size=15)
    os.makedirs('output', exist_ok=True)
    out_path = 'output/review_themes.json'
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    print(f'Wrote themes to {out_path}')

    report = generate_report(analysis)
    weekly_out = 'output/weekly_note.md'
    with open(weekly_out, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f'Wrote weekly report to {weekly_out}')


if __name__ == '__main__':
    main()
