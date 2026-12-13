import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
import urllib.request

# 目標領域與關鍵字設定
CATEGORIES = {
    "輔具": ["輔具", "無障礙", "復健器材", "Assistive Technology", "Rehabilitation Expo"],
    "長照": ["長照", "銀髮", "高齡", "照護展", "Elderly Care", "Senior Care Expo"],
    "遠距醫療": ["遠距醫療", "遠距照護", "Telemedicine", "Telehealth"],
    "智慧醫療": ["智慧醫療", "醫療科技展", "數位醫療", "Smart Healthcare", "Medical Expo", "MEDICA"]
}

# 必須包含「展覽」相關字眼，排除純產品新聞
EXPO_KEYWORDS = ["展", "博覽會", "Expo", "Exhibition", "Fair", "Show", "論壇暨展覽"]

def fetch_rss_items(query):
    encoded_query = urllib.parse.quote(query)
    # 抓取台灣繁體中文與國際英文展覽資訊
    urls = [
        f"https://news.google.com/rss/search?q={encoded_query}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
        f"https://news.google.com/rss/search?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
    ]
    items = []
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as response:
                xml_data = response.read()
                root = ET.fromstring(xml_data)
                for item in root.findall('.//item'):
                    title = item.find('title').text if item.find('title') is not None else ""
                    link = item.find('link').text if item.find('link') is not None else ""
                    pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ""
                    source = item.find('source').text if item.find('source') is not None else "公開展覽資訊"
                    
                    # 清理標題後的媒體名稱 (例如 " - 經濟日報")
                    clean_title = re.sub(r'\s+-\s+[^-]+$', '', title).strip()
                    
                    items.append({
                        "title": clean_title,
                        "link": link,
                        "pubDate": pub_date,
                        "source": source
                    })
        except Exception as e:
            print(f"抓取 {url} 時發生錯誤: {e}")
    return items

def classify_and_filter(raw_items):
    seen_titles = set()
    valid_expos = []

    for item in raw_items:
        title = item["title"]
        if title in seen_titles:
            continue
        
        # 1. 確認是否為展覽活動公告
        if not any(expo_kw.lower() in title.lower() for expo_kw in EXPO_KEYWORDS):
            continue

        # 2. 比對四大領域標籤
        matched_tags = []
        for cat, keywords in CATEGORIES.items():
            if any(kw.lower() in title.lower() for kw in keywords):
                matched_tags.append(cat)
        
        if not matched_tags:
            continue

        # 3. 判斷國內或國外
        is_domestic = any(tw_kw in title for tw_kw in ["台灣", "臺灣", "台北", "臺北", "高雄", "台中", "臺中", "南港", "世貿"]) or re.search(r'[\u4e00-\u9fff]', title)
        region = "國內" if is_domestic else "國外"

        # 格式化發布日期
        try:
            dt = datetime.strptime(item["pubDate"][:25].strip(), "%a, %d %b %Y %H:%M:%S")
            date_str = dt.strftime("%Y-%m-%d")
        except:
            date_str = datetime.now().strftime("%Y-%m-%d")

        seen_titles.add(title)
        valid_expos.append({
            "title": title,
            "link": item["link"],
            "date": date_str,
            "region": region,
            "tags": matched_tags,
            "source": item["source"]
        })

    # 依日期新到舊排序
    valid_expos.sort(key=lambda x: x["date"], reverse=True)
    return valid_expos

def main():
    all_raw = []
    queries = [
        "輔具 展覽", "長照 展覽", "遠距醫療 展覽", "智慧醫療 展覽",
        "Assistive Technology Expo", "Elderly Care Expo", "Telehealth Exhibition", "Smart Healthcare Expo"
    ]
    
    for q in queries:
        all_raw.extend(fetch_rss_items(q))

    filtered_expos = classify_and_filter(all_raw)

    # 讀取舊資料並合併去重，確保歷史展覽不遺失
    existing_data = []
    if os.path.exists("expos.json"):
        try:
            with open("expos.json", "r", encoding="utf-8") as f:
                old_json = json.load(f)
                existing_data = old_json.get("expos", [])
        except:
            existing_data = []

    merged_map = {item["title"]: item for item in existing_data}
    for item in filtered_expos:
        merged_map[item["title"]] = item

    final_list = sorted(list(merged_map.values()), key=lambda x: x["date"], reverse=True)[:100]

    output = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "expos": final_list
    }

    with open("expos.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"更新完成，共收錄 {len(final_list)} 筆真實展覽資訊。")

if __name__ == "__main__":
    main()
