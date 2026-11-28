"""
scrape_vic3_final.py  (v7 - FINAL CORRECT)
Confirmed column structure:
  D[0]=flag, D[1]=Name, D[2]=TAG, D[3]=Type, D[4]=Tier,
  D[5]=Capital, D[6]=Region, D[7]=Cultures, D[8]=Religion(a.title)
"""
import sys, os, json, re, asyncio
os.environ['PYTHONIOENCODING'] = 'utf-8'
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

BASE_URL = "https://vic3.paradoxwikis.com"


async def get_html():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,
            args=['--no-sandbox', '--disable-blink-features=AutomationControlled']
        )
        ctx = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36',
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
        page = await ctx.new_page()
        print("Opening Countries page...")
        await page.goto(f"{BASE_URL}/Countries", timeout=60000)
        print("Waiting 12s for Cloudflare...")
        await page.wait_for_timeout(12000)
        print(f"Title: {await page.title()}")
        html = await page.content()
        await browser.close()
        print(f"HTML: {len(html):,} chars")
        return html


def parse(html):
    soup = BeautifulSoup(html, 'html.parser')

    # Find biggest table (730 rows)
    tables = soup.find_all('table')
    big = max(tables, key=lambda t: len(t.find_all('tr')))
    rows = big.find_all('tr')
    print(f"Table rows: {len(rows)}")

    results = []
    for row in rows[1:]:  # skip header
        cells = row.find_all(['td', 'th'])

        # CONFIRMED: row[1] (id='A') is a section divider with 1 cell, skip
        if len(cells) < 8:
            continue

        def cell_text(idx):
            if idx >= len(cells): return ''
            return cells[idx].get_text(' ', strip=True)

        def cell_link_title(idx):
            if idx >= len(cells): return ''
            a = cells[idx].find('a')
            return (a.get('title', '') if a else '').strip()

        # D[1] = Name (text)
        name = cell_text(1)
        # Remove "Other names: ..." suffix
        name = re.split(r'\s+Other names:', name)[0].strip()
        if not name or len(name) < 2:
            continue

        # D[2] = TAG
        tag = cell_text(2).strip()
        if not re.match(r'^[A-Z]{2,4}$', tag):
            continue  # skip non-TAG rows (e.g. section letters A, B...)

        # D[3] = Type
        ctype = cell_text(3)

        # D[4] = Tier
        tier = cell_text(4)

        # D[5] = Capital
        capital = cell_text(5)

        # D[6] = Region
        region = cell_text(6)

        # D[7] = Cultures
        cultures = cell_text(7)

        # D[8] = Religion: stored in a.title NOT cell text
        religion = cell_link_title(8)
        if not religion:
            religion = cell_text(8)

        # D[9] = Exists at start (E icon = exists)
        exists_raw = cell_text(9) + cell_link_title(9)
        exists_at_start = bool(exists_raw.strip())

        results.append({
            'tag':            tag,
            'name':           name,
            'country_type':   ctype,
            'country_tier':   tier,
            'capital':        capital,
            'region':         region,
            'cultures':       cultures,
            'state_religion': religion,
            'exists_1836':    exists_at_start,
        })

    return results


def merge(rows, gdp_path="data/historical_gdp.json"):
    with open(gdp_path, 'r', encoding='utf-8') as f:
        gdp = json.load(f)

    updated = added = 0

    for row in rows:
        tag = row['tag']
        wiki_fields = {k: v for k, v in {
            'wiki_name':         row['name'],
            'country_tier':      row['country_tier'],
            'country_type_wiki': row['country_type'],
            'capital':           row['capital'],
            'cultures':          row['cultures'],
            'state_religion':    row['state_religion'],
            'capital_region':    row['region'],
            'exists_1836':       row['exists_1836'],
        }.items() if v not in ('', None)}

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

    print(f"\n=== MERGE ===")
    print(f"  Updated: {updated} | Added new: {added}")
    print(f"  Total: {len(gdp)} countries in historical_gdp.json")
    print("\n  Sample:")
    for t in ['GBR', 'FRA', 'RUS', 'CHI', 'JAP', 'USA', 'ABK', 'ABS', 'ACE', 'TUR']:
        if t in gdp:
            g = gdp[t]
            print(f"    {t}: {g.get('wiki_name','?'):25} tier={g.get('country_tier','?'):15} type={g.get('country_type_wiki','?'):15} cap={g.get('capital','?')}")


async def main():
    # Check if HTML already saved (avoid re-downloading)
    if os.path.exists("countries_page.html"):
        print("Using cached countries_page.html")
        with open("countries_page.html", encoding='utf-8') as f:
            html = f.read()
    else:
        html = await get_html()
        with open("countries_page.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print("Saved: countries_page.html")

    print("\nParsing...")
    rows = parse(html)
    print(f"Extracted: {len(rows)} rows")

    if not rows:
        print("ERROR!"); return

    print("\nSample:")
    for r in rows[:8]:
        print(f"  {r['tag']:4} {r['name']:25} tier={r['country_tier']:15} type={r['country_type']:15} cap={r['capital'][:15]} rel={r['state_religion']}")

    # CSV
    df = pd.DataFrame(rows)
    df.to_csv("victoria3_countries_raw.csv", index=False, encoding='utf-8-sig')
    print(f"\nCSV: {len(df)} rows | unique TAGs: {df['tag'].nunique()}")
    print(f"Tiers: {df['country_tier'].value_counts().head(6).to_dict()}")

    # Merge
    print("\nMerging into historical_gdp.json...")
    merge(rows)
    print("\nDONE!")

if __name__ == "__main__":
    asyncio.run(main())
