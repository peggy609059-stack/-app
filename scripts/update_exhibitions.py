import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus
import feedparser

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "exhibitions.json"

# 1. 自動搜尋來源（Google News RSS 聚合國內外長照、輔具、遠距與智慧醫療展訊）
SEARCH_QUERIES = [
    # 國內（台灣）
    {"q": "長照 展覽 OR 博覽會", "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant", "default_region": "domestic"},
    {"q": "輔具 展覽 OR 大展", "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant", "default_region": "domestic"},
    {"q": "高齡 照護 展覽 OR 銀髮 展", "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant", "default_region": "domestic"},
    {"q": "智慧醫療 展覽 OR 遠距醫療 展", "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant", "default_region": "domestic"},
    # 國外（國際展會）
    {"q": '"long-term care" OR "elderly care" exhibition OR expo', "hl": "en-US", "gl": "US", "ceid": "US:en", "default_region": "international"},
    {"q": '"assistive technology" OR "rehabilitation" expo OR exhibition', "hl": "en-US", "gl": "US", "ceid": "US:en", "default_region": "international"},
    {"q": '"telehealth" OR "smart healthcare" OR "age-tech" expo OR exhibition', "hl": "en-US", "gl": "US", "ceid": "US:en", "default_region": "international"},
]

# 2. 四大領域分類關鍵字（長照為主軸，同步標記輔具、遠距醫療、智慧醫療）
CATEGORY_KEYWORDS = {
    "long_term_care": [
        "長照", "長期照護", "高齡", "銀髮", "照護", "養老", "日照", "失智", "安養",
        "long-term care", "long term care", "elderly care", "senior care", "aging", "age-tech", "aged care", "nursing care"
    ],
    "assistive": [
        "輔具", "行動輔具", "復能", "復健", "輪椅", "無障礙",
        "assistive", "rehabilitation", "mobility", "prosthetic", "accessibility"
    ],
    "telemedicine": [
        "遠距醫療", "遠距照護", "遠距健康", "視訊看診",
        "telemedicine", "telehealth", "remote care", "virtual care", "remote monitoring"
    ],
    "smart_healthcare": [
        "智慧醫療", "智慧照護", "ai 醫療", "數位健康", "醫療科技", "穿戴式",
        "smart healthcare", "smart care", "digital health", "medtech", "healthtech", "ai health"
    ],
}

# 3. 判斷「僅展覽資訊」與排除非展覽雜訊
EXPO_MUST_HAVE = [
    "展", "博覽會", "expo", "exhibition", "trade show", "trade fair", "fair"
]
EXCLUDE_NOISE = [
    "徵才", "招募", "股價", "財報", "法說會", "得獎名單", "hiring", "stock", "earnings"
]

DOMESTIC_HINTS = [
    "台灣", "臺灣", "台北", "臺北", "新北", "桃園", "台中", "臺中",
    "台南", "臺南", "高雄", "南港展覽館", "世貿", "taiwan", "taipei"
]


def build_rss_url(item: dict) -> str:
    q = quote_plus(item["q"])
    return f"https://news.google.com/rss/search?q={q}&hl={item['hl']}&gl={item['gl']}&ceid={item['ceid']}"


def make_id(title: str) -> str:
    # 以正規化標題產生穩定 ID，避免同一展覽不同新聞連結重複出現
    norm = re.sub(r"\s+", "", title.lower())
    return hashlib.md5(norm.encode("utf-8")).hexdigest()[:12]


def is_valid_exhibition(text: str) -> bool:
    low = text.lower()
    if any(bad in low for bad in EXCLUDE_NOISE):
        return False
    return any(good in low for good in EXPO_MUST_HAVE)


def detect_region(text: str, default_region: str) -> str:
    low = text.lower()
    if any(k in low for k in DOMESTIC_HINTS):
        return "domestic"
    return default_region


def detect_categories(text: str) -> list[str]:
    low = text.lower()
    matched = [cat for cat, words in CATEGORY_KEYWORDS.items() if any(w in low for w in words)]
    return matched


def clean_title(raw_title: str) -> str:
    # 去除 Google News 標題後方 " - 媒體名稱"
    return re.sub(r"\s+-\s+[^-]+$", "", raw_title).strip()


def parse_date(entry) -> str:
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc).strftime("%Y-%m-%d")
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def fetch_all() -> list[dict]:
    collected = []
    for query_cfg in SEARCH_QUERIES:
        url = build_rss_url(query_cfg)
        feed = feedparser.parse(url)
        for entry in feed.entries:
            title = clean_title(getattr(entry, "title", "") or "")
            summary = re.sub(r"<[^>]+>", " ", getattr(entry, "summary", "") or "").strip()
            link = (getattr(entry, "link", "") or "").strip()
            combined = f"{title} {summary}"

            if not title or not is_valid_exhibition(combined):
                continue

            categories = detect_categories(combined)
            # 確保至少屬於四大領域之一
            if not categories:
                continue

            pub_date = parse_date(entry)
            collected.append({
                "id": make_id(title),
                "title": title,
                "region": detect_region(combined, query_cfg["default_region"]),
                "country": "台灣" if detect_region(combined, query_cfg["default_region"]) == "domestic" else "國際",
                "city": "",
                "venue": "",
                "start_date": pub_date,
                "end_date": pub_date,
                "categories": categories,
                "url": link,
            })
    return collected


def main():
    existing = []
    if DATA_FILE.exists():
        try:
            existing = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = []

    by_id = {item["id"]: item for item in existing if "id" in item}

    for item in fetch_all():
        if item["id"] not in by_id:
            by_id[item["id"]] = item

    # 依日期新到舊排序，最多保留最新 300 筆避免檔案無限膨脹
    merged = sorted(by_id.values(), key=lambda x: x.get("start_date", ""), reverse=True)[:300]

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Done. Total exhibitions stored: {len(merged)}")


if __name__ == "__main__":
    main()
