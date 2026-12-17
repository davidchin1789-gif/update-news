#!/usr/bin/env python3
"""
24/7 自動抓取 8 大台灣媒體 RSS -> 多媒體去重合併 -> 新進黃底標記 -> 自選股紅字標記 -> 產生 index.html 與 news.json
僅使用 Python 標準函式庫，無須額外 pip install。
"""
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime

TW_TZ = timezone(timedelta(hours=8))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SEEN_PATH = os.path.join(DATA_DIR, "seen.json")
TRANS_CACHE_PATH = os.path.join(DATA_DIR, "trans_cache.json")
NEWS_JSON_PATH = os.path.join(BASE_DIR, "news.json")
INDEX_HTML_PATH = os.path.join(BASE_DIR, "index.html")
TEMPLATE_PATH = os.path.join(BASE_DIR, "template.html")

os.makedirs(DATA_DIR, exist_ok=True)

# 預設追蹤清單（台股 96 檔 + 美股 51 檔 = 147 檔）
DEFAULT_TW_TICKERS = [
    "2330","2303","3443","3661","3529","8227","6223","6510","6515","6683",
    "2383","6274","6213","6672","8046","3037","3189","3711","6257","3264",
    "2449","3653","3017","6805","3324","6715","6426","3081","4573","7856",
    "6830","7828","3491","7717","2367","2313","6285","4916","2312","6278",
    "7769","2308","2301","6781","3211","6531","6415","2481","5425","6271",
    "3374","7799","3026","6831","3162","2345","2454","3008","3406","3441",
    "3362","8358","8021","8996","3605","7734","6139","2404","5536","7751",
    "6826","1815","1802","1303","4991","4971","3163","2455","3450","4979",
    "7750","2464","7610","3167","1717","1711","3691","6538",
    "7765","5490","3029","6590","6614","7819","6163","6690"
]
DEFAULT_US_CYBER = ["PANW", "FTNT", "OKTA", "NTSK", "SAIL", "PLTR"]
DEFAULT_US_TECH = ['NVDA', 'AMD', 'INTC', 'META', 'GOOGL', 'AAPL', 'AMZN', 'AVGO', 'MRVL', 'LITE', 'COHR', 'AAOI', 'GLW', 'QCOM', 'SPCX', 'TSLA', 'BE', 'SOXX', 'ARM', 'CBRS', 'ANT', 'AXTI', 'MU', 'SNDK', 'SKHY', 'STX', 'CRWV', 'NBIS', 'ALAB', 'CRDO', 'STM', 'VRT', 'FORM', 'IBM', 'IONQ', 'QBTS', 'CRWD', 'NET', 'RBRK', 'HPQ', 'DELL', 'ORCL', 'ANET', 'LSCC', 'TTMI']
DEFAULT_US_TICKERS = DEFAULT_US_CYBER + DEFAULT_US_TECH

# 常見公司名稱對應（用於新聞標題／摘要自動命中代號）
TICKER_NAMES = {
    "2330": "台積電", "2303": "聯電", "3443": "創意", "3661": "世芯-KY", "3529": "力旺",
    "2454": "聯發科", "2308": "台達電", "2301": "光寶科", "3037": "欣興", "3189": "景碩",
    "8046": "南電", "2383": "台光電", "6274": "台燿", "6213": "聯茂", "3711": "日月光",
    "2449": "京元電", "3017": "奇鋐", "3324": "雙鴻", "3653": "健策", "6805": "富世達",
    "3491": "昇達科", "3081": "聯亞", "4979": "華星光", "3163": "波若威", "6426": "統新",
    "2455": "全新", "4991": "環宇", "4971": "IET", "4916": "事欣科", "7750": "新代",
    "2464": "盟立", "8996": "高力", "6781": "AES", "3211": "順達", "2313": "華通",
    "6285": "啟碁", "2345": "智邦", "3008": "大立光", "3406": "玉晶光", "2404": "漢唐",
    "1815": "富喬", "1802": "台玻", "1303": "南亞", "1711": "永光", "1717": "長興",
    "7765": "中華資安", "5490": "同亨", "3029": "零壹", "6590": "普鴻", "6614": "資拓宏宇",
    "7819": "精誠金融", "6163": "華電網", "6690": "安碁資訊",
    "PANW": "Palo Alto", "FTNT": "Fortinet", "OKTA": "Okta", "NTSK": "Netskope",
    "SAIL": "SailPoint", "PLTR": "Palantir",
    "NVDA": "輝達", "AMD": "超微", "INTC": "英特爾", "META": "Meta", "GOOGL": "Google", "AAPL": "蘋果", "AMZN": "亞馬遜", "AVGO": "博通", "MRVL": "邁威爾", "LITE": "Lumentum", "COHR": "Coherent", "AAOI": "AAOI", "GLW": "康寧", "QCOM": "高通", "SPCX": "SpaceX", "TSLA": "特斯拉", "BE": "Bloom", "SOXX": "SOXX", "ARM": "Arm", "CBRS": "Cerebras", "ANT": "ANT", "AXTI": "AXT", "MU": "美光", "SNDK": "SanDisk", "SKHY": "海力士", "STX": "希捷", "CRWV": "CoreWeave", "NBIS": "Nebius", "ALAB": "Astera", "CRDO": "Credo", "STM": "意法半導體", "VRT": "Vertiv", "FORM": "FormFactor", "IBM": "IBM", "IONQ": "IonQ", "QBTS": "D-Wave", "CRWD": "CrowdStrike", "NET": "Cloudflare", "RBRK": "Rubrik", "HPQ": "惠普", "DELL": "戴爾", "ORCL": "甲骨文", "ANET": "Arista", "LSCC": "Lattice", "TTMI": "TTM"
}

def gnews_url(query: str, hl: str = "zh-TW", gl: str = "TW", ceid: str = "TW:zh-Hant") -> str:
    params = urllib.parse.urlencode({
        "q": query,
        "hl": hl,
        "gl": gl,
        "ceid": ceid
    })
    return f"https://news.google.com/rss/search?{params}"

# 同時抓取的 8 大媒體 RSS 清單
RSS_FEEDS = [
    {"media": "中央社", "category": "中央社", "url": "https://feeds.feedburner.com/rsscna/finance"},
    {"media": "中央社科技", "category": "中央社", "url": "https://feeds.feedburner.com/rsscna/technology"},
    {"media": "自由財經", "category": "自由財經", "url": "https://news.ltn.com.tw/rss/business.xml"},
    {"media": "科技新報", "category": "科技新報", "url": "https://technews.tw/feed/"},
    {"media": "iThome", "category": "Google 新聞／其他", "url": "https://www.ithome.com.tw/rss.xml"},
    {"media": "鉅亨網", "category": "鉅亨網", "url": gnews_url("site:news.cnyes.com when:1d")},
    {"media": "經濟日報", "category": "經濟日報", "url": gnews_url("site:money.udn.com when:1d")},
    {"media": "工商時報", "category": "工商時報", "url": gnews_url("site:ctee.com.tw when:1d")},
    {"media": "ETtoday", "category": "ETtoday", "url": gnews_url("site:finance.ettoday.net when:1d")},
    {"media": "Google 新聞", "category": "Google 新聞／其他", "url": gnews_url("台股 OR 台積電 OR 半導體 OR AI OR 央行 when:1d")},
    {"media": "Google 資安", "category": "Google 新聞／其他", "url": gnews_url("資安 OR 後量子 OR 中華資安 OR Palo Alto OR Fortinet when:2d")},
    {"media": "金十新聞", "category": "金十新聞", "url": gnews_url("site:jin10.com OR 金十數據 when:1d")},
    {"media": "CNBC", "category": "CNBC", "url": "https://www.cnbc.com/id/10000664/device/rss/rss.html"},
    {"media": "CNBC Top", "category": "CNBC", "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html"},
    {"media": "CNN", "category": "CNN", "url": gnews_url("site:cnn.com/business OR site:cnn.com/tech when:1d", hl="en-US", gl="US", ceid="US:en")},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; NewsDashboardBot/1.0; +https://github.com/)"
}

def is_english_text(text: str) -> bool:
    if not text:
        return False
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_count = len(re.findall(r"[A-Za-z]", text))
    if latin_count < 12:
        return False
    if cjk_count <= 2:
        return True
    return (cjk_count / max(cjk_count + latin_count, 1)) < 0.08

def translate_to_zh_tw(text: str, cache: dict) -> str:
    clean = (text or "").strip()
    if not clean:
        return clean
    key = hashlib.sha1(clean.encode("utf-8")).hexdigest()[:16]
    if key in cache:
        return cache[key]
    try:
        q = urllib.parse.urlencode({
            "client": "gtx",
            "sl": "en",
            "tl": "zh-TW",
            "dt": "t",
            "q": clean[:800],
        })
        url = f"https://translate.googleapis.com/translate_a/single?{q}"
        req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
        if translated:
            cache[key] = translated
            return translated
    except Exception as exc:
        print(f"[WARN] Translation skipped: {exc}")
    return clean

def strip_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()

def normalize_title(title: str) -> str:
    # 去除 Google News 尾巴 " - 經濟日報" 之類的媒體名稱
    t = re.sub(r"\s+[-–|]\s+[^-–|]{2,15}$", "", title.strip())
    return re.sub(r"\s+", " ", t)

def title_signature(title: str) -> str:
    t = normalize_title(title).lower()
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", t)

def classify_topic(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ["資安", "駭客", "後量子", "pqc", "零信任", "勒索", "中華資安", "安碁", "普鴻", "資拓", "panw", "ftnt", "okta", "ntsk", "sail", "pltr", "crowdstrike"]):
        return "資安"
    if any(k in low for k in ["光通訊", "cpo", "矽光子", "低軌衛星", "衛星", "機器人", "無人機", "工業電腦", "穩懋", "昇達科", "聯亞", "華星光", "波若威"]):
        return "光通訊／衛星／機器人"
    if any(k in low for k in ["台積電", "聯電", "聯發科", "輝達", "nvidia", "美光", "ai", "晶片", "半導體", "記憶體", "hbm", "先進封裝", "cowos", "openai", "anthropic"]):
        return "AI／半導體"
    if any(k in low for k in ["電力", "能源", "儲能", "重電", "變壓器", "太陽能", "綠電", "核電", "華城", "台達電"]):
        return "電力能源"
    if any(k in low for k in ["生技", "醫療", "新藥", "fda", "tfda", "臨床", "藥品", "諾華", "癌症", "腫瘤"]):
        return "生醫藥品"
    if any(k in low for k in ["央行", "升息", "降息", "利率", "fed", "聯準會", "新台幣", "台幣", "匯率", "美元", "比特幣", "btc", "加密貨幣"]):
        return "總經／匯率／加密"
    return "台股盤勢"

def detect_tickers(text: str) -> list:
    hits = []
    upper = text.upper()
    for code in DEFAULT_TW_TICKERS:
        if re.search(rf"(?<![0-9]){re.escape(code)}(?![0-9])", text):
            hits.append(code)
            continue
        name = TICKER_NAMES.get(code)
        if name and name in text:
            hits.append(code)
    for code in DEFAULT_US_CYBER:
        if re.search(rf"(?<![A-Z]){re.escape(code)}(?![A-Z])", upper):
            hits.append(code)
            continue
        name = TICKER_NAMES.get(code)
        if name and name.lower() in text.lower():
            hits.append(code)
    if "比特幣" in text or "BTC" in upper:
        hits.append("BTC")
    return sorted(set(hits))

def parse_pub_date(raw: str) -> datetime:
    if not raw:
        return datetime.now(TW_TZ)
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(TW_TZ)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(TW_TZ)
    except Exception:
        return datetime.now(TW_TZ)

def fetch_feed(feed: dict) -> list:
    items = []
    try:
        req = urllib.request.Request(feed["url"], headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        # 同時支援 RSS 2.0 (<item>) 與 Atom (<entry>)
        entries = root.findall(".//item")
        is_atom = False
        if not entries:
            entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
            is_atom = True

        for entry in entries[:25]:
            if not is_atom:
                title = strip_html(entry.findtext("title") or "")
                link = (entry.findtext("link") or "").strip()
                desc = strip_html(entry.findtext("description") or "")
                pub = entry.findtext("pubDate") or ""
            else:
                ns = "{http://www.w3.org/2005/Atom}"
                title = strip_html(entry.findtext(f"{ns}title") or "")
                link_el = entry.find(f"{ns}link")
                link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
                desc = strip_html(entry.findtext(f"{ns}summary") or entry.findtext(f"{ns}content") or "")
                pub = entry.findtext(f"{ns}updated") or entry.findtext(f"{ns}published") or ""

            if not title or not link:
                continue
            clean_title = normalize_title(title)
            dt = parse_pub_date(pub)
            items.append({
                "title": clean_title,
                "sig": title_signature(clean_title),
                "summary": desc[:220] + ("…" if len(desc) > 220 else ""),
                "time_dt": dt,
                "time": dt.strftime("%Y-%m-%d %H:%M"),
                "media": feed["media"],
                "category": feed["category"],
                "url": link,
            })
    except Exception as exc:
        print(f"[WARN] Failed to fetch {feed['media']}: {exc}")
    return items

def is_similar(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    # 前後子字串包含或相似度門檻
    if min(len(a), len(b)) >= 10 and (a in b or b in a):
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.62

def merge_items(raw_items: list, seen_ids: set) -> tuple[list, set]:
    # 依時間新到舊排序，只保留過去 48 小時內新聞
    cutoff = datetime.now(TW_TZ) - timedelta(hours=48)
    filtered = [x for x in raw_items if x["time_dt"] >= cutoff]
    filtered.sort(key=lambda x: x["time_dt"], reverse=True)

    clusters = []
    for item in filtered:
        matched_cluster = None
        for cl in clusters:
            if is_similar(item["sig"], cl["sig"]):
                matched_cluster = cl
                break
        if matched_cluster:
            # 避免同一家媒體同一網址重複出現
            if not any(s["url"] == item["url"] for s in matched_cluster["sources"]):
                matched_cluster["sources"].append({
                    "media": item["media"],
                    "category": item["category"],
                    "url": item["url"],
                })
            if len(item["summary"]) > len(matched_cluster["summary"]):
                matched_cluster["summary"] = item["summary"]
        else:
            item_id = hashlib.sha1(item["sig"].encode("utf-8")).hexdigest()[:12]
            clusters.append({
                "id": item_id,
                "sig": item["sig"],
                "title": item["title"],
                "summary": item["summary"] or "點擊右側來源連結閱讀完整報導。",
                "time_dt": item["time_dt"],
                "time": item["time"],
                "sources": [{
                    "media": item["media"],
                    "category": item["category"],
                    "url": item["url"],
                }],
            })

    # 只保留前 80 則合併事件
    clusters = clusters[:80]
    new_seen = set(seen_ids)
    output_news = []
    for cl in clusters:
        orig_title = cl["title"]
        orig_summary = cl["summary"]
        display_title = orig_title
        display_summary = orig_summary
        was_translated = False

        if is_english_text(orig_title):
            t_title = translate_to_zh_tw(orig_title, trans_cache)
            if t_title != orig_title:
                display_title = t_title
                was_translated = True
            if orig_summary and is_english_text(orig_summary):
                t_sum = translate_to_zh_tw(orig_summary, trans_cache)
                if t_sum != orig_summary:
                    display_summary = t_sum
                    was_translated = True
            elif orig_summary == "點擊右側來源連結閱讀完整報導。":
                display_summary = orig_summary

        full_text = f"{orig_title} {orig_summary} {display_title} {display_summary}"
        is_new = cl["id"] not in seen_ids
        new_seen.add(cl["id"])
        entry = {
            "id": cl["id"],
            "title": display_title,
            "summary": display_summary,
            "topic": classify_topic(full_text),
            "time": cl["time"],
            "isNew": is_new,
            "tickers": detect_tickers(full_text),
            "sources": cl["sources"],
        }
        if was_translated:
            entry["translated"] = True
            entry["origTitle"] = orig_title
        output_news.append(entry)

    # 控制 seen.json 大小
    if len(new_seen) > 1200:
        new_seen = set(x["id"] for x in output_news)

    return output_news, new_seen

def main():
    trans_cache = {}
    if os.path.exists(TRANS_CACHE_PATH):
        try:
            with open(TRANS_CACHE_PATH, "r", encoding="utf-8") as f:
                loaded_cache = json.load(f)
                if isinstance(loaded_cache, dict):
                    trans_cache = loaded_cache
        except Exception:
            trans_cache = {}

    seen_ids = set()
    if os.path.exists(SEEN_PATH):
        try:
            with open(SEEN_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    seen_ids = set(data)
        except Exception:
            seen_ids = set()

    raw_items = []
    for feed in RSS_FEEDS:
        fetched = fetch_feed(feed)
        print(f"[INFO] {feed['media']}: fetched {len(fetched)} items")
        raw_items.extend(fetched)

    news_list, updated_seen = merge_items(raw_items, seen_ids, trans_cache)
    now_str = datetime.now(TW_TZ).strftime("%Y/%m/%d %H:%M:%S")

    payload = {
        "updatedAt": now_str,
        "count": len(news_list),
        "news": news_list,
    }

    with open(NEWS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    with open(SEEN_PATH, "w", encoding="utf-8") as f:
        json.dump(sorted(updated_seen), f, ensure_ascii=False, indent=2)

    if len(trans_cache) > 1500:
        trans_cache = dict(list(trans_cache.items())[-1000:])
    with open(TRANS_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(trans_cache, f, ensure_ascii=False, indent=2)

    # 將最新資料注入 template.html 產出靜態 index.html
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        tpl = f.read()

    injected = json.dumps(payload, ensure_ascii=False)
    html_out = tpl.replace("__INITIAL_PAYLOAD__", injected)

    with open(INDEX_HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_out)

    print(f"[DONE] Built {INDEX_HTML_PATH} with {len(news_list)} merged stories at {now_str}")

if __name__ == "__main__":
    main()
