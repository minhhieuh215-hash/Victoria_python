"""
fix_and_update.py
1. Re-parse countries_page.html voi exists_1836 chinh xac (img alt=Yes/No)
2. Update historical_gdp.json: exists_1836 + country_type tu wiki
3. Sync country_type vao compiled_countries.json
"""
import sys, os, json, re
os.environ['PYTHONIOENCODING'] = 'utf-8'
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd
from bs4 import BeautifulSoup

# ── PARSE HTML ────────────────────────────────────────────────────────────────
def parse_countries(html):
    soup = BeautifulSoup(html, 'html.parser')
    tables = soup.find_all('table')
    big = max(tables, key=lambda t: len(t.find_all('tr')))
    rows = big.find_all('tr')
    print(f"Table rows: {len(rows)}")

    results = []
    for row in rows[1:]:
        cells = row.find_all(['td', 'th'])
        if len(cells) < 8:
            continue

        def cell_text(idx):
            if idx >= len(cells): return ''
            return cells[idx].get_text(' ', strip=True)

        def cell_img_alt(idx):
            """Lay alt text cua anh trong cell."""
            if idx >= len(cells): return ''
            img = cells[idx].find('img')
            return (img.get('alt', '') if img else '').strip()

        def cell_link_title(idx):
            if idx >= len(cells): return ''
            a = cells[idx].find('a')
            return (a.get('title', '') if a else '').strip()

        # D[1]=Name, D[2]=TAG, D[3]=Type, D[4]=Tier, D[5]=Capital,
        # D[6]=Region, D[7]=Cultures, D[8]=Religion(img alt), D[9]=Exists(img alt)
        name = cell_text(1)
        name = re.split(r'\s+Other names:', name)[0].strip()
        if not name or len(name) < 2:
            continue

        tag = cell_text(2).strip()
        if not re.match(r'^[A-Z]{2,4}$', tag):
            continue

        ctype    = cell_text(3)
        tier     = cell_text(4)
        capital  = cell_text(5)
        region   = cell_text(6)
        cultures = cell_text(7)

        # D[8]: Religion — stored as img alt (e.g. "Sunni", "Catholic")
        religion = cell_img_alt(8)
        if not religion:
            religion = cell_link_title(8) or cell_text(8)

        # D[9]: Exists at start — img alt = "Yes" or "No"
        exists_alt = cell_img_alt(9)
        exists_1836 = (exists_alt.lower() == 'yes')

        results.append({
            'tag':          tag,
            'wiki_name':    name,
            'country_type_wiki': ctype,
            'country_tier': tier,
            'capital':      capital,
            'capital_region': region,
            'cultures':     cultures,
            'state_religion': religion,
            'exists_1836':  exists_1836,
        })

    return results


# ── UPDATE historical_gdp.json ────────────────────────────────────────────────
def update_gdp(rows, gdp_path="data/historical_gdp.json"):
    with open(gdp_path, 'r', encoding='utf-8') as f:
        gdp = json.load(f)

    updated = added = 0
    for row in rows:
        tag = row['tag']
        wf = {k: v for k, v in row.items() if v not in ('', None) and k != 'tag'}

        if tag in gdp:
            gdp[tag].update(wf)
            updated += 1
        else:
            gdp[tag] = {
                "gdp": 20, "population": 1.0, "army_size": 10,
                "treasury": 30, "prestige": 10, "literacy": 0.10,
                **wf
            }
            added += 1

    with open(gdp_path, 'w', encoding='utf-8') as f:
        json.dump(gdp, f, indent=2, ensure_ascii=False)

    exist_count = sum(1 for v in gdp.values() if v.get('exists_1836') == True)
    print(f"historical_gdp.json: updated={updated} added={added} total={len(gdp)}")
    print(f"  exists_1836=True: {exist_count} countries")
    return gdp


# ── SYNC country_type vao compiled_countries.json ─────────────────────────────
# Mapping tu wiki type sang compiled type
TYPE_MAP = {
    'Recognized':    'recognized',
    'Unrecognized':  'unrecognized',
    'Decentralized': 'decentralized',
    'Colonial':      'colonial',
    'Company':       'colonial',  # Company treated as colonial
}

def sync_compiled(rows, compiled_path="data/compiled_countries.json"):
    with open(compiled_path, 'r', encoding='utf-8') as f:
        compiled = json.load(f)

    synced = added_new = 0
    wiki_by_tag = {r['tag']: r for r in rows}

    for tag, row in wiki_by_tag.items():
        wiki_type = row.get('country_type_wiki', '')
        mapped = TYPE_MAP.get(wiki_type, None)

        if tag in compiled:
            if mapped:
                old_type = compiled[tag].get('type', '')
                if old_type != mapped:
                    compiled[tag]['type'] = mapped
                    synced += 1
            # Also update name if wiki has better one
            if row.get('wiki_name') and not compiled[tag].get('name'):
                compiled[tag]['name'] = row['wiki_name']
        else:
            # Add new country to compiled
            color = [80, 80, 80]  # default gray
            compiled[tag] = {
                'name': row.get('wiki_name', tag),
                'type': mapped or 'decentralized',
                'color': color,
            }
            added_new += 1

    with open(compiled_path, 'w', encoding='utf-8') as f:
        json.dump(compiled, f, indent=2, ensure_ascii=False)

    print(f"compiled_countries.json: synced_type={synced} added={added_new} total={len(compiled)}")
    return compiled


# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=== Step 1: Parse HTML ===")
    with open("countries_page.html", encoding='utf-8') as f:
        html = f.read()

    rows = parse_countries(html)
    print(f"Parsed: {len(rows)} rows")

    # Stats
    exist_true  = sum(1 for r in rows if r['exists_1836'])
    exist_false = sum(1 for r in rows if not r['exists_1836'])
    print(f"  exists_1836=True: {exist_true} | False: {exist_false}")

    # Save CSV
    df = pd.DataFrame(rows)
    df.to_csv("victoria3_countries_raw.csv", index=False, encoding='utf-8-sig')

    print("\n=== Step 2: Update historical_gdp.json ===")
    gdp = update_gdp(rows)

    # Show sample exists_1836=True
    print("\n  Sample countries exists_1836=True:")
    count = 0
    for tag, info in gdp.items():
        if info.get('exists_1836') == True and count < 15:
            print(f"    {tag}: {info.get('wiki_name','?'):25} tier={info.get('country_tier','?')}")
            count += 1

    print("\n=== Step 3: Sync compiled_countries.json ===")
    sync_compiled(rows)

    print("\nDONE!")
