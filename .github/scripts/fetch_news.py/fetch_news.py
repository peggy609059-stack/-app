from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import xml.etree.ElementTree as ET


QUERY = '("medical exhibition" OR "healthcare expo" OR "medical trade fair" OR "assistive technology" OR "smart healthcare" OR telemedicine OR 長照展 OR 醫療展 OR 輔具展)'
FEED_URL = (
    "https://news.google.com/rss/search?q="
    + quote(QUERY)
    + "&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
)


def main():
    request = Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; ExpoRadar/1.0)"})
    with urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    items = []
    for item in root.findall("./channel/item")[:30]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        source = item.findtext("source") or "公開消息"
        published = item.findtext("pubDate") or ""
        if not title or not link or not link.startswith("https://"):
            continue
        try:
            published_at = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            published_at = ""
        items.append({
            "title": title,
            "link": link,
            "source": source,
            "published_at": published_at,
        })

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }
    Path("news.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched {len(items)} news items from Google News RSS")


if __name__ == "__main__":
    main()
