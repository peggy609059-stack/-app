from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import re
import time
from urllib.error import HTTPError, URLError
import xml.etree.ElementTree as ET


QUERY = '("medical exhibition" OR "healthcare expo" OR "medical trade fair" OR "assistive technology" OR "smart healthcare" OR telemedicine OR 長照展 OR 醫療展 OR 輔具展)'
FEED_URL = (
    "https://news.google.com/rss/search?q="
    + quote(QUERY)
    + "&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
)


def main():
    request = Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; ExpoRadar/1.0)"})
    for attempt in range(5):
        try:
            with urlopen(request, timeout=30) as response:
                root = ET.fromstring(response.read())
            break
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 4:
                raise
            delay = 2 ** attempt
            print(f"RSS request failed ({error}); retrying in {delay}s")
            time.sleep(delay)

    items = []
    seen = set()
    cutoff = datetime.now(timezone.utc) - timedelta(days=180)
    exhibition_terms = ("展覽", "醫療展", "照護展", "expo", "exhibition", "trade fair", "medical fair", "health fair", "rehacare", "medica")
    for item in root.findall("./channel/item")[:30]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        source = item.findtext("source") or "公開消息"
        published = item.findtext("pubDate") or ""
        if not title or not link or not link.startswith("https://"):
            continue
        try:
            published_dt = parsedate_to_datetime(published).astimezone(timezone.utc)
            if published_dt < cutoff:
                continue
            published_at = published_dt.isoformat()
        except (TypeError, ValueError, OverflowError):
            published_at = ""
        title_lower = title.casefold()
        if not any(term in title_lower for term in exhibition_terms):
            continue
        title_key = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", title_lower)[:35]
        if title_key in seen:
            continue
        seen.add(title_key)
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
