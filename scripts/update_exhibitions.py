import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import feedparser

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "exhibitions.json"

# 在此填入你要自動追蹤的 RSS 來源（可放國內外展會或活動 RSS）
SOURCES = [
    # {"url": "https://example.com/expo-rss.xml", "default_region": "international"}
]

CATEGORY_KEYWORDS = {
    "assistive": ["輔具", "行動輔具", "復能", "assistive", "rehabilitation", "mobility", "prosthetic"],
    "long_term_care": ["長照", "長期照護", "高齡", "銀髮", "照護", "long-term care", "elderly", "senior care", "aging"],
    "telemedicine": ["遠距醫療", "遠距照護", "telemedicine", "telehealth", "remote care", "virtual care"],
    "smart_healthcare": ["智慧醫療", "ai 醫療", "數位健康", "醫療科技", "smart healthcare", "digital health", "medtech", "healthtech"],
}

DOMESTIC_HINTS = ["台灣", "臺灣", "台北", "臺北", "新北", "桃園", "台中", "臺中", "台南", "臺南", "高雄", "南港展覽館", "世貿", "taiwan", "taipei"]
EXPO_HINTS = ["展", "expo", "exhibition", "trade show", "fair"]


def make_id(title: str, url: str) -> str:
    raw = f"{title.strip().lower()}|{url.strip().lower()}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]


def is_exhibition(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in EXPO_HINTS)


def detect_region(text: str, default_region: str) -> str:
    low = text.lower()
    if any(k in low for k in DOMESTIC_HINTS):
        return "domestic"
    return default_region if default_region in ("domestic", "international") else "international"


def detect_categories(text: str) -> list[str]:
    low = text.lower()
    matched = []
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in low for w in words):
            matched.append(cat)
    return matched


def parse_date(entry) -> str:
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc).strftime("%Y-%m-%d")
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def fetch_from_sources() -> list[dict]:
    items = []
    for src in SOURCES:
        feed = feedparser.parse(src["url"])
        for entry in feed.entries:
            title = (getattr(entry, "title", "") or "").strip()
            summary = re.sub(r"<[^>]+>", " ", getattr(entry, "summary", "") or "").strip()
            link = (getattr(entry, "link", "") or "").strip()
            combined = f"{title} {summary}"

            if not title or not is_exhibition(combined):
                continue

            cats = detect_categories(combined)
            if not cats:
                continue

            start_date = parse_date(entry)
            items.append({
                "id": make_id(title, link),
                "title": title,
                "region": detect_region(combined, src.get("default_region", "international")),
                "country": "",
                "city": "",
                "venue": "",
                "start_date": start_date,
                "end_date": start_date,
                "categories": cats,
                "url": link,
            })
    return items


def main():
    existing = []
    if DATA_FILE.exists():
        existing = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    by_id = {item["id"]: item for item in existing if "id" in item}
    for fresh in fetch_from_sources():
        by_id[fresh["id"]] = {**by_id.get(fresh["id"], {}), **fresh}

    merged = sorted(by_id.values(), key=lambda x: x.get("start_date", ""), reverse=True)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {len(merged)} exhibitions.")


if __name__ == "__main__":
    main()
