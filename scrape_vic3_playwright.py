"""
scrape_vic3_playwright.py  (v3)
Bypass Cloudflare bang visible browser + 10s wait.
Chay: python -X utf8 scrape_vic3_playwright.py
Luu y: Se hien browser Chrome len man hinh - DO NOT close it!
"""
import asyncio, sys, os, json, re, time
os.environ['PYTHONIOENCODING'] = 'utf-8'

import pandas as pd
from tqdm import tqdm
from playwright.async_api import async_playwright, TimeoutError as PWTimeout

BASE_URL = "https://vic3.paradoxwikis.com"

# Các từ khóa trang KHÔNG phải quốc gia
SKIP_KEYWORDS = [
    'Category:', 'File:', 'Special:', 'Template:', 'Talk:', 'Help:',
    'Wikipedia:', 'User:', 'Victoria_3_Wiki:', 'index.php', '#',
    'Main_Page', 'Patch_', 'DLC_', 'Tutorial', 'Achievement',
    'console', 'modding', 'Economy', 'Technology', 'Politics',
    'Warfare', 'Diplomacy', 'Events', 'Buildings', 'Laws',
    'Population', 'Trade', 'Religion', 'Culture', 'Province',
    'State_region', 'Interest_group', 'Characters', 'Formable',
    'Power_bloc', 'Journal', 'Decisions', 'Military_formation',
    'Market', 'Goods', 'Production', 'Institution', 'Front',
    'Agitator', 'Commander', 'Company', 'Movement',
]


async def wait_for_real_page(page, timeout=20000):
    """Chờ trang thật load xong (bypass Cloudflare redirect)."""
    start = asyncio.get_event_loop().time()
    while True:
        title = await page.title()
        url   = page.url
        # Trang thật của wiki thường có title không phải "Loading..."
        if title and "Loading" not in title and "Challenge" not in title and "Just a moment" not in title:
            return True
        if (asyncio.get_event_loop().time() - start) * 1000 > timeout:
            return False
        await page.wait_for_timeout(500)


async def get_country_links(page):
    """Lấy danh sách tất cả trang quốc gia từ trang Countries."""
    print("[1] Mo trang Countries...")
    try:
        await page.goto(f"{BASE_URL}/Countries", timeout=60000)
        # Cho Cloudflare challenge giai quyet (can 8-10s)
        print("    Waiting 12s for Cloudflare challenge...")
        await page.wait_for_timeout(12000)
        ok = await wait_for_real_page(page, 10000)
        if not ok:
            print("    WARN: Trang co the chua load xong")
    except PWTimeout:
        print("    Timeout, thu tiep...")

    await page.wait_for_timeout(1000)

    # Lấy tất cả <a href> trong body
    hrefs = await page.evaluate("""
        () => {
            const results = [];
            const seen = new Set();
            for (const a of document.querySelectorAll('a[href]')) {
                const href = a.getAttribute('href') || '';
                const text = (a.textContent || '').trim();
                if (!href.startsWith('/') || seen.has(href) || !text) continue;
                seen.add(href);
                results.push({href, text});
            }
            return results;
        }
    """)

    print(f"[2] Raw links: {len(hrefs)}")

    # Lọc
    filtered = {}
    for item in hrefs:
        href = item['href']
        text = item['text']
        if any(kw in href for kw in SKIP_KEYWORDS):
            continue
        slug = href.lstrip('/')
        if not slug or len(slug) < 2 or len(slug) > 60:
            continue
        filtered[href] = text

    print(f"[3] Filtered country links: {len(filtered)}")
    for href, name in list(filtered.items())[:10]:
        print(f"    {name}: {href}")

    return [(BASE_URL + href, name) for href, name in filtered.items()]


async def scrape_one_page(page, url, name):
    """Cào infobox từ 1 trang quốc gia."""
    try:
        await page.goto(url, timeout=25000)
        # Cloudflare wait cho moi trang
        await page.wait_for_timeout(5000)
        ok = await wait_for_real_page(page, 8000)
        if not ok:
            return None

        await page.wait_for_timeout(500)

        result = await page.evaluate(r"""
            () => {
                // Tên nước
                const h1El = document.querySelector('h1#firstHeading, h1.firstHeading');
                const cname = h1El ? h1El.textContent.trim() : '';

                // TAG: pattern [A-Z]{2,4} trong text các ô
                let tag = 'N/A';
                for (const el of document.querySelectorAll('td, th, b, code, span')) {
                    const t = el.textContent.trim();
                    if (/^[A-Z]{2,4}$/.test(t) && t.length >= 2 && t.length <= 4) {
                        tag = t;
                        break;
                    }
                }

                const out = {
                    tag, name: cname,
                    capital: 'N/A', government_type: 'N/A',
                    cultures: 'N/A', state_religion: 'N/A',
                    country_tier: 'N/A', country_type: 'N/A', tech_era: 'N/A',
                };

                // Infobox – thử nhiều selector
                const infobox = document.querySelector(
                    'table.infobox, aside.portable-infobox, .infobox, table.wikitable'
                );
                if (infobox) {
                    for (const row of infobox.querySelectorAll('tr')) {
                        const th = row.querySelector('th');
                        const td = row.querySelector('td');
                        if (!th || !td) continue;
                        const key = th.textContent.toLowerCase().trim();
                        const val = td.textContent.replace(/\s+/g, ' ').trim();

                        if      (key.includes('tag') || key.includes('abbrev')) out.tag = val.trim();
                        else if (key.includes('capital'))      out.capital = val;
                        else if (key.includes('gov'))          out.government_type = val;
                        else if (key.includes('cultur'))       out.cultures = val;
                        else if (key.includes('religion'))     out.state_religion = val;
                        else if (key.includes('tier'))         out.country_tier = val;
                        else if (key.includes('type'))         out.country_type = val;
                        else if (key.includes('tech'))         out.tech_era = val;
                    }
                }
                return out;
            }
        """)

        result['url'] = url
        return result

    except Exception as e:
        return None


def merge_to_gdp_json(all_data, gdp_path="data/historical_gdp.json"):
    if not os.path.exists(gdp_path):
        print(f"WARN: {gdp_path} not found")
        return
    with open(gdp_path, 'r', encoding='utf-8') as f:
        gdp = json.load(f)

    added, updated = 0, 0
    for row in all_data:
        tag = (row.get('tag') or '').strip().upper()
        if not tag or tag == 'N/A' or not re.match(r'^[A-Z]{2,4}$', tag):
            continue

        wiki_fields = {}
        for k in ['capital', 'government_type', 'cultures', 'state_religion',
                  'country_tier', 'country_type', 'tech_era', 'name']:
            v = row.get(k, 'N/A')
            if v and v != 'N/A':
                wiki_fields[k if k != 'name' else 'wiki_name'] = v

        if not wiki_fields:
            continue

        if tag in gdp:
            gdp[tag].update(wiki_fields)
            updated += 1
        else:
            gdp[tag] = {
                "gdp": 20, "population": 1.0, "army_size": 10,
                "treasury": 30, "prestige": 10, "literacy": 0.10,
                **wiki_fields
            }
            added += 1

    with open(gdp_path, 'w', encoding='utf-8') as f:
        json.dump(gdp, f, indent=2, ensure_ascii=False)

    print(f"\nMerge: {updated} updated + {added} added -> {gdp_path}")
    print(f"Total countries: {len(gdp)}")


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,   # visible browser: bypass Cloudflare
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--start-maximized',
            ]
        )
        context = await browser.new_context(
            user_agent=(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.6099.109 Safari/537.36'
            ),
            viewport={'width': 1280, 'height': 800},
            locale='en-US',
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            }
        )
        # Anti-detection scripts
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
            window.chrome = {runtime: {}};
        """)
        page = await context.new_page()

        # Lấy danh sách link
        country_links = await get_country_links(page)

        if not country_links:
            print("ERROR: Khong lay duoc links!")
            await browser.close()
            return

        # Cào từng trang
        all_data = []
        failed   = 0

        print(f"\n[4] Bat dau cao {len(country_links)} trang...")

        for i, (url, name) in enumerate(country_links):
            data = await scrape_one_page(page, url, name)
            if data:
                all_data.append(data)
                status = f"OK tag={data.get('tag','?')}"
            else:
                failed += 1
                status = "FAIL"

            if (i + 1) % 20 == 0 or i < 5:
                print(f"  [{i+1}/{len(country_links)}] {name[:30]}: {status}")

            await page.wait_for_timeout(300)

        await browser.close()

        print(f"\n=== Ket qua: {len(all_data)} OK, {failed} fail ===")

        if not all_data:
            print("ERROR: Khong cao duoc gi!")
            return

        # Xuất CSV
        df = pd.DataFrame(all_data)
        df.to_csv("victoria3_wiki_data.csv", index=False, encoding='utf-8-sig')
        print(f"CSV saved: victoria3_wiki_data.csv")
        print(df[['tag', 'name', 'country_type', 'government_type']].head(15).to_string())

        # Merge JSON
        merge_to_gdp_json(all_data)


if __name__ == "__main__":
    asyncio.run(main())
