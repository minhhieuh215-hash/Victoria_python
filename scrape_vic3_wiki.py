"""
scrape_vic3_wiki.py
Cào dữ liệu 730 quốc gia từ Victoria 3 Paradox Wiki.
Xuất ra: victoria3_wiki_data.csv + merge vào data/historical_gdp.json
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import re
import time
import os
from tqdm import tqdm

BASE_URL = "https://vic3.paradoxwikis.com"
START_URL = "https://vic3.paradoxwikis.com/Countries"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Victoria3DataCollector/1.0; research)"
}

# ── Bước 1: Lấy tất cả links quốc gia ────────────────────────────────────────
def get_all_country_links():
    print("🔄 Quét trang Countries list...")
    try:
        r = requests.get(START_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return []

    soup = BeautifulSoup(r.content, 'html.parser')
    links = {}

    for table in soup.find_all('table', class_='wikitable'):
        for row in table.find_all('tr')[1:]:  # bỏ header
            cells = row.find_all(['td', 'th'])
            if not cells:
                continue
            # Cell đầu tiên thường có tên nước + link
            first_cell = cells[0]
            a = first_cell.find('a', href=True)
            if not a:
                continue
            href = a['href']
            if not href.startswith('/'):
                continue
            if any(x in href for x in ['Category:', 'File:', 'index.php', 'Template:', 'Special:']):
                continue
            full_url = BASE_URL + href
            name = a.get_text(strip=True)
            if name and full_url not in links:
                links[full_url] = name

    # Fallback: nếu wikitable không tìm thấy, tìm tất cả links có dạng /XX_ hoặc /XXX
    if len(links) < 10:
        print("⚠️  Thử tìm links theo cách khác...")
        for a in soup.find_all('a', href=True):
            href = a['href']
            if not href.startswith('/'):
                continue
            if any(x in href for x in ['Category:', 'File:', 'index.php', 'Template:', 'Special:', 'Main_Page']):
                continue
            # Chỉ lấy links trông như trang quốc gia
            page_name = href.lstrip('/')
            if len(page_name) > 2 and not ':' in page_name:
                full_url = BASE_URL + href
                if full_url not in links:
                    links[full_url] = a.get_text(strip=True)

    print(f"✅ Tìm thấy {len(links)} link quốc gia.")
    return [(url, name) for url, name in links.items()]


# ── Bước 2: Cào thông tin từng trang ─────────────────────────────────────────
def scrape_country_page(url, name):
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.content, 'html.parser')

        # Tên từ h1
        h1 = soup.find('h1', id='firstHeading')
        country_name = h1.get_text(strip=True) if h1 else name

        # TAG: tìm trong infobox hoặc URL
        tag = extract_tag(soup, url)

        data = {
            "tag":             tag,
            "name":            country_name,
            "url":             url,
            "capital":         "N/A",
            "government_type": "N/A",
            "cultures":        "N/A",
            "state_religion":  "N/A",
            "country_tier":    "N/A",
            "country_type":    "N/A",
            "tech_era":        "N/A",
        }

        # Infobox
        infobox = soup.find('table', class_='infobox')
        if infobox:
            for row in infobox.find_all('tr'):
                th = row.find('th')
                td = row.find('td')
                if not th or not td:
                    continue
                key = th.get_text(strip=True).lower()
                val = td.get_text(separator=' ', strip=True)
                val = re.sub(r'\s+', ' ', val)

                if 'capital'       in key: data['capital']         = val
                elif 'gov'         in key: data['government_type'] = val
                elif 'cultur'      in key: data['cultures']        = val
                elif 'religion'    in key: data['state_religion']  = val
                elif 'tier'        in key: data['country_tier']    = val
                elif 'type'        in key: data['country_type']    = val
                elif 'tech'        in key: data['tech_era']        = val

        return data

    except Exception as e:
        return None


def extract_tag(soup, url):
    """Tìm TAG 3 ký tự từ trang wiki."""
    # 1. Tìm trong infobox hoặc đầu trang (thường có dạng "TAG: GBR")
    for b in soup.find_all(['b', 'code', 'td', 'th']):
        text = b.get_text(strip=True)
        m = re.match(r'^([A-Z]{2,4})$', text)
        if m and len(m.group(1)) in (2, 3, 4):
            return m.group(1)

    # 2. Thử lấy từ URL (e.g. /Great_Britain → không phải TAG)
    # Tìm trong nội dung trang pattern như "TAG = GBR" hay "[GBR]"
    page_text = soup.get_text()
    m = re.search(r'\bTAG[:\s=]+([A-Z]{2,4})\b', page_text)
    if m:
        return m.group(1)

    # 3. Fallback: lấy từ URL slug (bỏ qua, dùng N/A)
    return "N/A"


# ── Bước 3: Merge vào historical_gdp.json ────────────────────────────────────
def merge_to_gdp_json(wiki_data, gdp_path="data/historical_gdp.json"):
    """Thêm các trường mới từ wiki vào historical_gdp.json."""
    if not os.path.exists(gdp_path):
        print(f"⚠️  Không tìm thấy {gdp_path}, chỉ xuất CSV.")
        return

    with open(gdp_path, 'r', encoding='utf-8') as f:
        gdp = json.load(f)

    # Index wiki data theo TAG
    wiki_by_tag = {}
    for row in wiki_data:
        tag = row.get('tag', 'N/A')
        if tag != 'N/A':
            wiki_by_tag[tag] = row

    # Merge: cập nhật các nước đã có, thêm nước mới
    added = 0
    updated = 0
    for tag, row in wiki_by_tag.items():
        wiki_fields = {
            "capital":         row.get('capital', 'N/A'),
            "government_type": row.get('government_type', 'N/A'),
            "cultures":        row.get('cultures', 'N/A'),
            "state_religion":  row.get('state_religion', 'N/A'),
            "country_tier":    row.get('country_tier', 'N/A'),
            "country_type":    row.get('country_type', 'N/A'),
            "wiki_name":       row.get('name', ''),
        }

        if tag in gdp:
            # Cập nhật thêm fields mới vào nước đã có
            for k, v in wiki_fields.items():
                if v != 'N/A':
                    gdp[tag][k] = v
            updated += 1
        else:
            # Thêm nước mới với dữ liệu mặc định + wiki fields
            gdp[tag] = {
                "gdp": 20,
                "population": 1.0,
                "army_size": 10,
                "treasury": 30,
                "prestige": 10,
                "literacy": 0.10,
                **wiki_fields
            }
            added += 1

    with open(gdp_path, 'w', encoding='utf-8') as f:
        json.dump(gdp, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Merge xong: {updated} nước cập nhật, {added} nước thêm mới → {gdp_path}")


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # 1. Lấy links
    country_links = get_all_country_links()

    if not country_links:
        print("❌ Không lấy được links! Kiểm tra kết nối mạng.")
        exit(1)

    # 2. Cào từng trang
    print(f"\n🚀 Bắt đầu cào {len(country_links)} quốc gia...")
    all_data = []
    failed = 0

    for url, name in tqdm(country_links, desc="Cào wiki"):
        data = scrape_country_page(url, name)
        if data:
            all_data.append(data)
        else:
            failed += 1
        time.sleep(0.25)  # tránh rate limit

    print(f"\n📊 Kết quả: {len(all_data)} thành công, {failed} thất bại")

    if not all_data:
        print("❌ Không cào được dữ liệu nào!")
        exit(1)

    # 3. Xuất CSV
    df = pd.DataFrame(all_data)
    csv_path = "victoria3_wiki_data.csv"
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"💾 Đã lưu CSV → {csv_path}")
    print(df[['tag', 'name', 'country_type', 'government_type']].head(10).to_string())

    # 4. Merge vào historical_gdp.json
    merge_to_gdp_json(all_data)
