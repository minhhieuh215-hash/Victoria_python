# tools/extract_vic2_gfx.py
# Trich xuat do hoa Victoria II (ban do giay co, loading screens, khung panel & tranh su kien)
# sang thu muc data/vic2_gfx/ cua Victoria-code duoi dang PNG toi uu.
import os
import sys
from PIL import Image

VIC2_ROOT = r"C:\Users\Admin\Desktop\Victoria.II.v3.04.Inclu.ALL.DLC\Victoria.II.v3.04.Inclu.ALL.DLC"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST_ROOT = os.path.join(PROJECT_ROOT, "data", "vic2_gfx")


def convert_img(src: str, dst: str, max_size=None) -> bool:
    if not os.path.exists(src):
        print(f"  [Skip] Missing: {src}")
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        with Image.open(src) as im:
            im = im.convert("RGBA")
            if max_size and (im.width > max_size[0] or im.height > max_size[1]):
                im.thumbnail(max_size, Image.Resampling.LANCZOS)
            im.save(dst, "PNG", optimize=True)
        return True
    except Exception as e:
        print(f"  [ERR] {src}: {e}")
        return False


def main():
    if not os.path.exists(VIC2_ROOT):
        print(f"Error: Khong tim thay Victoria II tai {VIC2_ROOT}")
        sys.exit(1)

    total = 0

    # 1. Map vintage paper & ocean textures
    map_assets = {
        "map/terrain/map_overlay_tile.dds": "map/map_overlay_tile.png",
        "map/terrain/colormap_water.dds": "map/colormap_water.png",
        "map/terrain/colormap_political.dds": "map/colormap_political.png",
        "map/terrain/noise-2d.dds": "map/noise_2d.png",
    }
    for rel_src, rel_dst in map_assets.items():
        if convert_img(os.path.join(VIC2_ROOT, rel_src), os.path.join(DEST_ROOT, rel_dst)):
            total += 1

    # 2. Loading screens (for Main Menu & Map Loading screen)
    ls_dir = os.path.join(VIC2_ROOT, "gfx", "loadingscreens")
    if os.path.isdir(ls_dir):
        for fname in sorted(os.listdir(ls_dir)):
            if fname.lower().endswith((".dds", ".tga")):
                stem = os.path.splitext(fname)[0]
                if convert_img(
                    os.path.join(ls_dir, fname),
                    os.path.join(DEST_ROOT, "loadingscreens", f"{stem}.png"),
                ):
                    total += 1

    # 3. Full-size Victoria II Panels & Buttons
    panel_assets = {
        "gfx/interface/event_country_background.dds": "panels/event_country_background.png",
        "gfx/interface/event_country_button.dds": "panels/event_country_button.png",
        "gfx/interface/event_major_background.dds": "panels/event_major_background.png",
        "gfx/interface/diplomacy_bg.dds": "panels/diplomacy_bg.png",
        "gfx/interface/diplo_declarewar_bg.dds": "panels/diplo_declarewar_bg.png",
        "gfx/interface/military_bg.dds": "panels/military_bg.png",
        "gfx/interface/combat_bg.dds": "panels/combat_bg.png",
        "gfx/interface/politics_bg.dds": "panels/politics_bg.png",
        "gfx/interface/prod_bg.dds": "panels/prod_bg.png",
        "gfx/interface/tech_bg.dds": "panels/tech_bg.png",
        "gfx/interface/bg_budget.dds": "panels/bg_budget.png",
        "gfx/interface/ledger_bg.dds": "panels/ledger_bg.png",
        "gfx/interface/button_close.dds": "panels/button_close.png",
    }
    for rel_src, rel_dst in panel_assets.items():
        if convert_img(os.path.join(VIC2_ROOT, rel_src), os.path.join(DEST_ROOT, rel_dst)):
            total += 1

    # 4. Curated Event Pictures by theme (classic Victoria II paintings!)
    event_assets = {
        "GFX_event_no_image.tga": "default_map.png",
        "Opiumwar.tga": "war_1.png",
        "flagstaffwar.tga": "war_2.png",
        "Oldsoldiers.tga": "war_3.png",
        "supportwar.tga": "war_4.png",
        "ship_attacked.tga": "navy_1.png",
        "ssgreatbritan.tga": "navy_2.png",
        "railroad.tga": "industry_1.png",
        "railway_company.tga": "industry_2.png",
        "Factoryattack.tga": "industry_3.png",
        "colonial_factory.tga": "industry_4.png",
        "goldrush.tga": "economy_1.png",
        "private_banks.tga": "economy_2.png",
        "Bankruptcy.tga": "economy_3.png",
        "CrossofGold.tga": "economy_4.png",
        "Rebellion.tga": "revolt_1.png",
        "Revolution.tga": "revolt_2.png",
        "Riot.tga": "revolt_3.png",
        "treaty.tga": "diplomacy_1.png",
        "greatpowers.tga": "diplomacy_2.png",
        "Greatfour.tga": "diplomacy_3.png",
        "crisis.tga": "diplomacy_4.png",
        "danishgovernment.tga": "politics_1.png",
        "asian_ruler.tga": "politics_2.png",
        "Nobel_Medicine.tga": "science_1.png",
        "Worldsfair.tga": "science_2.png",
        "parisworldsfair.tga": "science_3.png",
        "colonial_uprising.tga": "colonial_1.png",
        "penal_colony.tga": "colonial_2.png",
        "airship.tga": "tech_1.png",
    }
    ev_src_dir = os.path.join(VIC2_ROOT, "gfx", "pictures", "events")
    for src_name, dst_name in event_assets.items():
        if convert_img(
            os.path.join(ev_src_dir, src_name),
            os.path.join(DEST_ROOT, "events", dst_name),
        ):
            total += 1

    # Measure total extracted size
    sz = 0
    for r, _, files in os.walk(DEST_ROOT):
        for f in files:
            sz += os.path.getsize(os.path.join(r, f))
    print(f"Done! Extracted {total} Victoria II graphics to {DEST_ROOT} ({sz/1048576:.2f} MB)")


if __name__ == "__main__":
    main()
