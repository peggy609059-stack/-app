"""Collect recent public exhibition announcements from Google News RSS."""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

CATEGORIES = {
    "輔具": ["輔具", "無障礙", "復健器材", "assistive technology", "rehabilitation"],
    "長照": ["長照", "銀髮", "高齡照護", "照護展", "elderly care", "senior care", "long-term care"],
    "遠距醫療": ["遠距醫療", "遠距照護", "telemedicine", "telehealth"],
    "智慧醫療": ["智慧醫療", "醫療科技", "數位醫療", "smart healthcare", "medical technology", "medica"],
}
EXPO_KEYWORDS = ["展", "博覽會", "expo", "exhibition", "fair", "trade show"]
TAIWAN_HINTS = ["台灣", "臺灣", "台北", "臺北", "高雄", "台中", "臺中", "南港", "世貿", "taiwan", "taipei", "kaohsiung"]
COUNTRY_HINTS = ["germany", "german", "china", "japan", "singapore", "usa", "united states", "korea", "uk", "france", "dubai", "tokyo", "shanghai", "hong kong", "india", "italy", "switzerland"]
QUERIES = [(f'台灣 {topic} 展覽', "國內") for topic in ("輔具", "長照", "遠距醫療", "智慧醫療")] + [
    (f'"{topic}" exhibition OR expo', "國外") for topic in ("assistive technology", "elderly care", "telehealth", "smart healthcare")
]
ROOT = Path(__file__).resolve().parent


def fetch_items(query, query_region):
    params = urllib.parse.urlencode({"q": query, "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant"})
    url = f"https://news.google.com/rss/search?{params}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ExpoNoticeBot/1.0)"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            root = ET.fromstring(response.read())
    except Exception as exc:
        print(f"RSS unavailable for {query!r}: {exc}")
        return []
    items = []
    for item in root.findall(".//item"):
        title = item.findtext("title", default="").strip()
        # Keep the source in the title context because the RSS title includes the publisher.
        title = re.sub(r"\s+-\s+[^-]+$", "", title).strip()
        link = item.findtext("link", default="").strip()
        pub_date = item.findtext("pubDate", default="").strip()
        source = item.findtext("source", default="Google News").strip()
        if title and link:
            items.append({"title": title, "link": link, "pubDate": pub_date, "source": source, "query_region": query_region})
    return items


def parse_date(value):
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def classify(items):
    by_url = {}
    cutoff = datetime.now(timezone.utc) - timedelta(days=180)
    for item in items:
        title = item["title"]
        lowered = title.casefold()
        if not any(word.casefold() in lowered for word in EXPO_KEYWORDS):
            continue
        tags = [category for category, words in CATEGORIES.items() if any(word.casefold() in lowered for word in words)]
        if not tags:
            continue
        published = parse_date(item["pubDate"])
        if published and published < cutoff:
            continue
        if any(word.casefold() in lowered for word in TAIWAN_HINTS):
            region = "國內"
        elif any(word.casefold() in lowered for word in COUNTRY_HINTS):
            region = "國外"
        else:
            region = item["query_region"]
        key = item["link"].split("&", 1)[0]
        candidate = {"title": title, "link": item["link"], "date": published.strftime("%Y-%m-%d") if published else "", "region": region, "tags": tags, "source": item["source"]}
        by_url.setdefault(key, candidate)
        if candidate["region"] == "國內":
            by_url[key] = candidate
    return sorted(by_url.values(), key=lambda x: x["date"], reverse=True)[:150]


def main():
    raw = []
    for query, region in QUERIES:
        raw.extend(fetch_items(query, region))
    expos = classify(raw)
    output = {"last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "expos": expos}
    (ROOT / "expos.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {len(expos)} recent exhibition announcements.")


if __name__ == "__main__":
    main()
