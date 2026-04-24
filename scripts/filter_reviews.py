import pandas as pd
from pathlib import Path


# `load_and_filter` removed: pipeline now uses Play Store fetch (`fetch_playstore`) only.
# If you need CSV-based filtering in future, re-add a small helper.


def fetch_playstore(app_id: str = "com.nextbillion.groww", count: int = 5000, weeks: int = 8, save_excel: bool = False) -> pd.DataFrame:
    """Fetch recent reviews from Google Play, filter last `weeks` weeks, save CSV (and optional Excel), and return DataFrame.

    Requires `google_play_scraper` to be installed.
    """
    try:
        from google_play_scraper import reviews, Sort
    except Exception as e:
        raise RuntimeError("google_play_scraper is required to fetch Play Store reviews. Install with: pip install google-play-scraper") from e

    result, _ = reviews(app_id, lang='en', country='in', sort=Sort.NEWEST, count=count)
    df = pd.DataFrame(result)
    df['at'] = pd.to_datetime(df['at'], errors='coerce')

    cutoff = pd.Timestamp.now().normalize() - pd.Timedelta(weeks=weeks)
    df = df[df['at'] >= cutoff].copy()

    out_dir = Path("data")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "reviews_last8weeks.csv"
    df.to_csv(csv_path, index=False)

    if save_excel:
        xlsx_path = out_dir / "reviews_last8weeks.xlsx"
        df.to_excel(xlsx_path, index=False)

    return df


if __name__ == "__main__":
    # Default behavior: load from local CSV and save filtered output
    import os

    use_playstore = os.getenv("FETCH_PLAYSTORE", "0") in ("1", "true", "yes")
    if use_playstore:
        app_id = os.getenv("PLAYSTORE_APP_ID", "com.nextbillion.groww")
        count = int(os.getenv("PLAYSTORE_COUNT", "5000"))
        weeks = int(os.getenv("FETCH_WEEKS", "8"))
        save_excel = os.getenv("SAVE_EXCEL", "0") in ("1", "true", "yes")

        print(f"Fetching up to {count} reviews for {app_id} from Google Play...")
        df = fetch_playstore(app_id=app_id, count=count, weeks=weeks, save_excel=save_excel)
        csv_path = Path("data") / "reviews_last8weeks.csv"
        print(f"Fetched and saved {len(df)} reviews to {csv_path}")
    else:
        print("No CSV-based filtering helper available. To fetch reviews from Play Store set FETCH_PLAYSTORE=1.")
        print("If you have a local CSV you want filtered, re-add a CSV filter helper or run the Play Store fetch and save the CSV.")
