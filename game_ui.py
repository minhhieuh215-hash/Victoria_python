import pygame, numpy as np, sys, os, json, pickle
from typing import Any

# ── Constants ──────────────────────────────────────
from config import (
    SCREEN_W, SCREEN_H, FPS, TITLE, ZOOM_MAX,
    C_BG, C_PANEL, C_BORDER, C_GOLD, C_GOLD_DIM,
    C_SEA, C_LAKE, C_WHITE, C_GREY, C_GREEN, C_RED,
    C_LAND_EMPTY, C_COLONIZABLE, COLONIZABLE_TYPES
)
from engine.state_resource_loader import RESOURCE_DISPLAY
from engine.state_resource_loader import get_state_for_province
from engine.country_names import get_country_display_name, COUNTRY_NAMES

SIDEBAR_W = 280
HUD_H     = 76
MONTH_FULL = ["January","February","March","April","May","June",
              "July","August","September","October","November","December"]

GOVT_LABELS = {
    "default":"Mac dinh",           "absolute_monarchy":"Quan chu chuyen che",
    "republic":"Cong hoa",          "dictatorship":"Doc tai",
    "theocracy":"Than quyen",       "communist":"Cong san",
    "fascist":"Phat xit",           "subject":"Phu thuoc",
}

DIPLOMACY_PANEL_W = 530
DIPLOMACY_PANEL_H = 620
MAP_MODE_POLITICAL = 0
MAP_MODE_COUNTRY_NAMES = 1
MAP_MODE_PROVINCE_NAMES = 2
MAP_MODE_EPIDEMIC = 3
MAP_MODE_DIPLOMACY = 4
C_DECENTRALIZED_BEIGE = (196, 180, 148)

_toast_queue = []   # [{title, subtitle, color, action, created_ms, ttl_ms}]
_toast_prev_click = False
_alert_prev_click = False
_mapmode_prev_click = False

current_map_mode = MAP_MODE_POLITICAL
country_name_surface = None
province_name_surface = None
_cached_u32_map = None
_cached_state_borders_mask = None
_cached_coast_mask = None
pristine_pol_map = None
pristine_country_name_surface = None
pristine_combined_political = None
game_state_ref = None
show_diplomacy = False
show_build_panel = False
show_politics_panel = False
show_war_panel = False
show_projects_panel = False
show_market_panel = False
show_research_panel = False
show_focus_panel = False
active_war_tab = "front"
_war_force_tab = "land"          # "land" | "navy" | "air"
_research_branch = "production"  # "production" | "military" | "society"
_research_prev_click = False
_focus_prev_click = False
_focus_era_id = 1
_build_tab = "all"
_build_page = 0
_build_state_scroll = 0
_selected_build_state = None
_inspected_state = None        # State đang xem chi tiết khi click trái trên bản đồ
_hovered_state_name = None     # State đang di chuột trên bản đồ để vẽ viền sáng
_state_outline_cache = {}      # { state_name: (Surface, (x0, y0)) } viền sáng từng bang (60fps!)
_law_icon_cache = {}           # { (law_name, size): Surface }
_army_icon_cache = {}          # { (icon_id, size): Surface }
_politics_tab = "laws"         # "laws" | "factions"
_market_tab = "prices"         # "prices" | "rankings"
_market_selected_good = "grain"
_trade_cat = "all"             # "all" | "econ" | "diplo" | "land"
_hud_hover_tooltip = None      # (title, [(label, val_str, col), ...], footer_str, anchor_x)
_hud_nav_tooltip = None        # (label_str, center_x) tooltip gọn dưới icon nút điều hướng Topbar
_colonize_state = None         # State object đang mở ở bảng Khai phá Đất hoang
_profile_tab = "info"          # "info" | "diplomacy" | "trade"
_trade_offer = set()           # Vic3/AoH2 trade articles offered by player
_trade_demand = set()          # Vic3/AoH2 trade articles demanded from target
_trade_target_tag = None
diplomacy_selected_tag = None
_province_to_state_fast = {}  # fast lookup: province_color -> State object
countries_full = {}
_diplo_scroll = 0              # scroll offset for diplomacy detail view
_diplo_list_scroll = 0         # scroll offset for diplomacy country list
_leaderboard_open = False      # collapsible leaderboard state
_leaderboard_scroll = 0        # scroll offset for country leaderboard
_profile_tag = None            # selected country for profile panel
_focus_country_tag = None      # country requested by UI to center on map
_profile_scroll = 0           # scroll offset for profile panel
_state_resources = None

# ── Global flags cache ──────────────────────────────
_flags = {}   # { TAG: { mode: Surface } }
_country_centers = {}   # { TAG: (cx, cy) }

# ── Fonts ───────────────────────────────────────────
def load_fonts():
    from engine.fonts import load_vic3_fonts
    return load_vic3_fonts()

_btn_texture = None
def get_button_texture():
    global _btn_texture
    if _btn_texture is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "data", "hud", "frontend_button.png")
        if os.path.exists(path):
            try:
                _btn_texture = pygame.image.load(path).convert_alpha()
            except Exception as e:
                print(f"Error loading button texture: {e}")
    return _btn_texture

_btn_play_texture = None
def get_play_button_texture():
    global _btn_play_texture
    if _btn_play_texture is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "data", "hud", "frontend_play_button.png")
        if os.path.exists(path):
            try:
                _btn_play_texture = pygame.image.load(path).convert_alpha()
            except Exception as e:
                print(f"Error loading play button texture: {e}")
    return _btn_play_texture

# ── Victoria II Graphics Cache & Helpers ─────────────
_vic2_tex_cache = {}
_cached_vic2_paper_mul = None
_cached_vic2_ocean_rgb = None
_cached_is_land_mask = None
_cached_coast_rings = None

def _load_vic2_tex(rel_path, size=None, alpha=True, folder="vic2_gfx"):
    """Nap va cache anh do hoa Victoria II (tranh doc o cung 60 lan/giay)."""
    key = (folder, rel_path, size, alpha)
    if key in _vic2_tex_cache:
        return _vic2_tex_cache[key]
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, "data", folder, rel_path)
    if not os.path.exists(full_path):
        _vic2_tex_cache[key] = None
        return None
    try:
        img = pygame.image.load(full_path)
        img = img.convert_alpha() if alpha else img.convert()
        if size is not None and img.get_size() != size:
            img = pygame.transform.smoothscale(img, size)
        _vic2_tex_cache[key] = img
        return img
    except Exception as e:
        print(f"[Vic2 GFX] Error loading {full_path}: {e}")
        _vic2_tex_cache[key] = None
        return None

def _pick_vic2_event_picture(ev, size=(448, 174)):
    """Chon tranh minh hoa su kien Victoria II phu hop chu de (co cache & on dinh theo ten)."""
    text_blob = f"{ev.get('title', '')} {ev.get('desc', '')} {ev.get('id', '')}".lower()
    theme_rules = [
        (["chiến tranh", "chien tranh", "quân", "quan doi", "trận", "tran danh", "war", "battle", "army", "tấn công", "xâm lược", "invade", "mobiliz"],
         ["war_1.png", "war_2.png", "war_3.png", "war_4.png"]),
        (["hải quân", "hai quan", "tàu", "tau chien", "hạm đội", "navy", "ship", "fleet", "blockade", "biển"],
         ["navy_1.png", "navy_2.png"]),
        (["nổi loạn", "noi loan", "cách mạng", "cach mang", "biểu tình", "rebel", "revol", "riot", "uprising", "đình công", "strike"],
         ["revolt_1.png", "revolt_2.png", "revolt_3.png"]),
        (["nhà máy", "nha may", "đường sắt", "duong sat", "công nghiệp", "cong nghiep", "factory", "rail", "industry", "steel", "coal"],
         ["industry_1.png", "industry_2.png", "industry_3.png", "industry_4.png"]),
        (["kinh tế", "kinh te", "ngân hàng", "ngan hang", "vàng", "thuế", "phá sản", "bank", "gold", "tax", "econ", "trade", "thương mại", "nợ"],
         ["economy_1.png", "economy_2.png", "economy_3.png", "economy_4.png"]),
        (["ngoại giao", "ngoai giao", "hòa ước", "hoa uoc", "đồng minh", "khủng hoảng", "treaty", "diplom", "peace", "alliance", "crisis", "congress"],
         ["diplomacy_1.png", "diplomacy_2.png", "diplomacy_3.png", "diplomacy_4.png"]),
        (["khoa học", "khoa hoc", "y tế", "dịch bệnh", "dich benh", "công nghệ", "triển lãm", "science", "tech", "medic", "disease", "epidemic", "fair", "cholera"],
         ["science_1.png", "science_2.png", "science_3.png", "tech_1.png"]),
        (["thuộc địa", "thuoc dia", "châu phi", "colon", "africa", "expedition", "khám phá"],
         ["colonial_1.png", "colonial_2.png"]),
        (["chính trị", "chinh tri", "luật", "quốc hội", "vua", "bầu cử", "law", "reform", "parliament", "election", "king", "monarch", "senate"],
         ["politics_1.png", "politics_2.png"]),
    ]
    candidates = ["default_map.png"]
    for keywords, files in theme_rules:
        if any(kw in text_blob for kw in keywords):
            candidates = files
            break
    idx = abs(hash(ev.get("title", "") or "default")) % len(candidates)
    chosen = candidates[idx]
    img = _load_vic2_tex(os.path.join("events", chosen), size=size, alpha=False)
    if img is None:
        img = _load_vic2_tex(os.path.join("events", "default_map.png"), size=size, alpha=False)
    return img

def _get_vic2_loading_screen(screen_size, idx=0):
    """Nap tranh Loading Screen Victoria II (crop vua khit ty le man hinh)."""
    ls_names = [f"load_{i}.png" for i in range(1, 8)]
    chosen = ls_names[idx % len(ls_names)]
    key = ("loading_cover", chosen, screen_size)
    if key in _vic2_tex_cache:
        return _vic2_tex_cache[key]
    raw = _load_vic2_tex(os.path.join("loadingscreens", chosen), size=None, alpha=False)
    if raw is None:
        return None
    sw, sh = screen_size
    iw, ih = raw.get_size()
    scale = max(sw / iw, sh / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    scaled = pygame.transform.smoothscale(raw, (nw, nh))
    surf = pygame.Surface((sw, sh))
    surf.blit(scaled, ((sw - nw) // 2, (sh - nh) // 2))
    # Subtle warm vintage vignette
    vig = pygame.Surface((sw, sh), pygame.SRCALPHA)
    vig.fill((12, 9, 6, 45))
    surf.blit(vig, (0, 0))
    _vic2_tex_cache[key] = surf
    return surf

def _draw_vic2_loading_progress(screen, fonts, step_text, pct, bg_idx=0):
    """Hien thi man hinh tai ban do phong cach tranh son dau Victoria II."""
    sw, sh = screen.get_size()
    bg = _get_vic2_loading_screen((sw, sh), idx=bg_idx)
    if bg is not None:
        screen.blit(bg, (0, 0))
    else:
        screen.fill((18, 16, 15))
    # Bottom antique banner
    bar_h = 96
    banner = pygame.Surface((sw, bar_h), pygame.SRCALPHA)
    banner.fill((22, 17, 13, 215))
    screen.blit(banner, (0, sh - bar_h))
    pygame.draw.line(screen, C_GOLD, (0, sh - bar_h), (sw, sh - bar_h), 2)

    title_s = fonts["title"].render("VICTORIA", True, C_GOLD)
    screen.blit(title_s, title_s.get_rect(centerx=sw // 2, y=sh - bar_h + 12))
    sub_s = fonts["sm"].render(step_text, True, (235, 225, 200))
    screen.blit(sub_s, sub_s.get_rect(centerx=sw // 2, y=sh - bar_h + 48))

    # Progress bar
    pw = min(520, sw - 80)
    px = (sw - pw) // 2
    py = sh - 22
    pygame.draw.rect(screen, (45, 36, 26), (px, py, pw, 10), border_radius=4)
    fill_w = max(4, int(pw * max(0.0, min(1.0, pct))))
    pygame.draw.rect(screen, C_GOLD, (px, py, fill_w, 10), border_radius=4)
    pygame.draw.rect(screen, (140, 110, 50), (px, py, pw, 10), 1, border_radius=4)
    pygame.display.flip()
    pygame.event.pump()

_resource_icons = {}
def get_resource_icon(good_key):
    global _resource_icons
    if good_key not in _resource_icons:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "data", "hud", "resources.png")
        if os.path.exists(path):
            try:
                sheet = pygame.image.load(path).convert_alpha()
                fw, fh = 28, 23
                mapping = {
                    "grain": 34,
                    "fish": 32,
                    "meat": 31,
                    "fruit": 33,
                    "wood": 13,
                    "coal": 10,
                    "iron": 12,
                    "steel": 18,
                    "fabric": 28,
                    "clothes": 43,
                    "glass": 21,
                    "tools": 20,
                    "paper": 30,
                    "furniture": 45,
                    "opium": 38,
                    "tea": 36,
                    "coffee": 37,
                    "sugar": 33,
                    "oil": 16,
                    "rubber": 15,
                    "electricity": 27
                }
                idx = mapping.get(good_key, 0)
                rect = pygame.Rect(idx * fw, 0, fw, fh)
                sub_img = sheet.subsurface(rect).copy()
                sub_img = pygame.transform.smoothscale(sub_img, (20, 16))
                _resource_icons[good_key] = sub_img
            except Exception as e:
                print(f"Error cutting resource icon {good_key}: {e}")
                _resource_icons[good_key] = None
        else:
            _resource_icons[good_key] = None
    return _resource_icons[good_key]

def draw_close_button(screen, fonts, rect, mouse_pos):
    """Vẽ nút đóng dùng ảnh gốc data/hud/button_close.png (KHÔNG viền khung thô)."""
    hover = rect.collidepoint(mouse_pos)
    tex = _load_vic2_tex("button_close.png", size=(rect.width, rect.height), alpha=True, folder="hud")
    if tex is not None:
        screen.blit(tex, rect.topleft)
        if hover:
            ov = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            ov.fill((255, 255, 255, 38))
            screen.blit(ov, rect.topleft)
    else:
        pygame.draw.rect(screen, (150, 44, 44) if hover else (105, 32, 32), rect, border_radius=4)
        xs = fonts["med"].render("X", True, C_WHITE)
        screen.blit(xs, xs.get_rect(center=rect.center))
    return hover


def draw_button(screen, fonts, rect, text_str, bg_color, border_color, text_color, mouse_pos, font_key="sm"):
    """Vẽ nút giao diện không viền thô — ưu tiên dùng texture gốc data/hud/frontend_button.png & button_close.png."""
    hover = rect.collidepoint(mouse_pos)

    if str(text_str).strip().upper() == "X" and rect.width <= 36 and rect.height <= 36:
        return draw_close_button(screen, fonts, rect, mouse_pos)

    is_small = rect.width < 56 or rect.height < 22
    is_red = len(bg_color) >= 3 and bg_color[0] > bg_color[1] + 25
    is_green = len(bg_color) >= 3 and bg_color[1] > bg_color[0] + 10 and bg_color[1] > bg_color[2] + 10

    btn_tex = None
    if not is_small and not is_red:
        if is_green:
            btn_tex = get_play_button_texture()
        else:
            btn_tex = get_button_texture()

    has_tex = False
    if btn_tex is not None:
        try:
            scaled_tex = pygame.transform.smoothscale(btn_tex, (rect.width, rect.height))
            screen.blit(scaled_tex, rect.topleft)
            has_tex = True
        except Exception:
            pass

    if not has_tex:
        bg_draw = tuple(min(255, c + 22) for c in bg_color) if hover else bg_color
        pygame.draw.rect(screen, bg_draw, rect, border_radius=4)

    # Hover sáng nhẹ không vẽ khung border sắc cạnh
    if hover:
        overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        overlay.fill((255, 248, 220, 28))
        screen.blit(overlay, rect.topleft)

    if text_str:
        s = fonts[font_key].render(text_str, True, text_color)
        screen.blit(s, s.get_rect(center=rect.center))
    return hover

# ── Flag helpers ────────────────────────────────────
def load_flags(base_dir):
    global _flags
    d = os.path.join(base_dir, "data", "flags")
    if not os.path.exists(d): return
    for fn in os.listdir(d):
        if not fn.endswith(".png"): continue
        parts = fn[:-4].split("_")
        if len(parts) < 2 or parts[0].lower() != "flag": continue
        tag  = parts[1].upper()
        
        # Only load flags for active countries or special sub canton flags
        if tag != "SUB" and game_state_ref and tag not in game_state_ref.countries:
            continue
            
        mode = "_".join(parts[2:]) or "default"
        try:
            img = pygame.image.load(os.path.join(d,fn)).convert_alpha()
            _flags.setdefault(tag, {})[mode] = img
        except: pass
    print(f"Flags: {len(_flags)} quoc gia")

def wrap_text(text, font, max_width):
    """Wrap text thành nhiều dòng, trả về list các dòng."""
    if not text:
        return []
    words = text.split()
    lines = []
    current_line = []
    for word in words:
        test_line = ' '.join(current_line + [word])
        if font.size(test_line)[0] <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
    if current_line:
        lines.append(' '.join(current_line))
    return lines

_ranks = {}
_leaderboard_row_held = False
_hud_flag_held = False
_hud_pol_held = False
_leaderboard_btn_held = False
_menu_btn_held_global = False
_menu_open = False
_menu_mode = "main"  # main, save, load
_leaderboard_sort_by = "prestige"
_leaderboard_header_held = False
initial_game_state_backup_bytes = None

PARSED_LAWS = {}
_selected_law_category = None
_law_scroll = 0
_pol_prev_mouse_down = False

def load_laws_from_txt(base_dir):
    global PARSED_LAWS
    PARSED_LAWS = {}
    
    # THÊM ĐOẠN NÀY: Đọc từ JSON trước
    json_path = os.path.join(base_dir, "data", "laws", "laws.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                laws_data = json.load(f)
            
            for category, laws in laws_data.items():
                for law_name, law_info in laws.items():
                    PARSED_LAWS[law_name] = {
                        "category": category,
                        "desc": law_info.get("desc", ""),
                        "requirements": [],  # JSON không có requirements, để trống
                        "effects": law_info.get("effects", [])
                    }
            print(f"[OK] Loaded {len(PARSED_LAWS)} laws from laws.json")
            return  # Thoát hàm, không cần parse txt nữa
        except Exception as e:
            print(f"[WARN] Error loading laws.json: {e}, falling back to txt parsing...")
    
    # ===== PHẦN CODE CŨ (GIỮ NGUYÊN ĐỂ FALLBACK) =====
    d = os.path.join(base_dir, "data", "laws")
    if not os.path.exists(d):
        print(f"Laws directory not found: {d}")
        return
        
    for fn in os.listdir(d):
        if not fn.endswith(".txt"):
            continue
        path = os.path.join(d, fn)
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            category = fn.replace(".txt", "")
            
            rows = content.split("|-")
            for row in rows:
                if "{{" not in row:
                    continue
                import re
                match = re.search(r"\{\{iconbox\|([^|]+)\|([^|}]+)", row)
                if not match:
                    continue
                name = match.group(1).strip()
                desc = match.group(2).strip()
                
                lines = row.split("\n")
                reqs = []
                effects = []
                
                cell_idx = 0
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    if line.startswith("|-"):
                        continue
                    if line.startswith("|"):
                        cell_idx += 1
                        line = line[1:].strip()
                    
                    if not line:
                        continue
                        
                    if cell_idx == 2:
                        clean_req = re.sub(r"\{\{[^|]+\|([^|}]+)[^}]*\}\}", r"\1", line)
                        clean_req = clean_req.replace("'''", "").replace("''", "").strip()
                        if clean_req and not clean_req.startswith("image="):
                            reqs.append(clean_req)
                    elif cell_idx == 3:
                        if line.startswith("*"):
                            clean_eff = line[1:].strip()
                            clean_eff = re.sub(r"\{\{[^|]+\|([^|}]+)[^}]*\}\}", r"\1", clean_eff)
                            clean_eff = clean_eff.replace("'''", "").replace("''", "").strip()
                            if clean_eff:
                                effects.append(clean_eff)
                                
                if not effects:
                    for line in lines:
                        line = line.strip()
                        if line.startswith("*"):
                            clean_eff = re.sub(r"\{\{[^|]+\|([^|}]+)[^}]*\}\}", r"\1", line[1:])
                            clean_eff = clean_eff.replace("'''", "").replace("''", "").strip()
                            if clean_eff:
                                effects.append(clean_eff)
                                
                PARSED_LAWS[name] = {
                    "category": category,
                    "desc": desc,
                    "requirements": [r for r in reqs if r and not r.startswith("{") and not r.startswith("image=")],
                    "effects": effects
                }
        except Exception as e:
            print(f"Error parsing law file {fn}: {e}")
            
    print(f"Parsed {len(PARSED_LAWS)} laws dynamically from txt files.")

def load_ranks(base_dir):
    global _ranks
    d = os.path.join(base_dir, "data", "rank")
    if not os.path.exists(d): 
        print(f"Directory not found: {d}")
        return
    for fn in os.listdir(d):
        if not fn.endswith(".png"): continue
        name = fn[:-4].lower()
        try:
            img = pygame.image.load(os.path.join(d, fn)).convert_alpha()
            _ranks[name] = img
        except Exception as e:
            print(f"Error loading rank image {fn}: {e}")
    print(f"Ranks: {len(_ranks)} classes loaded")
    load_laws_from_txt(base_dir)

_hud_icons = {}
def get_hud_icon(name):
    if name not in _hud_icons:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # Load gold coin image from Victoria II converted assets
        if name == "£":
            path = os.path.join(base_dir, "data", "hud", "icon_money_small.png")
        else:
            path = os.path.join(base_dir, "data", "hud", f"{name}.png")
            
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert_alpha()
                if name == "£":
                    img = pygame.transform.smoothscale(img, (20, 20))
                _hud_icons[name] = img
            except Exception as e:
                print(f"Error loading HUD icon {name}: {e}")
                _hud_icons[name] = None
        else:
            _hud_icons[name] = None
    return _hud_icons[name]

_regime_icons = {}
def get_regime_icon(r_type):
    if r_type not in _regime_icons:
        mapping = {
            "default": "Monarchy.png",
            "absolute_monarchy": "Monarchy.png",
            "republic": "Presidential Republic.png",
            "dictatorship": "Autocracy.png",
            "theocracy": "Theocracy.png",
            "communist": "Council Republic.png",
            "fascist": "Corporate State.png"
        }
        fn = mapping.get(r_type)
        if fn:
            path = os.path.join("data", "laws", fn)
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    _regime_icons[r_type] = img
                except Exception as e:
                    print(f"Error loading regime icon {fn}: {e}")
                    _regime_icons[r_type] = None
            else:
                _regime_icons[r_type] = None
        else:
            _regime_icons[r_type] = None
    return _regime_icons[r_type]

_law_icons = {}
def get_law_icon(law_fn):
    if not law_fn:
        return None
    if law_fn not in _law_icons:
        path = os.path.join("data", "laws", law_fn)
        if os.path.exists(path):
            try:
                _law_icons[law_fn] = pygame.image.load(path).convert_alpha()
            except Exception as e:
                print(f"Error loading law icon {law_fn}: {e}")
                _law_icons[law_fn] = None
        else:
            _law_icons[law_fn] = None
    return _law_icons[law_fn]

LAW_ICONS = {
    "Tự do Thương mại": "Law_merchant_fleet.png",
    "Thương mại tự do": "Law_merchant_fleet.png",
    "Luật Báo chí tự do": "Law_guaranteed_liberties.png",
    "Tự do ngôn luận": "Law_guaranteed_liberties.png",
    "Quyền Tự do ngôn luận": "Law_guaranteed_liberties.png",
    "Nghĩa vụ Quân sự": "Law_mass_conscription.png",
    "Nghĩa vụ Quân sự bắt buộc": "Law_mass_conscription.png",
    "Phổ thông đầu phiếu": "Law_universal_suffrage.png",
    "Tôn giáo Quốc giáo": "Law_state_religion.png",
    "Quyền lực Giáo hội tăng": "Law_state_religion.png",
    "Cải cách ruộng đất": "Law_organic_regulation.png",
    "Nghiệp đoàn lao động": "Law_affirmative_action.png",
    "BẤT HỢP PHÁP: Phổ thông đầu phiếu": "Law_universal_suffrage.png",
    "BẤT HỢP PHÁP: Tự do báo chí": "Law_guaranteed_liberties.png",
    "BẤT HỢP PHÁP: Tự do ngôn luận": "Law_guaranteed_liberties.png",
    "BẤT HỢP PHÁP: Nghiệp đoàn lao động": "Law_affirmative_action.png",
    "BẤT HỢP PHÁP: Thương mại tự do": "Law_merchant_fleet.png"
}

REGIME_SIGNATURE_LAWS = {
    "default": ["Monarchy", "Appointed Bureaucrats", "Freedom of Conscience"],
    "absolute_monarchy": ["Monarchy", "Autocracy", "Professional Army", "Secret Police"],
    "republic": ["Presidential Republic", "Universal Suffrage", "Appointed Bureaucrats"],
    "dictatorship": ["Autocracy", "Appointed Bureaucrats", "Secret Police"],
    "theocracy": ["Theocracy", "State Religion", "Hereditary Bureaucrats"],
    "communist": ["Council Republic", "Universal Suffrage", "Appointed Bureaucrats"],
    "fascist": ["Single-Party State", "Corporate State", "Secret Police"]
}

def resolve_law_icon_fn(law_id):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    laws_dir = os.path.join(base_dir, "data", "laws")
    
    # Danh sách các định dạng tên file có thể
    candidates = [
        f"{law_id}.png",
        law_id.replace(" ", "_") + ".png",
        law_id.lower().replace(" ", "_") + ".png",
        "Law_" + law_id.replace(" ", "_") + ".png",
        "Law_" + law_id.lower().replace(" ", "_") + ".png",
        law_id.replace(" ", "") + ".png",
        law_id.lower().replace(" ", "") + ".png",
    ]
    
    for fn in candidates:
        if os.path.exists(os.path.join(laws_dir, fn)):
            return fn
    
    # Nếu không tìm thấy, thử tìm bất kỳ file nào chứa tên luật
    try:
        for f in os.listdir(laws_dir):
            if f.endswith(".png") and law_id.lower() in f.lower():
                return f
    except:
        pass
    return None

def get_sol_icon_name(sol_val):
    if sol_val < 5.0:
        return "SOL_destitute"
    elif sol_val < 10.0:
        return "SOL_struggling"
    elif sol_val < 15.0:
        return "SOL_impoverished"
    elif sol_val < 20.0:
        return "SOL_middling"
    elif sol_val < 25.0:
        return "SOL_secure"
    elif sol_val < 30.0:
        return "SOL_prosperous"
    elif sol_val < 40.0:
        return "SOL_affluent"
    elif sol_val < 50.0:
        return "SOL_wealthy"
    elif sol_val < 60.0:
        return "SOL_lavish"
    else:
        return "SOL_opulent"

_country_rank_cache = {}
_cached_max_prestige = 0.0
_cached_avg_prestige = 0.0
_cached_overlord_map = {}

def get_country_rank(country, game_state):
    global _country_rank_cache, _cached_max_prestige, _cached_avg_prestige
    if country.tag in _country_rank_cache:
        return _country_rank_cache[country.tag]
        
    if not _country_rank_cache:
        sorted_countries = sorted(game_state.countries.values(), key=lambda c: c.prestige, reverse=True)
        countries_list = list(game_state.countries.values())
        if not countries_list:
            _cached_max_prestige = 0.0
            _cached_avg_prestige = 0.0
        else:
            prestige_values = [c.prestige for c in countries_list]
            _cached_max_prestige = max(prestige_values)
            _cached_avg_prestige = sum(prestige_values) / len(countries_list)
            
        for idx, c in enumerate(sorted_countries):
            prestige = c.prestige
            if prestige >= 5.0 * _cached_avg_prestige or prestige >= 0.75 * _cached_max_prestige:
                rank_class = "great_power"
                rank_name = "Cuong quoc"
            elif prestige >= 2.5 * _cached_avg_prestige or prestige >= 0.5 * _cached_max_prestige:
                rank_class = "major_power"
                rank_name = "Dai cuong"
            elif prestige >= 0.6 * _cached_avg_prestige or prestige >= 0.15 * _cached_max_prestige:
                rank_class = "minor_power"
                rank_name = "Cuong quoc nho"
            else:
                rank_class = "insignificant_power"
                rank_name = "Nhuoc tieu"
            _country_rank_cache[c.tag] = (idx + 1, rank_class, rank_name)
            
    return _country_rank_cache.get(country.tag, (999, "insignificant_power", "Nhuoc tieu"))

def get_overlord(tag, game_state=None):
    global _cached_overlord_map
    gs = game_state or game_state_ref
    if not gs: return None
    
    if tag in _cached_overlord_map:
        return _cached_overlord_map[tag]
        
    for c_tag, c in gs.countries.items():
        if tag in getattr(c, 'subjects', set()):
            _cached_overlord_map[tag] = c_tag
            return c_tag
            
    _cached_overlord_map[tag] = None
    return None

_shaded_flags_cache = {}

def apply_flag_shader(surf):
    w, h = surf.get_size()
    shader = pygame.Surface((w, h), pygame.SRCALPHA)
    import math
    for x in range(w):
        wave1 = math.sin(x * 0.15) * 28
        wave2 = math.cos(x * 0.08) * 15
        for y in range(h):
            diag = (1.0 - (x / w + y / h) / 2.0) * 45
            edge_x = min(x, w - 1 - x) / w
            edge_y = min(y, h - 1 - y) / h
            edge_shade = (1.0 - min(1.0, (edge_x * 6.0) * (edge_y * 6.0))) * -55
            
            shade = int(128 + wave1 + wave2 + diag + edge_shade)
            shade = max(0, min(255, shade))
            
            if shade > 128:
                alpha = int((shade - 128) * 1.6)
                alpha = max(0, min(255, alpha))
                shader.set_at((x, y), (255, 255, 255, alpha))
            else:
                alpha = int((128 - shade) * 1.6)
                alpha = max(0, min(255, alpha))
                shader.set_at((x, y), (0, 0, 0, alpha))
    surf.blit(shader, (0, 0))

def make_rounded_surface(src_surf, border_radius):
    w, h = src_surf.get_size()
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=border_radius)
    rounded = pygame.Surface((w, h), pygame.SRCALPHA)
    rounded.blit(src_surf, (0, 0))
    rounded.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return rounded

_custom_flag_raw_cache = {}

def invalidate_flag_caches():
    """Xóa cache cờ, overlord & cache chế độ bản đồ khi có thay đổi chư hầu / Formable."""
    global _map_topology_ver
    _cached_overlord_map.clear()
    _shaded_flags_cache.clear()
    _custom_flag_raw_cache.clear()
    _map_topology_ver += 1
    _map_mode_cache.clear()


_LAW_ICON_ALIASES = {
    "Multiculturalism": "Law_multicultural.png",
    "Merchant Navy": "Law_merchant_fleet.png",
    "Capital Fleet": "Law_ocean_domination.png",
    "Diplomatic Fleet": "Law_diplomatic_interest.png",
    "Single-Party State": "Law_single_party_state.png",
    "National Supremacy": "Law_national_supremacy.png",
    "Racial Segregation": "Law_racial_segregation.png",
    "Cultural Exclusion": "Law_cultural_exclusion.png",
    "State Religion": "Law_state_religion.png",
    "Freedom of Conscience": "Law_freedom_of_conscience.png",
    "Total Separation": "Law_total_separation.png",
    "Hereditary Bureaucrats": "Law_hereditary_bureaucrats.png",
    "Appointed Bureaucrats": "Law_appointed_bureaucrats.png",
    "Elected Bureaucrats": "Law_elected_bureaucrats.png",
    "Peasant Levies": "Law_peasant_levies.png",
    "Professional Army": "Law_professional_army.png",
    "Mass Conscription": "Law_mass_conscription.png",
    "National Militia": "Law_national_militia.png",
    "No Home Affairs": "Law_no_home_affairs.png",
    "National Guard": "Law_national_guard.png",
    "Secret Police": "Law_secret_police.png",
    "Guaranteed Liberties": "Law_guaranteed_liberties.png",
    "Universal Suffrage": "Law_universal_suffrage.png",
    "Wealth Voting": "Law_wealth_voting.png",
    "Census Suffrage": "Law_census_suffrage.png",
    "Landed Voting": "Law_landed_voting.png",
}


def _load_law_icon(law_name, category="", size=(34, 34)):
    """Ưu tiên nạp logo luật Victoria 3 thật trong data/laws/, fallback về data/hud/politics_*.png."""
    key = (law_name, category, size)
    if key in _law_icon_cache:
        return _law_icon_cache[key]
    base_dir = os.path.dirname(os.path.abspath(__file__))
    laws_dir = os.path.join(base_dir, "data", "laws")
    slug = law_name.lower().replace(" ", "_").replace("-", "_").replace("'", "")
    candidates = []
    if law_name in _LAW_ICON_ALIASES:
        candidates.append(os.path.join(laws_dir, _LAW_ICON_ALIASES[law_name]))
    candidates.extend([
        os.path.join(laws_dir, f"{law_name}.png"),
        os.path.join(laws_dir, f"Law_{slug}.png"),
    ])
    img = None
    for p in candidates:
        if os.path.exists(p):
            try:
                raw = pygame.image.load(p).convert_alpha()
                img = pygame.transform.smoothscale(raw, size)
                break
            except Exception:
                pass
    if img is None:
        cat_fallback = {
            "Governance Principles": "politics_upperhouse.png",
            "Distribution of Power": "politics_votingsys.png",
            "Citizenship":           "politics_votefran.png",
            "Church and State":      "politics_pluralism.png",
            "Bureaucracy":           "politics_admin_reform.png",
            "Army Model":            "politics_army_training.png",
            "Navy Model":            "politics_naval_training.png",
            "Internal Security":     "politics_officer_training.png",
            "Economic System":       "politics_industrial_construction.png",
            "Trade Policy":          "politics_finance_reform.png",
            "Taxation":              "icon_money_big.png",
            "Land Reform":           "politics_land_reform.png",
            "Colonization":          "politics_foreign_naval_units.png",
            "Policing":              "politics_revanchism.png",
            "Education System":      "politics_school.png",
            "Health System":         "politics_healthcare.png",
            "Free Speech":           "politics_pressrights.png",
            "Labor Rights":          "politics_safetyreg.png",
            "Children's Rights":     "politics_maxwork.png",
            "Rights of Women":       "politics_publicmeet.png",
            "Welfare":               "politics_pensions.png",
            "Migration":             "politics_transportation_system.png",
            "Slavery":               "politics_slavery.png",
            "Labor Associations":    "politics_tradeunions.png",
        }
        fb = cat_fallback.get(category)
        if fb:
            img = _load_vic2_tex(fb, size=size, alpha=True, folder="hud")
    _law_icon_cache[key] = img
    return img


def _load_army_icon(icon_id, size=(28, 28)):
    """Ưu tiên nạp icon Lục quân tùy chỉnh từ data/logo_army/<icon_id>.png, fallback về data/hud/."""
    key = (icon_id, size)
    if key in _army_icon_cache:
        return _army_icon_cache[key]
    base_dir = os.path.dirname(os.path.abspath(__file__))
    custom_path = os.path.join(base_dir, "data", "logo_army", f"{icon_id}.png")
    img = None
    if os.path.exists(custom_path):
        try:
            img = pygame.transform.smoothscale(pygame.image.load(custom_path).convert_alpha(), size)
        except Exception:
            img = None
    if img is None:
        fb_map = {
            "irregular_infantry": "politics_army_training.png",
            "line_infantry":      "politics_army_training.png",
            "skirmish_infantry":  "politics_training_methods.png",
            "trench_infantry":    "politics_military_constructions.png",
            "squad_infantry":     "politics_officer_training.png",
            "cannon_artillery":   "politics_foreign_weapons.png",
            "mobile_artillery":   "politics_foreign_weapons.png",
            "shrapnel_artillery": "politics_foreign_weapons.png",
            "siege_artillery":    "politics_military_constructions.png",
            "hussars":            "politics_officer_training.png",
            "dragoons":           "politics_officer_training.png",
            "cuirassiers":        "politics_officer_training.png",
            "lancers":            "politics_officer_training.png",
            "extra_supplies":     "icon_money_big.png",
            "forced_march":       "politics_transportation_system.png",
            "field_hospitals":    "politics_healthcare.png",
            "reconnaissance":     "politics_foreign_naval_units.png",
            "liquor_rations":     "SOL_prosperous.png",
            "machine_gunners":    "politics_foreign_weapons.png",
        }
        fb = fb_map.get(icon_id, "politics_army_training.png")
        img = _load_vic2_tex(fb, size=size, alpha=True, folder="hud")
    _army_icon_cache[key] = img
    return img


def get_flag(tag, mode="default", size=(72,48), overlord=None, game_state=None):
    gs = game_state or game_state_ref
    if overlord is None:
        overlord = get_overlord(tag, gs)

    c_obj = gs.countries.get(tag) if (gs and hasattr(gs, "countries")) else None
    # Đồng bộ mode: luôn ưu tiên chính thể thật của quốc gia khi gọi mặc định để cờ nhất quán 100% ở mọi bảng!
    if mode == "default" and c_obj is not None:
        mode = getattr(c_obj, "government", "default")

    # Ưu tiên tuyệt đối mã cờ Formable / Puppet lưu trên Country (KHÔNG BAO GIỜ mất khi đổi chính thể / cập nhật / lưu tải!)
    custom_ftag = None
    if c_obj is not None:
        custom_ftag = getattr(c_obj, "formed_flag_tag", None) or getattr(c_obj, "flag_source_tag", None)

    cache_key = (tag, mode, size, overlord, custom_ftag)
    if cache_key in _shaded_flags_cache:
        return _shaded_flags_cache[cache_key]

    img = None
    if custom_ftag:
        if custom_ftag not in _custom_flag_raw_cache:
            from engine.formables import load_flag_surface_by_tag
            fb_col = getattr(c_obj, "color", (120, 120, 120))
            fl_raw, _ = load_flag_surface_by_tag(custom_ftag, fallback_color=fb_col)
            _custom_flag_raw_cache[custom_ftag] = fl_raw
        img = _custom_flag_raw_cache.get(custom_ftag)

    if img is None:
        entry = _flags.get(tag, {})
        if not entry:
            return None
        if mode != "default":
            img = entry.get(mode) or entry.get(mode.lower()) or entry.get(mode.upper())
        if not img:
            img = entry.get("default")
        
    if img:
        scaled = pygame.transform.smoothscale(img, size).convert_alpha()

        if overlord:
            ov_entry = _flags.get(overlord, {})
            ov_mode = "default"
            if gs and overlord in getattr(gs, "countries", {}):
                ov_mode = getattr(gs.countries[overlord], "government", "default")
            ov_img = ov_entry.get(ov_mode) or ov_entry.get("default")
            if ov_img is not None:
                cw = max(8, int(size[0] * 0.48))
                ch = max(6, int(size[1] * 0.48))
                ov_scaled = pygame.transform.smoothscale(ov_img, (cw, ch)).convert_alpha()
                pygame.draw.rect(scaled, (238, 228, 198, 235), (0, 0, cw + 1, ch + 1))
                scaled.blit(ov_scaled, (0, 0))
                pygame.draw.rect(scaled, (26, 22, 18, 210), (0, 0, cw + 1, ch + 1), 1)

        apply_flag_shader(scaled)
        
        r_val = max(1, min(4, size[0] // 5, size[1] // 5))
        scaled = make_rounded_surface(scaled, r_val)
        
        _shaded_flags_cache[cache_key] = scaled
        return scaled
    return None

def draw_flag_or_tag(screen, fonts, tag, rect, game_state=None, mode="default"):
    fl = get_flag(tag, mode, size=(rect.width, rect.height), game_state=game_state)
    if fl:
        screen.blit(fl, rect.topleft)
    else:
        raw_c = (game_state.countries_data.get(tag, [100, 100, 100])
                 if game_state and hasattr(game_state, "countries_data") else [100, 100, 100])
        base = _rgb_color(raw_c)
        pygame.draw.rect(screen, base, rect, border_radius=3)
        pygame.draw.rect(screen, (0, 0, 0), rect, 1, border_radius=3)
        label = str(tag or "?")[:3].upper()
        label_s = fonts["sm"].render(label, True, C_WHITE)
        shadow_s = fonts["sm"].render(label, True, (0, 0, 0))
        label_rect = label_s.get_rect(center=rect.center)
        screen.blit(shadow_s, (label_rect.x + 1, label_rect.y + 1))
        screen.blit(label_s, label_rect.topleft)
    pygame.draw.rect(screen, C_BORDER, rect, 1, border_radius=3)

def avail_modes(tag):
    entry = _flags.get(tag, {})
    if not entry:
        return ["default"]
    modes = sorted(list(entry.keys()))
    modes = [m for m in modes if not m.lower().startswith("subject")]
    if "default" in modes:
        modes.remove("default")
    modes.insert(0, "default")
    return modes


# ── Border masks ──────────────────────────────────────
def generate_state_border_mask(original_image, color_to_province):
    """Tạo mask viền giữa các bang. Dùng numpy LUT để đạt tốc độ tối đa."""
    global _cached_state_borders_mask, _cached_u32_map
    if _cached_state_borders_mask is not None:
        return _cached_state_borders_mask
        
    arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
    h, w = arr.shape[:2]
    
    from engine.state_resource_loader import _color_to_state_cache

    state_lut = np.zeros(16777216, dtype=np.uint32)
    for rgb, prov in color_to_province.items():
        state = _color_to_state_cache.get(rgb)
        if state:
            state_lut[rgb[0]*65536 + rgb[1]*256 + rgb[2]] = hash(state.name) % (2**32) or 1

    if _cached_u32_map is None:
        # Build 32-bit keys safely using uint32 shifts to satisfy static type checkers
        _cached_u32_map = ((arr[:, :, 0].astype(np.uint32) << np.uint32(16)) |
                           (arr[:, :, 1].astype(np.uint32) << np.uint32(8)) |
                           arr[:, :, 2].astype(np.uint32))
    state_map = state_lut[_cached_u32_map]

    mask = np.zeros((h, w), dtype=bool)
    mask[:, 1:] |= (state_map[:, 1:] != state_map[:, :-1]) & (state_map[:, 1:] != 0) & (state_map[:, :-1] != 0)
    mask[1:, :] |= (state_map[1:, :] != state_map[:-1, :]) & (state_map[1:, :] != 0) & (state_map[:-1, :] != 0)
    mask &= (state_map != 0)
    _cached_state_borders_mask = mask
    return mask

def generate_province_border_mask(original_image, color_to_province, countries_data):
    """
    Tạo mask cho viền tỉnh, CHỆ vẽ viền giữa các tỉnh khác quốc gia.
    Dùng numpy LUT → nhanh hơn ~100x so với Python loop.
    """
    arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
    h, w = arr.shape[:2]

    owner_lut = np.zeros(16777216, dtype=np.uint32)
    for rgb, prov in color_to_province.items():
        owner = getattr(prov, 'owner', None)
        if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
            owner_lut[rgb[0]*65536 + rgb[1]*256 + rgb[2]] = hash(owner) % (2**32) or 1

    global _cached_u32_map
    if _cached_u32_map is None:
        # Use bit shifts with uint32 constants to avoid mixing numpy arrays and Python literals
        _cached_u32_map = ((arr[:, :, 0].astype(np.uint32) << np.uint32(16)) |
                           (arr[:, :, 1].astype(np.uint32) << np.uint32(8)) |
                           arr[:, :, 2].astype(np.uint32))
    owner_map = owner_lut[_cached_u32_map]

    mask = np.zeros((h, w), dtype=bool)
    mask[:, 1:] |= (owner_map[:, 1:] != owner_map[:, :-1]) & (owner_map[:, 1:] != 0) & (owner_map[:, :-1] != 0)
    mask[1:, :] |= (owner_map[1:, :] != owner_map[:-1, :]) & (owner_map[1:, :] != 0) & (owner_map[:-1, :] != 0)
    mask &= (owner_map != 0)
    return mask

def generate_province_border_mask_only(original_image, color_to_province):
    """Tạo mask viền cho TẤT CẢ các tỉnh. Dùng numpy LUT."""
    arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
    h, w = arr.shape[:2]

    prov_lut = np.zeros(16777216, dtype=np.uint32)
    for rgb, prov in color_to_province.items():
        prov_lut[rgb[0]*65536 + rgb[1]*256 + rgb[2]] = prov.id

    global _cached_u32_map
    if _cached_u32_map is None:
        _cached_u32_map = (arr[:,:,0].astype(np.uint32)*65536 +
                           arr[:,:,1].astype(np.uint32)*256 +
                           arr[:,:,2].astype(np.uint32))
    province_map = prov_lut[_cached_u32_map]

    mask = np.zeros((h, w), dtype=bool)
    mask[:, 1:] |= (province_map[:, 1:] != province_map[:, :-1]) & (province_map[:, 1:] != 0) & (province_map[:, :-1] != 0)
    mask[1:, :] |= (province_map[1:, :] != province_map[:-1, :]) & (province_map[1:, :] != 0) & (province_map[:-1, :] != 0)
    mask &= (province_map != 0)
    return mask


def generate_political_border_mask(original_image, color_to_province, countries_full):
    """Viền nhạt giữa các nước decentralized / unrecognized / colonial (giống Vic3). Dùng numpy LUT."""
    arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
    h, w = arr.shape[:2]

    oid_lut = np.zeros(16777216, dtype=np.uint32)
    col_lut = np.zeros(16777216, dtype=np.uint8)  # 1 = colonizable

    for rgb, prov in color_to_province.items():
        owner = getattr(prov, "owner", None)
        if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
            k = rgb[0]*65536 + rgb[1]*256 + rgb[2]
            oid_lut[k] = hash(owner) % (2**32) or 1
            ctype = countries_full.get(owner, {}).get("type", "recognized")
            col_lut[k] = 1 if ctype in COLONIZABLE_TYPES else 0

    global _cached_u32_map
    if _cached_u32_map is None:
        _cached_u32_map = (arr[:,:,0].astype(np.uint32)*65536 +
                           arr[:,:,1].astype(np.uint32)*256 +
                           arr[:,:,2].astype(np.uint32))
    oid = oid_lut[_cached_u32_map]
    col = col_lut[_cached_u32_map].astype(bool)

    mask = np.zeros((h, w), dtype=bool)
    diff_h = (oid[:, 1:] != oid[:, :-1]) & (oid[:, 1:] != 0) & (oid[:, :-1] != 0)
    col_h = col[:, 1:] | col[:, :-1]
    mask[:, 1:] |= diff_h & col_h
    mask[:, :-1] |= diff_h & col_h

    diff_v = (oid[1:, :] != oid[:-1, :]) & (oid[1:, :] != 0) & (oid[:-1, :] != 0)
    col_v = col[1:, :] | col[:-1, :]
    mask[1:, :] |= diff_v & col_v
    mask[:-1, :] |= diff_v & col_v
    return mask

# ── Map generation & Incremental Partial Patching + War Frontlines ──
_cached_pol_rgb: Any = None
_cached_owner_map: Any = None
_cached_top_owner_map: Any = None
_cached_map_mode: Any = None
_cached_war_sig: Any = None
_cached_orig_arr: Any = None
_cached_border_ver: int = -1
_cached_vassal_border: Any = None
_cached_nat_halo: Any = None
_cached_nat_dilated: Any = None
_map_topology_ver: int = 0
_map_mode_cache: dict = {}         # { mode: (sig, pygame.Surface) }
_war_front_cache: dict = {}
_frontline_click_rects: list = []
_army_token_rects: list = []
_selected_army_id: Any = None
_active_letter_modal: bool = False
_pending_war_confirm: Any = None
_active_battle_report_modal: bool = False
_search_open: bool = False
_search_query: str = ""
_projects_page: int = 0


def _compute_map_mode_sig(mode):
    """Chữ ký trạng thái gọn nhẹ để chuyển qua lại Map Mode 1/2/3 tức thì (<20ms) từ cache."""
    if mode == MAP_MODE_POLITICAL:
        return ("pol", _map_topology_ver, _compute_war_render_sig())
    if mode == MAP_MODE_DIPLOMACY and game_state_ref:
        p_tag = getattr(game_state_ref, "player_tag", None)
        pc = getattr(game_state_ref, "player_country", None)
        if pc and p_tag:
            ov_tags = tuple(sorted(
                t for t, co in (getattr(game_state_ref, "countries", {}) or {}).items()
                if p_tag in getattr(co, "subjects", set())
            ))
            rel_buckets = tuple(
                (t, 1 if r >= 35 else (-1 if r <= -45 else 0))
                for t, r in sorted(getattr(pc, "relations", {}).items())
                if r >= 35 or r <= -45
            )
            return (
                "diplo", _map_topology_ver, p_tag, ov_tags,
                tuple(sorted(getattr(pc, "at_war_with", set()))),
                tuple(sorted(getattr(pc, "subjects", set()))),
                tuple(sorted(getattr(pc, "allies", set()))),
                tuple(sorted(getattr(pc, "defense_pacts", set()))),
                tuple(sorted(getattr(pc, "power_bloc", set()))),
                rel_buckets,
            )
    if mode == MAP_MODE_EPIDEMIC and game_state_ref:
        epis = getattr(game_state_ref, "active_epidemics", {}) or {}
        epi_sig = tuple((dn, len(e.get("provinces", ()))) for dn, e in sorted(epis.items()))
        return ("epi", _map_topology_ver, epi_sig)
    return (mode, _map_topology_ver)


def _compute_war_render_sig():
    """Trả về chữ ký trạng thái chiến tranh của người chơi để quyết định có cần vẽ lại toàn bản đồ hay chỉ vá cục bộ."""
    if not game_state_ref:
        return None
    p_tag = getattr(game_state_ref, "player_tag", None)
    pc = getattr(game_state_ref, "player_country", None)
    if not p_tag or not pc or not getattr(pc, "at_war_with", None):
        return None
    active_wars_map = getattr(game_state_ref, "active_wars", {}) or {}
    for pair, w_info in active_wars_map.items():
        try:
            if p_tag in pair:
                return (
                    pair,
                    tuple(sorted(w_info.get("allies_a", set()))),
                    tuple(sorted(w_info.get("allies_b", set()))),
                )
        except TypeError:
            continue
    return None


def _build_subject_overlord_map():
    subject_to_overlord = {}
    if game_state_ref:
        countries_map = getattr(game_state_ref, "countries", {}) or {}
        for tag, country in countries_map.items():
            for subj in getattr(country, "subjects", set()):
                subject_to_overlord[subj] = tag
    return subject_to_overlord


def _resolve_top_overlord(t_in, subject_to_overlord):
    cur_t = t_in
    seen_t = set()
    while cur_t in subject_to_overlord and cur_t not in seen_t:
        seen_t.add(cur_t)
        cur_t = subject_to_overlord[cur_t]
    return cur_t


def generate_political_map(original_image, color_to_province, countries_data, countries_full, mode=MAP_MODE_POLITICAL):
    global _cached_orig_arr, _cached_u32_map
    cur_sig = _compute_map_mode_sig(mode)
    cached_entry = _map_mode_cache.get(mode)
    if cached_entry is not None and cached_entry[0] == cur_sig:
        return cached_entry[1]

    print(f"Dang to mau ban do (mode={mode})...")
    ow, oh = original_image.get_size()
    if _cached_orig_arr is None or _cached_orig_arr.shape[0] != oh or _cached_orig_arr.shape[1] != ow:
        _cached_orig_arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
        _cached_u32_map = None
    arr = _cached_orig_arr
    lut_r = np.zeros(16777216, dtype=np.uint8)
    lut_g = np.zeros(16777216, dtype=np.uint8)
    lut_b = np.zeros(16777216, dtype=np.uint8)
    in_lut = np.zeros(16777216, dtype=bool)

    active_war_info = None
    player_is_side_a = True
    player_war_pair = None
    subject_to_overlord = {}
    if game_state_ref:
        p_tag = getattr(game_state_ref, "player_tag", None)
        # Safely obtain mappings or fallback to empty dicts to avoid iterating None
        active_wars_map = getattr(game_state_ref, "active_wars", {}) or {}
        countries_map = getattr(game_state_ref, "countries", {}) or {}

        if p_tag and getattr(game_state_ref, "player_country", None) and getattr(game_state_ref.player_country, "at_war_with", False):
            for pair, w_info in active_wars_map.items():
                # pair might not be iterable in malformed data; guard against TypeError
                try:
                    if p_tag in pair:
                        active_war_info = w_info
                        player_is_side_a = (pair[0] == p_tag)
                        player_war_pair = pair
                        break
                except TypeError:
                    continue

        for tag, country in countries_map.items():
            for subj in getattr(country, 'subjects', set()):
                subject_to_overlord[subj] = tag

    p_tag_m = getattr(game_state_ref, "player_tag", None) if game_state_ref else None
    pc_m = getattr(game_state_ref, "player_country", None) if game_state_ref else None
    p_bloc_m = getattr(pc_m, "power_bloc", set()) if pc_m else set()

    def _top_overlord(t_in):
        cur_t = t_in
        seen_t = set()
        while cur_t in subject_to_overlord and cur_t not in seen_t:
            seen_t.add(cur_t)
            cur_t = subject_to_overlord[cur_t]
        return cur_t

    for rgb, prov in color_to_province.items():
        if getattr(prov,"is_sea",False):
            nr,ng,nb = C_SEA
        elif getattr(prov,"is_lake",False):
            nr,ng,nb = C_SEA  # Lakes same colour as sea
        else:
            owner = getattr(prov,"owner",None)
            if mode == MAP_MODE_DIPLOMACY and pc_m and p_tag_m:
                if owner == p_tag_m:
                    nr, ng, nb = (48, 168, 92)
                elif owner in getattr(pc_m, "at_war_with", set()):
                    nr, ng, nb = (205, 56, 56)
                elif owner in getattr(pc_m, "subjects", set()) or p_tag_m in getattr(countries_map.get(owner), "subjects", set()):
                    nr, ng, nb = (62, 188, 175)
                elif owner in getattr(pc_m, "allies", set()) or owner in getattr(pc_m, "defense_pacts", set()) or owner in p_bloc_m:
                    nr, ng, nb = (74, 152, 224)
                elif owner and owner in countries_data:
                    rel_d = pc_m.relations.get(owner, 0)
                    if rel_d >= 35:
                        nr, ng, nb = (118, 182, 118)
                    elif rel_d <= -45:
                        nr, ng, nb = (182, 92, 74)
                    else:
                        nr, ng, nb = (108, 114, 120)
                else:
                    nr, ng, nb = (158, 154, 144)
            elif mode == MAP_MODE_EPIDEMIC and game_state_ref:
                infected_color = None
                for d_name, epi in getattr(game_state_ref, "active_epidemics", {}).items():
                    if prov.id in epi["provinces"]:
                        template = epi.get("template")
                        if template:
                            dc = template["color"]
                            if owner and owner in countries_data:
                                oc = countries_data[owner]
                                nr = int(dc[0] * 0.7 + oc[0] * 0.3)
                                ng = int(dc[1] * 0.7 + oc[1] * 0.3)
                                nb = int(dc[2] * 0.7 + oc[2] * 0.3)
                            else:
                                nr = int(dc[0] * 0.7 + 80 * 0.3)
                                ng = int(dc[1] * 0.7 + 80 * 0.3)
                                nb = int(dc[2] * 0.7 + 80 * 0.3)
                            infected_color = (nr, ng, nb)
                            break
                if infected_color:
                    nr, ng, nb = infected_color
                else:
                    nr, ng, nb = (80, 80, 80)
            elif active_war_info and player_war_pair:
                # We are at war! Show war coloring
                war_leader_a, war_leader_b = player_war_pair
                allies_a = active_war_info.get("allies_a", set())
                allies_b = active_war_info.get("allies_b", set())
                
                side_player = allies_a | {war_leader_a} if player_is_side_a else allies_b | {war_leader_b}
                side_enemy = allies_b | {war_leader_b} if player_is_side_a else allies_a | {war_leader_a}
                
                if owner in side_player:
                    nr, ng, nb = (46, 125, 50)  # Green
                elif owner in side_enemy:
                    nr, ng, nb = (198, 40, 40)  # Red
                elif owner and owner in countries_data:
                    nr, ng, nb = (120, 120, 120)  # Gray for uninvolved
                else:
                    nr, ng, nb = C_LAND_EMPTY
            else:
                # Normal coloring (hỗ trợ cả chư hầu bậc 2 như Ấn Độ -> BIC -> GBR!)
                if countries_full.get(owner, {}).get("type") == "decentralized":
                    nr, ng, nb = C_DECENTRALIZED_BEIGE
                elif owner and owner in countries_data:
                    actual_owner = _top_overlord(owner)
                    v = countries_data.get(actual_owner, countries_data[owner])
                    nr, ng, nb = int(v[0]), int(v[1]), int(v[2])
                else:
                    nr, ng, nb = C_LAND_EMPTY

        k = rgb[0]*65536+rgb[1]*256+rgb[2]
        lut_r[k]=nr; lut_g[k]=ng; lut_b[k]=nb; in_lut[k]=True

    if _cached_u32_map is None:
        # Compose u32 keys using bit shifts (R<<16 | G<<8 | B)
        _cached_u32_map = ((arr[:, :, 0].astype(np.uint32) << np.uint32(16)) |
                           (arr[:, :, 1].astype(np.uint32) << np.uint32(8)) |
                           arr[:, :, 2].astype(np.uint32))
    u32 = _cached_u32_map
    mask = in_lut[u32]
    result = np.stack([
        np.where(mask, lut_r[u32], arr[:,:,0]),
        np.where(mask, lut_g[u32], arr[:,:,1]),
        np.where(mask, lut_b[u32], arr[:,:,2]),
    ], axis=2)

    if mode == MAP_MODE_PROVINCE_NAMES:
        border_mask = generate_province_border_mask_only(original_image, color_to_province)
        result[border_mask] = np.array([80, 80, 80], dtype=np.uint8)
    else:
        h, w = arr.shape[:2]

        # ── Victoria II Vintage Parchment Map Layer (cached once for fast redraws) ──
        global _cached_coast_mask, _cached_is_land_mask, _cached_coast_rings
        global _cached_vic2_paper_mul, _cached_vic2_ocean_rgb

        if _cached_coast_mask is None or _cached_is_land_mask is None:
            land_lut = np.zeros(16777216, dtype=np.uint8)
            for rgb, prov in color_to_province.items():
                if not getattr(prov, 'is_sea', False) and not getattr(prov, 'is_lake', False):
                    land_lut[rgb[0]*65536 + rgb[1]*256 + rgb[2]] = 1
            is_land = (land_lut[u32] != 0)
            coast_mask = np.zeros((h, w), dtype=bool)
            coast_mask[:, 1:] |= (is_land[:, 1:] != is_land[:, :-1])
            coast_mask[1:, :] |= (is_land[1:, :] != is_land[:-1, :])
            _cached_is_land_mask = is_land
            _cached_coast_mask = coast_mask

            # 3-ring coastal bathymetry glow on water (classic Vic2 atlas coastline!)
            def _dilate(m, steps=2):
                out = m.copy()
                for _ in range(steps):
                    nxt = out.copy()
                    nxt[:-1, :] |= out[1:, :]
                    nxt[1:, :] |= out[:-1, :]
                    nxt[:, :-1] |= out[:, 1:]
                    nxt[:, 1:] |= out[:, :-1]
                    out = nxt
                return out

            r1 = _dilate(coast_mask, 3) & (~is_land)
            r2 = _dilate(r1, 5) & (~is_land) & (~r1)
            r3 = _dilate(r2, 7) & (~is_land) & (~r1) & (~r2)
            _cached_coast_rings = (r1, r2, r3)
        else:
            is_land = _cached_is_land_mask
            coast_mask = _cached_coast_mask

        if _cached_vic2_paper_mul is None:
            try:
                from PIL import Image as _PILImage
                base_dir = os.path.dirname(os.path.abspath(__file__))
                paper_p = os.path.join(base_dir, "data", "vic2_gfx", "map", "map_overlay_tile.png")
                if os.path.exists(paper_p):
                    tile = np.array(_PILImage.open(paper_p).convert("L"), dtype=np.float32)
                    # Normalize gentle parchment fiber grain around 0.88..1.07
                    tile_mul = 1.0 + ((tile / 156.0) - 1.0) * 0.58
                    tile_mul = np.clip(tile_mul, 0.84, 1.08)
                    th, tw = tile_mul.shape
                    reps_y = (h + th - 1) // th
                    reps_x = (w + tw - 1) // tw
                    _cached_vic2_paper_mul = np.tile(tile_mul, (reps_y, reps_x))[:h, :w].astype(np.float32)
                else:
                    _cached_vic2_paper_mul = False

                water_p = os.path.join(base_dir, "data", "vic2_gfx", "map", "colormap_water.png")
                if os.path.exists(water_p):
                    w_im = _PILImage.open(water_p).convert("RGB").resize((w, h), _PILImage.Resampling.BILINEAR)
                    w_arr = np.array(w_im, dtype=np.float32)
                    # Blend Vic2 colormap_water with vintage parchment ocean slate-blue
                    ocean = w_arr * 0.55 + np.array([124.0, 146.0, 158.0], dtype=np.float32) * 0.45
                    if isinstance(_cached_vic2_paper_mul, np.ndarray):
                        ocean *= _cached_vic2_paper_mul[:, :, None]
                    # Apply 3-ring coastal glow
                    if _cached_coast_rings is not None:
                        r1, r2, r3 = _cached_coast_rings
                        ocean[r1] = np.clip(ocean[r1] + np.array([26.0, 24.0, 18.0]), 0, 255)
                        ocean[r2] = np.clip(ocean[r2] + np.array([14.0, 14.0, 10.0]), 0, 255)
                        ocean[r3] = np.clip(ocean[r3] + np.array([6.0, 6.0, 4.0]), 0, 255)
                    _cached_vic2_ocean_rgb = ocean.astype(np.uint8)
                else:
                    _cached_vic2_ocean_rgb = False
            except Exception as e:
                print(f"[Vic2 Map] Texture fallback: {e}")
                _cached_vic2_paper_mul = False
                _cached_vic2_ocean_rgb = False

        # Apply Victoria II Ocean texture
        if isinstance(_cached_vic2_ocean_rgb, np.ndarray):
            sea_mask = ~is_land
            result[sea_mask] = _cached_vic2_ocean_rgb[sea_mask]

        # Apply Victoria II Warm Parchment Tint & Paper Grain on Land
        if isinstance(_cached_vic2_paper_mul, np.ndarray):
            land_f = result[is_land].astype(np.float32)
            # Soften into vintage 19th-century atlas ink palette (84% nation + 16% parchment)
            land_f = land_f * 0.84 + np.array([226.0, 214.0, 190.0], dtype=np.float32) * 0.16
            land_f *= _cached_vic2_paper_mul[is_land, None]
            result[is_land] = np.clip(land_f, 0, 255).astype(np.uint8)

        # Tái sử dụng cache biên giới quốc gia & chư hầu khi chỉ đổi chế độ bản đồ (giảm 70%+ thời gian tô màu!)
        global _cached_pol_rgb, _cached_owner_map, _cached_top_owner_map, _cached_map_mode, _cached_war_sig
        global _cached_border_ver, _cached_vassal_border, _cached_nat_halo, _cached_nat_dilated

        if (
            _cached_border_ver == _map_topology_ver
            and _cached_vassal_border is not None
            and _cached_nat_halo is not None
            and _cached_nat_dilated is not None
            and _cached_nat_dilated.shape == (h, w)
        ):
            vassal_border = _cached_vassal_border
            nat_halo = _cached_nat_halo
            nat_dilated = _cached_nat_dilated
            owner_map = _cached_owner_map
            top_owner_map = _cached_top_owner_map
        else:
            # Xây dựng owner_map (trực tiếp) và top_owner_map (mẫu quốc tối cao) để phân biệt:
            # - Biên giới Quốc gia Độc lập + Đường bờ biển -> ĐẬM, SẮC NÉT (2-3px)
            # - Biên giới Thuộc địa / Chư hầu cùng một Đế quốc -> MỎNG NHẸ (1px)!
            owner_lut = np.zeros(16777216, dtype=np.uint32)
            top_owner_lut = np.zeros(16777216, dtype=np.uint32)
            for rgb, prov in color_to_province.items():
                owner = getattr(prov, 'owner', None)
                if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
                    k_o = rgb[0]*65536 + rgb[1]*256 + rgb[2]
                    owner_lut[k_o] = hash(owner) % (2**32) or 1
                    top_o = _top_overlord(owner)
                    top_owner_lut[k_o] = hash(top_o) % (2**32) or 1
            owner_map = owner_lut[u32]
            top_owner_map = top_owner_lut[u32]

            # 2a. Biên giới Quốc gia Độc lập (khác mẫu quốc tối cao!)
            sovereign_border = np.zeros((h, w), dtype=bool)
            s_diff_h = (top_owner_map[:, 1:] != top_owner_map[:, :-1]) & (top_owner_map[:, 1:] != 0) & (top_owner_map[:, :-1] != 0)
            s_diff_v = (top_owner_map[1:, :] != top_owner_map[:-1, :]) & (top_owner_map[1:, :] != 0) & (top_owner_map[:-1, :] != 0)
            sovereign_border[:, 1:] |= s_diff_h
            sovereign_border[1:, :] |= s_diff_v

            # 2b. Biên giới Chư hầu / Thuộc địa nội bộ (khác tag trực tiếp nhưng CÙNG mẫu quốc tối cao -> nét MỎNG 1px!)
            vassal_border = np.zeros((h, w), dtype=bool)
            v_diff_h = (owner_map[:, 1:] != owner_map[:, :-1]) & (top_owner_map[:, 1:] == top_owner_map[:, :-1]) & (owner_map[:, 1:] != 0) & (owner_map[:, :-1] != 0)
            v_diff_v = (owner_map[1:, :] != owner_map[:-1, :]) & (top_owner_map[1:, :] == top_owner_map[:-1, :]) & (owner_map[1:, :] != 0) & (owner_map[:-1, :] != 0)
            vassal_border[:, 1:] |= v_diff_h
            vassal_border[1:, :] |= v_diff_v
            vassal_border &= (~sovereign_border) & (~coast_mask)

            # 3. Biên giới Độc lập + Đường bờ biển ĐẬM đều & sắc nét như bản đồ Victoria!
            bold_border = sovereign_border | coast_mask
            nat_dilated = bold_border.copy()
            nat_dilated[:-1, :] |= bold_border[1:, :]
            nat_dilated[:, :-1] |= bold_border[:, 1:]
            nat_dilated[1:, :] |= bold_border[:-1, :]
            nat_dilated[:, 1:] |= bold_border[:, :-1]

            nat_halo = nat_dilated.copy()
            nat_halo[:-1, :] |= nat_dilated[1:, :]
            nat_halo[:, :-1] |= nat_dilated[:, 1:]
            nat_halo[1:, :] |= nat_dilated[:-1, :]
            nat_halo[:, 1:] |= nat_dilated[:, :-1]
            nat_halo &= (~nat_dilated) & is_land

            _cached_owner_map = owner_map
            _cached_top_owner_map = top_owner_map
            _cached_vassal_border = vassal_border
            _cached_nat_halo = nat_halo
            _cached_nat_dilated = nat_dilated
            _cached_border_ver = _map_topology_ver

        # Vẽ biên giới Chư hầu / Thuộc địa MỎNG 1px + Biên giới Độc lập ĐẬM
        result[vassal_border] = (result[vassal_border].astype(np.float32) * 0.58).astype(np.uint8)
        result[nat_halo] = (result[nat_halo].astype(np.float32) * 0.72).astype(np.uint8)
        result[nat_dilated] = np.array([32, 26, 20], dtype=np.uint8)

        if mode == MAP_MODE_POLITICAL:
            _cached_pol_rgb = result.copy()
            _cached_map_mode = mode
            _cached_war_sig = _compute_war_render_sig()

    print("-> Hoan tat!")
    out_surf = pygame.surfarray.make_surface(result.transpose(1, 0, 2))
    _map_mode_cache[mode] = (cur_sig, out_surf)
    return out_surf


def patch_political_map_dirty(pol_map, color_to_province, countries_data, countries_full, dirty_colors, mode=MAP_MODE_POLITICAL):
    """Vá bản đồ CỤC BỘ (Incremental Partial Redraw) — CHỈ vẽ lại vùng bounding-box quanh các tỉnh thay đổi chủ!
    Tốc độ ~15-45ms thay vì vẽ lại toàn bộ 8192x3616 pixel (3,000ms+).
    Trả về pygame.Rect vùng đã vá nếu thành công, hoặc None nếu cần fallback vẽ toàn bộ.
    """
    global _cached_pol_rgb, _cached_owner_map, _cached_top_owner_map, _cached_map_mode, _cached_war_sig
    if (
        not dirty_colors
        or mode != MAP_MODE_POLITICAL
        or _cached_map_mode != MAP_MODE_POLITICAL
        or not isinstance(_cached_pol_rgb, np.ndarray)
        or not isinstance(_cached_u32_map, np.ndarray)
        or not isinstance(_cached_owner_map, np.ndarray)
        or not isinstance(_cached_top_owner_map, np.ndarray)
        or not isinstance(_cached_is_land_mask, np.ndarray)
        or not isinstance(_cached_coast_mask, np.ndarray)
    ):
        return None

    # Nếu vừa vào/thoát chiến tranh hoặc đổi danh sách đồng minh tham chiến -> cần vẽ lại toàn bộ màu chiến tranh
    cur_war_sig = _compute_war_render_sig()
    if cur_war_sig != _cached_war_sig:
        return None

    u32 = _cached_u32_map
    h, w = u32.shape

    # Tìm bounding box của các tỉnh dirty cực nhanh trên lưới giảm mẫu 4x (~15-35ms thay vì quét 30M pixel!)
    dirty_lut = np.zeros(16777216, dtype=bool)
    for rgb in dirty_colors:
        if rgb and len(rgb) >= 3:
            dirty_lut[(int(rgb[0]) << 16) | (int(rgb[1]) << 8) | int(rgb[2])] = True
    bstep = 4
    dirty_sub = dirty_lut[u32[::bstep, ::bstep]]
    row_any = np.any(dirty_sub, axis=1)
    if not np.any(row_any):
        # Fallback cho tỉnh siêu nhỏ (<4px) nếu lọt lưới 4x
        dirty_mask = dirty_lut[u32]
        row_any = np.any(dirty_mask, axis=1)
        if not np.any(row_any):
            return None
        col_any = np.any(dirty_mask, axis=0)
        ys = np.nonzero(row_any)[0]
        xs = np.nonzero(col_any)[0]
        pad = 8
        y0 = max(0, int(ys[0]) - pad)
        y1 = min(h, int(ys[-1]) + 1 + pad)
        x0 = max(0, int(xs[0]) - pad)
        x1 = min(w, int(xs[-1]) + 1 + pad)
    else:
        col_any = np.any(dirty_sub, axis=0)
        ys = np.nonzero(row_any)[0]
        xs = np.nonzero(col_any)[0]
        pad = 12
        y0 = max(0, int(ys[0]) * bstep - pad)
        y1 = min(h, int(ys[-1] + 1) * bstep + pad)
        x0 = max(0, int(xs[0]) * bstep - pad)
        x1 = min(w, int(xs[-1] + 1) * bstep + pad)

    # Nếu vùng vá quá lớn (>55% diện tích thế giới) thì vẽ lại toàn bộ cho gọn
    if (y1 - y0) * (x1 - x0) > int(h * w * 0.55):
        return None

    sub_u32 = u32[y0:y1, x0:x1]
    sub_land = _cached_is_land_mask[y0:y1, x0:x1]
    sub_coast = _cached_coast_mask[y0:y1, x0:x1]
    sh_p, sw_p = sub_u32.shape

    subject_to_overlord = _build_subject_overlord_map()

    # Kiểm tra chế độ chiến tranh đang bật hay không
    active_war_info = None
    player_is_side_a = True
    player_war_pair = None
    if cur_war_sig is not None and game_state_ref:
        p_tag = getattr(game_state_ref, "player_tag", None)
        player_war_pair = cur_war_sig[0]
        active_war_info = (getattr(game_state_ref, "active_wars", {}) or {}).get(player_war_pair)
        player_is_side_a = (player_war_pair[0] == p_tag)

    # Chỉ lặp qua các màu tỉnh THỰC SỰ CÓ MẶT trong vùng cắt (thường chỉ ~40-250 tỉnh thay vì 40,000!)
    uniq_u32 = np.unique(sub_u32)
    sub_res = _cached_pol_rgb[y0:y1, x0:x1].copy()
    sub_owner = _cached_owner_map[y0:y1, x0:x1].copy()
    sub_top = _cached_top_owner_map[y0:y1, x0:x1].copy()

    # Bảng tra nhanh cục bộ bằng chỉ số rút gọn (searchsorted)
    n_u = len(uniq_u32)
    col_r = np.zeros(n_u, dtype=np.uint8)
    col_g = np.zeros(n_u, dtype=np.uint8)
    col_b = np.zeros(n_u, dtype=np.uint8)
    has_col = np.zeros(n_u, dtype=bool)
    own_id_arr = np.zeros(n_u, dtype=np.uint32)
    top_id_arr = np.zeros(n_u, dtype=np.uint32)

    for idx_u, kv in enumerate(uniq_u32.tolist()):
        rgb_k = ((kv >> 16) & 255, (kv >> 8) & 255, kv & 255)
        prov = color_to_province.get(rgb_k)
        if prov is None:
            continue
        if getattr(prov, "is_sea", False) or getattr(prov, "is_lake", False):
            nr, ng, nb = C_SEA
        else:
            owner = getattr(prov, "owner", None)
            if active_war_info and player_war_pair:
                wl_a, wl_b = player_war_pair
                al_a = active_war_info.get("allies_a", set())
                al_b = active_war_info.get("allies_b", set())
                side_p = (al_a | {wl_a}) if player_is_side_a else (al_b | {wl_b})
                side_e = (al_b | {wl_b}) if player_is_side_a else (al_a | {wl_a})
                if owner in side_p:
                    nr, ng, nb = (46, 125, 50)
                elif owner in side_e:
                    nr, ng, nb = (198, 40, 40)
                elif owner and owner in countries_data:
                    nr, ng, nb = (120, 120, 120)
                else:
                    nr, ng, nb = C_LAND_EMPTY
            else:
                if countries_full.get(owner, {}).get("type") == "decentralized":
                    nr, ng, nb = C_DECENTRALIZED_BEIGE
                elif owner and owner in countries_data:
                    top_o = _resolve_top_overlord(owner, subject_to_overlord)
                    v = countries_data.get(top_o, countries_data[owner])
                    nr, ng, nb = int(v[0]), int(v[1]), int(v[2])
                else:
                    nr, ng, nb = C_LAND_EMPTY
            if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
                own_id_arr[idx_u] = hash(owner) % (2**32) or 1
                top_o2 = _resolve_top_overlord(owner, subject_to_overlord)
                top_id_arr[idx_u] = hash(top_o2) % (2**32) or 1
        col_r[idx_u] = nr
        col_g[idx_u] = ng
        col_b[idx_u] = nb
        has_col[idx_u] = True

    idx_map = np.searchsorted(uniq_u32, sub_u32)
    m_valid = has_col[idx_map]
    sub_res[:, :, 0] = np.where(m_valid, col_r[idx_map], sub_res[:, :, 0])
    sub_res[:, :, 1] = np.where(m_valid, col_g[idx_map], sub_res[:, :, 1])
    sub_res[:, :, 2] = np.where(m_valid, col_b[idx_map], sub_res[:, :, 2])
    sub_owner = own_id_arr[idx_map]
    sub_top = top_id_arr[idx_map]

    # Áp lại chất liệu biển & giấy da cổ Victoria II chỉ trong vùng cắt
    if isinstance(_cached_vic2_ocean_rgb, np.ndarray):
        sub_sea = ~sub_land
        sub_res[sub_sea] = _cached_vic2_ocean_rgb[y0:y1, x0:x1][sub_sea]
    if isinstance(_cached_vic2_paper_mul, np.ndarray):
        land_f = sub_res[sub_land].astype(np.float32)
        land_f = land_f * 0.84 + np.array([226.0, 214.0, 190.0], dtype=np.float32) * 0.16
        land_f *= _cached_vic2_paper_mul[y0:y1, x0:x1][sub_land, None]
        sub_res[sub_land] = np.clip(land_f, 0, 255).astype(np.uint8)

    # Cập nhật bản đồ chủ quyền toàn cục tại vùng vá
    _cached_owner_map[y0:y1, x0:x1] = sub_owner
    _cached_top_owner_map[y0:y1, x0:x1] = sub_top

    # Tính lại biên giới Quốc gia Độc lập + Chư hầu + Đường bờ biển CHỈ trên lát cắt nhỏ
    sov_b = np.zeros((sh_p, sw_p), dtype=bool)
    s_dh = (sub_top[:, 1:] != sub_top[:, :-1]) & (sub_top[:, 1:] != 0) & (sub_top[:, :-1] != 0)
    s_dv = (sub_top[1:, :] != sub_top[:-1, :]) & (sub_top[1:, :] != 0) & (sub_top[:-1, :] != 0)
    sov_b[:, 1:] |= s_dh
    sov_b[1:, :] |= s_dv

    vas_b = np.zeros((sh_p, sw_p), dtype=bool)
    v_dh = (sub_owner[:, 1:] != sub_owner[:, :-1]) & (sub_top[:, 1:] == sub_top[:, :-1]) & (sub_owner[:, 1:] != 0) & (sub_owner[:, :-1] != 0)
    v_dv = (sub_owner[1:, :] != sub_owner[:-1, :]) & (sub_top[1:, :] == sub_top[:-1, :]) & (sub_owner[1:, :] != 0) & (sub_owner[:-1, :] != 0)
    vas_b[:, 1:] |= v_dh
    vas_b[1:, :] |= v_dv
    vas_b &= (~sov_b) & (~sub_coast)
    sub_res[vas_b] = (sub_res[vas_b].astype(np.float32) * 0.58).astype(np.uint8)

    bold_b = sov_b | sub_coast
    nat_d = bold_b.copy()
    nat_d[:-1, :] |= bold_b[1:, :]
    nat_d[:, :-1] |= bold_b[:, 1:]
    nat_d[1:, :] |= bold_b[:-1, :]
    nat_d[:, 1:] |= bold_b[:, :-1]

    nat_h = nat_d.copy()
    nat_h[:-1, :] |= nat_d[1:, :]
    nat_h[:, :-1] |= nat_d[:, 1:]
    nat_h[1:, :] |= nat_d[:-1, :]
    nat_h[:, 1:] |= nat_d[:, :-1]
    nat_h &= (~nat_d) & sub_land
    sub_res[nat_h] = (sub_res[nat_h].astype(np.float32) * 0.72).astype(np.uint8)
    sub_res[nat_d] = np.array([32, 26, 20], dtype=np.uint8)

    # Cắt bỏ viền rìa 2px bị cụt (chỉ giữ phần lõi sạch khi không sát mép bản đồ)
    iy0 = 2 if y0 > 0 else 0
    iy1 = sh_p - 2 if y1 < h else sh_p
    ix0 = 2 if x0 > 0 else 0
    ix1 = sw_p - 2 if x1 < w else sw_p
    if iy1 <= iy0 or ix1 <= ix0:
        iy0, iy1, ix0, ix1 = 0, sh_p, 0, sw_p

    py0, py1 = y0 + iy0, y0 + iy1
    px0, px1 = x0 + ix0, x0 + ix1
    clean_patch = sub_res[iy0:iy1, ix0:ix1]
    _cached_pol_rgb[py0:py1, px0:px1] = clean_patch

    patch_surf = pygame.surfarray.make_surface(clean_patch.transpose(1, 0, 2))
    pol_map.blit(patch_surf, (px0, py0))
    return pygame.Rect(px0, py0, px1 - px0, py1 - py0)


def get_war_frontline_overlay(original_map, color_to_province, game_state, pair, war_info):
    """Tạo overlay tuyến mặt trận chiến tranh phát sáng vàng kiểu Victoria 3 giữa 2 phe đang giao chiến."""
    global _cached_u32_map
    if _cached_u32_map is None:
        arr_tmp = pygame.surfarray.array3d(original_map).transpose(1, 0, 2)
        _cached_u32_map = (
            (arr_tmp[:, :, 0].astype(np.uint32) << np.uint32(16))
            | (arr_tmp[:, :, 1].astype(np.uint32) << np.uint32(8))
            | arr_tmp[:, :, 2].astype(np.uint32)
        )
    u32 = _cached_u32_map
    h, w = u32.shape

    tag_a, tag_b = pair
    side_a = {tag_a} | set(war_info.get("allies_a", set()))
    side_b = {tag_b} | set(war_info.get("allies_b", set()))
    occ_a = tuple(sorted(war_info.get("occupied_by_a", [])))
    occ_b = tuple(sorted(war_info.get("occupied_by_b", [])))
    cache_key = (pair, tuple(sorted(side_a)), tuple(sorted(side_b)), occ_a, occ_b)
    if cache_key in _war_front_cache:
        return _war_front_cache[cache_key]

    # Xây dựng mask 2 phe bằng LUT trên lưới giảm mẫu 2x (4096x1808) để siêu mượt (<25ms)
    step = 2
    sub_u32 = u32[::step, ::step]
    sh_s, sw_s = sub_u32.shape
    side_lut = np.zeros(16777216, dtype=np.uint8)
    for rgb, prov in color_to_province.items():
        if getattr(prov, "is_sea", False) or getattr(prov, "is_lake", False):
            continue
        own = getattr(prov, "owner", None)
        if own in side_a:
            side_lut[(rgb[0] << 16) | (rgb[1] << 8) | rgb[2]] = 1
        elif own in side_b:
            side_lut[(rgb[0] << 16) | (rgb[1] << 8) | rgb[2]] = 2

    smap = side_lut[sub_u32]
    m_a = (smap == 1)
    m_b = (smap == 2)

    # Tìm biên giới trực tiếp giữa phe A và phe B (giãn 1px để bắt trọn đường biên giới)
    a_near_b = np.zeros((sh_s, sw_s), dtype=bool)
    b_near_a = np.zeros((sh_s, sw_s), dtype=bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ys_dst = slice(max(0, dy), sh_s + min(0, dy))
        xs_dst = slice(max(0, dx), sw_s + min(0, dx))
        ys_src = slice(max(0, -dy), sh_s + min(0, -dy))
        xs_src = slice(max(0, -dx), sw_s + min(0, -dx))
        a_near_b[ys_dst, xs_dst] |= (m_a[ys_dst, xs_dst] & m_b[ys_src, xs_src])
        b_near_a[ys_dst, xs_dst] |= (m_b[ys_dst, xs_dst] & m_a[ys_src, xs_src])

    front_core = a_near_b | b_near_a
    fys, fxs = np.nonzero(front_core)

    # Tính tâm 2 phe để đặt pill quân số đúng bên trái / phải của mặt trận
    ays, axs = np.nonzero(m_a)
    bys, bxs = np.nonzero(m_b)
    center_a = (float(np.mean(axs)) * step, float(np.mean(ays)) * step) if len(axs) > 0 else (w * 0.45, h * 0.5)
    center_b = (float(np.mean(bxs)) * step, float(np.mean(bys)) * step) if len(bxs) > 0 else (w * 0.55, h * 0.5)

    surf_info = None
    if len(fxs) > 0:
        # Lấy điểm giữa mặt trận (median trên chính tuyến mặt trận để biểu tượng kiếm luôn nằm ngay trên chiến tuyến!)
        mid_idx = len(fxs) // 2
        order_f = np.argsort(fys * 10000 + fxs)
        pick_i = int(order_f[mid_idx])
        mid_x = float(fxs[pick_i]) * step
        mid_y = float(fys[pick_i]) * step

        pad_f = 10
        fy0 = max(0, int(np.min(fys)) - pad_f)
        fy1 = min(sh_s, int(np.max(fys)) + 1 + pad_f)
        fx0 = max(0, int(np.min(fxs)) - pad_f)
        fx1 = min(sw_s, int(np.max(fxs)) + 1 + pad_f)

        crop = front_core[fy0:fy1, fx0:fx1]
        def _dil1(m):
            o = m.copy()
            o[:-1, :] |= m[1:, :]
            o[1:, :] |= m[:-1, :]
            o[:, :-1] |= m[:, 1:]
            o[:, 1:] |= m[:, :-1]
            return o
        ring1 = _dil1(crop)
        ring2 = _dil1(_dil1(ring1))
        ring3 = _dil1(_dil1(ring2))

        ch, cw = crop.shape
        rgba = np.zeros((ch, cw, 4), dtype=np.uint8)
        # Vầng sáng vàng hổ phách kiểu Victoria 3!
        rgba[ring3] = (235, 145, 35, 78)
        rgba[ring2] = (255, 190, 52, 165)
        rgba[ring1] = (255, 224, 96, 232)
        rgba[crop] = (255, 248, 196, 255)

        raw_s = pygame.image.frombuffer(rgba.tobytes(), (cw, ch), "RGBA").convert_alpha()
        # Scale lại đúng tọa độ bản đồ 1:1
        full_s = pygame.transform.smoothscale(raw_s, (cw * step, ch * step))
        surf_info = (full_s, (fx0 * step, fy0 * step))
    else:
        # Chiến tranh hải quân / cách biển -> đặt biểu tượng ở trung điểm 2 phe
        mid_x = (center_a[0] + center_b[0]) * 0.5
        mid_y = (center_a[1] + center_b[1]) * 0.5

    res = {
        "surf_info": surf_info,
        "mid": (mid_x, mid_y),
        "center_a": center_a,
        "center_b": center_b,
        "has_land_front": len(fxs) > 0,
    }
    _war_front_cache[cache_key] = res
    return res


def draw_war_frontlines_on_map(screen, fonts, original_map, color_to_province, game_state, cam_x, cam_y, zoom, sw2):
    """Vẽ tuyến mặt trận phát sáng vàng + biểu tượng Kiếm chéo + Chỉ số Ưu thế (+/-) + Pill tiểu đoàn Xanh/Đỏ kiểu Victoria 3!"""
    global _frontline_click_rects
    _frontline_click_rects = []

    p_tag = getattr(game_state, "player_tag", None)
    active_wars = getattr(game_state, "active_wars", None) or {}
    if not p_tag or not active_wars:
        return

    sw_scr, sh_scr = screen.get_size()
    for pair, war_info in list(active_wars.items()):
        try:
            if p_tag not in pair:
                continue
        except TypeError:
            continue
        tag_a, tag_b = pair
        c_a = game_state.countries.get(tag_a)
        c_b = game_state.countries.get(tag_b)
        if not c_a or not c_b:
            continue

        ov = get_war_frontline_overlay(original_map, color_to_province, game_state, pair, war_info)

        # 1. Vẽ dải biên giới mặt trận phát sáng vàng trên bản đồ
        if ov["surf_info"] is not None:
            f_surf, (fx0, fy0) = ov["surf_info"]
            sc_fw = max(1, int(f_surf.get_width() * zoom))
            sc_fh = max(1, int(f_surf.get_height() * zoom))
            sc_f = pygame.transform.scale(f_surf, (sc_fw, sc_fh))
            for ox_w in (0, -sw2, sw2):
                dx = int(cam_x + fx0 * zoom) + ox_w
                dy = int(cam_y + fy0 * zoom)
                if dx + sc_fw >= 0 and dx <= sw_scr and dy + sc_fh >= 0 and dy <= sh_scr:
                    screen.blit(sc_f, (dx, dy))

        # 2. Tính quân số & điểm ưu thế mặt trận (dạng +18 / -17 giống Victoria 3!)
        player_is_a = (tag_a == p_tag)
        al_a = war_info.get("allies_a", set())
        al_b = war_info.get("allies_b", set())
        army_a = c_a.army_size + sum(game_state.countries[t].army_size for t in al_a if t in game_state.countries)
        army_b = c_b.army_size + sum(game_state.countries[t].army_size for t in al_b if t in game_state.countries)
        my_army = army_a if player_is_a else army_b
        en_army = army_b if player_is_a else army_a

        my_bat = max(1, my_army // 1000)
        en_bat = max(1, en_army // 1000)
        tot_bat = max(1, my_bat + en_bat)
        adv_ratio = (my_bat - en_bat) / tot_bat
        fp = war_info.get("front_progress", 0.0)
        fp_my = fp if player_is_a else -fp
        adv_score = int(round(adv_ratio * 60.0 + fp_my * 0.25))
        adv_score = max(-99, min(99, adv_score))

        # Xác định bên trái / bên phải cho pill Xanh (phe ta) và Đỏ (phe địch)
        my_cx = ov["center_a"][0] if player_is_a else ov["center_b"][0]
        en_cx = ov["center_b"][0] if player_is_a else ov["center_a"][0]
        my_on_left = (my_cx <= en_cx)

        mid_x, mid_y = ov["mid"]
        for ox_w in (0, -sw2, sw2):
            sx = int(cam_x + mid_x * zoom) + ox_w
            sy = int(cam_y + mid_y * zoom)
            if sx < -120 or sx > sw_scr + 120 or sy < HUD_H - 30 or sy > sh_scr + 60:
                continue

            # Vẽ Pill quân số Xanh (Phe ta) & Đỏ (Phe địch) 2 bên biểu tượng kiếm
            def _draw_bat_pill(cx_p, cy_p, count_val, is_friendly):
                pw_b, ph_b = 52, 24
                pr_b = pygame.Rect(cx_p - pw_b // 2, cy_p - ph_b // 2, pw_b, ph_b)
                bg_b = (38, 128, 62) if is_friendly else (168, 44, 42)
                bd_b = (155, 240, 175) if is_friendly else (250, 160, 150)
                pygame.draw.rect(screen, (14, 16, 18), pr_b.inflate(4, 4), border_radius=12)
                pygame.draw.rect(screen, bg_b, pr_b, border_radius=10)
                pygame.draw.rect(screen, bd_b, pr_b, 1, border_radius=10)
                # Chấm biểu tượng quân đội nhỏ bên trái số
                pygame.draw.circle(screen, (245, 235, 195), (pr_b.x + 11, pr_b.centery), 3)
                txt_b = fonts["sm"].render(f"{count_val}", True, C_WHITE)
                screen.blit(txt_b, txt_b.get_rect(center=(pr_b.centerx + 5, pr_b.centery)))

            left_x = sx - 56
            right_x = sx + 56
            if my_on_left:
                _draw_bat_pill(left_x, sy, my_bat, True)
                _draw_bat_pill(right_x, sy, en_bat, False)
            else:
                _draw_bat_pill(left_x, sy, en_bat, False)
                _draw_bat_pill(right_x, sy, my_bat, True)

            # Biểu tượng tròn Chiến tuyến Kiếm chéo kiểu Victoria 3
            rad = 20
            pygame.draw.circle(screen, (18, 14, 12), (sx, sy), rad + 3)
            pygame.draw.circle(screen, (48, 36, 26), (sx, sy), rad)
            pygame.draw.circle(screen, (238, 196, 86), (sx, sy), rad, 2)
            # 2 thanh kiếm vàng bắt chéo sắc nét
            pygame.draw.line(screen, (248, 224, 142), (sx - 9, sy - 9), (sx + 9, sy + 9), 3)
            pygame.draw.line(screen, (248, 224, 142), (sx + 9, sy - 9), (sx - 9, sy + 9), 3)
            # Chuôi kiếm
            pygame.draw.line(screen, (212, 160, 56), (sx - 11, sy + 5), (sx - 5, sy + 11), 2)
            pygame.draw.line(screen, (212, 160, 56), (sx + 5, sy + 11), (sx + 11, sy + 5), 2)

            # Badge điểm ưu thế (+18 xanh / -17 đỏ) ngay dưới vòng kiếm
            adv_str = f"{adv_score:+d}" if adv_score != 0 else "0"
            adv_bg = (32, 118, 56) if adv_score >= 0 else (158, 38, 38)
            adv_fg = (225, 255, 230) if adv_score >= 0 else (255, 225, 220)
            adv_r = pygame.Rect(sx - 22, sy + 16, 44, 19)
            pygame.draw.rect(screen, (16, 14, 12), adv_r.inflate(2, 2), border_radius=8)
            pygame.draw.rect(screen, adv_bg, adv_r, border_radius=7)
            pygame.draw.rect(screen, C_GOLD, adv_r, 1, border_radius=7)
            adv_s = fonts["sm"].render(adv_str, True, adv_fg)
            screen.blit(adv_s, adv_s.get_rect(center=adv_r.center))

            # Vùng click mở thẳng Bảng Chiến tranh
            click_r = pygame.Rect(sx - 82, sy - 24, 164, 62)
            _frontline_click_rects.append((click_r, pair))


def draw_armies_and_battles_on_map(screen, fonts, original_map, color_to_province, game_state, cam_x, cam_y, zoom, sw2):
    """Vẽ Quân đoàn trên bản đồ, Mũi tên Hành quân & Bong bóng Giao tranh HOI4/AoH3 (Bước 3)."""
    global _army_token_rects, _selected_army_id
    _army_token_rects = []

    p_tag = getattr(game_state, "player_tag", None)
    pc = getattr(game_state, "player_country", None)
    if not p_tag or not pc:
        return

    from engine.armies_map import ensure_state_graph_and_centers, ensure_armies_attrs, sync_country_armies
    centers, _adj = ensure_state_graph_and_centers(
        game_state, original_map=original_map, u32_map=_cached_u32_map, color_to_province=color_to_province
    )
    ensure_armies_attrs(game_state)

    sync_country_armies(pc, game_state)
    war_enemies = set(getattr(pc, "at_war_with", set()) or set())
    allies_set = set(getattr(pc, "allies", set()) or set()) | set(getattr(pc, "subjects", set()) or set())
    for t_sync in (war_enemies | allies_set):
        if t_sync in game_state.countries:
            sync_country_armies(game_state.countries[t_sync], game_state)

    sw_scr, sh_scr = screen.get_size()
    by_state_offsets = {}

    # Chỉ hiển thị Quân đoàn của Người chơi & Kẻ địch đang giao chiến (giữ bản đồ sạch sẽ kiểu Victoria 3!)
    visible_tags = {p_tag} | war_enemies

    ic_manpower = _load_vic2_tex("map_army_manpower.png", size=(15, 15), alpha=True, folder="hud")
    ic_battle = _load_vic2_tex("map_battle_icon.png", size=(24, 24), alpha=True, folder="hud")

    # 1. Vẽ Mũi tên Hành quân (Movement Arrows) tinh tế kiểu Victoria 3 + ETA theo lượt
    from engine.army_system import ensure_army_composition as _eac_arr
    for tag in visible_tags:
        corps = game_state.field_armies.get(tag, [])
        is_mine = (tag == p_tag)
        arrow_col = (224, 186, 86) if is_mine else (210, 74, 70)
        for a in corps:
            path = a.get("path") or []
            if not path or a["men"] <= 0:
                continue
            pts_map = [centers.get(a["state"])] + [centers.get(sn) for sn in path]
            pts_map = [pt for pt in pts_map if pt is not None]
            if len(pts_map) < 2:
                continue
            c_tag_o = game_state.countries.get(tag)
            comp_t = _eac_arr(c_tag_o) if c_tag_o else {}
            has_rail_t = bool(c_tag_o and any(
                b.type == "railway" for st in getattr(c_tag_o, "states", {}).values() for b in getattr(st, "buildings", [])
            ))
            steps_pt = 2 if ("forced_march" in comp_t.get("mobilization", []) or has_rail_t) else 1
            eta_turns = max(1, (len(path) + steps_pt - 1) // steps_pt)
            for ox_w in (0, -sw2, sw2):
                scr_pts = [(int(cam_x + mx_p * zoom) + ox_w, int(cam_y + my_p * zoom)) for mx_p, my_p in pts_map]
                if all(px < -80 or px > sw_scr + 80 for px, _ in scr_pts):
                    continue
                pygame.draw.lines(screen, (22, 20, 18), False, scr_pts, 4)
                pygame.draw.lines(screen, arrow_col, False, scr_pts, 2)
                p1, p2 = scr_pts[-2], scr_pts[-1]
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
                ux, uy = dx / dist, dy / dist
                perp_x, perp_y = -uy, ux
                tip = p2
                left_pt = (int(p2[0] - ux * 10 + perp_x * 5), int(p2[1] - uy * 10 + perp_y * 5))
                right_pt = (int(p2[0] - ux * 10 - perp_x * 5), int(p2[1] - uy * 10 - perp_y * 5))
                pygame.draw.polygon(screen, arrow_col, [tip, left_pt, right_pt])

                mid_seg = scr_pts[len(scr_pts) // 2]
                eta_s = fonts["sm"].render(f"~{eta_turns}L", True, C_GOLD if is_mine else C_WHITE)
                eta_r = pygame.Rect(mid_seg[0] - eta_s.get_width() // 2 - 4, mid_seg[1] - 9, eta_s.get_width() + 8, 17)
                pygame.draw.rect(screen, (20, 26, 24), eta_r, border_radius=4)
                pygame.draw.rect(screen, arrow_col, eta_r, 1, border_radius=4)
                screen.blit(eta_s, (eta_r.x + 4, eta_r.y + 1))

    # 2. Vẽ Quân đoàn trên bản đồ theo phong cách Thẻ Đồng/Đá Victoria 3 (không dùng hộp xanh chói!)
    for tag in visible_tags:
        corps = game_state.field_armies.get(tag, [])
        is_mine = (tag == p_tag)
        is_enemy = (tag in war_enemies)
        fl_s = get_flag(tag, getattr(game_state, "player_mode", "default") if is_mine else "default", size=(18, 12), game_state=game_state)
        accent_c = (86, 178, 114) if is_mine else (205, 72, 68)

        for a in corps:
            if a["men"] <= 0:
                continue
            cpt = centers.get(a["state"])
            if not cpt:
                continue
            slot = by_state_offsets.get(a["state"], 0)
            by_state_offsets[a["state"]] = slot + 1
            off_y = (slot % 3) * 25 - (12 if slot > 0 else 0)
            off_x = (slot // 3) * 70

            is_sel = (_selected_army_id == a["id"])
            for ox_w in (0, -sw2, sw2):
                sx = int(cam_x + cpt[0] * zoom) + ox_w + off_x
                sy = int(cam_y + cpt[1] * zoom) + off_y
                if sx < -80 or sx > sw_scr + 80 or sy < HUD_H - 10 or sy > sh_scr + 40:
                    continue

                pw_t, ph_t = 68, 22
                tr = pygame.Rect(sx - pw_t // 2, sy - ph_t // 2, pw_t, ph_t)
                # Bóng đổ mềm + Nền đá trầm Victoria 3
                sh_s = pygame.Surface((pw_t + 4, ph_t + 4), pygame.SRCALPHA)
                sh_s.fill((10, 12, 12, 110))
                screen.blit(sh_s, (tr.x - 1, tr.y))

                card_s = pygame.Surface((pw_t, ph_t), pygame.SRCALPHA)
                card_s.fill((36, 44, 38, 238) if is_sel else (22, 29, 27, 230))
                screen.blit(card_s, tr.topleft)

                # Thanh màu phe ở mép trái + Viền đồng mảnh
                pygame.draw.rect(screen, accent_c, (tr.x, tr.y + 1, 3, tr.height - 2), border_radius=1)
                pygame.draw.rect(screen, C_GOLD if is_sel else (112, 96, 62), tr, 2 if is_sel else 1, border_radius=4)

                if fl_s is not None:
                    screen.blit(fl_s, (tr.x + 5, tr.y + 4))
                if ic_manpower is not None:
                    screen.blit(ic_manpower, (tr.x + 25, tr.y + 2))
                k_val = int(round(a["men"] / 1000.0)) if a["men"] >= 1000 else int(a["men"])
                m_txt = f"{k_val}k" if a["men"] >= 1000 else f"{int(a['men'])}"
                ms = fonts["sm"].render(m_txt, True, C_GOLD if is_sel else (238, 232, 214))
                screen.blit(ms, (tr.x + 41, tr.y + 2))

                org_p = max(0.0, min(1.0, a.get("org", 100.0) / 100.0))
                if org_p < 0.30:
                    try:
                        blink_on = (pygame.time.get_ticks() // 280) % 2 == 0
                    except Exception:
                        blink_on = True
                    org_col = (245, 72, 66) if blink_on else (130, 34, 32)
                    if blink_on:
                        pygame.draw.rect(screen, (245, 78, 72), tr, 1, border_radius=4)
                elif org_p >= 0.45:
                    org_col = (104, 198, 130)
                else:
                    org_col = (218, 158, 72)
                pygame.draw.rect(screen, (14, 18, 16), (tr.x + 4, tr.bottom - 3, tr.width - 7, 2))
                pygame.draw.rect(screen, org_col, (tr.x + 4, tr.bottom - 3, max(2, int((tr.width - 7) * org_p)), 2))

                if is_mine:
                    _army_token_rects.append((tr, a))

    # 3. Vẽ Bong bóng Giao tranh Chiến thuật (dùng icon battle_icon.png gốc Victoria 3!)
    for b_info in getattr(game_state, "active_map_battles", []):
        cpt = centers.get(b_info["state"])
        if not cpt:
            continue
        for ox_w in (0, -sw2, sw2):
            sx = int(cam_x + cpt[0] * zoom) + ox_w
            sy = int(cam_y + cpt[1] * zoom) - 26
            if sx < -60 or sx > sw_scr + 60 or sy < HUD_H or sy > sh_scr:
                continue
            br = pygame.Rect(sx - 32, sy - 14, 64, 26)
            pygame.draw.rect(screen, (24, 20, 18), br, border_radius=12)
            pygame.draw.rect(screen, C_GOLD, br, 1, border_radius=12)
            if ic_battle is not None:
                screen.blit(ic_battle, (br.x + 2, br.y + 1))
            else:
                kx, ky = br.x + 12, br.centery
                pygame.draw.line(screen, C_GOLD, (kx - 5, ky - 5), (kx + 5, ky + 5), 2)
                pygame.draw.line(screen, C_GOLD, (kx + 5, ky - 5), (kx - 5, ky + 5), 2)
            win_pct = b_info.get("win_pct_a", 50)
            p_is_a = (b_info["tag_a"] == p_tag)
            my_pct = win_pct if p_is_a else (100 - win_pct if b_info["tag_b"] == p_tag else win_pct)
            col_b = (115, 224, 145) if my_pct >= 50 else (238, 105, 95)
            bs = fonts["sm"].render(f"{my_pct}%", True, col_b)
            screen.blit(bs, (br.x + 27, br.y + 4))


def draw_diplomatic_letter_modal(screen, fonts, game_state):
    """Hộp thoại Quốc thư Ngoại giao từ AI (World Protection / Liên minh / Thông thương / Tối hậu thư)."""
    global _active_letter_modal
    letters = getattr(game_state, "diplomatic_letters", None) or []
    if not _active_letter_modal or not letters:
        _active_letter_modal = False
        return

    ltr = letters[0]
    pc = game_state.player_country
    s_tag = ltr.get("sender_tag")
    sc = game_state.countries.get(s_tag)
    if not pc or not sc:
        letters.pop(0)
        return

    sw, sh = screen.get_size()
    mw, mh = 540, 260
    mx_p, my_p = (sw - mw) // 2, (sh - mh) // 2
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 130))
    screen.blit(ov, (0, 0))

    panel(screen, mx_p, my_p, mw, mh, 250)
    pygame.draw.rect(screen, (82, 26, 34), (mx_p, my_p, mw, 44), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, C_GOLD, (mx_p, my_p + 44), (mx_p + mw, my_p + 44), 1)

    fl_s = get_flag(s_tag, "default", size=(34, 24), game_state=game_state)
    if fl_s:
        screen.blit(fl_s, (mx_p + 14, my_p + 10))
    text(screen, fonts, "med", ltr.get("title", "QUỐC THƯ NGOẠI GIAO")[:42], mx_p + 58, my_p + 11, C_GOLD)

    # Thân thư (tự động xuống dòng)
    body = ltr.get("body", "")
    cy = my_p + 58
    for para in body.split("\n"):
        words = para.split()
        cur_l = ""
        for w in words:
            tl = (cur_l + " " + w).strip()
            if fonts["sm"].size(tl)[0] <= mw - 36:
                cur_l = tl
            else:
                text(screen, fonts, "sm", cur_l, mx_p + 18, cy, C_WHITE)
                cy += 22
                cur_l = w
        if cur_l:
            text(screen, fonts, "sm", cur_l, mx_p + 18, cy, C_WHITE)
            cy += 24

    bw = (mw - 48) // 2
    btn_acc = pygame.Rect(mx_p + 16, my_p + mh - 52, bw, 36)
    btn_dec = pygame.Rect(mx_p + 32 + bw, my_p + mh - 52, bw, 36)
    ahv = btn_acc.collidepoint(mx, my)
    dhv = btn_dec.collidepoint(mx, my)

    pygame.draw.rect(screen, (48, 112, 68) if ahv else (34, 84, 52), btn_acc, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if ahv else C_GOLD_DIM, btn_acc, 1, border_radius=5)
    as1 = fonts["sm"].render(ltr.get("accept_label", "Chấp thuận"), True, C_WHITE)
    screen.blit(as1, as1.get_rect(center=btn_acc.center))

    pygame.draw.rect(screen, (116, 42, 42) if dhv else (82, 32, 32), btn_dec, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if dhv else C_GOLD_DIM, btn_dec, 1, border_radius=5)
    ds1 = fonts["sm"].render(ltr.get("decline_label", "Từ chối"), True, C_WHITE)
    screen.blit(ds1, ds1.get_rect(center=btn_dec.center))

    if m_down and (ahv or dhv):
        kind = ltr.get("kind")
        if ahv:
            if kind == "coalition":
                pc.defense_pacts.add(s_tag); sc.defense_pacts.add(pc.tag)
                pc.allies.add(s_tag); sc.allies.add(pc.tag)
                pc.relations[s_tag] = min(100, pc.relations.get(s_tag, 0) + 20)
                sc.relations[pc.tag] = pc.relations[s_tag]
                push_toast("Liên minh Bảo vệ Thế giới", f"Đã ký Phòng thủ & Liên minh với {get_country_display_name(s_tag, s_tag)}", color=(110, 225, 145))
            elif kind == "trade":
                pc.trade_agreements.add(s_tag); sc.trade_agreements.add(pc.tag)
                pc.treasury += 80
                pc.relations[s_tag] = min(100, pc.relations.get(s_tag, 0) + 10)
                sc.relations[pc.tag] = pc.relations[s_tag]
                push_toast("Thông thương thành công", "+£80 thuế quan · +10 Quan hệ", color=(110, 225, 145))
            elif kind == "ally":
                pc.allies.add(s_tag); sc.allies.add(pc.tag)
                pc.relations[s_tag] = min(100, pc.relations.get(s_tag, 0) + 15)
                sc.relations[pc.tag] = pc.relations[s_tag]
                push_toast("Đồng minh mới!", get_country_display_name(s_tag, s_tag), color=(110, 225, 145))
            elif kind == "warning":
                pc.treasury -= 120
                from engine.infamy import ensure_infamy_attr
                pc.infamy = max(0.0, ensure_infamy_attr(pc) - 5.0)
                pc.relations[s_tag] = min(100, pc.relations.get(s_tag, 0) + 15)
                sc.relations[pc.tag] = pc.relations[s_tag]
                push_toast("Đã trấn an cường quốc", "-£120 · -5 Tai tiếng", color=(235, 195, 78))
        else:
            if kind == "warning":
                pc.prestige += 10
                pc.relations[s_tag] = max(-100, pc.relations.get(s_tag, 0) - 15)
                sc.relations[pc.tag] = pc.relations[s_tag]
                push_toast("Lập trường cứng rắn", "+10 Uy tín · -15 Quan hệ", color=(235, 130, 100))
        letters.pop(0)
        if not letters:
            _active_letter_modal = False
        pygame.time.wait(180)


def _execute_declare_war(player, c_obj, game_state, is_my_overlord=False):
    """Thực thi tuyên chiến sau khi người chơi xác nhận qua Cảnh báo Đồng minh & Tương quan lực lượng."""
    from engine.infamy import add_infamy
    tag = c_obj.tag
    cname = get_country_display_name(tag, tag)
    rel = int(player.relations.get(tag, 0))
    player.at_war_with.add(tag)
    c_obj.at_war_with.add(player.tag)
    player.allies.discard(tag)
    c_obj.allies.discard(player.tag)
    player.subjects.discard(tag)
    player.relations[tag] = max(-100, rel - 50)
    inf_w = 3.0 if is_my_overlord else 8.0
    add_infamy(player, inf_w, f"Chiến tranh Độc lập chống {cname}" if is_my_overlord else f"Tuyên chiến với {cname}", game_state)
    pair = tuple(sorted((player.tag, tag)))
    if pair not in game_state.active_wars:
        c_a = game_state.countries[pair[0]]
        c_b = game_state.countries[pair[1]]
        al_a = {t for t in (getattr(c_a, "allies", set()) | getattr(c_a, "subjects", set()) | getattr(c_a, "defense_pacts", set())) if t in game_state.countries and t not in pair and not game_state.countries[t].is_colonizable}
        al_b = {t for t in (getattr(c_b, "allies", set()) | getattr(c_b, "subjects", set()) | getattr(c_b, "defense_pacts", set())) if t in game_state.countries and t not in pair and t not in al_a and not game_state.countries[t].is_colonizable}
        game_state.active_wars[pair] = {
            "score": 0.0, "battles_count": 0, "allies_a": al_a, "allies_b": al_b,
            "dead_a": 0, "dead_b": 0, "battles": [],
            "war_support_a": 100.0, "war_support_b": 100.0, "front_progress": 0.0,
            "stance_a": "advance", "stance_b": "advance",
            "mobilized_a": False, "mobilized_b": False,
            "war_goal_a": "independence" if (is_my_overlord and pair[0] == player.tag) else "conquer_state",
            "war_goal_b": "independence" if (is_my_overlord and pair[1] == player.tag) else "conquer_state",
            "independence_war": player.tag if is_my_overlord else None,
            "occupied_by_a": [], "occupied_by_b": [],
        }
    game_state.needs_map_update = True
    import game_ui as _g
    _g.show_war_panel = True
    _g._profile_tag = None
    _g._pending_war_confirm = None


def draw_war_confirm_modal(screen, fonts, game_state):
    """Cảnh báo trước khi Tuyên chiến: hiện rõ Đồng minh/Chư hầu địch sẽ bị kéo vào & Tương quan lực lượng."""
    global _pending_war_confirm
    if not _pending_war_confirm:
        return
    pc = game_state.player_country
    t_tag = _pending_war_confirm.get("target_tag")
    is_indep = bool(_pending_war_confirm.get("is_independence", False))
    tc = game_state.countries.get(t_tag)
    if not pc or not tc:
        _pending_war_confirm = None
        return

    sw, sh = screen.get_size()
    mw, mh = 560, 356
    mx_p, my_p = (sw - mw) // 2, (sh - mh) // 2
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 145))
    screen.blit(ov, (0, 0))

    panel(screen, mx_p, my_p, mw, mh, 252)
    pygame.draw.rect(screen, (112, 26, 32), (mx_p, my_p, mw, 46), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, C_GOLD, (mx_p, my_p + 46), (mx_p + mw, my_p + 46), 1)

    t_name = get_country_display_name(t_tag, t_tag)
    hdr_t = f"XÁC NHẬN TUYÊN CHIẾN: {t_name.upper()[:20]}" if not is_indep else f"CHIẾN TRANH ĐỘC LẬP: {t_name.upper()[:18]}"
    hdr_s = fonts["title"].render(hdr_t, True, (248, 226, 185))
    screen.blit(hdr_s, hdr_s.get_rect(centerx=mx_p + mw // 2, y=my_p + 10))

    # Tính toàn bộ đồng minh, chư hầu & phòng thủ chung 2 phe
    en_allies = [
        t for t in (getattr(tc, "allies", set()) | getattr(tc, "subjects", set()) | getattr(tc, "defense_pacts", set()))
        if t in game_state.countries and t not in (pc.tag, t_tag) and not game_state.countries[t].is_colonizable
    ]
    my_allies = [
        t for t in (getattr(pc, "allies", set()) | getattr(pc, "subjects", set()) | getattr(pc, "defense_pacts", set()))
        if t in game_state.countries and t not in (pc.tag, t_tag) and t not in en_allies and not game_state.countries[t].is_colonizable
    ]

    my_tot = pc.army_size + sum(game_state.countries[t].army_size for t in my_allies)
    en_tot = tc.army_size + sum(game_state.countries[t].army_size for t in en_allies)
    tot_all = max(1, my_tot + en_tot)
    my_ratio = my_tot / float(tot_all)

    # Thanh Tương quan Lực lượng (Xanh vs Đỏ)
    y = my_p + 58
    text(screen, fonts, "med", f"Tương quan Tổng Quân số: Phe ta {my_tot // 1000:,}k  vs  Phe địch {en_tot // 1000:,}k", mx_p + 18, y, C_WHITE)
    y += 26
    bar_r = pygame.Rect(mx_p + 18, y, mw - 36, 18)
    pygame.draw.rect(screen, (158, 42, 42), bar_r, border_radius=5)
    pygame.draw.rect(screen, (46, 138, 72), (bar_r.x, bar_r.y, max(4, int(bar_r.width * my_ratio)), bar_r.height), border_radius=5)
    pygame.draw.rect(screen, C_GOLD_DIM, bar_r, 1, border_radius=5)
    y += 28

    # 2 cột liệt kê đồng minh bị kéo vào
    cw = (mw - 46) // 2
    for ci, (ctitle, clist, ccol) in enumerate([
        (f"PHE TA ({1 + len(my_allies)} nước)", [pc.tag] + my_allies, (115, 225, 150)),
        (f"PHE ĐỊCH SẼ THAM CHIẾN ({1 + len(en_allies)} nước)", [t_tag] + en_allies, (240, 115, 105)),
    ]):
        bx = mx_p + 18 + ci * (cw + 10)
        box = pygame.Rect(bx, y, cw, 128)
        pygame.draw.rect(screen, (18, 28, 25), box, border_radius=5)
        pygame.draw.rect(screen, (58, 74, 68), box, 1, border_radius=5)
        text(screen, fonts, "sm", ctitle[:28], bx + 8, y + 6, ccol)
        cy = y + 28
        for tag_i in clist[:4]:
            co_i = game_state.countries[tag_i]
            nm_i = get_country_display_name(tag_i, tag_i)[:16]
            text(screen, fonts, "sm", f"• {nm_i} ({co_i.army_size // 1000}k)", bx + 10, cy, C_WHITE)
            cy += 21
        if len(clist) > 4:
            text(screen, fonts, "sm", f"+ {len(clist) - 4} nước khác...", bx + 10, cy, C_GREY)

    y += 138
    inf_cost = 3 if is_indep else 8
    warn_col = (240, 120, 110) if en_tot > my_tot * 1.15 else (235, 198, 82)
    warn_txt = (
        f"CẢNH BÁO: Phe địch đông hơn ({en_tot // 1000}k vs {my_tot // 1000}k)! (+{inf_cost} Tai tiếng)"
        if en_tot > my_tot * 1.15
        else f"Chi phí ngoại giao: +{inf_cost} Tai tiếng · Các nước trong khối liên quan sẽ tự động tham chiến."
    )
    text(screen, fonts, "sm", warn_txt[:74], mx_p + 18, y, warn_col)

    bw = (mw - 48) // 2
    btn_go = pygame.Rect(mx_p + 16, my_p + mh - 50, bw, 36)
    btn_no = pygame.Rect(mx_p + 32 + bw, my_p + mh - 50, bw, 36)
    ghv, nhv = btn_go.collidepoint(mx, my), btn_no.collidepoint(mx, my)

    pygame.draw.rect(screen, (168, 38, 38) if ghv else (132, 30, 30), btn_go, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if ghv else C_GOLD_DIM, btn_go, 1, border_radius=5)
    gs1 = fonts["med"].render("Xác nhận Tuyên chiến!", True, C_WHITE)
    screen.blit(gs1, gs1.get_rect(center=btn_go.center))

    pygame.draw.rect(screen, (54, 72, 66) if nhv else (36, 48, 44), btn_no, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if nhv else C_GOLD_DIM, btn_no, 1, border_radius=5)
    ns1 = fonts["med"].render("Hủy bỏ", True, C_WHITE)
    screen.blit(ns1, ns1.get_rect(center=btn_no.center))

    if m_down:
        if ghv:
            _execute_declare_war(pc, tc, game_state, is_my_overlord=is_indep)
            pygame.time.wait(180)
        elif nhv:
            _pending_war_confirm = None
            pygame.time.wait(160)


def draw_battle_report_modal(screen, fonts, game_state):
    """Báo cáo sau trận (Battle Report): giải thích quân số, thương vong & lý do thắng/thua."""
    global _active_battle_report_modal
    reports = getattr(game_state, "last_battle_reports", None) or []
    if not _active_battle_report_modal or not reports:
        _active_battle_report_modal = False
        return

    rep = reports[0]
    sw, sh = screen.get_size()
    mw, mh = 500, 300
    mx_p, my_p = (sw - mw) // 2, (sh - mh) // 2
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 125))
    screen.blit(ov, (0, 0))

    panel(screen, mx_p, my_p, mw, mh, 250)
    hdr_c = (34, 88, 52) if rep["won"] else (112, 32, 36)
    pygame.draw.rect(screen, hdr_c, (mx_p, my_p, mw, 44), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, C_GOLD, (mx_p, my_p + 44), (mx_p + mw, my_p + 44), 1)
    title_b = f"{'CHIẾN THẮNG' if rep['won'] else 'THẤT BẠI'}: TRẬN {rep['state_name'].upper()[:22]}"
    text(screen, fonts, "med", title_b, mx_p + 18, my_p + 11, C_GOLD)

    y = my_p + 56
    text(screen, fonts, "med", f"Đối thủ: {rep['enemy_name']}   |   Ưu thế: {rep['win_pct']}%", mx_p + 18, y, C_WHITE)
    y += 28
    text(screen, fonts, "sm", f"Quân số tham chiến: Ta {rep['my_men']:,}  vs  Địch {rep['en_men']:,}", mx_p + 18, y, (185, 215, 200))
    y += 22
    text(screen, fonts, "sm", f"Thương vong trận đánh: Ta -{rep['my_loss']:,}  |  Địch -{rep['en_loss']:,}", mx_p + 18, y, (240, 165, 145))
    y += 28

    text(screen, fonts, "sm", "PHÂN TÍCH LÝ DO THẮNG / THUA:", mx_p + 18, y, C_GOLD)
    y += 22
    for rsn in rep.get("reasons", [])[:4]:
        text(screen, fonts, "sm", f"• {rsn}", mx_p + 24, y, C_WHITE)
        y += 21

    btn_ok = pygame.Rect(mx_p + mw // 2 - 80, my_p + mh - 46, 160, 32)
    ohv = btn_ok.collidepoint(mx, my)
    pygame.draw.rect(screen, (48, 102, 66) if ohv else (34, 76, 48), btn_ok, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if ohv else C_GOLD_DIM, btn_ok, 1, border_radius=5)
    os1 = fonts["sm"].render("Đã hiểu", True, C_WHITE)
    screen.blit(os1, os1.get_rect(center=btn_ok.center))
    if ohv and m_down:
        _active_battle_report_modal = False
        pygame.time.wait(160)


def _search_countries_and_states(query, game_state):
    """Tìm nhanh Quốc gia & Bang khớp từ khóa (Ctrl+F)."""
    q = (query or "").strip().lower()
    if not q:
        return []
    results = []
    for tag, c in game_state.countries.items():
        if getattr(c, "is_colonizable", False):
            continue
        disp = get_country_display_name(tag, tag)
        if q in disp.lower() or q in tag.lower():
            results.append(("country", tag, f"[Quốc gia] {disp} ({tag})", tag))
    for sn, st in game_state.states.items():
        s_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
        if q in str(s_disp).lower() or q in sn.lower():
            own_s = get_country_display_name(st.owner, st.owner) if st.owner else "Đất hoang"
            results.append(("state", sn, f"[Bang] {s_disp} ({own_s})", st.owner))
    return results[:8]


def draw_search_bar_modal(screen, fonts, game_state):
    """Thanh tìm kiếm nhanh Bang / Quốc gia (Ctrl+F) giúp bay camera tới ngay trong 40,924 tỉnh."""
    global _search_open, _search_query, _focus_country_tag
    if not _search_open:
        return None
    sw, _sh = screen.get_size()
    bw = 460
    bx = (sw - bw) // 2
    by = 84
    results = _search_countries_and_states(_search_query, game_state)
    bh = 52 + (len(results) * 28 + 8 if results else 24)

    bg = pygame.Surface((bw, bh), pygame.SRCALPHA)
    bg.fill((18, 28, 25, 248))
    screen.blit(bg, (bx, by))
    pygame.draw.rect(screen, C_GOLD, (bx, by, bw, bh), 1, border_radius=6)

    box = pygame.Rect(bx + 12, by + 10, bw - 24, 32)
    pygame.draw.rect(screen, (28, 42, 38), box, border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, box, 1, border_radius=4)
    disp_q = _search_query if _search_query else "Gõ tên Bang hoặc Quốc gia (Enter để nhảy tới, ESC đóng)..."
    text(screen, fonts, "sm", disp_q[:56], box.x + 10, box.y + 7, C_WHITE if _search_query else C_GREY)

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]
    chosen_jump = None
    ry = by + 50
    if not results:
        text(screen, fonts, "sm", "Không có kết quả khớp." if _search_query else "Ví dụ: Prussia, Đại Nam, Paris, Siberia...", bx + 16, ry, C_GREY)
    else:
        for kind, key, label, _own in results:
            rr = pygame.Rect(bx + 12, ry, bw - 24, 26)
            rhv = rr.collidepoint(mx, my)
            if rhv:
                pygame.draw.rect(screen, (42, 66, 56), rr, border_radius=4)
            text(screen, fonts, "sm", label[:54], rr.x + 8, rr.y + 4, C_GOLD if rhv else C_WHITE)
            if rhv and m_down:
                chosen_jump = (kind, key)
                pygame.time.wait(150)
                break
            ry += 28
    return chosen_jump

def _cluster_landmasses(pixels, link_dist=22, merge_dist=70):
    """Gom pixel mau thanh cac khoi dat lien thong (luc dia / dao rieng) dung spatial grid hashing O(N)."""
    n = len(pixels)
    if n == 0:
        return []

    parent = list(range(n))
    def find(i):
        path = []
        while parent[i] != i:
            path.append(i)
            i = parent[i]
        for node in path:
            parent[node] = i
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj

    grid = {}
    for idx, (x, y) in enumerate(pixels):
        cell = (x // link_dist, y // link_dist)
        grid.setdefault(cell, []).append(idx)

    link2 = link_dist * link_dist
    for cell, indices in grid.items():
        cx, cy = cell
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                neighbor_cell = (cx + dx, cy + dy)
                if neighbor_cell in grid:
                    for i in indices:
                        xi, yi = pixels[i]
                        for j in grid[neighbor_cell]:
                            if j <= i:
                                continue
                            dx_val = xi - pixels[j][0]
                            dy_val = yi - pixels[j][1]
                            if dx_val * dx_val + dy_val * dy_val <= link2:
                                union(i, j)

    groups = {}
    for i in range(n):
        r = find(i)
        groups.setdefault(r, []).append(pixels[i])

    landmasses = []
    for pts in groups.values():
        if len(pts) < 6:
            continue
        cx = sum(p[0] for p in pts) // len(pts)
        cy = sum(p[1] for p in pts) // len(pts)
        landmasses.append({"cx": cx, "cy": cy, "area": len(pts), "points": pts})

    if not landmasses:
        return []

    landmasses.sort(key=lambda m: -m["area"])
    used = [False] * len(landmasses)
    merged = []
    merge2 = merge_dist * merge_dist

    for i, lm in enumerate(landmasses):
        if used[i]:
            continue
        cluster = [lm]
        used[i] = True
        for j, lm2 in enumerate(landmasses):
            if used[j]:
                continue
            dx = lm["cx"] - lm2["cx"]
            dy = lm["cy"] - lm2["cy"]
            if dx * dx + dy * dy <= merge2:
                cluster.append(lm2)
                used[j] = True
        total = sum(c["area"] for c in cluster)
        cx = sum(c["cx"] * c["area"] for c in cluster) // total
        cy = sum(c["cy"] * c["area"] for c in cluster) // total
        all_pts = []
        for c in cluster:
            all_pts.extend(c["points"])
        merged.append({"cx": cx, "cy": cy, "area": total, "points": all_pts})

    return merged


def _landmass_angle(points):
    import numpy as np
    sample = points[:: max(1, len(points) // 120)]
    if len(sample) < 3:
        return 0.0
    xs = np.array([p[0] for p in sample], dtype=float)
    ys = np.array([p[1] for p in sample], dtype=float)
    try:
        cov = np.cov(xs, ys)
        eigenvalues, eigenvectors = np.linalg.eig(cov)
        idx = int(np.argmax(eigenvalues))
        vx, vy = eigenvectors[:, idx]
        angle = float(np.degrees(np.arctan2(vy, vx)))
        return max(-30, min(30, angle))
    except Exception:
        return 0.0


def generate_country_name_map(original_image, color_to_province, countries_data, fonts):
    """Tên quốc gia trên bản đồ chuẩn Victoria II / III:
    - Tìm tâm sâu nhất bên trong lãnh thổ (Distance Transform) để không đâm ra biển hay sang nước khác
    - Chữ in hoa mực nâu-đen cổ điển + viền sáng mờ kiểu bản đồ giấy cổ, render 2x supersampling siêu nét
    - Tự co cỡ chữ vừa khít vùng đất + chống đè nhãn lẫn nhau
    """
    print("Dang tao ban do ten quoc gia (Atlas Vic2/Vic3 style)...")

    map_w, map_h = original_image.get_size()
    text_surface = pygame.Surface((map_w, map_h), pygame.SRCALPHA)

    global _country_centers
    _country_centers = {}

    step = 8
    gh = (map_h + step - 1) // step
    gw = (map_w + step - 1) // step

    # Downsampled owner grid (1024 x 452 for 8K map — tái sử dụng _cached_u32_map cực nhanh!)
    if isinstance(_cached_u32_map, np.ndarray):
        sub_u32 = _cached_u32_map[::step, ::step]
    else:
        arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)
        sub_arr = arr[::step, ::step, :]
        sub_u32 = (
            (sub_arr[:, :, 0].astype(np.uint32) << np.uint32(16))
            | (sub_arr[:, :, 1].astype(np.uint32) << np.uint32(8))
            | sub_arr[:, :, 2].astype(np.uint32)
        )

    tag_list = sorted(countries_data.keys())
    tag_to_idx = {t: i + 1 for i, t in enumerate(tag_list)}
    owner_lut = np.zeros(16777216, dtype=np.int32)
    for rgb, prov in color_to_province.items():
        owner = getattr(prov, "owner", None)
        if owner and owner in tag_to_idx:
            owner_lut[(rgb[0] << 16) | (rgb[1] << 8) | rgb[2]] = tag_to_idx[owner]

    owner_grid = owner_lut[sub_u32]

    # Fast 2-pass Chamfer Distance Transform (distance to nearest border of same owner)
    # Interior pixels far from any border get high distance values -> true visual center!
    same_up = np.zeros((gh, gw), dtype=bool)
    same_dn = np.zeros((gh, gw), dtype=bool)
    same_lt = np.zeros((gh, gw), dtype=bool)
    same_rt = np.zeros((gh, gw), dtype=bool)
    same_up[1:, :] = (owner_grid[1:, :] == owner_grid[:-1, :]) & (owner_grid[1:, :] > 0)
    same_dn[:-1, :] = (owner_grid[:-1, :] == owner_grid[1:, :]) & (owner_grid[:-1, :] > 0)
    same_lt[:, 1:] = (owner_grid[:, 1:] == owner_grid[:, :-1]) & (owner_grid[:, 1:] > 0)
    same_rt[:, :-1] = (owner_grid[:, :-1] == owner_grid[:, 1:]) & (owner_grid[:, :-1] > 0)
    is_interior = same_up & same_dn & same_lt & same_rt

    # Fast vectorized Manhattan distance transform via neighbor relaxation (~15ms on 1024x452!)
    dist = np.where(owner_grid > 0, 1, 0).astype(np.int16)
    cur_mask = is_interior.copy()
    for d in range(2, 42):
        if not np.any(cur_mask):
            break
        # A pixel has distance >= d iff itself & all 4 neighbors had distance >= d-1
        prev_ok = dist >= (d - 1)
        ok = cur_mask.copy()
        ok[1:, :] &= prev_ok[:-1, :]
        ok[:-1, :] &= prev_ok[1:, :]
        ok[:, 1:] &= prev_ok[:, :-1]
        ok[:, :-1] &= prev_ok[:, 1:]
        dist[ok] = d
        cur_mask = ok

    # Group pixels per country tag
    ys_all, xs_all = np.nonzero(owner_grid > 0)
    ids_all = owner_grid[ys_all, xs_all]

    order = np.argsort(ids_all, kind="mergesort")
    ids_sorted = ids_all[order]
    xs_sorted = xs_all[order] * step
    ys_sorted = ys_all[order] * step

    unique_ids, start_idxs, counts = np.unique(ids_sorted, return_index=True, return_counts=True)

    link_dist = max(24, min(map_w, map_h) // 90)
    merge_dist = max(350, min(map_w, map_h) // 3)

    labels = []
    for uid, s_idx, cnt in zip(unique_ids, start_idxs, counts):
        if cnt < 8:
            continue
        owner = tag_list[uid - 1]
        pts = list(zip(xs_sorted[s_idx : s_idx + cnt].tolist(), ys_sorted[s_idx : s_idx + cnt].tolist()))
        landmasses = _cluster_landmasses(pts, link_dist=link_dist, merge_dist=merge_dist)
        if not landmasses:
            continue

        # Sort landmasses largest first
        landmasses.sort(key=lambda m: m["area"], reverse=True)
        max_m_area = landmasses[0]["area"]
        min_show = max(14, int(max_m_area * 0.08))

        for idx_m, mass in enumerate(landmasses):
            if idx_m > 0 and mass["area"] < min_show:
                continue
            if mass["area"] < 20:
                continue

            m_pts = mass["points"]
            # Find Pole of Inaccessibility (deepest interior point in this landmass)
            gx_arr = np.array([p[0] // step for p in m_pts], dtype=np.int32)
            gy_arr = np.array([p[1] // step for p in m_pts], dtype=np.int32)
            d_vals = dist[gy_arr, gx_arr]
            max_d = int(d_vals.max()) if len(d_vals) else 1

            # Average top-tier deepest interior points for smooth visual centering
            top_mask = d_vals >= max(1, int(max_d * 0.85))
            best_cx = int(np.mean(gx_arr[top_mask]) * step)
            best_cy = int(np.mean(gy_arr[top_mask]) * step)

            # Bounding span of this landmass (used to cap font width so text stays INSIDE borders!)
            px_min, px_max = int(gx_arr.min() * step), int(gx_arr.max() * step)
            py_min, py_max = int(gy_arr.min() * step), int(gy_arr.max() * step)
            span_w = max(step * 4, px_max - px_min)
            span_h = max(step * 4, py_max - py_min)
            inscribed_r = max_d * step

            if idx_m == 0:
                _country_centers[owner] = (best_cx, best_cy)

            # Gentle angle capped to [-24, 24] deg; horizontal for compact/square nations
            raw_angle = _landmass_angle(m_pts)
            aspect = max(span_w, span_h) / max(1, min(span_w, span_h))
            angle = max(-24.0, min(24.0, raw_angle)) if aspect > 1.35 else 0.0

            labels.append((owner, best_cx, best_cy, mass["area"], angle, span_w, span_h, inscribed_r))

    if not labels:
        return text_surface

    # Chọn font Serif chắc chắn hợp lệ với SDL_ttf (test .size('A') để tránh lỗi NULL pointer)
    _base_fonts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fonts")
    _candidates = [
        os.path.join(_base_fonts_dir, "EBGaramond-SemiBold.ttf"),
        os.path.join(_base_fonts_dir, "EBGaramond-Bold.ttf"),
        r"C:\Windows\Fonts\timesbd.ttf",
        os.path.join(_base_fonts_dir, "EBGaramond-Regular.ttf"),
    ]
    font_path = None
    for _cand in _candidates:
        if os.path.exists(_cand):
            try:
                _tf = pygame.font.Font(_cand, 24)
                _tf.size("A")
                font_path = _cand
                break
            except Exception:
                continue

    # Sort biggest empires first so major powers claim prime space cleanly
    labels.sort(key=lambda x: x[3], reverse=True)

    from collections import Counter
    tag_label_count = Counter()
    MAX_LABELS_PER_TAG = 2
    placed_rects = []
    font_cache = {}

    def _get_f(sz):
        sz = max(12, int(sz))
        if sz not in font_cache:
            if font_path:
                try:
                    f = pygame.font.Font(font_path, sz)
                    f.size("A")
                    font_cache[sz] = f
                    return f
                except Exception:
                    pass
            font_cache[sz] = pygame.font.SysFont("timesnewroman", sz, bold=True)
        return font_cache[sz]

    def _render_spaced_text(font_obj, txt, color, tracking=2):
        """Render text with elegant Victoria II/III letter spacing."""
        if tracking <= 0 or len(txt) <= 1:
            return font_obj.render(txt, True, color)
        glyphs = [font_obj.render(ch, True, color) for ch in txt]
        total_w = sum(g.get_width() for g in glyphs) + tracking * (len(glyphs) - 1)
        max_h = max(g.get_height() for g in glyphs)
        out = pygame.Surface((total_w, max_h), pygame.SRCALPHA)
        x_cur = 0
        for g in glyphs:
            out.blit(g, (x_cur, (max_h - g.get_height()) // 2))
            x_cur += g.get_width() + tracking
        return out

    drawn_count = 0
    for owner, cx, cy, area, angle, span_w, span_h, inscribed_r in labels:
        if tag_label_count[owner] >= MAX_LABELS_PER_TAG:
            continue

        raw_name = get_country_display_name(owner)
        if not raw_name or len(raw_name) < 2:
            continue

        # Classic Victoria II / III style: UPPERCASE for clean cartographic readability
        name = raw_name.upper()
        if len(name) > 22:
            name = name[:20] + ".."

        # Target width proportional to landmass diagonal / horizontal span
        diag_span = int((span_w ** 2 + span_h ** 2) ** 0.5)
        target_w = min(int(diag_span * 0.62), max(64, int(inscribed_r * 5.2)))
        target_h = max(16, int(inscribed_r * 1.45))

        # Estimate ideal font size (from 14px for small states up to 118px for great empires)
        base_sz = int(14 + (area ** 0.34) * 2.1)
        font_size = max(14, min(118, base_sz, target_h))

        # Shrink font_size if rendered text exceeds landmass width
        tracking = max(1, font_size // 14)
        while font_size > 13:
            f_test = _get_f(font_size)
            est_w = f_test.size(name)[0] + tracking * max(0, len(name) - 1)
            if est_w <= target_w:
                break
            font_size = max(13, int(font_size * 0.86))
            tracking = max(1, font_size // 14)

        # Render at 2x supersampling for crisp anti-aliased rotation!
        hi_sz = min(220, font_size * 2)
        hi_font = _get_f(hi_sz)
        hi_track = tracking * 2

        try:
            ink_surf = _render_spaced_text(hi_font, name, (26, 20, 15), tracking=hi_track)
            halo_surf = _render_spaced_text(hi_font, name, (244, 236, 218), tracking=hi_track)
        except pygame.error:
            continue

        # Compose soft parchment highlight halo + deep sepia cartographic ink
        pad = 6
        comp_w = ink_surf.get_width() + pad * 2
        comp_h = ink_surf.get_height() + pad * 2
        comp = pygame.Surface((comp_w, comp_h), pygame.SRCALPHA)

        halo_surf.set_alpha(95)
        for ox, oy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2)]:
            comp.blit(halo_surf, (pad + ox, pad + oy))
        ink_surf.set_alpha(228)
        comp.blit(ink_surf, (pad, pad))

        # Smoothly downsample 2x -> 1x with high-quality rotation (rotozoom = scale + rotate in 1 pass!)
        final_surf = pygame.transform.rotozoom(comp, -angle if abs(angle) > 2.5 else 0.0, 0.5)
        tr = final_surf.get_rect(center=(cx, cy))

        # Collision check against already placed larger labels
        shrink_rect = tr.inflate(-4, -4)
        if any(shrink_rect.colliderect(pr) for pr in placed_rects):
            # Try a smaller version (72%) before skipping
            small_surf = pygame.transform.rotozoom(comp, -angle if abs(angle) > 2.5 else 0.0, 0.36)
            tr_small = small_surf.get_rect(center=(cx, cy))
            if any(tr_small.inflate(-4, -4).colliderect(pr) for pr in placed_rects):
                continue
            final_surf = small_surf
            tr = tr_small

        text_surface.blit(final_surf, tr.topleft)
        placed_rects.append(tr.inflate(-2, -2))
        tag_label_count[owner] += 1
        drawn_count += 1

    print(f"-> Hoan tat! {drawn_count} nhan ten chuan Atlas.")
    return text_surface

def generate_province_name_map(original_image, color_to_province, fonts):
    """Tạo bản đồ tên tỉnh với kích thước chữ theo diện tích - Bỏ qua để tối ưu tốc độ load"""
    print("Bypass generate_province_name_map to speed up startup...")
    map_w, map_h = original_image.get_size()
    return pygame.Surface((map_w, map_h), pygame.SRCALPHA)

def generate_combined_political_map(original_image, color_to_province, countries_data, countries_full, fonts):
    """Tạo bản đồ chính trị kết hợp tên quốc gia"""
    print("Dang tao ban do chinh tri + ten quoc gia...")
    political = generate_political_map(original_image, color_to_province,
                                        countries_data, countries_full,
                                        mode=MAP_MODE_POLITICAL)
    country_names = generate_country_name_map(original_image, color_to_province, countries_data, fonts)
    political.blit(country_names, (0, 0))
    return political


def build_province_state_lookup(game_state):
    """Xây dựng index O(1): province_color -> State object."""
    global _province_to_state_fast
    _province_to_state_fast.clear()
    for state in game_state.states.values():
        for prov in state.provinces:
            _province_to_state_fast[prov.color] = state
    print(f"-> Province-State fast index: {len(_province_to_state_fast)} entries")


def generate_state_level_map(original_image, color_to_province, game_state):
    """Bản đồ kiểu Victoria 3: tô màu theo Bang với viền bang/quốc gia rõ ràng."""
    print("Generating unified map (Victoria 3 style)...")
    map_w, map_h = original_image.get_size()
    arr = pygame.surfarray.array3d(original_image).transpose(1, 0, 2)

    # LUT approach for speed
    lut_r = np.zeros(16777216, dtype=np.uint8)
    lut_g = np.zeros(16777216, dtype=np.uint8)
    lut_b = np.zeros(16777216, dtype=np.uint8)
    lut_s = np.zeros(16777216, dtype=np.int32)   # state_id
    lut_c = np.zeros(16777216, dtype=np.int32)   # country_id
    in_lut = np.zeros(16777216, dtype=bool)

    # Build state flat colors
    country_state_lists = {}
    for state in game_state.states.values():
        owner = state.owner or ""
        country_state_lists.setdefault(owner, []).append(state.name)

    state_color_map = {}   # state_name -> (R,G,B)
    state_id_map = {}      # state_name -> int
    state_ctr = 1
    country_id_map = {}    # country_tag -> int
    country_ctr = 1

    for owner, snames in country_state_lists.items():
        if owner not in country_id_map:
            country_id_map[owner] = country_ctr; country_ctr += 1
        base = game_state.countries_data.get(owner, [120, 120, 120])
        br, bg, bb = int(base[0]), int(base[1]), int(base[2])
        for i, sname in enumerate(snames):
            state_color_map[sname] = (br, bg, bb)
            state_id_map[sname] = state_ctr; state_ctr += 1

    # Đăng ký country_id cho tất cả các nước (kể cả nước nhỏ không có bang)
    for tag in game_state.countries_data:
        if tag not in country_id_map:
            country_id_map[tag] = country_ctr; country_ctr += 1

    # Province color -> state name lookup
    prov_to_state = {}
    for state in game_state.states.values():
        for prov in state.provinces:
            prov_to_state[prov.color] = state

    for rgb, prov in color_to_province.items():
        k = rgb[0] * 65536 + rgb[1] * 256 + rgb[2]
        if getattr(prov, "is_sea", False) or getattr(prov, "is_lake", False):
            nr, ng, nb = C_SEA
            sid, cid = -1, -1
        else:
            state = prov_to_state.get(rgb)
            if state and state.name in state_color_map:
                nr, ng, nb = state_color_map[state.name]
                sid = state_id_map.get(state.name, 0)
                owner = state.owner or ""
                cid = country_id_map.get(owner, 0)
            elif getattr(prov, "owner", None) and prov.owner in game_state.countries_data:
                # Tỉnh có chủ nhưng không thuộc bang nào → dùng màu quốc gia trực tiếp
                v = game_state.countries_data[prov.owner]
                nr, ng, nb = int(v[0]), int(v[1]), int(v[2])
                # Gán country_id để vẽ viền quốc gia đúng
                cid = country_id_map.get(prov.owner, 0)
                if cid == 0:
                    country_id_map[prov.owner] = country_ctr
                    cid = country_ctr; country_ctr += 1
                sid = 0
            else:
                nr, ng, nb = C_LAND_EMPTY
                sid, cid = 0, 0
        lut_r[k] = nr; lut_g[k] = ng; lut_b[k] = nb
        lut_s[k] = sid; lut_c[k] = cid
        in_lut[k] = True

    u32 = ((arr[:, :, 0].astype(np.uint32) << np.uint32(16)) |
           (arr[:, :, 1].astype(np.uint32) << np.uint32(8)) |
           arr[:, :, 2].astype(np.uint32))
    mask = in_lut[u32]
    result = np.stack([
        np.where(mask, lut_r[u32], arr[:, :, 0]),
        np.where(mask, lut_g[u32], arr[:, :, 1]),
        np.where(mask, lut_b[u32], arr[:, :, 2]),
    ], axis=2).astype(np.uint8)

    sid_arr = np.where(mask, lut_s[u32], -2).astype(np.int32)
    cid_arr = np.where(mask, lut_c[u32], -2).astype(np.int32)

    # Draw borders
    land = sid_arr >= 0

    # 1. Province transitions (where the source province image color changes)
    diff_p_h = (arr[:-1, :, :] != arr[1:, :, :]).any(axis=2) & land[:-1, :] & land[1:, :]
    diff_p_v = (arr[:, :-1, :] != arr[:, 1:, :]).any(axis=2) & land[:, :-1] & land[:, 1:]

    # 2. State transitions within same country
    diff_s_h = (sid_arr[:-1, :] != sid_arr[1:, :]) & land[:-1, :] & land[1:, :] & (cid_arr[:-1, :] == cid_arr[1:, :])
    diff_s_v = (sid_arr[:, :-1] != sid_arr[:, 1:]) & land[:, :-1] & land[:, 1:] & (cid_arr[:, :-1] == cid_arr[:, 1:])

    # 3. Country transitions
    diff_c_h = (cid_arr[:-1, :] != cid_arr[1:, :]) & land[:-1, :] & land[1:, :] & (cid_arr[:-1, :] > 0) & (cid_arr[1:, :] > 0)
    diff_c_v = (cid_arr[:, :-1] != cid_arr[:, 1:]) & land[:, :-1] & land[:, 1:] & (cid_arr[:, :-1] > 0) & (cid_arr[:, 1:] > 0)

    prov_bdr  = np.array([80,  80,  80],  dtype=np.uint8)  # faint province border
    state_bdr = np.array([45,  45,  45],  dtype=np.uint8)  # medium state border
    ctry_bdr  = np.array([8,   8,   8],   dtype=np.uint8)  # thick country border

    # Set province borders
    result[:-1, :][diff_p_h] = prov_bdr
    result[1:,  :][diff_p_h] = prov_bdr
    result[:, :-1][diff_p_v] = prov_bdr
    result[:, 1: ][diff_p_v] = prov_bdr

    # Overwrite with state borders
    result[:-1, :][diff_s_h] = state_bdr
    result[1:,  :][diff_s_h] = state_bdr
    result[:, :-1][diff_s_v] = state_bdr
    result[:, 1: ][diff_s_v] = state_bdr

    # Overwrite with country borders
    result[:-1, :][diff_c_h] = ctry_bdr
    result[1:,  :][diff_c_h] = ctry_bdr
    result[:, :-1][diff_c_v] = ctry_bdr
    result[:, 1: ][diff_c_v] = ctry_bdr

    result = (result * 0.92).astype(np.uint8)
    print("-> State-level map done!")
    return pygame.surfarray.make_surface(result.transpose(1, 0, 2))

_vignette_surface = None

def draw_map_vignette(screen):
    global _vignette_surface
    sw, sh = screen.get_size()
    if _vignette_surface is None or _vignette_surface.get_size() != (sw, sh):
        _vignette_surface = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for i in range(16):
            w = 8
            rect = pygame.Rect(i * w, i * w, sw - 2 * i * w, sh - 2 * i * w)
            alpha = int((1.0 - (i / 16)) ** 1.5 * 180)
            if alpha > 0:
                pygame.draw.rect(_vignette_surface, (0, 0, 0, alpha), rect, w, border_radius=12)
    screen.blit(_vignette_surface, (0, 0))

# ── Draw helpers (Clean borderless Victoria 3 style) ──
def panel(screen, x, y, w, h, alpha=244):
    # Đổ bóng mềm không viền khung thô
    sh = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
    pygame.draw.rect(sh, (0, 0, 0, 95), (0, 0, w + 8, h + 8), border_radius=6)
    screen.blit(sh, (x - 4, y - 2))
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*C_PANEL, alpha), (0, 0, w, h), border_radius=4)
    screen.blit(s, (x, y))

def gold_border(screen, x, y, w, h, r=4):
    # Bỏ viền thô trên giao diện, giữ hàm tương thích
    pass

def text(screen, fonts, key, txt, x, y, color=None):
    s = fonts[key].render(str(txt), True, color or C_WHITE)
    screen.blit(s,(x,y)); return s

def row(screen, fonts, x, y, label, value, vcol=None):
    text(screen,fonts,"sm",label,x,y,C_GREY)
    vs = fonts["med"].render(str(value),True,vcol or C_WHITE)
    screen.blit(vs,(x+SIDEBAR_W-vs.get_width()-28,y))
    return y+26

def divider(screen, x, y, w):
    pygame.draw.line(screen,C_BORDER,(x+8,y),(x+w-8,y)); return y+10

def _handle_text_field_key(event, txt, cursor, sel_all, max_len=32):
    """Xử lý nhập liệu chuẩn: di chuyển con trỏ Left/Right/Home/End, xóa nhanh Ctrl+A / Ctrl+Backspace / Delete."""
    mods = pygame.key.get_mods()
    ctrl = bool(mods & pygame.KMOD_CTRL)
    if ctrl and event.key == pygame.K_a:
        return txt, len(txt), True
    if event.key == pygame.K_LEFT:
        return txt, max(0, cursor - 1), False
    if event.key == pygame.K_RIGHT:
        return txt, min(len(txt), cursor + 1), False
    if event.key == pygame.K_HOME:
        return txt, 0, False
    if event.key == pygame.K_END:
        return txt, len(txt), False
    if event.key == pygame.K_BACKSPACE:
        if sel_all:
            return "", 0, False
        if cursor > 0:
            if ctrl:
                # Xóa nhanh cả từ trước con trỏ
                i = cursor - 1
                while i > 0 and txt[i - 1] == " ":
                    i -= 1
                while i > 0 and txt[i - 1] != " ":
                    i -= 1
                return txt[:i] + txt[cursor:], i, False
            return txt[:cursor - 1] + txt[cursor:], cursor - 1, False
        return txt, cursor, False
    if event.key == pygame.K_DELETE:
        if sel_all:
            return "", 0, False
        if cursor < len(txt):
            return txt[:cursor] + txt[cursor + 1:], cursor, False
        return txt, cursor, False
    if event.unicode and event.unicode.isprintable() and not ctrl:
        if sel_all:
            txt = ""
            cursor = 0
        if len(txt) < max_len:
            txt = txt[:cursor] + event.unicode + txt[cursor:]
            cursor += len(event.unicode)
        return txt, cursor, False
    return txt, cursor, sel_all


def _cursor_from_click_x(font, txt, click_x, text_start_x):
    """Tính vị trí con trỏ chính xác nhất theo tọa độ X người dùng bấm chuột vào ô nhập."""
    rel_x = click_x - text_start_x
    if rel_x <= 0:
        return 0
    best_i = len(txt)
    best_d = abs(font.size(txt)[0] - rel_x)
    for i in range(len(txt)):
        d = abs(font.size(txt[:i])[0] - rel_x)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def draw_text_input_modal(screen, fonts, title, default_text=""):
    import pygame
    sw, sh = screen.get_size()
    txt = str(default_text or "")
    cursor = len(txt)
    sel_all = False
    clock = pygame.time.Clock()

    overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))

    mw, mh = 460, 210
    mx = sw // 2 - mw // 2
    my = sh // 2 - mh // 2

    input_rect = pygame.Rect(mx + 24, my + 74, mw - 102, 36)
    btn_clear = pygame.Rect(input_rect.right + 6, my + 74, 48, 36)
    btn_confirm = pygame.Rect(mx + 24, my + 148, 180, 38)
    btn_cancel = pygame.Rect(mx + mw - 204, my + 148, 180, 38)

    tick = 0
    pygame.time.wait(150)
    pygame.key.set_repeat(320, 35)
    screen_snapshot = screen.copy()

    try:
        while True:
            tick += 1
            m_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    import sys
                    sys.exit()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if input_rect.collidepoint(event.pos):
                        cursor = _cursor_from_click_x(fonts["med"], txt, event.pos[0], input_rect.x + 8)
                        sel_all = False
                    elif btn_clear.collidepoint(event.pos):
                        txt = ""
                        cursor = 0
                        sel_all = False
                    elif btn_confirm.collidepoint(event.pos):
                        pygame.time.wait(120)
                        return txt.strip()
                    elif btn_cancel.collidepoint(event.pos):
                        pygame.time.wait(120)
                        return None
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        pygame.time.wait(120)
                        return txt.strip()
                    elif event.key == pygame.K_ESCAPE:
                        pygame.time.wait(120)
                        return None
                    else:
                        txt, cursor, sel_all = _handle_text_field_key(event, txt, cursor, sel_all, max_len=36)

            screen.blit(screen_snapshot, (0, 0))
            screen.blit(overlay, (0, 0))

            panel(screen, mx, my, mw, mh, 255)
            pygame.draw.rect(screen, C_GOLD, (mx, my, mw, mh), 2, border_radius=8)

            title_s = fonts["med"].render(title, True, C_GOLD)
            screen.blit(title_s, title_s.get_rect(centerx=sw // 2, y=my + 18))
            hint_s = fonts["sm"].render("Click đặt con trỏ · Ctrl+A chọn hết · Giữ Backspace / Ctrl+Backspace để xóa nhanh", True, (150, 168, 160))
            screen.blit(hint_s, hint_s.get_rect(centerx=sw // 2, y=my + 46))

            # Input box
            pygame.draw.rect(screen, (22, 32, 30), input_rect, border_radius=4)
            pygame.draw.rect(screen, C_GOLD, input_rect, 1, border_radius=4)
            if sel_all and txt:
                sw_sel = min(input_rect.width - 14, fonts["med"].size(txt)[0])
                pygame.draw.rect(screen, (52, 86, 128), (input_rect.x + 7, input_rect.y + 5, sw_sel, 26), border_radius=2)

            text_s = fonts["med"].render(txt, True, C_WHITE)
            screen.set_clip(input_rect.inflate(-6, -4))
            screen.blit(text_s, (input_rect.x + 8, input_rect.y + 6))
            if (tick // 28) % 2 == 0:
                cursor_x = input_rect.x + 8 + fonts["med"].size(txt[:cursor])[0]
                pygame.draw.line(screen, C_GOLD, (cursor_x, input_rect.y + 6), (cursor_x, input_rect.y + 30), 2)
            screen.set_clip(None)

            # Clear button
            cl_hv = btn_clear.collidepoint(m_pos)
            pygame.draw.rect(screen, (120, 46, 46) if cl_hv else (72, 34, 34), btn_clear, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if cl_hv else C_BORDER, btn_clear, 1, border_radius=4)
            cls = fonts["sm"].render("Xóa", True, C_WHITE)
            screen.blit(cls, cls.get_rect(center=btn_clear.center))

            confirm_hov = btn_confirm.collidepoint(m_pos)
            pygame.draw.rect(screen, (35, 88, 54) if confirm_hov else (22, 58, 36), btn_confirm, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if confirm_hov else C_BORDER, btn_confirm, 1, border_radius=4)
            cf_s = fonts["med"].render("Xác nhận", True, C_WHITE)
            screen.blit(cf_s, cf_s.get_rect(center=btn_confirm.center))

            cancel_hov = btn_cancel.collidepoint(m_pos)
            pygame.draw.rect(screen, (112, 42, 42) if cancel_hov else (68, 26, 26), btn_cancel, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if cancel_hov else C_BORDER, btn_cancel, 1, border_radius=4)
            cc_s = fonts["med"].render("Hủy bỏ", True, C_WHITE)
            screen.blit(cc_s, cc_s.get_rect(center=btn_cancel.center))

            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.key.set_repeat(0)


def draw_puppet_creator_modal(screen, fonts, state, game_state):
    """Hộp thoại Lập / Khôi phục Quốc gia Chư hầu nâng cao:
    - Hiển thị TOÀN BỘ các quốc gia lịch sử chưa xuất hiện trên bản đồ (tính từ bản đồ gốc 1836 + quốc gia bị sáp nhập!),
      ưu tiên các nước có lãnh thổ gốc ngay tại bang đang chọn (vd Circassia, United Baltic, Poland, Scotland, Canada, Jabal Shammar...)
    - Click chọn 1 quốc gia gốc để khôi phục ĐÚNG TAG, ĐÚNG MÀU, ĐÚNG CỜ THẬT (+ tùy chọn giao toàn bộ vùng lịch sử của nước đó!)
    - Vẫn hỗ trợ gõ tên & mã cờ tùy ý với con trỏ tự do và xóa nhanh.
    Trả về tuple: (custom_name, flag_tag, revive_tag, release_all_homeland) hoặc (None, None, None, False) nếu hủy.
    """
    import pygame
    from engine.formables import suggest_puppet_flag_and_name, resolve_flag_tag_from_text, load_flag_surface_by_tag
    from engine.releasables import get_releasable_candidates

    sw, sh = screen.get_size()
    ov_tag = getattr(game_state, "player_tag", None)
    all_cands = get_releasable_candidates(game_state, ov_tag, clicked_state=state)

    init_ftag, init_name = suggest_puppet_flag_and_name(state, game_state)
    selected_revive_tag = None
    selected_hl_count = 0
    release_all_homeland = False

    # Nếu có quốc gia lịch sử bản địa ngay trong bang này (Tier 0) -> gợi ý sẵn ở đầu danh sách!
    if all_cands and all_cands[0]["tier"] == 0:
        c0 = all_cands[0]
        selected_revive_tag = c0["tag"]
        init_name = c0["name"]
        init_ftag = c0["flag_tag"]
        selected_hl_count = len(c0["owned_homeland_states"])

    name_txt = init_name or "New Dominion"
    flag_txt = init_ftag or ""
    search_txt = ""
    name_cur, flag_cur, search_cur = len(name_txt), len(flag_txt), 0
    name_sel, flag_sel, search_sel = False, False, False
    active_field = "search"  # "search" | "name" | "flag"
    flag_manually_edited = False
    list_scroll = 0

    overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    mw, mh = 700, 510
    mx = sw // 2 - mw // 2
    my = sh // 2 - mh // 2

    search_rect = pygame.Rect(mx + 20, my + 70, mw - 102, 30)
    search_clr = pygame.Rect(search_rect.right + 6, my + 70, 56, 30)
    list_box = pygame.Rect(mx + 20, my + 106, mw - 40, 176)
    up_btn = pygame.Rect(list_box.right - 52, my + 48, 22, 18)
    dn_btn = pygame.Rect(list_box.right - 26, my + 48, 22, 18)

    # Phần thông tin & tùy chỉnh bên dưới
    name_rect = pygame.Rect(mx + 20, my + 312, mw - 210, 32)
    name_clr = pygame.Rect(name_rect.right + 6, my + 312, 48, 32)
    flag_rect = pygame.Rect(mx + 20, my + 368, 150, 32)
    flag_clr = pygame.Rect(flag_rect.right + 6, my + 368, 48, 32)
    sync_name_btn = pygame.Rect(flag_clr.right + 8, my + 368, 148, 32)
    preview_r = pygame.Rect(mx + mw - 128, my + 310, 108, 72)

    all_hl_chk = pygame.Rect(mx + 20, my + 412, 390, 26)
    btn_confirm = pygame.Rect(mx + 20, my + mh - 50, 316, 36)
    btn_cancel = pygame.Rect(mx + mw - 336, my + mh - 50, 316, 36)

    clock = pygame.time.Clock()
    tick = 0
    pygame.time.wait(150)
    pygame.key.set_repeat(320, 35)
    screen_snapshot = screen.copy()

    _prev_cache = {"key": None, "surf": None, "is_real": False}
    _mini_flag_cache = {}
    ov_flag_raw = (_flags.get(ov_tag, {}).get("default") if ov_tag else None)

    def _get_mini_flag(ftag_s, col_fb):
        k = (ftag_s, col_fb)
        if k not in _mini_flag_cache:
            sr, _ = load_flag_surface_by_tag(ftag_s, fallback_color=col_fb)
            _mini_flag_cache[k] = pygame.transform.smoothscale(sr, (32, 21)).convert_alpha()
        return _mini_flag_cache[k]

    def _get_preview(ftag_s):
        k = (ftag_s.strip().upper(), ov_tag)
        if _prev_cache["key"] != k:
            surf_raw, is_real = load_flag_surface_by_tag(k[0], fallback_color=(72, 128, 92))
            sc_s = pygame.transform.smoothscale(surf_raw, (preview_r.width, preview_r.height)).convert_alpha()
            if ov_flag_raw is not None:
                cw = int(preview_r.width * 0.48)
                ch = int(preview_r.height * 0.48)
                ov_s = pygame.transform.smoothscale(ov_flag_raw, (cw, ch)).convert_alpha()
                pygame.draw.rect(sc_s, (238, 228, 198, 235), (0, 0, cw + 1, ch + 1))
                sc_s.blit(ov_s, (0, 0))
            apply_flag_shader(sc_s)
            _prev_cache["key"] = k
            _prev_cache["surf"] = sc_s
            _prev_cache["is_real"] = is_real
        return _prev_cache["surf"], _prev_cache["is_real"]

    filtered_cands = all_cands
    last_q = ""
    row_h = 34
    vis_rows = list_box.height // row_h

    try:
        while True:
            tick += 1
            m_pos = pygame.mouse.get_pos()

            if search_txt != last_q:
                last_q = search_txt
                filtered_cands = get_releasable_candidates(game_state, ov_tag, clicked_state=state, search_query=search_txt)
                list_scroll = 0

            max_scroll = max(0, len(filtered_cands) - vis_rows)
            list_scroll = max(0, min(list_scroll, max_scroll))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    import sys
                    sys.exit()
                elif event.type == pygame.MOUSEWHEEL:
                    if list_box.collidepoint(m_pos):
                        list_scroll = max(0, min(max_scroll, list_scroll - event.y * 2))
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if search_rect.collidepoint(event.pos):
                        active_field = "search"
                        search_cur = _cursor_from_click_x(fonts["sm"], search_txt, event.pos[0], search_rect.x + 8)
                        search_sel = False
                    elif search_clr.collidepoint(event.pos):
                        active_field = "search"
                        search_txt, search_cur, search_sel = "", 0, False
                    elif up_btn.collidepoint(event.pos):
                        list_scroll = max(0, list_scroll - 3)
                    elif dn_btn.collidepoint(event.pos):
                        list_scroll = min(max_scroll, list_scroll + 3)
                    elif list_box.collidepoint(event.pos):
                        rel_y = event.pos[1] - list_box.y
                        r_idx = list_scroll + (rel_y // row_h)
                        if 0 <= r_idx < len(filtered_cands):
                            pick = filtered_cands[r_idx]
                            selected_revive_tag = pick["tag"]
                            selected_hl_count = len(pick["owned_homeland_states"])
                            name_txt = pick["name"]
                            flag_txt = pick["flag_tag"]
                            name_cur, flag_cur = len(name_txt), len(flag_txt)
                            flag_manually_edited = False
                            if selected_hl_count <= 1:
                                release_all_homeland = False
                    elif name_rect.collidepoint(event.pos):
                        active_field = "name"
                        name_cur = _cursor_from_click_x(fonts["med"], name_txt, event.pos[0], name_rect.x + 8)
                        name_sel = False
                    elif name_clr.collidepoint(event.pos):
                        active_field = "name"
                        name_txt, name_cur, name_sel = "", 0, False
                        selected_revive_tag = None
                    elif flag_rect.collidepoint(event.pos):
                        active_field = "flag"
                        flag_cur = _cursor_from_click_x(fonts["med"], flag_txt, event.pos[0], flag_rect.x + 8)
                        flag_sel = False
                    elif flag_clr.collidepoint(event.pos):
                        active_field = "flag"
                        flag_txt, flag_cur, flag_sel = "", 0, False
                        flag_manually_edited = False
                    elif sync_name_btn.collidepoint(event.pos):
                        ft_u = flag_txt.strip().upper()
                        if ft_u:
                            nm_from_id = get_country_display_name(ft_u, ft_u)
                            name_txt = nm_from_id
                            name_cur = len(name_txt)
                            name_sel = False
                            selected_revive_tag = ft_u if ft_u not in game_state.countries else None
                    elif all_hl_chk.collidepoint(event.pos) and selected_revive_tag and selected_hl_count > 1:
                        release_all_homeland = not release_all_homeland
                    elif btn_confirm.collidepoint(event.pos):
                        pygame.time.wait(120)
                        final_nm = name_txt.strip() or init_name or "New Dominion"
                        final_ft = flag_txt.strip().upper() or (resolve_flag_tag_from_text(final_nm) or init_ftag or "")
                        return final_nm, final_ft, selected_revive_tag, release_all_homeland
                    elif btn_cancel.collidepoint(event.pos):
                        pygame.time.wait(120)
                        return None, None, None, False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        pygame.time.wait(120)
                        final_nm = name_txt.strip() or init_name or "New Dominion"
                        final_ft = flag_txt.strip().upper() or (resolve_flag_tag_from_text(final_nm) or init_ftag or "")
                        return final_nm, final_ft, selected_revive_tag, release_all_homeland
                    elif event.key == pygame.K_ESCAPE:
                        pygame.time.wait(120)
                        return None, None, None, False
                    elif event.key == pygame.K_TAB:
                        order_f = ["search", "name", "flag"]
                        active_field = order_f[(order_f.index(active_field) + 1) % 3]
                    elif active_field == "search":
                        search_txt, search_cur, search_sel = _handle_text_field_key(event, search_txt, search_cur, search_sel, max_len=32)
                    elif active_field == "name":
                        old_n = name_txt
                        name_txt, name_cur, name_sel = _handle_text_field_key(event, name_txt, name_cur, name_sel, max_len=32)
                        if name_txt != old_n:
                            selected_revive_tag = None
                            if not flag_manually_edited:
                                auto_ft = resolve_flag_tag_from_text(name_txt)
                                if auto_ft:
                                    flag_txt = auto_ft
                                    flag_cur = len(flag_txt)
                    else:
                        old_f = flag_txt
                        flag_txt, flag_cur, flag_sel = _handle_text_field_key(event, flag_txt, flag_cur, flag_sel, max_len=12)
                        flag_txt = flag_txt.upper()
                        if flag_txt != old_f:
                            flag_manually_edited = bool(flag_txt.strip())

            screen.blit(screen_snapshot, (0, 0))
            screen.blit(overlay, (0, 0))

            panel(screen, mx, my, mw, mh, 252)
            pygame.draw.rect(screen, (78, 24, 32), (mx, my, mw, 42), border_radius=4)
            t_s = fonts["med"].render(f"KHÔI PHỤC / THIẾT LẬP CHƯ HẦU ({len(all_cands)} quốc gia gốc lưu sẵn)", True, (242, 226, 188))
            screen.blit(t_s, t_s.get_rect(centerx=mx + mw // 2, y=my + 10))

            # Khu vực 1: Danh sách Quốc gia gốc / bị sáp nhập
            text(screen, fonts, "sm", f"Chọn nhanh Quốc gia gốc chưa trên bản đồ (hiển thị {len(filtered_cands)} nước · cuộn chuột hoặc tìm theo tên/TAG):", mx + 20, my + 48, C_GOLD)
            for b_sc, lbl_sc in [(up_btn, "^"), (dn_btn, "v")]:
                pygame.draw.rect(screen, (52, 68, 60) if b_sc.collidepoint(m_pos) else (32, 42, 38), b_sc, border_radius=3)
                screen.blit(fonts["sm"].render(lbl_sc, True, C_GOLD), fonts["sm"].render(lbl_sc, True, C_GOLD).get_rect(center=b_sc.center))

            pygame.draw.rect(screen, (22, 34, 30), search_rect, border_radius=4)
            if active_field == "search":
                pygame.draw.rect(screen, C_GOLD, search_rect, 1, border_radius=4)
            s_disp = search_txt if search_txt else "Tìm kiếm bất kỳ quốc gia gốc nào (vd: Circassia, Poland, Scotland, Canada, Jabal...)"
            screen.set_clip(search_rect.inflate(-6, -2))
            screen.blit(fonts["sm"].render(s_disp, True, C_WHITE if search_txt else (130, 148, 140)), (search_rect.x + 8, search_rect.y + 7))
            if active_field == "search" and (tick // 28) % 2 == 0:
                cx_s = search_rect.x + 8 + fonts["sm"].size(search_txt[:search_cur])[0]
                pygame.draw.line(screen, C_GOLD, (cx_s, search_rect.y + 5), (cx_s, search_rect.y + 25), 2)
            screen.set_clip(None)

            pygame.draw.rect(screen, (92, 40, 40) if search_clr.collidepoint(m_pos) else (62, 32, 32), search_clr, border_radius=4)
            screen.blit(fonts["sm"].render("Xóa", True, C_WHITE), fonts["sm"].render("Xóa", True, C_WHITE).get_rect(center=search_clr.center))

            pygame.draw.rect(screen, (15, 23, 21), list_box, border_radius=4)
            for vi in range(vis_rows):
                ri = list_scroll + vi
                if ri >= len(filtered_cands):
                    break
                cand = filtered_cands[ri]
                rr = pygame.Rect(list_box.x + 4, list_box.y + 2 + vi * row_h, list_box.width - 8, row_h - 3)
                is_sel_c = (selected_revive_tag == cand["tag"])
                rhv_c = rr.collidepoint(m_pos)
                rbg_c = (46, 82, 58) if is_sel_c else ((32, 48, 42) if rhv_c else (22, 33, 30))
                pygame.draw.rect(screen, rbg_c, rr, border_radius=4)
                mfl = _get_mini_flag(cand["flag_tag"], cand["color"])
                screen.blit(mfl, (rr.x + 6, rr.y + 5))
                text(screen, fonts, "sm", f"{cand['name']}  [{cand['tag']}]", rr.x + 46, rr.y + 7, C_GOLD if is_sel_c else C_WHITE)
                if cand["in_clicked_state"]:
                    b_txt, b_col = "★ Bản địa vùng này", (245, 212, 95)
                elif cand["owned_homeland_states"]:
                    b_txt, b_col = f"◆ Có {len(cand['owned_homeland_states'])} bang lịch sử", (125, 225, 155)
                else:
                    b_txt, b_col = "Quốc gia gốc (1836)", (155, 168, 162)
                bs_t = fonts["sm"].render(b_txt, True, b_col)
                screen.blit(bs_t, (rr.right - bs_t.get_width() - 10, rr.y + 7))

            # Khu vực 2: Tên & Mã cờ + Xem trước
            mode_tag_str = f"Khôi phục TAG gốc: [{selected_revive_tag}]" if selected_revive_tag else "Chế độ Tạo mới tùy chỉnh"
            text(screen, fonts, "sm", f"Tên Quốc gia ({mode_tag_str}):", mx + 20, my + 292, C_GOLD)
            pygame.draw.rect(screen, (22, 34, 30), name_rect, border_radius=4)
            if active_field == "name":
                pygame.draw.rect(screen, C_GOLD, name_rect, 1, border_radius=4)
            screen.set_clip(name_rect.inflate(-6, -2))
            screen.blit(fonts["med"].render(name_txt, True, C_WHITE), (name_rect.x + 8, name_rect.y + 5))
            if active_field == "name" and (tick // 28) % 2 == 0:
                cx_n = name_rect.x + 8 + fonts["med"].size(name_txt[:name_cur])[0]
                pygame.draw.line(screen, C_GOLD, (cx_n, name_rect.y + 5), (cx_n, name_rect.y + 27), 2)
            screen.set_clip(None)
            pygame.draw.rect(screen, (110, 44, 44) if name_clr.collidepoint(m_pos) else (68, 32, 32), name_clr, border_radius=4)
            screen.blit(fonts["sm"].render("Xóa", True, C_WHITE), fonts["sm"].render("Xóa", True, C_WHITE).get_rect(center=name_clr.center))

            text(screen, fonts, "sm", "Mã cờ (Flag ID, vd: CIR, UBD, POL, CAN, JOH...):", mx + 20, my + 349, C_GOLD)
            pygame.draw.rect(screen, (22, 34, 30), flag_rect, border_radius=4)
            if active_field == "flag":
                pygame.draw.rect(screen, C_GOLD, flag_rect, 1, border_radius=4)
            screen.set_clip(flag_rect.inflate(-6, -2))
            screen.blit(fonts["med"].render(flag_txt, True, C_GOLD), (flag_rect.x + 8, flag_rect.y + 5))
            if active_field == "flag" and (tick // 28) % 2 == 0:
                cx_f = flag_rect.x + 8 + fonts["med"].size(flag_txt[:flag_cur])[0]
                pygame.draw.line(screen, C_GOLD, (cx_f, flag_rect.y + 5), (cx_f, flag_rect.y + 27), 2)
            screen.set_clip(None)
            pygame.draw.rect(screen, (110, 44, 44) if flag_clr.collidepoint(m_pos) else (68, 32, 32), flag_clr, border_radius=4)
            screen.blit(fonts["sm"].render("Xóa", True, C_WHITE), fonts["sm"].render("Xóa", True, C_WHITE).get_rect(center=flag_clr.center))

            pygame.draw.rect(screen, (46, 74, 102) if sync_name_btn.collidepoint(m_pos) else (32, 54, 78), sync_name_btn, border_radius=4)
            sn_s = fonts["sm"].render("Lấy tên theo Mã cờ", True, C_WHITE)
            screen.blit(sn_s, sn_s.get_rect(center=sync_name_btn.center))

            prev_s, is_real_fl = _get_preview(flag_txt)
            screen.blit(prev_s, preview_r.topleft)
            st_lbl = f"Flag_{flag_txt.upper()}.png" if (is_real_fl and flag_txt.strip()) else "Cờ mặc định"
            text(screen, fonts, "sm", st_lbl, preview_r.x, preview_r.bottom + 4, (115, 225, 150) if is_real_fl else (235, 185, 85))

            # Tùy chọn giao toàn bộ vùng lịch sử nếu quốc gia gốc có >1 bang bạn đang nắm giữ
            if selected_revive_tag and selected_hl_count > 1:
                chk_bg = (36, 76, 52) if release_all_homeland else (26, 38, 34)
                pygame.draw.rect(screen, chk_bg, all_hl_chk, border_radius=4)
                chk_sym = "[X]" if release_all_homeland else "[ ]"
                text(screen, fonts, "sm", f"{chk_sym} Giao toàn bộ vùng lịch sử của {name_txt[:18]} ({selected_hl_count} bang)", all_hl_chk.x + 8, all_hl_chk.y + 5, C_GOLD if release_all_homeland else C_WHITE)
            else:
                text(screen, fonts, "sm", "Sẽ giải phóng bang hiện tại làm chư hầu (kèm Canton Mẫu quốc).", mx + 20, my + 416, (160, 175, 168))

            draw_button(screen, fonts, btn_confirm, "Thành lập Chư hầu »", (36, 98, 56), C_GOLD, C_WHITE, m_pos, "med")
            draw_button(screen, fonts, btn_cancel, "Hủy bỏ", (95, 34, 34), C_BORDER, C_WHITE, m_pos, "med")

            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.key.set_repeat(0)

def _rgb_color(data, default=(120, 120, 120)):
    """Safe (R,G,B) from countries_data entry."""
    if not data:
        return default
    try:
        parts = list(data)[:3]
        if len(parts) < 3:
            return default
        return tuple(int(v) for v in parts)
    except (TypeError, ValueError):
        return default


def get_relations_color(value):
    if value >= 75: return (80, 220, 100)
    if value >= 50: return (80, 200, 120)
    if value >= 25: return (120, 200, 120)
    if value >= 0: return (180, 180, 100)
    if value >= -25: return (200, 150, 80)
    if value >= -50: return (200, 120, 60)
    if value >= -75: return (210, 80, 80)
    return (220, 50, 50)


# ── Tooltip ─────────────────────────────────────────
def draw_province_tooltip(screen, fonts, original_map, color_to_province, mx, my, cam_x, cam_y, zoom, screen_h):
    if is_ui_blocking_click((mx, my), game_state_ref):
        return

    map_w, map_h = original_map.get_size()
    map_x = mx - cam_x
    map_y = my - cam_y
    sw2 = int(map_w * zoom)

    while map_x < 0:
        map_x += sw2
    while map_x >= sw2:
        map_x -= sw2

    if not (0 <= map_x < sw2 and 0 <= map_y < map_h * zoom):
        return

    rx = int(map_x / zoom)
    ry = int(map_y / zoom)
    if not (0 <= rx < map_w and 0 <= ry < map_h):
        return
    rgb = original_map.get_at((rx, ry))[:3]
    prov = color_to_province.get(rgb)
    if not prov:
        prov = find_closest_province(rgb, color_to_province, tolerance=5)
    if not prov or prov.is_sea or prov.is_lake:
        return

    owner = getattr(prov, "owner", None) or "Không có"
    owner_name = get_country_display_name(owner, owner)
    
    state = get_state_for_province(rgb)
    state_name = state.display_name() if state else "Không xác định"
    
    lines = [
        f"🏛️ {state_name}",
        f"👑 {owner_name}",
        f"📍 Tỉnh {prov.id}"
    ]
    
    if state and state.capped_resources:
        top_res = list(state.capped_resources.items())[:2]
        for res, amount in top_res:
            name, icon = RESOURCE_DISPLAY.get(res, (res, "📦"))
            lines.append(f"{icon} {name}: {amount}")
    
    width = max(fonts["sm"].size(line)[0] for line in lines) + 16
    height = len(lines) * (fonts["sm"].get_height() + 4) + 10
    tx = min(mx + 20, SCREEN_W - width - 10)
    ty = max(HUD_H + 10, min(my + 20, screen_h - height - 10))

    panel(screen, tx, ty, width, height, 220)
    pygame.draw.rect(screen, C_GOLD, (tx, ty, width, height), 1, border_radius=4)
    for i, line in enumerate(lines):
        text(screen, fonts, "sm", line, tx + 8, ty + 8 + i * (fonts["sm"].get_height() + 4), C_WHITE)

def draw_build_tooltip(screen, fonts, text_str, mx, my):
    sw, sh = screen.get_size()
    tw, th = 320, 80
    tx, ty = mx + 15, my + 15
    if tx + tw > sw:
        tx = mx - tw - 15
    if ty + th > sh:
        ty = my - th - 15
    # Render tooltip background
    s = pygame.Surface((tw, th), pygame.SRCALPHA)
    s.fill((20, 20, 20, 245))
    screen.blit(s, (tx, ty))
    pygame.draw.rect(screen, C_GOLD, (tx, ty, tw, th), 1, border_radius=4)
    # Word wrap text_str
    words = text_str.split(" ")
    lines = []
    curr = []
    for w in words:
        if fonts["sm"].size(" ".join(curr + [w]))[0] <= tw - 20:
            curr.append(w)
        else:
            lines.append(" ".join(curr))
            curr = [w]
    if curr:
        lines.append(" ".join(curr))
    # Draw lines
    line_y = ty + 10
    for line in lines[:3]:
        text(screen, fonts, "sm", line, tx + 10, line_y, C_WHITE)
        line_y += 18

def draw_market_tooltip(screen, fonts, data, mx, my):
    """Vẽ khung thông tin chi tiết (tooltip) khi di chuột qua hàng hóa."""
    tw, th = 260, 150
    tx = mx + 15
    ty = my + 15
    
    # Adjust position if it goes off screen
    sw, sh = screen.get_size()
    if tx + tw > sw:
        tx = mx - tw - 15
    if ty + th > sh:
        ty = sh - th - 10
        
    pygame.draw.rect(screen, (30, 27, 24), (tx, ty, tw, th), border_radius=4)
    pygame.draw.rect(screen, C_GOLD, (tx, ty, tw, th), 1, border_radius=4)
    
    # Header
    text(screen, fonts, "med", f"{data['icon']} {data['name'].upper()} ({data['good'].upper()})", tx + 12, ty + 10, C_GOLD)
    pygame.draw.line(screen, C_BORDER, (tx + 12, ty + 32), (tx + tw - 12, ty + 32), 1)
    
    # Prices
    text(screen, fonts, "sm", f"Gia co ban: £{data['base']:.2f}", tx + 12, ty + 40, (200, 200, 200))
    text(screen, fonts, "sm", f"Gia hien tai: £{data['price']:.2f}", tx + 12, ty + 60, C_WHITE)
    
    dev_str = f"Lech gia: {data['dev']:+.1f}%"
    dev_color = (240, 110, 110) if data['dev'] > 0 else ((100, 220, 140) if data['dev'] < 0 else C_GREY)
    text(screen, fonts, "sm", dev_str, tx + 12, ty + 80, dev_color)
    
    # Supply and Demand details
    ratio = data['dem'] / max(1.0, data['sup'])
    text(screen, fonts, "sm", f"Tong Cung cap: {int(data['sup'])}", tx + 12, ty + 105, (170, 170, 170))
    text(screen, fonts, "sm", f"Tong Nhu cau: {int(data['dem'])}", tx + 12, ty + 122, (170, 170, 170))
    
    ratio_str = f"Cau/Cung: {ratio*100:.1f}%"
    ratio_s = fonts["sm"].render(ratio_str, True, C_GOLD_DIM)
    screen.blit(ratio_s, (tx + tw - 12 - ratio_s.get_width(), ty + 112))

def create_market_panel_gui(ui_manager, game_state, sw, sh):
    import pygame
    import importlib
    try:
        pygame_gui = importlib.import_module("pygame_gui")
        elements = getattr(pygame_gui, "elements", None)
        UIPanel = getattr(elements, "UIPanel", None) if elements else None
        UILabel = getattr(elements, "UILabel", None) if elements else None
        UIButton = getattr(elements, "UIButton", None) if elements else None
        UIImage = getattr(elements, "UIImage", None) if elements else None
    except Exception:
        pygame_gui = None
        UIPanel = UILabel = UIButton = UIImage = None

    # If pygame_gui isn't installed, fail gracefully (caller should handle None)
    if UIPanel is None or UILabel is None or UIButton is None or UIImage is None:
        return None
    
    panel_w, panel_h = 1000, 530
    panel_x = (sw - panel_w) // 2
    panel_y = max(76, (sh - panel_h) // 2)
    
    container = UIPanel(
        relative_rect=pygame.Rect(panel_x, panel_y, panel_w, panel_h),
        starting_height=1,
        manager=ui_manager
    )
    
    title_label = UILabel(
        relative_rect=pygame.Rect(20, 12, panel_w - 60, 30),
        text="THỊ TRƯỜNG HÀNG HÓA TOÀN CẦU (GLOBAL MARKET)",
        manager=ui_manager,
        container=container,
        object_id="#market_title"
    )
    
    close_btn = UIButton(
        relative_rect=pygame.Rect(panel_w - 40, 8, 30, 30),
        text="X",
        manager=ui_manager,
        container=container,
        object_id="#market_close_btn"
    )
    container.close_btn = close_btn
    
    groups = [
        ("NÔNG NGHIỆP & THỰC PHẨM", ["grain", "fish", "meat", "fruit", "sugar", "tea", "coffee"]),
        ("NGUYÊN LIỆU & NĂNG LƯỢNG", ["wood", "coal", "iron", "fabric", "oil", "rubber", "electricity"]),
        ("CÔNG NGHIỆP & TIÊU DÙNG", ["steel", "clothes", "glass", "tools", "paper", "furniture", "opium"])
    ]
    
    GOODS_INFO = {
        "grain": ("Lúa mì", "🌾"),
        "fish": ("Cá tươi", "🐟"),
        "meat": ("Thịt gia súc", "🥩"),
        "fruit": ("Trái cây", "🍇"),
        "wood": ("Gỗ lâm sản", "🪵"),
        "coal": ("Than đá", "🪨"),
        "iron": ("Quặng sắt", "🔩"),
        "steel": ("Thép tấm", "🪙"),
        "fabric": ("Vải sợi", "🧶"),
        "clothes": ("Quần áo", "👔"),
        "glass": ("Thủy tinh", "🥛"),
        "tools": ("Công cụ", "🛠️"),
        "paper": ("Giấy viết", "📄"),
        "furniture": ("Nội thất", "🪑"),
        "opium": ("Thuốc phiện", "🌿"),
        "tea": ("Chè xanh", "🍵"),
        "coffee": ("Cà phê", "☕"),
        "sugar": ("Đường mía", "🍬"),
        "oil": ("Dầu mỏ", "🛢️"),
        "rubber": ("Cao su", "🧱"),
        "electricity": ("Điện năng", "⚡")
    }
    
    col_x_offsets = [20, 345, 670]
    
    for col_idx, (group_title, goods_list) in enumerate(groups):
        cx = col_x_offsets[col_idx]
        cy = 55
        
        UILabel(
            relative_rect=pygame.Rect(cx, cy, 310, 25),
            text=group_title,
            manager=ui_manager,
            container=container,
            object_id="#market_group_title"
        )
        
        y_item = cy + 30
        for good in goods_list:
            price_val = game_state.market.prices.get(good, 1.0)
            base_val = game_state.market.BASE_PRICES.get(good, 1.0)
            dev_pct = (price_val - base_val) / base_val * 100.0
            
            sup = game_state.market.supply.get(good, 0.0)
            dem = game_state.market.demand.get(good, 0.0)
            
            g_name, g_icon = GOODS_INFO.get(good, (good, "📦"))
            
            dev_color_hex = "#f06e6e" if dev_pct > 0 else ("#64dc8c" if dev_pct < 0 else "#aaaaaa")
            ratio = dem / max(1.0, sup)
            
            tooltip_html = (
                f"<b>{g_icon} {g_name.upper()} ({good.upper()})</b><br>"
                f"Giá cơ bản: £{base_val:.2f}<br>"
                f"Giá hiện tại: <b>£{price_val:.2f}</b><br>"
                f"Lệch giá: <font color=\"{dev_color_hex}\">{dev_pct:+.1f}%</font><br>"
                f"Tổng Cung cấp: {int(sup)}<br>"
                f"Tổng Nhu cầu: {int(dem)}<br>"
                f"Cầu/Cung: {ratio*100:.1f}%"
            )
            
            item_panel = UIPanel(
                relative_rect=pygame.Rect(cx, y_item, 310, 52),
                starting_height=2,
                manager=ui_manager,
                container=container
            )
            
            item_btn = UIButton(
                relative_rect=pygame.Rect(0, 0, 310, 52),
                text="",
                manager=ui_manager,
                container=item_panel,
                tool_tip_text=tooltip_html,
                object_id="#market_good_btn"
            )
            
            icon_surf = get_resource_icon(good)
            if icon_surf is not None:
                UIImage(
                    relative_rect=pygame.Rect(10, 6, 20, 16),
                    image_surface=icon_surf,
                    manager=ui_manager,
                    container=item_panel
                )
                UILabel(
                    relative_rect=pygame.Rect(34, 4, 150, 20),
                    text=g_name,
                    manager=ui_manager,
                    container=item_panel,
                    object_id="#market_good_name"
                )
            else:
                UILabel(
                    relative_rect=pygame.Rect(12, 4, 180, 20),
                    text=f"{g_icon} {g_name}",
                    manager=ui_manager,
                    container=item_panel,
                    object_id="#market_good_name"
                )
            
            UILabel(
                relative_rect=pygame.Rect(180, 4, 118, 20),
                text=f"£{price_val:.2f}",
                manager=ui_manager,
                container=item_panel,
                object_id="#market_good_price"
            )
            
            UILabel(
                relative_rect=pygame.Rect(12, 26, 180, 20),
                text=f"Cung: {int(sup)} | Cầu: {int(dem)}",
                manager=ui_manager,
                container=item_panel,
                object_id="#market_good_stats"
            )
            
            dev_label = UILabel(
                relative_rect=pygame.Rect(180, 26, 118, 20),
                text=f"{dev_pct:+.1f}%",
                manager=ui_manager,
                container=item_panel,
                object_id="#market_good_dev"
            )
            try:
                dev_label.text_colour = pygame.Color(dev_color_hex)
                dev_label.rebuild()
            except:
                pass
                
            y_item += 58
            
    return container

def draw_market_indicators(screen, game_state):
    """Không còn dùng (bảng Thị trường đã đồng bộ hoàn toàn sang native Pygame Victoria 3)."""
    return


def draw_market_panel(screen, fonts, game_state):
    """Bảng Thị trường Hàng hóa Toàn cầu đồng bộ phong cách Victoria 3 + Bảng Xếp hạng Sản xuất & Thưởng Hạng #1."""
    global show_market_panel, _market_tab, _market_selected_good
    from engine.economy import (
        COMMODITY_LEADER_BONUSES, compute_commodity_rankings, get_country_top1_goods,
    )

    sw, sh = screen.get_size()
    panel_w = min(1100, sw - 40)
    panel_h = min(640, sh - 80)
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, (sh - panel_h) // 2)
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    # Nền xanh rêu Victoria 3 + Tiêu đề đỏ rượu vang đồng bộ với Chính trị & Hồ sơ!
    dim_surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
    dim_surf.fill((0, 0, 0, 145))
    screen.blit(dim_surf, (0, 0))

    bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(bg, (20, 30, 27, 252), (0, 0, panel_w, panel_h), border_radius=5)
    screen.blit(bg, (panel_x, panel_y))
    pygame.draw.rect(screen, (86, 24, 32), (panel_x, panel_y, panel_w, 46), border_radius=4)

    t_s = fonts["title"].render("THỊ TRƯỜNG HÀNG HÓA & XẾP HẠNG SẢN XUẤT", True, (242, 226, 188))
    screen.blit(t_s, t_s.get_rect(centerx=panel_x + panel_w // 2, y=panel_y + 11))

    # Nút đóng
    cl_r = pygame.Rect(panel_x + panel_w - 36, panel_y + 9, 28, 28)
    cl_h = cl_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (165, 45, 45) if cl_h else (105, 32, 32), cl_r, border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, cl_r, 1, border_radius=4)
    xs = fonts["med"].render("X", True, C_WHITE)
    screen.blit(xs, xs.get_rect(center=cl_r.center))
    if cl_h and m_down:
        show_market_panel = False
        pygame.time.wait(180)
        return

    rankings = getattr(game_state, "commodity_rankings", None)
    if not rankings:
        rankings = compute_commodity_rankings(game_state.countries)
        game_state.commodity_rankings = rankings

    player_tag = game_state.player_tag
    my_top1 = get_country_top1_goods(player_tag, game_state)

    # 2 Tab chính + tóm tắt Hạng #1 của ta
    tab_y = panel_y + 54
    for ti, (tid, tlbl) in enumerate([
        ("prices", "Giá cả Thị trường (21 Mặt hàng)"),
        ("rankings", f"Bảng Xếp hạng & Thưởng Hạng #1 (Ta giữ {len(my_top1)} Top 1)"),
    ]):
        tr = pygame.Rect(panel_x + 16 + ti * 336, tab_y, 328, 30)
        tsel = (_market_tab == tid)
        thv = tr.collidepoint(mx, my)
        pygame.draw.rect(screen, (78, 28, 34) if tsel else ((36, 52, 46) if thv else (24, 36, 32)), tr, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if tsel else (62, 78, 72), tr, 1, border_radius=4)
        ts = fonts["sm"].render(tlbl, True, C_GOLD if tsel else C_WHITE)
        screen.blit(ts, ts.get_rect(center=tr.center))
        if thv and m_down and not tsel:
            _market_tab = tid
            pygame.time.wait(140)

    if my_top1:
        top_names = ", ".join(COMMODITY_LEADER_BONUSES[g][0] for g, _ in my_top1[:4])
        if len(my_top1) > 4:
            top_names += f" +{len(my_top1)-4}"
        text(screen, fonts, "sm", f"Đứng #1 Thế giới: {top_names}", panel_x + 696, tab_y + 7, C_GOLD)
    else:
        text(screen, fonts, "sm", "Click mặt hàng bất kỳ để xem Top 10 & Thưởng #1!", panel_x + 696, tab_y + 7, C_GREY)

    groups = [
        ("NÔNG NGHIỆP & THỰC PHẨM", ["grain", "fish", "meat", "fruit", "sugar", "tea", "coffee"]),
        ("NGUYÊN LIỆU & NĂNG LƯỢNG", ["wood", "coal", "iron", "fabric", "oil", "rubber", "electricity"]),
        ("CÔNG NGHIỆP & TIÊU DUNG", ["steel", "clothes", "glass", "tools", "paper", "furniture", "opium"]),
    ]

    body_y = tab_y + 38
    if _market_tab == "prices":
        col_w = (panel_w - 56) // 3
        for ci, (gtitle, glist) in enumerate(groups):
            cx = panel_x + 16 + ci * (col_w + 12)
            col_h = panel_h - (body_y - panel_y) - 16
            pygame.draw.rect(screen, (17, 26, 23), (cx, body_y, col_w, col_h), border_radius=5)
            pygame.draw.rect(screen, (56, 72, 66), (cx, body_y, col_w, col_h), 1, border_radius=5)
            pygame.draw.rect(screen, (64, 24, 30), (cx + 1, body_y + 1, col_w - 2, 26), border_radius=4)
            hs = fonts["sm"].render(gtitle, True, (240, 224, 185))
            screen.blit(hs, hs.get_rect(center=(cx + col_w // 2, body_y + 14)))

            iy = body_y + 32
            rh = max(58, (col_h - 38) // 7)
            for g in glist:
                rr = pygame.Rect(cx + 6, iy, col_w - 12, rh - 6)
                hov = rr.collidepoint(mx, my)
                price_v = game_state.market.prices.get(g, 1.0)
                base_v = game_state.market.BASE_PRICES.get(g, 1.0)
                dev = (price_v - base_v) / max(0.1, base_v) * 100.0
                sup = int(game_state.market.supply.get(g, 100))
                dem = int(game_state.market.demand.get(g, 100))
                edge_c = (225, 95, 95) if dev > 10 else ((95, 220, 140) if dev < -10 else C_GOLD_DIM)
                dev_c = (235, 110, 110) if dev > 1 else ((105, 225, 145) if dev < -1 else C_GREY)

                pygame.draw.rect(screen, (36, 52, 46) if hov else (25, 37, 33), rr, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if hov else (50, 66, 60), rr, 1, border_radius=4)
                pygame.draw.rect(screen, edge_c, (rr.x + 1, rr.y + 1, 4, rr.height - 2), border_radius=2)

                ric = get_resource_icon(g)
                tx = rr.x + 10
                if ric is not None:
                    screen.blit(ric, (rr.x + 10, rr.y + 7))
                    tx = rr.x + 36
                g_vi = COMMODITY_LEADER_BONUSES.get(g, (g, 0, "", {}))[0]
                text(screen, fonts, "med", g_vi, tx, rr.y + 4, C_WHITE)

                pr_s = fonts["med"].render(f"£{price_v:.2f}", True, C_GOLD)
                screen.blit(pr_s, (rr.right - pr_s.get_width() - 8, rr.y + 4))
                dv_s = fonts["sm"].render(f"{dev:+.1f}%", True, dev_c)
                screen.blit(dv_s, (rr.right - dv_s.get_width() - 8, rr.y + 28))

                # Hiện cờ nước Hạng #1 mặt hàng này ngay trên thẻ!
                top_rows = rankings.get(g, [])
                if top_rows:
                    l_tag = top_rows[0][0]
                    fl1 = get_flag(l_tag, size=(20, 13), game_state=game_state)
                    if fl1:
                        screen.blit(fl1, (rr.x + 10, rr.y + 30))
                    l_nm = get_country_display_name(l_tag, l_tag)[:12]
                    text(screen, fonts, "sm", f"#1 {l_nm}  (Cung {sup})", rr.x + 34, rr.y + 28, C_GOLD if l_tag == player_tag else C_GREY)
                else:
                    text(screen, fonts, "sm", f"Cung: {sup} | Cầu: {dem}", rr.x + 10, rr.y + 28, C_GREY)

                if hov and m_down:
                    _market_selected_good = g
                    _market_tab = "rankings"
                    pygame.time.wait(150)
                iy += rh
    else:
        # ── TAB 2: BẢNG XẾP HẠNG SẢN XUẤT THẾ GIỚI & THƯỞNG HẠNG #1 ──
        lw = 350
        lh = panel_h - (body_y - panel_y) - 16
        lx = panel_x + 16
        rx = lx + lw + 14
        rw = panel_w - lw - 46

        # Cột trái: Chọn 1 trong 21 mặt hàng (lưới 2 cột nhỏ gọn)
        pygame.draw.rect(screen, (17, 26, 23), (lx, body_y, lw, lh), border_radius=5)
        pygame.draw.rect(screen, (56, 72, 66), (lx, body_y, lw, lh), 1, border_radius=5)
        pygame.draw.rect(screen, (64, 24, 30), (lx + 1, body_y + 1, lw - 2, 26), border_radius=4)
        text(screen, fonts, "sm", "CHỌN MẶT HÀNG (21 LOẠI)", lx + 12, body_y + 5, C_GOLD)

        all_goods = list(COMMODITY_LEADER_BONUSES.keys())
        gw = (lw - 20) // 2
        gh = 38
        for gi, g in enumerate(all_goods):
            gx = lx + 6 + (gi % 2) * (gw + 6)
            gy = body_y + 32 + (gi // 2) * (gh + 4)
            gr = pygame.Rect(gx, gy, gw, gh)
            gsel = (_market_selected_good == g)
            ghv = gr.collidepoint(mx, my)
            rows_g = rankings.get(g, [])
            is_p1 = bool(rows_g and rows_g[0][0] == player_tag)
            gbg = (74, 32, 36) if gsel else ((34, 62, 46) if is_p1 else ((36, 52, 46) if ghv else (24, 36, 32)))
            pygame.draw.rect(screen, gbg, gr, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if (gsel or is_p1) else (52, 68, 62), gr, 1, border_radius=4)
            ric = get_resource_icon(g)
            tx = gx + 6
            if ric is not None:
                screen.blit(ric, (gx + 6, gy + 10))
                tx = gx + 30
            g_vi = COMMODITY_LEADER_BONUSES[g][0]
            text(screen, fonts, "sm", g_vi[:12], tx, gy + 5, C_GOLD if is_p1 else C_WHITE)
            if is_p1:
                text(screen, fonts, "sm", "#1 Thế giới!", tx, gy + 20, (110, 230, 145))
            elif rows_g:
                text(screen, fonts, "sm", f"#1 {rows_g[0][0]}", tx, gy + 20, C_GREY)
            if ghv and m_down:
                _market_selected_good = g
                pygame.time.wait(130)

        # Cột phải: Chi tiết Thưởng Hạng #1 + Top 10 Quốc gia sản xuất
        pygame.draw.rect(screen, (17, 26, 23), (rx, body_y, rw, lh), border_radius=5)
        pygame.draw.rect(screen, (56, 72, 66), (rx, body_y, rw, lh), 1, border_radius=5)

        g_key = _market_selected_good
        g_vi, g_pres, g_stat, _ = COMMODITY_LEADER_BONUSES.get(g_key, (g_key, 4.0, "+£30", {}))
        pygame.draw.rect(screen, (68, 26, 32), (rx + 1, body_y + 1, rw - 2, 66), border_radius=4)
        ric_b = get_resource_icon(g_key)
        if ric_b is not None:
            screen.blit(pygame.transform.smoothscale(ric_b, (32, 26)), (rx + 14, body_y + 18))
        text(screen, fonts, "title", f"XẾP HẠNG SẢN XUẤT: {g_vi.upper()}", rx + 56, body_y + 8, C_GOLD)
        text(screen, fonts, "sm", f"Thưởng Hạng #1 Thế giới:  +{g_pres:.0f} Uy tín  |  {g_stat}", rx + 56, body_y + 38, (130, 235, 160))

        # Bảng Top 10 sản xuất
        rows_top = rankings.get(g_key, [])
        tot_world = max(1.0, sum(a for _, a in rows_top))
        ry = body_y + 76
        text(screen, fonts, "sm", "Hạng", rx + 16, ry, C_GOLD_DIM)
        text(screen, fonts, "sm", "Quốc gia", rx + 80, ry, C_GOLD_DIM)
        text(screen, fonts, "sm", "Sản lượng", rx + 360, ry, C_GOLD_DIM)
        text(screen, fonts, "sm", "Thị phần", rx + 470, ry, C_GOLD_DIM)
        text(screen, fonts, "sm", "Danh hiệu", rx + 560, ry, C_GOLD_DIM)
        pygame.draw.line(screen, (58, 74, 68), (rx + 12, ry + 20), (rx + rw - 12, ry + 20), 1)
        ry += 26

        if not rows_top:
            text(screen, fonts, "sm", "Chưa có quốc gia nào sản xuất mặt hàng này. Hãy xây công trình tương ứng để chiếm Hạng #1!", rx + 20, ry + 20, C_GREY)
        else:
            for idx_r, (r_tag, r_amt) in enumerate(rows_top[:10]):
                is_me = (r_tag == player_tag)
                rbox = pygame.Rect(rx + 10, ry, rw - 20, 34)
                rbg = (34, 68, 48) if is_me else ((48, 42, 26) if idx_r == 0 else (24, 36, 32))
                pygame.draw.rect(screen, rbg, rbox, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if (idx_r == 0 or is_me) else (48, 62, 56), rbox, 1, border_radius=4)

                rk_c = C_GOLD if idx_r == 0 else ((200, 210, 220) if idx_r == 1 else ((205, 145, 95) if idx_r == 2 else C_GREY))
                text(screen, fonts, "med", f"#{idx_r + 1}", rx + 18, ry + 6, rk_c)
                fl_r = get_flag(r_tag, size=(28, 18), game_state=game_state)
                if fl_r:
                    screen.blit(fl_r, (rx + 78, ry + 8))
                r_nm = get_country_display_name(r_tag, r_tag)
                text(screen, fonts, "sm", r_nm[:24] + (" (BẠN)" if is_me else ""), rx + 114, ry + 8, C_GOLD if is_me else C_WHITE)
                text(screen, fonts, "sm", f"{r_amt:,.1f}", rx + 360, ry + 8, (135, 225, 165))
                text(screen, fonts, "sm", f"{(r_amt / tot_world) * 100:.1f}%", rx + 470, ry + 8, C_WHITE)
                badge = "BÁ CHỦ HÀNG HÓA" if idx_r == 0 else ("Cường sản" if idx_r < 3 else "Nhà cung cấp")
                text(screen, fonts, "sm", badge, rx + 560, ry + 8, C_GOLD if idx_r == 0 else C_GREY)
                ry += 38

def draw_build_panel(screen, fonts, game_state, selected_state=None):
    """Bảng Xây dựng Công trình gọn theo Tab kiểu AoH3 + Cột chọn toàn bộ Bang sở hữu bên trái + Tab Công ty Tự xây Vic3."""
    global _build_tab, _build_page, _build_state_scroll, _selected_build_state
    from engine.law_effects import AOH3_BUILDINGS

    sw, sh = screen.get_size()
    panel_w = min(1140, sw - 32)
    panel_h = min(640, sh - 80)
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, (sh - panel_h) // 2)

    bg_b = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(bg_b, (20, 30, 27, 250), (0, 0, panel_w, panel_h), border_radius=5)
    screen.blit(bg_b, (panel_x, panel_y))
    pygame.draw.rect(screen, (86, 24, 32), (panel_x, panel_y, panel_w, 46), border_radius=4)
    text(screen, fonts, "title", "XÂY DỰNG CÔNG TRÌNH", panel_x + 18, panel_y + 9, C_GOLD)

    country = game_state.player_country
    if not country:
        return False

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    # Nút đóng dùng ảnh gốc data/hud/button_close.png
    close_btn = pygame.Rect(panel_x + panel_w - 36, panel_y + 8, 28, 28)
    if draw_close_button(screen, fonts, close_btn, (mx, my)) and m_down:
        pygame.time.wait(200)
        return True

    # Lấy toàn bộ danh sách bang có đất thuộc chủ quyền của người chơi (bao gồm cả bang chia tách!)
    from engine.game_state import get_country_owned_states
    owned_states = get_country_owned_states(game_state, game_state.player_tag)
    owned_states.sort(key=lambda s: s.display_name if not callable(getattr(s, "display_name", None)) else s.display_name())

    def _player_owns_in_state(st_obj):
        if not st_obj:
            return False
        if getattr(st_obj, "owner", None) == game_state.player_tag:
            return True
        return any(getattr(p, "owner", None) == game_state.player_tag for p in getattr(st_obj, "provinces", []))

    if _selected_build_state and _player_owns_in_state(_selected_build_state):
        active_st = _selected_build_state
    elif selected_state and _player_owns_in_state(selected_state):
        active_st = selected_state
        _selected_build_state = selected_state
    elif owned_states:
        active_st = owned_states[0]
        _selected_build_state = active_st
    else:
        text(screen, fonts, "sm", "Bạn chưa sở hữu bang nào để xây dựng!", panel_x + 24, panel_y + 120, C_RED)
        return False
    selected_state = active_st

    state_display = getattr(selected_state, 'display_name', None)
    if callable(state_display):
        state_display = state_display()
    elif state_display is None:
        state_display = getattr(selected_state, 'name', 'Unknown')

    total_built = sum(b.level for b in getattr(selected_state, "buildings", []))
    text(screen, fonts, "sm", f"Đang chọn: {state_display}   |   Đã xây: {total_built} công trình   |   Ngân khố: £{int(country.treasury):,}", panel_x + 290, panel_y + 15, (238, 226, 194))

    # ── CỘT TRÁI: DANH SÁCH TOÀN BỘ BANG SỞ HỮU (CHỌN BANG NHANH KHÔNG CẦN ĐÓNG PANEL!) ──
    side_w = 224
    side_x = panel_x + 12
    side_y = panel_y + 54
    side_h = panel_h - 66
    pygame.draw.rect(screen, (16, 24, 22), (side_x, side_y, side_w, side_h), border_radius=5)
    pygame.draw.rect(screen, (58, 74, 68), (side_x, side_y, side_w, side_h), 1, border_radius=5)
    pygame.draw.rect(screen, (62, 24, 30), (side_x + 1, side_y + 1, side_w - 2, 28), border_radius=4)
    text(screen, fonts, "sm", f"BANG CỦA BẠN ({len(owned_states)})", side_x + 10, side_y + 6, C_GOLD)

    # Nút cuộn danh sách bang lên / xuống
    st_row_h = 44
    max_vis_st = max(1, (side_h - 66) // st_row_h)
    max_st_scroll = max(0, len(owned_states) - max_vis_st)
    _build_state_scroll = max(0, min(_build_state_scroll, max_st_scroll))

    if max_st_scroll > 0:
        up_st = pygame.Rect(side_x + side_w - 52, side_y + 3, 22, 22)
        dn_st = pygame.Rect(side_x + side_w - 26, side_y + 3, 22, 22)
        for sr_btn, slbl, dlt in [(up_st, "^", -3), (dn_st, "v", 3)]:
            shv = sr_btn.collidepoint(mx, my)
            pygame.draw.rect(screen, (72, 46, 36) if shv else (42, 32, 28), sr_btn, border_radius=3)
            pygame.draw.rect(screen, C_GOLD_DIM, sr_btn, 1, border_radius=3)
            ss_b = fonts["sm"].render(slbl, True, C_GOLD)
            screen.blit(ss_b, ss_b.get_rect(center=sr_btn.center))
            if shv and m_down:
                _build_state_scroll = max(0, min(max_st_scroll, _build_state_scroll + dlt))
                pygame.time.wait(110)

    sy_item = side_y + 34
    for st_i in owned_states[_build_state_scroll : _build_state_scroll + max_vis_st]:
        sr = pygame.Rect(side_x + 6, sy_item, side_w - 12, st_row_h - 4)
        is_cur_st = (st_i.name == selected_state.name)
        shv = sr.collidepoint(mx, my)
        sbg = (42, 74, 54) if is_cur_st else ((32, 48, 42) if shv else (22, 33, 30))
        pygame.draw.rect(screen, sbg, sr, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if is_cur_st else (52, 68, 62), sr, 1, border_radius=4)
        dn = st_i.display_name if not callable(getattr(st_i, "display_name", None)) else st_i.display_name()
        cnt_b = sum(b.level for b in getattr(st_i, "buildings", []))
        is_c = game_state.player_tag in getattr(st_i, "core_owners", {game_state.player_tag})
        text(screen, fonts, "sm", dn[:19], sr.x + 8, sr.y + 4, C_GOLD if is_cur_st else C_WHITE)
        c_tag = "Core" if is_c else "Chưa ĐH"
        c_col = (120, 220, 150) if is_c else (235, 165, 95)
        text(screen, fonts, "sm", f"{cnt_b} CT · {st_i.population:.1f}M · {c_tag}", sr.x + 8, sr.y + 21, c_col)
        if shv and m_down and not is_cur_st:
            _selected_build_state = st_i
            selected_state = st_i
            pygame.time.wait(120)
        sy_item += st_row_h

    if max_st_scroll > 0:
        text(screen, fonts, "sm", f"Trang {_build_state_scroll + 1}-{min(len(owned_states), _build_state_scroll + max_vis_st)}/{len(owned_states)}", side_x + 12, side_y + side_h - 22, C_GREY)

    # Dịch toàn bộ vùng xây dựng sang bên phải cột chọn Bang!
    orig_panel_x, orig_panel_w = panel_x, panel_w
    panel_x = side_x + side_w + 8
    panel_w = orig_panel_w - side_w - 20

    # ── 7 Tabs: 5 nhóm công trình + Công ty Tự xây + Dự án Quốc gia tích hợp chung! ──
    from engine.companies import COMPANY_DEFS, ensure_company_config, run_company_auto_build, apply_building_instant_effects
    from engine.projects import ensure_project_attrs, get_available_projects, start_project, cancel_project
    ensure_company_config(country)
    ensure_project_attrs(country)
    avail_projects_list = get_available_projects(country, game_state)
    auto_badge = " [BẬT]" if country.auto_build_enabled else ""
    tabs = [
        ("all",       "Tất cả"),
        ("economy",   "Kinh tế"),
        ("industry",  "Công nghiệp"),
        ("military",  "Quân sự"),
        ("admin",     "Hành chính"),
        ("companies", f"Công ty{auto_badge}"),
        ("projects",  f"Dự án QG ({len(avail_projects_list)})"),
    ]
    tab_x = panel_x + 12
    tab_y = panel_y + 54
    tab_h = 30
    for tid, tlabel in tabs:
        tw = max(78, fonts["sm"].size(tlabel)[0] + 18)
        trect = pygame.Rect(tab_x, tab_y, tw, tab_h)
        is_sel = (_build_tab == tid)
        thov = trect.collidepoint(mx, my)
        bg = (
            (86, 62, 22) if (tid == "projects" and country.active_project and not is_sel)
            else ((36, 78, 52) if (tid == "companies" and country.auto_build_enabled and not is_sel)
                  else ((72, 48, 28) if is_sel else ((48, 42, 36) if thov else (32, 28, 24))))
        )
        bord = C_GOLD if is_sel else (C_GOLD_DIM if thov else C_BORDER)
        pygame.draw.rect(screen, bg, trect, border_radius=4)
        pygame.draw.rect(screen, bord, trect, 1, border_radius=4)
        ts = fonts["sm"].render(tlabel, True, C_GOLD if is_sel else C_WHITE)
        screen.blit(ts, ts.get_rect(center=trect.center))
        if thov and m_down and not is_sel:
            _build_tab = tid
            _build_page = 0
            pygame.time.wait(140)
        tab_x += tw + 5

    pygame.draw.line(screen, C_GOLD_DIM, (panel_x + 12, tab_y + tab_h + 6), (panel_x + panel_w - 12, tab_y + tab_h + 6), 1)

    # ── TAB DỰ ÁN QUỐC GIA (TÍCH HỢP NGAY TRONG BẢNG XÂY DỰNG!) ──
    if _build_tab == "projects":
        global _projects_page
        py0_p = tab_y + tab_h + 12
        special_cnt_p = sum(1 for _, pd in avail_projects_list if pd.get("scope") != "Chung")
        text(screen, fonts, "sm", f"Khả dụng: {len(avail_projects_list)} dự án ({special_cnt_p} đặc thù theo quốc gia/vùng đất) · Đang chạy: {country.active_project or 'Không'}", panel_x + 14, py0_p + 2, (195, 212, 200))

        per_pg_p = 6
        tot_pg_p = max(1, (len(avail_projects_list) + per_pg_p - 1) // per_pg_p)
        _projects_page = max(0, min(_projects_page, tot_pg_p - 1))
        if tot_pg_p > 1:
            pr_prev = pygame.Rect(panel_x + panel_w - 188, py0_p - 2, 60, 24)
            pr_next = pygame.Rect(panel_x + panel_w - 74, py0_p - 2, 60, 24)
            if draw_button(screen, fonts, pr_prev, "< Trước", (36, 48, 42), C_GOLD_DIM, C_GOLD, (mx, my), "sm") and m_down:
                _projects_page = (_projects_page - 1) % tot_pg_p
                pygame.time.wait(150)
            if draw_button(screen, fonts, pr_next, "Sau >", (36, 48, 42), C_GOLD_DIM, C_GOLD, (mx, my), "sm") and m_down:
                _projects_page = (_projects_page + 1) % tot_pg_p
                pygame.time.wait(150)
            pg_sp = fonts["sm"].render(f"{_projects_page + 1}/{tot_pg_p}", True, C_GOLD)
            screen.blit(pg_sp, pg_sp.get_rect(centerx=(pr_prev.right + pr_next.left) // 2, centery=pr_prev.centery))

        p_slice = avail_projects_list[_projects_page * per_pg_p : (_projects_page + 1) * per_pg_p]
        p_cols = 3
        p_gap_x, p_gap_y = 10, 12
        p_cw = (panel_w - 28 - p_gap_x * (p_cols - 1)) // p_cols
        p_ch = 228
        p_grid_y = py0_p + 28
        tech_names_p = {
            "steam_engine": "Động cơ hơi nước", "railway": "Đường sắt",
            "medicine": "Y học", "education": "Giáo dục",
            "bureaucracy": "Hành chính", "nationalism": "Dân tộc",
            "electricity": "Điện khí hóa",
        }

        for idx_p, (pk, p_data) in enumerate(p_slice):
            cx_p = panel_x + 14 + (idx_p % p_cols) * (p_cw + p_gap_x)
            cy_p = p_grid_y + (idx_p // p_cols) * (p_ch + p_gap_y)

            is_done_p = (pk in country.completed_projects)
            is_act_p = (country.active_project == pk)
            is_spec_p = (p_data.get("scope", "Chung") != "Chung")

            req_p = p_data.get("requirements", {})
            r_tech = req_p.get("tech")
            has_t = (r_tech in getattr(country, "technologies", [])) if r_tech else True
            r_gdp = req_p.get("gdp")
            has_g = (country.gdp >= r_gdp) if r_gdp else True
            req_ok_p = has_t and has_g
            has_m_p = (country.treasury >= p_data["cost"])

            cbg_p = (36, 32, 24) if is_spec_p else (26, 33, 30)
            cbd_p = C_GOLD if is_act_p else (C_GREEN if is_done_p else ((186, 148, 64) if is_spec_p else C_BORDER))
            pygame.draw.rect(screen, cbg_p, (cx_p, cy_p, p_cw, p_ch), border_radius=5)
            pygame.draw.rect(screen, cbd_p, (cx_p, cy_p, p_cw, p_ch), 2 if (is_act_p or is_spec_p) else 1, border_radius=5)

            sc_lbl = f"[{p_data.get('scope', 'Chung')}]"
            sc_s = fonts["sm"].render(sc_lbl, True, (255, 226, 130) if is_spec_p else (145, 220, 200))
            sc_r = pygame.Rect(cx_p + p_cw - sc_s.get_width() - 14, cy_p + 7, sc_s.get_width() + 8, 18)
            pygame.draw.rect(screen, (92, 66, 22) if is_spec_p else (32, 62, 56), sc_r, border_radius=3)
            screen.blit(sc_s, sc_s.get_rect(center=sc_r.center))

            text(screen, fonts, "med", p_data["name"][:22], cx_p + 10, cy_p + 8, C_GOLD if not is_done_p else C_GREY)
            d_lines = wrap_text(p_data["desc"], fonts["sm"], p_cw - 20)
            for li_d, dl_d in enumerate(d_lines[:2]):
                text(screen, fonts, "sm", dl_d, cx_p + 10, cy_p + 34 + li_d * 17, C_WHITE)

            eff_lines = wrap_text(f"Hiệu ứng: {p_data['effects_desc']}", fonts["sm"], p_cw - 20)
            for li_e, el_d in enumerate(eff_lines[:2]):
                text(screen, fonts, "sm", el_d, cx_p + 10, cy_p + 74 + li_e * 17, (145, 225, 175))

            text(screen, fonts, "sm", f"Chi phí: £{p_data['cost']:,}  |  {p_data['time']} lượt", cx_p + 10, cy_p + 114, C_GOLD_DIM)

            if not r_tech and not r_gdp:
                r_txt, r_col = "Yêu cầu: Không", C_WHITE
            else:
                rp = []
                if r_tech:
                    rp.append(f"{tech_names_p.get(r_tech, r_tech)} ({'Có' if has_t else 'Chưa'})")
                if r_gdp:
                    rp.append(f"GDP≥{r_gdp}M ({'Đạt' if has_g else 'Chưa'})")
                r_txt = "Yêu cầu: " + ", ".join(rp)
                r_col = C_GREEN if req_ok_p else C_RED
            text(screen, fonts, "sm", r_txt[:34], cx_p + 10, cy_p + 136, r_col)

            btn_p = pygame.Rect(cx_p + 10, cy_p + p_ch - 40, p_cw - 20, 30)
            if is_done_p:
                pygame.draw.rect(screen, (25, 45, 30), btn_p, border_radius=4)
                pygame.draw.rect(screen, C_GREEN, btn_p, 1, border_radius=4)
                ds_p = fonts["sm"].render("ĐÃ HOÀN THÀNH", True, C_GREEN)
                screen.blit(ds_p, ds_p.get_rect(center=btn_p.center))
            elif is_act_p:
                bw_p = p_cw - 92
                pygame.draw.rect(screen, C_BORDER, (cx_p + 10, cy_p + p_ch - 30, bw_p, 12), border_radius=3)
                pct_p = country.project_progress / max(1, country.project_time_needed)
                fw_p = int(bw_p * max(0.0, min(1.0, pct_p)))
                if fw_p > 0:
                    pygame.draw.rect(screen, C_GOLD, (cx_p + 10, cy_p + p_ch - 30, fw_p, 12), border_radius=3)
                text(screen, fonts, "sm", f"{country.project_progress}/{country.project_time_needed}L", cx_p + bw_p + 16, cy_p + p_ch - 34, C_WHITE)
                can_p = pygame.Rect(cx_p + p_cw - 38, cy_p + p_ch - 36, 28, 22)
                if draw_button(screen, fonts, can_p, "X", (120, 40, 40), C_GOLD, C_WHITE, (mx, my), "sm") and m_down:
                    cancel_project(country)
                    pygame.time.wait(180)
            else:
                can_go = req_ok_p and has_m_p and (country.active_project is None)
                bg_go = (42, 138, 78) if can_go else (52, 48, 44)
                lbl_go = "KÍCH HOẠT DỰ ÁN" if can_go else ("ĐANG CHẠY DỰ ÁN KHÁC" if country.active_project else ("CHƯA ĐỦ ĐIỀU KIỆN" if not req_ok_p else "THIẾU NGÂN KHỐ"))
                if draw_button(screen, fonts, btn_p, lbl_go, bg_go, C_GOLD if can_go else C_BORDER, C_WHITE if can_go else C_GREY, (mx, my), "sm"):
                    if m_down and can_go:
                        start_project(country, pk, game_state=game_state)
                        pygame.time.wait(180)
        return False

    # ── TAB CÔNG TY TỰ XÂY (PRIVATE CONSTRUCTION KIỂU VIC3) — BỐ CỤC 2 HÀNG GỌN KHÔNG BAO GIỜ TRÀN VIỀN! ──
    if _build_tab == "companies":
        cy0 = tab_y + tab_h + 12
        # Hàng 1: Công tắc tổng + Nút chạy thử 1 đợt ngay
        tog_r = pygame.Rect(panel_x + 12, cy0, 310, 34)
        thv = tog_r.collidepoint(mx, my)
        tbg = (36, 108, 62) if country.auto_build_enabled else (88, 38, 38)
        pygame.draw.rect(screen, tuple(min(255, c + 18) for c in tbg) if thv else tbg, tog_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD, tog_r, 1, border_radius=5)
        tlbl = "TỰ ĐỘNG XÂY DỰNG: ĐANG BẬT" if country.auto_build_enabled else "TỰ ĐỘNG XÂY DỰNG: ĐANG TẮT"
        ts2 = fonts["med"].render(tlbl, True, C_WHITE)
        screen.blit(ts2, ts2.get_rect(center=tog_r.center))
        if thv and m_down:
            country.auto_build_enabled = not country.auto_build_enabled
            pygame.time.wait(160)

        run_r = pygame.Rect(panel_x + 334, cy0, 235, 34)
        rhv = run_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (52, 86, 118) if rhv else (34, 60, 88), run_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD_DIM, run_r, 1, border_radius=5)
        rs2 = fonts["sm"].render("Cho Công ty xây ngay 1 đợt »", True, C_WHITE)
        screen.blit(rs2, rs2.get_rect(center=run_r.center))
        if rhv and m_down:
            was_en = country.auto_build_enabled
            country.auto_build_enabled = True
            run_company_auto_build(country, game_state)
            country.auto_build_enabled = was_en
            pygame.time.wait(180)

        # Hàng 2: Chọn mức dự trữ kho bạc (trái) & Giới hạn tối đa/lượt (phải) — nằm gọn 100% trong panel_w!
        cy1 = cy0 + 42
        text(screen, fonts, "sm", "Giữ tối thiểu kho bạc:", panel_x + 12, cy1 + 4, C_GOLD_DIM)
        rx_res = panel_x + 162
        for ri, rval in enumerate([100, 300, 600, 1200]):
            rr = pygame.Rect(rx_res + ri * 62, cy1, 56, 24)
            rsel = (country.auto_build_reserve == rval)
            rhv2 = rr.collidepoint(mx, my)
            pygame.draw.rect(screen, (78, 56, 26) if rsel else ((46, 52, 46) if rhv2 else (28, 34, 30)), rr, border_radius=3)
            pygame.draw.rect(screen, C_GOLD if rsel else C_BORDER, rr, 1, border_radius=3)
            rvs = fonts["sm"].render(f"£{rval}", True, C_GOLD if rsel else C_WHITE)
            screen.blit(rvs, rvs.get_rect(center=rr.center))
            if rhv2 and m_down:
                country.auto_build_reserve = rval
                pygame.time.wait(130)

        mx_lim = panel_x + 422
        text(screen, fonts, "sm", "Tối đa/lượt:", mx_lim, cy1 + 4, C_GOLD_DIM)
        lim_opts = [(1, "1"), (3, "3"), (5, "5"), (10, "10"), (0, "Tối đa")]
        lx_cur = mx_lim + 84
        for mval, mlbl in lim_opts:
            mw_l = 58 if mval == 0 else 36
            mr = pygame.Rect(lx_cur, cy1, mw_l, 24)
            msel = (country.auto_build_max_per_turn == mval)
            mhv2 = mr.collidepoint(mx, my)
            pygame.draw.rect(screen, (78, 56, 26) if msel else ((46, 52, 46) if mhv2 else (28, 34, 30)), mr, border_radius=3)
            mvs = fonts["sm"].render(mlbl, True, C_GOLD if msel else C_WHITE)
            screen.blit(mvs, mvs.get_rect(center=mr.center))
            if mhv2 and m_down:
                country.auto_build_max_per_turn = mval
                pygame.time.wait(130)
            lx_cur += mw_l + 5

        # Lưới 2x2 cho 4 Công ty Tư nhân
        grid_y = cy1 + 34
        cw2 = (panel_w - 36) // 2
        ch2 = 96
        for ci, cdef in enumerate(COMPANY_DEFS):
            cx_c = panel_x + 16 + (ci % 2) * (cw2 + 12)
            cy_c = grid_y + (ci // 2) * (ch2 + 12)
            cr = pygame.Rect(cx_c, cy_c, cw2, ch2)
            is_on = country.auto_build_companies.get(cdef["id"], True)
            chv = cr.collidepoint(mx, my)
            pygame.draw.rect(screen, (30, 46, 38) if is_on else (32, 28, 28), cr, border_radius=5)
            pygame.draw.rect(screen, C_GOLD if chv else (cdef["color"] if is_on else C_BORDER), cr, 1, border_radius=5)
            pygame.draw.rect(screen, cdef["color"] if is_on else C_GREY, (cx_c + 1, cy_c + 1, 5, ch2 - 2), border_radius=2)

            text(screen, fonts, "med", cdef["name"], cx_c + 14, cy_c + 10, C_WHITE if is_on else C_GREY)
            st_lbl = "ĐANG HOẠT ĐỘNG" if is_on else "TẠM DỪNG"
            st_s = fonts["sm"].render(st_lbl, True, C_GREEN if is_on else C_RED)
            screen.blit(st_s, (cr.right - st_s.get_width() - 12, cy_c + 12))

            dlines = wrap_text(cdef["desc"], fonts["sm"], cw2 - 28)
            for li, dl in enumerate(dlines[:2]):
                text(screen, fonts, "sm", dl, cx_c + 14, cy_c + 38 + li * 18, (195, 200, 195))
            text(screen, fonts, "sm", "Click vào thẻ để Bật / Tắt công ty này", cx_c + 14, cy_c + 80, C_GOLD_DIM)
            if chv and m_down:
                country.auto_build_companies[cdef["id"]] = not is_on
                pygame.time.wait(150)

        # Nhật ký tự xây gần đây
        log_y = grid_y + 2 * (ch2 + 12) + 4
        log_h = max(120, panel_y + panel_h - log_y - 14)
        pygame.draw.rect(screen, (18, 24, 22), (panel_x + 16, log_y, panel_w - 32, log_h), border_radius=5)
        pygame.draw.rect(screen, (58, 72, 66), (panel_x + 16, log_y, panel_w - 32, log_h), 1, border_radius=5)
        econ_law = getattr(country, "active_laws", {}).get("Economic System", "Traditionalism")
        bonus_txt = " (Luật Tự do Thị trường: -15% giá, +1 công trình/lượt!)" if econ_law == "Laissez-Faire" else ""
        text(screen, fonts, "sm", f"NHẬT KÝ CÔNG TY TỰ XÂY GẦN ĐÂY{bonus_txt}", panel_x + 26, log_y + 8, C_GOLD)
        logs = list(reversed(country.auto_build_log[-7:]))
        if not logs:
            text(screen, fonts, "sm", "Chưa có công trình tự xây nào. Bật công tắc trên và bấm Lượt kế » (hoặc bấm 'Cho Công ty xây ngay').", panel_x + 26, log_y + 34, C_GREY)
        else:
            for li, ltxt in enumerate(logs):
                ly2 = log_y + 32 + li * 20
                if ly2 + 18 < log_y + log_h:
                    text(screen, fonts, "sm", "• " + ltxt, panel_x + 26, ly2, (165, 225, 175))
        return False

    # Lọc danh sách công trình theo tab
    items = AOH3_BUILDINGS if _build_tab == "all" else [b for b in AOH3_BUILDINGS if b["cat"] == _build_tab]

    # Phân trang gọn 3 cột x 4 hàng = 12 công trình/trang
    per_page = 12
    total_pages = max(1, (len(items) + per_page - 1) // per_page)
    _build_page = max(0, min(_build_page, total_pages - 1))

    if total_pages > 1:
        p_prev = pygame.Rect(panel_x + panel_w - 148, tab_y, 32, tab_h)
        p_next = pygame.Rect(panel_x + panel_w - 48, tab_y, 32, tab_h)
        for prect, plbl, delta in [(p_prev, "«", -1), (p_next, "»", 1)]:
            phov = prect.collidepoint(mx, my)
            pygame.draw.rect(screen, (58, 48, 36) if phov else (36, 31, 26), prect, border_radius=4)
            pygame.draw.rect(screen, C_GOLD_DIM, prect, 1, border_radius=4)
            ps = fonts["med"].render(plbl, True, C_GOLD)
            screen.blit(ps, ps.get_rect(center=prect.center))
            if phov and m_down:
                _build_page = (_build_page + delta) % total_pages
                pygame.time.wait(150)
        pg_s = fonts["sm"].render(f"{_build_page + 1}/{total_pages}", True, C_WHITE)
        screen.blit(pg_s, pg_s.get_rect(centerx=panel_x + panel_w - 82, centery=tab_y + tab_h // 2))

    # ── Lưới 3 cột x 4 hàng cực gọn ──
    grid_top = tab_y + tab_h + 14
    cols = 3
    gap_x, gap_y = 12, 10
    card_w = (panel_w - 32 - gap_x * (cols - 1)) // cols
    card_h = 98
    page_items = items[_build_page * per_page : (_build_page + 1) * per_page]

    hover_tip = None
    for idx, binfo in enumerate(page_items):
        r_idx = idx // cols
        c_idx = idx % cols
        bx = panel_x + 16 + c_idx * (card_w + gap_x)
        by = grid_top + r_idx * (card_h + gap_y)

        btype = binfo["btype"]
        cost = binfo["cost"]
        max_lvl = binfo["max_lvl"]
        lvl = sum(b.level for b in selected_state.get_buildings_by_type(btype))
        level_ok = (lvl < max_lvl)
        can_afford = (country.treasury >= cost)
        can_build = level_ok and can_afford

        rect = pygame.Rect(bx, by, card_w, card_h)
        hov = rect.collidepoint(mx, my)

        if not level_ok:
            bg_c = (28, 40, 32)
            bord_c = C_GREEN
        elif can_build:
            bg_c = (44, 54, 42) if hov else (32, 36, 30)
            bord_c = C_GOLD if hov else (82, 92, 74)
        else:
            bg_c = (40, 34, 32) if hov else (30, 27, 25)
            bord_c = C_GOLD_DIM if hov else C_BORDER

        pygame.draw.rect(screen, bg_c, rect, border_radius=5)
        pygame.draw.rect(screen, bord_c, rect, 1, border_radius=5)
        pygame.draw.rect(screen, binfo["accent"], (bx + 1, by + 1, 4, card_h - 2), border_radius=2)

        # Icon + Tên công trình + Cấp độ
        tx = bx + 12
        ric = get_resource_icon(binfo["icon_key"])
        if ric is not None:
            screen.blit(ric, (bx + 11, by + 10))
            tx = bx + 42

        name_s = fonts["med"].render(binfo["name"], True, C_WHITE if can_build else (195, 190, 180))
        if name_s.get_width() > card_w - (tx - bx) - 62:
            name_s = fonts["sm"].render(binfo["name"], True, C_WHITE if can_build else (195, 190, 180))
        screen.blit(name_s, (tx, by + 10))

        lvl_col = C_GREEN if not level_ok else (C_GOLD if lvl > 0 else C_GREY)
        lvl_s = fonts["sm"].render(f"Cấp {lvl}/{max_lvl}", True, lvl_col)
        screen.blit(lvl_s, (bx + card_w - lvl_s.get_width() - 10, by + 12))

        # Hiệu ứng chính (màu xanh lá sáng dễ đọc ngay không cần hover!)
        eff_s = fonts["sm"].render(binfo["effect_short"], True, (115, 215, 145))
        screen.blit(eff_s, (bx + 12, by + 40))

        # Thanh đáy thẻ: Giá + Nút/Trạng thái xây nhanh
        pygame.draw.line(screen, (52, 46, 40), (bx + 10, by + 64), (bx + card_w - 10, by + 64), 1)
        cost_col = C_GOLD if can_afford else C_RED
        text(screen, fonts, "sm", f"Chi phí: £{cost}", bx + 12, by + 72, cost_col)

        status_txt = "Tối đa" if not level_ok else ("+ Xây ngay" if can_build else "Thiếu tiền")
        status_col = C_GREEN if not level_ok else (C_GOLD if (hov and can_build) else ((150, 220, 160) if can_build else C_RED))
        st_s = fonts["sm"].render(status_txt, True, status_col)
        screen.blit(st_s, (bx + card_w - st_s.get_width() - 12, by + 72))

        if hov:
            hover_tip = f"{binfo['name']}: {binfo['desc']}"
            if can_build and m_down:
                country.treasury -= cost
                selected_state.add_building(btype)
                from engine.companies import apply_building_instant_effects
                apply_building_instant_effects(country, btype)
                pygame.time.wait(180)

    # ── Thanh tóm tắt Cơ cấu Dân cư gọn 1 hàng dưới đáy ──
    footer_y = panel_y + panel_h - 86
    pygame.draw.rect(screen, (20, 17, 15), (panel_x + 2, footer_y, panel_w - 4, 84), border_radius=4)
    pygame.draw.line(screen, C_GOLD_DIM, (panel_x + 12, footer_y), (panel_x + panel_w - 12, footer_y), 1)
    text(screen, fonts, "sm", f"CƠ CẤU DÂN CƯ BANG {str(state_display).upper()} (Dân số: {selected_state.population:.2f}M)", panel_x + 16, footer_y + 8, C_GOLD)

    POP_INFO = {
        "farmers": ("Nông Dân", (100, 200, 100)),
        "laborers": ("Công Nhân", (100, 150, 210)),
        "machinists": ("Thợ Máy", (210, 180, 95)),
        "aristocrats": ("Quý Tộc", (200, 110, 210)),
        "clergymen": ("Giáo Sĩ", (240, 200, 110)),
        "bureaucrats": ("Quan Chức", (110, 210, 230)),
    }
    state_pop = selected_state.population
    pop_share = state_pop / max(0.01, country.population)
    cx = panel_x + 16
    cy = footer_y + 32
    chip_w = (panel_w - 32 - 5 * 10) // 6
    for pop in getattr(country, "pops", []):
        if pop.type not in POP_INFO:
            continue
        p_name, p_color = POP_INFO[pop.type]
        st_sz = int(pop.size * pop_share)
        pct = (st_sz / max(1, int(state_pop * 1000000))) * 100.0
        sz_str = f"{st_sz/1e6:.1f}M" if st_sz >= 1e6 else (f"{st_sz/1e3:.0f}K" if st_sz >= 1e3 else str(st_sz))
        pygame.draw.rect(screen, (32, 28, 24), (cx, cy, chip_w, 42), border_radius=4)
        pygame.draw.rect(screen, C_BORDER, (cx, cy, chip_w, 42), 1, border_radius=4)
        pygame.draw.rect(screen, p_color, (cx + 1, cy + 1, 3, 40))
        text(screen, fonts, "sm", p_name, cx + 10, cy + 4, C_WHITE)
        text(screen, fonts, "sm", f"{sz_str} ({pct:.0f}%)", cx + 10, cy + 21, C_GOLD_DIM)
        cx += chip_w + 10

    if hover_tip:
        draw_build_tooltip(screen, fonts, hover_tip, mx, my)

    return False

def update_regime_from_laws(country):
    gov_principle = country.active_laws.get("Governance Principles", "Monarchy")
    dist_power = country.active_laws.get("Distribution of Power", "Autocracy")
    
    new_gov = "default"
    if gov_principle in ("Monarchy", "Social Monarchy"):
        new_gov = "absolute_monarchy"
    elif gov_principle in ("Presidential Republic", "Parliamentary Republic"):
        if dist_power == "Autocracy":
            new_gov = "dictatorship"
        else:
            new_gov = "republic"
    elif gov_principle == "Theocracy":
        new_gov = "theocracy"
    elif gov_principle == "Council Republic":
        new_gov = "communist"
    elif gov_principle == "Corporate State":
        new_gov = "fascist"
    elif gov_principle == "Chiefdom":
        new_gov = "default"
    elif gov_principle == "Colonial Administration":
        new_gov = "default"
        
    country.government = new_gov

def draw_law_tooltip(screen, fonts, law_name, mx, my, sw, sh):
    data = PARSED_LAWS.get(law_name)
    if not data:
        return

    import re
        
    # Tính kích thước tooltip dựa trên nội dung
    tw = 380
    desc_lines = wrap_text(data.get("desc", ""), fonts["sm"], tw - 24)
    reqs = data.get("requirements", [])
    effects = data.get("effects", [])
    
    # Tính chiều cao cần
    line_h = 18
    th = 50 + len(desc_lines) * line_h + 10
    if reqs:
        th += 30 + line_h
    if effects:
        th += 30 + min(3, len(effects)) * line_h
    
    # Điều chỉnh vị trí
    tx, ty = mx + 15, my + 15
    if tx + tw > sw:
        tx = mx - tw - 15
    if ty + th > sh:
        ty = my - th - 15
    
    # Vẽ khung tooltip
    panel(screen, tx, ty, tw, th, 255)
    pygame.draw.rect(screen, C_GOLD, (tx, ty, tw, th), 1, border_radius=4)
    
    # Tiêu đề luật
    text(screen, fonts, "med", law_name.upper(), tx + 12, ty + 10, C_GOLD)
    
    # Mô tả
    dy = ty + 38
    for line in desc_lines[:4]:
        text(screen, fonts, "sm", line, tx + 12, dy, C_WHITE)
        dy += line_h
    
    # Yêu cầu
    if reqs:
        dy += 4
        text(screen, fonts, "sm", "Yêu cầu:", tx + 12, dy, (180, 220, 255))
        dy += line_h
        for req in reqs[:2]:
            clean_req = re.sub(r'\{\{[^|]+\|([^}]+)[^}]*\}\}', r'\1', req)
            text(screen, fonts, "sm", f"• {clean_req[:35]}", tx + 16, dy, (150, 200, 255))
            dy += line_h
    
    # Hiệu ứng
    if effects:
        dy += 4
        text(screen, fonts, "sm", "Hiệu ứng:", tx + 12, dy, C_GREEN)
        dy += line_h
        for eff in effects[:3]:
            clean_eff = re.sub(r'\{\{[^|]+\|([^}]+)[^}]*\}\}', r'\1', eff)
            clean_eff = clean_eff.replace("'''", "").replace("''", "")
            if len(clean_eff) > 42:
                clean_eff = clean_eff[:39] + "..."
            text(screen, fonts, "sm", f"• {clean_eff}", tx + 16, dy, C_GREY)
            dy += line_h

CATEGORY_DISPLAY = {
    "Governance Principles": "Nguyên tắc Cai trị (Governance Principles)",
    "Distribution of Power": "Phân chia Quyền lực (Distribution of Power)",
    "Bureaucracy": "Hệ thống Quan liêu (Bureaucracy)",
    "Internal Security": "An ninh Nội bộ (Internal Security)",
    "Caste Hegemony": "Hệ thống Đẳng cấp (Caste Hegemony)",
    "Army Model": "Mô hình Quân đội (Army Model)",
    "Navy Model": "Mô hình Hải quân (Navy Model)"
}


def draw_politics_panel(screen, fonts, game_state):
    """Vẽ bảng Chính trị kiểu Victoria 3: Tab [Luật pháp], [Phe phái], [Quốc gia Hợp nhất] — không border thô, không click-through."""
    global show_politics_panel, _selected_law_category, _law_scroll, _politics_tab, _pol_prev_mouse_down
    from engine.interest_groups import (
        ensure_interest_groups, calculate_law_enactment, start_law_enactment,
        improve_faction_relation, toggle_faction_government, toggle_suppress_faction,
    )
    sw, sh = screen.get_size()

    # Màu cho từng giá trị luật
    LAW_COLORS = {
        # Đỏ - lạc hậu/độc tài
        "Autocracy": (200, 70, 70),
        "Debt Slavery": (200, 70, 70),
        "Serfdom": (200, 70, 70),
        "Child Labor Allowed": (200, 70, 70),
        "No Freedom of Speech": (180, 80, 80),
        "No Workers' Rights": (180, 80, 80),
        "No Health System": (180, 80, 80),
        "No Schools": (180, 80, 80),
        "No Social Security": (180, 80, 80),
        "Legacy Slavery": (200, 70, 70),
        # Xanh - tiến bộ
        "Universal Suffrage": (80, 180, 100),
        "Multiculturalism": (80, 180, 100),
        "Slavery Banned": (80, 180, 100),
        "Women's Suffrage": (80, 180, 100),
        "Public Schools": (80, 180, 100),
        "Public Health Insurance": (80, 180, 100),
        "Workers' Protections": (80, 180, 100),
        "Protected Speech": (80, 180, 100),
        "Legalized Unions": (80, 180, 100),
        # Vàng - trung lập/quý tộc
        "Monarchy": (212, 175, 55),
        "Oligarchy": (180, 150, 60),
        "Professional Army": (180, 160, 80),
        "Mercantilism": (180, 160, 80),
        "Free Trade": (150, 200, 120),
    }

    DEFAULT_LAWS_BY_CAT = {
        "Governance Principles": ["Monarchy", "Presidential Republic", "Parliamentary Republic", "Theocracy", "Council Republic", "Corporate State"],
        "Distribution of Power": ["Autocracy", "Oligarchy", "Landowner Voting", "Wealth Voting", "Universal Suffrage", "Single-Party State", "Anarchy"],
        "Citizenship": ["National Supremacy", "Racial Segregation", "Cultural Exclusion", "Multiculturalism"],
        "Church and State": ["State Religion", "Freedom of Conscience", "Total Separation"],
        "Bureaucracy": ["Hereditary Bureaucrats", "Appointed Bureaucrats", "Elected Bureaucrats"],
        "Army Model": ["Peasant Levies", "Professional Army", "Mass Conscription"],
        "Navy Model": ["Merchant Navy", "Professional Navy", "Capital Fleet", "Diplomatic Fleet"],
        "Internal Security": ["No Home Affairs", "National Guard", "Secret Police", "Guaranteed Liberties"],
        "Economic System": ["Traditionalism", "Agrarianism", "Interventionism", "Laissez-Faire", "Command Economy"],
        "Trade Policy": ["Mercantilism", "Protectionism", "Free Trade"],
        "Taxation": ["Land-Based Taxation", "Per-Capita Taxation", "Proportional Taxation", "Graduated Taxation"],
        "Land Reform": ["Serfdom", "Tenant Farmers", "Commercialized Agriculture", "Homesteading"],
        "Colonization": ["No Colonial Affairs", "Frontier Colonization", "Colonial Exploitation", "Colonial Resettlement"],
        "Policing": ["No Police", "Local Police Force", "Dedicated Police Force"],
        "Education System": ["No Schools", "Religious Schools", "Private Schools", "Public Schools"],
        "Health System": ["No Health System", "Charity Hospitals", "Private Health Insurance", "Public Health Insurance"],
        "Free Speech": ["No Freedom of Speech", "Censorship", "Right of Assembly", "Protected Speech"],
        "Labor Rights": ["No Workers' Rights", "Workplace Safety Regulations", "Regulatory Bodies", "Workers' Protections"],
        "Children's Rights": ["Child Labor Allowed", "Restricted Child Labor", "Compulsory Primary School"],
        "Rights of Women": ["Legal Guardianship", "Women in the Workplace", "Women's Suffrage"],
        "Welfare": ["No Social Security", "Poor Laws", "Old Age Pension"],
        "Migration": ["Closed Borders", "Migration Controls", "No Migration Controls"],
        "Slavery": ["Debt Slavery", "Legacy Slavery", "Slavery Banned"],
        "Labor Associations": ["Guild System", "Labor Movement Banned", "Legalized Unions", "Workplace Councils"],
    }

    def _get_laws_for_category(cat_name):
        out = []
        seen = set()
        for ln, ld in PARSED_LAWS.items():
            if ld.get("category", "").lower() == cat_name.lower() and ln not in seen:
                out.append(ln)
                seen.add(ln)
        for ln in DEFAULT_LAWS_BY_CAT.get(cat_name, []):
            if ln not in seen:
                out.append(ln)
                seen.add(ln)
        return out or ["Monarchy"]

    # Khung chính phong cách Victoria 3 không border thô (chừa khoảng trống cho thanh gợi ý & MENU ở đáy)
    panel_w = min(1140, sw - 32)
    panel_h = min(600, sh - 114)
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, min(sh - panel_h - 38, (sh - panel_h) // 2))

    panel(screen, panel_x, panel_y, panel_w, panel_h, 250)
    pygame.draw.rect(screen, (86, 24, 32), (panel_x, panel_y, panel_w, 46), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, (110, 88, 52), (panel_x + 12, panel_y + 46), (panel_x + panel_w - 12, panel_y + 46), 1)

    t_pol = fonts["title"].render("CHÍNH TRỊ & LUẬT PHÁP", True, (240, 224, 185))
    screen.blit(t_pol, t_pol.get_rect(centerx=panel_x + panel_w // 2, y=panel_y + 11))

    country = game_state.player_country
    if not country:
        return False

    if not hasattr(country, "active_laws") or not country.active_laws:
        country.active_laws = {
            "Governance Principles": "Monarchy",
            "Distribution of Power": "Autocracy",
            "Citizenship": "National Supremacy",
            "Church and State": "State Religion",
            "Bureaucracy": "Appointed Bureaucrats",
            "Army Model": "Professional Army",
            "Navy Model": "Merchant Navy",
            "Internal Security": "No Home Affairs",
            "Economic System": "Traditionalism",
            "Trade Policy": "Mercantilism",
            "Taxation": "Land-Based Taxation",
            "Land Reform": "Serfdom",
            "Colonization": "No Colonial Affairs",
            "Policing": "Local Police Force",
            "Education System": "No Schools",
            "Health System": "No Health System",
            "Free Speech": "No Freedom of Speech",
            "Labor Rights": "No Workers' Rights",
            "Children's Rights": "Child Labor Allowed",
            "Rights of Women": "Legal Guardianship",
            "Welfare": "No Social Security",
            "Migration": "Closed Borders",
            "Slavery": "Debt Slavery",
            "Labor Associations": "Guild System"
        }

    mx, my = pygame.mouse.get_pos()
    m_down_pol = pygame.mouse.get_pressed()[0]
    m_click_pol = m_down_pol and (not _pol_prev_mouse_down)
    _pol_prev_mouse_down = m_down_pol

    modal_open = bool(_selected_law_category)
    bg_click = m_click_pol and (not modal_open)

    # Nút đóng dùng texture gốc button_close.png
    close_btn = pygame.Rect(panel_x + panel_w - 36, panel_y + 9, 28, 28)
    if draw_close_button(screen, fonts, close_btn, (mx, my)) and bg_click:
        _selected_law_category = None
        return True

    # Khởi tạo phe phái + 3 Tab: [Luật pháp] | [Phe phái] | [Quốc gia Hợp nhất (Formables)]!
    factions = ensure_interest_groups(country)
    ptab_y = panel_y + 52
    for idx_pt, (ptid, ptlbl) in enumerate([
        ("laws", "Luật pháp (24)"),
        ("factions", "Phe phái Chính trị (6)"),
        ("formables", "Quốc gia Hợp nhất (26)"),
    ]):
        ptr = pygame.Rect(panel_x + 16 + idx_pt * 194, ptab_y, 188, 28)
        psel = (_politics_tab == ptid)
        phv = (not modal_open) and ptr.collidepoint(mx, my)
        pygame.draw.rect(screen, (88, 30, 38) if psel else ((36, 52, 46) if phv else (26, 39, 35)), ptr, border_radius=4)
        if psel:
            pygame.draw.rect(screen, C_GOLD, (ptr.x + 8, ptr.bottom - 2, ptr.width - 16, 2))
        pts = fonts["sm"].render(ptlbl, True, C_GOLD if psel else C_WHITE)
        screen.blit(pts, pts.get_rect(center=ptr.center))
        if phv and bg_click and not psel:
            _politics_tab = ptid
            _selected_law_category = None

    # Hiển thị Bất ổn & Tiến trình thông qua luật ngay bên phải thanh Tab!
    enacting = getattr(country, "enacting_law", None)
    unrest_v = getattr(country, "unrest", 5.0)
    un_col = (105, 220, 140) if unrest_v < 25 else ((235, 190, 75) if unrest_v < 55 else C_RED)
    if enacting:
        from engine.law_effects import get_law_info as _gli
        en_vi = _gli(enacting["law_name"])[0]
        bar_box = pygame.Rect(panel_x + 604, ptab_y, panel_w - 620, 28)
        pygame.draw.rect(screen, (26, 40, 35), bar_box, border_radius=4)
        prog_w = int((bar_box.width - 74) * max(0.0, min(1.0, enacting.get("progress", 0) / 100.0)))
        if prog_w > 0:
            pygame.draw.rect(screen, (42, 118, 72), (bar_box.x + 2, bar_box.y + 2, prog_w, bar_box.height - 4), border_radius=3)
        en_txt = f"Đang trình: {en_vi[:24]} ({enacting.get('progress', 0)}%) · {enacting.get('success_chance', 0)}% · Bế tắc {enacting.get('stalls', 0)}/4"
        text(screen, fonts, "sm", en_txt[:66], bar_box.x + 8, bar_box.y + 5, C_WHITE)
        can_r = pygame.Rect(bar_box.right - 66, bar_box.y + 3, 62, 22)
        chv_e = (not modal_open) and can_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (145, 42, 42) if chv_e else (95, 34, 34), can_r, border_radius=3)
        cs_e = fonts["sm"].render("Hủy luật", True, C_WHITE)
        screen.blit(cs_e, cs_e.get_rect(center=can_r.center))
        if chv_e and bg_click:
            country.enacting_law = None
    else:
        text(screen, fonts, "sm", f"Bất ổn: {unrest_v:.1f}%  |  Chọn luật để trình nghị viện hoặc hợp nhất quốc gia", panel_x + 608, ptab_y + 5, un_col)

    # ── TAB 3: QUỐC GIA HỢP NHẤT (CHỈ HIỆN CÁC FORMABLE LIÊN QUAN — CÓ NÚT XEM TẤT CẢ!) ──
    if _politics_tab == "formables":
        from engine.formables import FORMABLE_NATIONS, check_formable_status, form_nation, load_flag_surface_by_tag, is_formable_relevant
        global _formables_page, _formable_flag_preview_cache, _formables_show_all
        if "_formables_page" not in globals():
            _formables_page = 0
        if "_formable_flag_preview_cache" not in globals():
            _formable_flag_preview_cache = {}
        if "_formables_show_all" not in globals():
            _formables_show_all = False

        rel_formables = [f for f in FORMABLE_NATIONS if is_formable_relevant(country, f, game_state)]
        display_formables = FORMABLE_NATIONS if _formables_show_all else (rel_formables if rel_formables else FORMABLE_NATIONS)

        fy0 = ptab_y + 36
        per_page = 9
        total_pages = max(1, (len(display_formables) + per_page - 1) // per_page)
        _formables_page = max(0, min(_formables_page, total_pages - 1))

        hdr_f_txt = (
            f"Hiển thị {len(display_formables)} Quốc gia Hợp nhất liên quan tới nước bạn (Đặt cờ tại data/flags/Flag_<Mã cờ>.png)"
            if not _formables_show_all
            else f"Đang xem toàn bộ {len(FORMABLE_NATIONS)} Quốc gia Hợp nhất (Đặt cờ tại data/flags/Flag_<Mã cờ>.png)"
        )
        text(screen, fonts, "sm", hdr_f_txt, panel_x + 18, fy0, (215, 220, 200))

        # Nút lọc Chỉ liên quan / Xem tất cả
        flt_r = pygame.Rect(panel_x + panel_w - 318, fy0 - 3, 132, 24)
        fhv_fl = flt_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (62, 46, 36) if fhv_fl else ((42, 68, 52) if not _formables_show_all else (58, 42, 34)), flt_r, border_radius=4)
        flt_lbl = f"Xem tất cả ({len(FORMABLE_NATIONS)})" if not _formables_show_all else f"Chỉ liên quan ({len(rel_formables)})"
        flt_s = fonts["sm"].render(flt_lbl, True, C_GOLD)
        screen.blit(flt_s, flt_s.get_rect(center=flt_r.center))
        if fhv_fl and bg_click:
            _formables_show_all = not _formables_show_all
            _formables_page = 0

        # Nút phân trang gọn bên phải
        pg_prev = pygame.Rect(panel_x + panel_w - 178, fy0 - 3, 52, 24)
        pg_next = pygame.Rect(panel_x + panel_w - 68, fy0 - 3, 52, 24)
        for pr_b, pl_b, pdlt in [(pg_prev, "< Trước", -1), (pg_next, "Sau >", 1)]:
            phv_p = pr_b.collidepoint(mx, my)
            pygame.draw.rect(screen, (72, 46, 36) if phv_p else (36, 48, 42), pr_b, border_radius=4)
            ps_b = fonts["sm"].render(pl_b, True, C_GOLD)
            screen.blit(ps_b, ps_b.get_rect(center=pr_b.center))
            if phv_p and bg_click:
                _formables_page = (_formables_page + pdlt) % total_pages
        pg_lbl = fonts["sm"].render(f"{_formables_page + 1}/{total_pages}", True, C_GOLD)
        screen.blit(pg_lbl, pg_lbl.get_rect(centerx=(pg_prev.right + pg_next.left) // 2, centery=pg_prev.centery))

        grid_y = fy0 + 28
        cols_f = 3
        gap_f = 12
        fw_f = (panel_w - 32 - gap_f * (cols_f - 1)) // cols_f
        fh_f = max(130, min(148, (panel_y + panel_h - grid_y - 12) // 3 - 10))

        page_items = display_formables[_formables_page * per_page : (_formables_page + 1) * per_page]
        for fi_n, fdef in enumerate(page_items):
            fx_n = panel_x + 16 + (fi_n % cols_f) * (fw_f + gap_f)
            fy_n = grid_y + (fi_n // cols_f) * (fh_f + 10)
            fr_n = pygame.Rect(fx_n, fy_n, fw_f, fh_f)
            fst = check_formable_status(country, fdef, game_state)
            can_f = fst["can_form"]
            done_f = fst["already_formed"]
            fhv_n = fr_n.collidepoint(mx, my)

            bg_n = (26, 52, 36) if done_f else ((38, 62, 44) if can_f else ((32, 46, 41) if fhv_n else (25, 37, 34)))
            pygame.draw.rect(screen, bg_n, fr_n, border_radius=5)
            pygame.draw.rect(screen, fdef["color"], (fx_n, fy_n + 2, 5, fh_f - 4), border_radius=2)

            # Xem trước lá cờ nhỏ của Formable (tự nạp từ data/flags/Flag_<flag_tag>.png!)
            ft_id = fdef.get("flag_tag") or fdef["id"]
            if ft_id not in _formable_flag_preview_cache:
                fl_raw, is_real_fl = load_flag_surface_by_tag(ft_id, fallback_color=fdef["color"])
                _formable_flag_preview_cache[ft_id] = (pygame.transform.smoothscale(fl_raw, (42, 28)), is_real_fl)
            fl_mini, is_real_fl = _formable_flag_preview_cache[ft_id]
            screen.blit(fl_mini, (fx_n + 14, fy_n + 8))

            text(screen, fonts, "med", (fdef.get("tag_title") or fdef["name"])[:24], fx_n + 62, fy_n + 6, C_GOLD if (can_f or done_f) else C_WHITE)
            text(screen, fonts, "sm", f"Mã cờ: Flag_{ft_id}.png" + ("" if is_real_fl else " (mẫu)"), fx_n + 62, fy_n + 26, (130, 210, 165) if is_real_fl else (180, 175, 145))

            prog_lbl = f"{fst['owned_count']}/{fst['min_states']} bang"
            ps_f = fonts["sm"].render(prog_lbl, True, C_GREEN if (can_f or done_f) else C_GOLD_DIM)
            screen.blit(ps_f, (fr_n.right - ps_f.get_width() - 10, fy_n + 8))

            text(screen, fonts, "sm", f"+{fdef['prestige']} UT · +{int((fdef['gdp_mult']-1)*100)}% GDP · +{fdef['army_bonus']//1000}k Quân", fx_n + 14, fy_n + 46, (125, 225, 155))
            miss_disp = ", ".join(s.replace("STATE_", "").replace("_", " ").title() for s in fst["missing_states"][:3])
            ex_blk = fst.get("extra_block") or ""
            if done_f or can_f:
                req_line = "Đã đủ toàn bộ điều kiện!"
            elif ex_blk:
                req_line = ex_blk
            else:
                req_line = f"Còn thiếu: {miss_disp}" if miss_disp else "Thiếu bang cốt lõi!"
            text(screen, fonts, "sm", req_line[:44], fx_n + 14, fy_n + 66, C_GOLD if can_f else ((240, 145, 115) if ex_blk else C_GREY))

            # Nút Thành lập
            btn_f = pygame.Rect(fx_n + 14, fy_n + fh_f - 38, fw_f - 28, 28)
            bhv_f = btn_f.collidepoint(mx, my)
            if done_f:
                pygame.draw.rect(screen, (26, 56, 36), btn_f, border_radius=4)
                bs_f = fonts["sm"].render("ĐÃ THÀNH LẬP", True, C_GREEN)
            elif can_f:
                pygame.draw.rect(screen, (145, 98, 28) if bhv_f else (112, 76, 22), btn_f, border_radius=4)
                bs_f = fonts["med"].render("THÀNH LẬP QUỐC GIA!", True, C_WHITE)
            else:
                pygame.draw.rect(screen, (32, 42, 39), btn_f, border_radius=4)
                rem_st = max(0, fst["min_states"] - fst["owned_count"])
                if ex_blk:
                    if "Pan-nationalism" in ex_blk:
                        blk_lbl = "Cần Pan-nationalism"
                    elif "Chủ nghĩa Dân tộc" in ex_blk:
                        blk_lbl = "Cần CN: Chủ nghĩa Dân tộc"
                    elif "Hòa bình" in ex_blk:
                        blk_lbl = "Cần trạng thái Hòa bình"
                    elif "Độc lập" in ex_blk:
                        blk_lbl = "Cần Quốc gia Độc lập"
                    elif "Council Republic" in ex_blk:
                        blk_lbl = "Cần Cộng hòa Hội đồng"
                    else:
                        blk_lbl = ex_blk[:34]
                else:
                    blk_lbl = f"Cần thêm {rem_st} bang" if rem_st > 0 else "Thiếu bang cốt lõi"
                bs_f = fonts["sm"].render(blk_lbl, True, C_GREY)
            screen.blit(bs_f, bs_f.get_rect(center=btn_f.center))
            if bhv_f and can_f and bg_click:
                form_nation(country, fdef, game_state)
                _selected_law_category = None
                return True
        return False

    # ── TAB 2: PHE PHÁI CHÍNH TRỊ (INTEREST GROUPS) — NÂNG CẤP BIỂU ĐỒ CLOUT & TÍNH CHÍNH DANH ──
    if _politics_tab == "factions":
        fy0 = ptab_y + 36
        gov_clout = sum(f["clout"] for f in factions.values() if f["in_government"])
        legit = int(max(15, min(100, gov_clout * 1.15 - unrest_v * 0.3)))
        leg_col = (105, 225, 145) if legit >= 65 else ((235, 195, 80) if legit >= 40 else C_RED)
        text(screen, fonts, "sm", f"Tính chính danh Chính phủ: {legit}%   |   Ảnh hưởng Chính phủ: {gov_clout:.1f}%   |   Bất ổn: {unrest_v:.1f}%", panel_x + 18, fy0, leg_col)

        # Thanh biểu đồ phân bổ Ảnh hưởng 6 phe phái (Stacked Clout Bar kiểu Victoria 3!)
        bar_x, bar_y, bar_w_tot, bar_h_tot = panel_x + 16, fy0 + 20, panel_w - 32, 14
        pygame.draw.rect(screen, (16, 22, 20), (bar_x, bar_y, bar_w_tot, bar_h_tot), border_radius=4)
        cur_bx = bar_x
        f_list = sorted(factions.values(), key=lambda x: x["clout"], reverse=True)
        for fi_s, f_s in enumerate(f_list):
            seg_w = max(4, int(bar_w_tot * (f_s["clout"] / 100.0)))
            if fi_s == len(f_list) - 1:
                seg_w = max(0, bar_x + bar_w_tot - cur_bx)
            if seg_w > 0:
                pygame.draw.rect(screen, f_s["color"], (cur_bx, bar_y + 1, seg_w, bar_h_tot - 2))
                cur_bx += seg_w

        if enacting and enacting.get("last_note"):
            text(screen, fonts, "sm", f"Diễn biến nghị viện: {enacting['last_note']}", panel_x + 18, fy0 + 38, C_GOLD)
        else:
            text(screen, fonts, "sm", "Cải thiện quan hệ với phe phái ủng hộ hoặc mời vào Chính phủ để tăng tỉ lệ thông qua Luật!", panel_x + 18, fy0 + 38, (190, 200, 195))
        grid_y = fy0 + 58
        fw = (panel_w - 48) // 2
        fh = max(118, min(136, (panel_y + panel_h - grid_y - 12) // 3 - 10))
        for fi, f in enumerate(f_list):
            fx = panel_x + 16 + (fi % 2) * (fw + 16)
            fy = grid_y + (fi // 2) * (fh + 10)
            fr = pygame.Rect(fx, fy, fw, fh)
            in_g = f["in_government"]
            sup = f["suppressed"]
            pygame.draw.rect(screen, (28, 45, 39) if in_g else ((42, 29, 29) if sup else (24, 36, 33)), fr, border_radius=5)
            pygame.draw.rect(screen, f["color"], (fx, fy + 2, 5, fh - 4), border_radius=2)

            text(screen, fonts, "med", f["name"], fx + 14, fy + 7, C_WHITE)
            role_lbl = "TRONG CHÍNH PHỦ" if in_g else ("BỊ ĐÀN ÁP" if sup else "ĐỐI LẬP")
            role_col = C_GREEN if in_g else (C_RED if sup else C_GREY)
            rs_f = fonts["sm"].render(role_lbl, True, role_col)
            screen.blit(rs_f, (fr.right - rs_f.get_width() - 12, fy + 9))

            app = f["approval"]
            app_col = C_GREEN if app >= 5 else (C_WHITE if app >= -4 else C_RED)
            text(screen, fonts, "sm", f"Ảnh hưởng (Clout): {f['clout']:.1f}%   |   Quan hệ: {app:+d}/20", fx + 14, fy + 32, app_col)

            # Thanh Quan hệ (-20 .. +20)
            bar_w_f = fw - 28
            pygame.draw.rect(screen, (16, 22, 22), (fx + 14, fy + 52, bar_w_f, 9), border_radius=4)
            aw = int(bar_w_f * max(0.0, min(1.0, (app + 20) / 40.0)))
            if aw > 0:
                pygame.draw.rect(screen, app_col, (fx + 14, fy + 52, aw, 9), border_radius=4)

            # Lập trường đối với dự luật đang trình (nếu có)
            if enacting:
                from engine.interest_groups import get_faction_stance
                st_v = get_faction_stance(f["id"], enacting["law_name"])
                st_txt = "ỦNG HỘ dự luật hiện tại" if st_v > 0 else ("PHẢN ĐỐI dự luật hiện tại!" if st_v < 0 else "Trung lập với dự luật hiện tại")
                st_c = (110, 225, 145) if st_v > 0 else ((240, 115, 110) if st_v < 0 else C_GREY)
                text(screen, fonts, "sm", st_txt, fx + 14, fy + 66, st_c)
            else:
                text(screen, fonts, "sm", "Quan hệ cao giúp tăng tỉ lệ thông qua & giảm chống đối.", fx + 14, fy + 66, C_GREY)

            # 3 nút tương tác Phe phái (Vận động tăng dần +1/lượt, -£15/tháng — có thể bật/tắt!)
            is_bolst = bool(f.get("bolstering", False))
            can_imp = is_bolst or ((not sup) and (f["approval"] < 20))
            btn_y_f = fy + fh - 34
            b1 = pygame.Rect(fx + 14, btn_y_f, 186, 26)
            b2 = pygame.Rect(fx + 206, btn_y_f, 162, 26)
            b3 = pygame.Rect(fx + 374, btn_y_f, fw - 388, 26)
            btns_f = [
                (b1, "Đang Vận động (+1/L)" if is_bolst else "Vận động (+1/L, -£15)", can_imp, (46, 112, 68) if is_bolst else (36, 84, 54), "imp"),
                (b2, "Loại khỏi Chính phủ" if in_g else "Mời vào Chính phủ", True, (86, 62, 28) if in_g else (42, 72, 98), "gov"),
                (b3, "Ngừng đàn áp" if sup else "Đàn áp (-Clout)", not in_g, (112, 42, 42), "sup"),
            ]
            for br_f, bl_f, ben_f, bbg_f, bact_f in btns_f:
                bhv_f = br_f.collidepoint(mx, my)
                bg_f = (tuple(min(255, c + 18) for c in bbg_f) if bhv_f else bbg_f) if ben_f else (34, 38, 38)
                pygame.draw.rect(screen, bg_f, br_f, border_radius=4)
                bs_f = fonts["sm"].render(bl_f, True, C_WHITE if ben_f else C_GREY)
                screen.blit(bs_f, bs_f.get_rect(center=br_f.center))
                if bhv_f and ben_f and bg_click:
                    if bact_f == "imp":
                        improve_faction_relation(country, f["id"])
                    elif bact_f == "gov":
                        toggle_faction_government(country, f["id"])
                    elif bact_f == "sup":
                        toggle_suppress_faction(country, f["id"])
        return False

    columns = [
        {
            "title": "Cơ cấu Quyền lực",
            "color": (212, 175, 55),
            "laws": ["Governance Principles", "Distribution of Power", "Citizenship",
                     "Church and State", "Bureaucracy", "Army Model", "Navy Model", "Internal Security"]
        },
        {
            "title": "Kinh tế & Xã hội",
            "color": (80, 185, 115),
            "laws": ["Economic System", "Trade Policy", "Taxation", "Land Reform",
                     "Colonization", "Policing", "Education System", "Health System"]
        },
        {
            "title": "Nhân quyền & Lao động",
            "color": (110, 165, 225),
            "laws": ["Free Speech", "Labor Rights", "Children's Rights", "Rights of Women",
                     "Welfare", "Migration", "Slavery", "Labor Associations"]
        }
    ]

    from engine.law_effects import get_law_info, apply_law_change_effects, CATEGORY_VI_NAMES

    hovered_law_tip = None
    col_w = (panel_w - 64) // 3
    col_y_start = panel_y + 112
    footer_h = 48
    avail_rows_h = (panel_y + panel_h - footer_h - 6) - col_y_start
    row_h = max(40, min(49, avail_rows_h // 8))

    just_opened_modal = False
    for col_idx, col_data in enumerate(columns):
        cx = panel_x + 16 + col_idx * (col_w + 16)

        # Khung cột sạch không viền gắt + tiêu đề đỏ rượu vang Victoria 3
        col_box = pygame.Rect(cx, col_y_start - 30, col_w, 30 + 8 * row_h + 4)
        pygame.draw.rect(screen, (18, 28, 25), col_box, border_radius=5)
        hdr_rect = pygame.Rect(cx, col_y_start - 30, col_w, 26)
        pygame.draw.rect(screen, (72, 24, 30), hdr_rect, border_top_left_radius=5, border_top_right_radius=5)
        hdr_s = fonts["sm"].render(col_data["title"], True, (238, 222, 185))
        screen.blit(hdr_s, hdr_s.get_rect(center=hdr_rect.center))

        for row_idx, law_cat in enumerate(col_data["laws"]):
            y = col_y_start + row_idx * row_h
            law_name = country.active_laws.get(law_cat, "—")
            vi_law, pros_txt, cons_txt, _ = get_law_info(law_name)
            vi_cat = CATEGORY_VI_NAMES.get(law_cat, law_cat)

            row_rect = pygame.Rect(cx + 5, y, col_w - 10, row_h - 4)
            hover = (not modal_open) and row_rect.collidepoint(mx, my)

            # Thẻ luật màu xanh ngọc trầm không border thô
            card_bg = (38, 56, 50) if hover else (26, 39, 35)
            pygame.draw.rect(screen, card_bg, row_rect, border_radius=4)

            ic_sz = max(28, min(34, row_rect.height - 10))
            ic_img = _load_law_icon(law_name, law_cat, size=(ic_sz, ic_sz))
            ic_y = row_rect.y + (row_rect.height - ic_sz) // 2
            ic_box = pygame.Rect(row_rect.x + 6, ic_y, ic_sz + 2, ic_sz + 2)
            pygame.draw.rect(screen, (16, 24, 22), ic_box, border_radius=4)
            if ic_img is not None:
                screen.blit(ic_img, (ic_box.x + 1, ic_box.y + 1))

            tx_l = ic_box.right + 10
            text(screen, fonts, "sm", vi_cat, tx_l, row_rect.y + 3, (150, 165, 158))
            law_color = LAW_COLORS.get(law_name, (240, 236, 224))
            law_display = vi_law if len(vi_law) <= 23 else vi_law[:21] + ".."
            text(screen, fonts, "med", law_display, tx_l, row_rect.y + 20, law_color)

            # Số lượng lựa chọn cải cách thực tế của từng nhóm luật!
            opt_cnt = len(_get_laws_for_category(law_cat))
            cnt_s = fonts["sm"].render(str(opt_cnt), True, C_GOLD if hover else (175, 185, 178))
            screen.blit(cnt_s, (row_rect.right - cnt_s.get_width() - 10, row_rect.y + (row_rect.height - cnt_s.get_height()) // 2))

            if hover:
                hovered_law_tip = (vi_law, law_name, pros_txt, cons_txt)
                if bg_click:
                    _selected_law_category = law_cat
                    _law_scroll = 0
                    just_opened_modal = True

    # Footer — thanh nền tối gọn bên trong panel (không đè chữ gợi ý phía dưới)
    footer_y = panel_y + panel_h - footer_h
    pygame.draw.rect(screen, (18, 22, 20), (panel_x, footer_y, panel_w, footer_h), border_bottom_left_radius=6, border_bottom_right_radius=6)
    pygame.draw.line(screen, (62, 74, 68), (panel_x + 12, footer_y), (panel_x + panel_w - 12, footer_y), 1)
    
    gov_labels = {
        "Default": "Quân chủ lập hiến", "Absolute Monarchy": "Quân chủ chuyên chế",
        "Republic": "Cộng hòa", "Dictatorship": "Độc tài", "Theocracy": "Thần quyền",
        "Communist": "Cộng sản", "Fascist": "Phát xít", "Subject": "Phụ thuộc"
    }
    gov_raw = getattr(country, 'government', 'default').replace('_', ' ').title()
    gov = gov_labels.get(gov_raw, gov_raw)
    
    prestige = getattr(country, 'prestige', 0)
    literacy = getattr(country, 'literacy', 0) * 100
    capital = getattr(country, 'capital', 'Không rõ')
    tier_raw = getattr(country, 'country_tier', 'City-State')
    tier_names = {
        'Empire': 'Đế chế', 'Kingdom': 'Vương quốc', 'Principality': 'Thân vương quốc',
        'Grand Princ.': 'Đại thân vương quốc', 'City-State': 'Thành bang', 'Hegemony': 'Bá chủ'
    }
    tier = tier_names.get(tier_raw, tier_raw)
    cultures = getattr(country, 'cultures', 'Không rõ')
    religion = getattr(country, 'state_religion', 'Không rõ')
    
    text(screen, fonts, "sm", f"Chế độ: {gov}  |  Thủ đô: {capital}  |  Cấp: {tier}", panel_x + 20, footer_y + 7, C_GOLD_DIM)
    text(screen, fonts, "sm", f"Uy tín: {prestige:.0f}  |  Học vấn: {literacy:.1f}%", panel_x + 320, footer_y + 27, C_GREY)
    text(screen, fonts, "sm", f"Văn hóa: {cultures}  |  Tôn giáo: {religion}", panel_x + 20, footer_y + 27, C_GOLD_DIM)
    text(screen, fonts, "sm", "Click vào luật để cải cách", panel_x + panel_w - 200, footer_y + 15, (125, 145, 160))

    # Modal chọn luật (CHỈ nhận click khi không phải chính khung hình vừa mở modal!)
    if _selected_law_category:
        category = _selected_law_category
        laws_in_cat = _get_laws_for_category(category)
        modal_click = m_click_pol and (not just_opened_modal)

        mw = min(680, sw - 40)
        mh = min(500, sh - 90)
        mx_pos = (sw - mw) // 2
        my_pos = max(72, (sh - mh) // 2)
        modal_rect = pygame.Rect(mx_pos, my_pos, mw, mh)

        dim_surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
        dim_surf.fill((0, 0, 0, 195))
        screen.blit(dim_surf, (0, 0))

        panel(screen, mx_pos, my_pos, mw, mh, 255)
        pygame.draw.rect(screen, (72, 24, 30), (mx_pos, my_pos, mw, 44), border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.line(screen, (110, 88, 52), (mx_pos + 10, my_pos + 44), (mx_pos + mw - 10, my_pos + 44), 1)

        cat_vi = str(CATEGORY_VI_NAMES.get(category, category) or category)
        text(screen, fonts, "title", f"CẢI CÁCH: {cat_vi.upper()}", mx_pos + 18, my_pos + 10, C_GOLD)

        close_rect = pygame.Rect(mx_pos + mw - 36, my_pos + 8, 28, 28)
        chov = draw_close_button(screen, fonts, close_rect, (mx, my))
        if modal_click and (chov or not modal_rect.collidepoint(mx, my)):
            _selected_law_category = None
            return False

        list_x = mx_pos + 16
        list_y = my_pos + 54
        list_w = mw - 32
        row_h_law = 96
        max_visible = max(1, (mh - 66) // row_h_law)
        max_scroll = max(0, len(laws_in_cat) - max_visible)
        _law_scroll = max(0, min(_law_scroll, max_scroll))

        if len(laws_in_cat) > max_visible:
            up_rect = pygame.Rect(list_x + list_w - 24, list_y, 22, 26)
            down_rect = pygame.Rect(list_x + list_w - 24, list_y + max_visible * row_h_law - 28, 22, 26)
            if draw_button(screen, fonts, up_rect, "^", (45, 38, 30), C_GOLD, C_WHITE, (mx, my), "sm"):
                if modal_click and _law_scroll > 0:
                    _law_scroll -= 1
            if draw_button(screen, fonts, down_rect, "v", (45, 38, 30), C_GOLD, C_WHITE, (mx, my), "sm"):
                if modal_click and _law_scroll < max_scroll:
                    _law_scroll += 1

        from engine.interest_groups import check_law_progression
        visible_laws = laws_in_cat[_law_scroll:_law_scroll + max_visible]
        for idx, law_name in enumerate(visible_laws):
            item_y = list_y + idx * row_h_law
            row_rect = pygame.Rect(list_x, item_y, list_w - (30 if len(laws_in_cat) > max_visible else 0), row_h_law - 6)

            is_active = (country.active_laws.get(category) == law_name)
            is_enacting_this = bool(enacting and enacting.get("law_name") == law_name)
            prog_ok, prog_reason, step_badge = check_law_progression(country, category, law_name)
            hover_row = row_rect.collidepoint(mx, my)
            law_col = LAW_COLORS.get(law_name, C_WHITE)
            vi_name, pros_s, cons_s, _ = get_law_info(law_name)
            odds = calculate_law_enactment(country, category, law_name)

            if is_active:
                pygame.draw.rect(screen, (28, 56, 38), row_rect, border_radius=5)
                pygame.draw.rect(screen, C_GOLD, (row_rect.x, row_rect.y + 2, 4, row_rect.height - 4), border_radius=2)
                text(screen, fonts, "sm", "Đang áp dụng", row_rect.right - 96, item_y + 8, C_GOLD)
            elif is_enacting_this and isinstance(enacting, dict):
                pygame.draw.rect(screen, (32, 58, 72), row_rect, border_radius=5)
                pygame.draw.rect(screen, (110, 200, 245), (row_rect.x, row_rect.y + 2, 4, row_rect.height - 4), border_radius=2)
                text(screen, fonts, "sm", f"Đang trình ({enacting.get('progress', 0)}%)", row_rect.right - 125, item_y + 8, (110, 215, 250))
            elif not prog_ok:
                pygame.draw.rect(screen, (32, 26, 28), row_rect, border_radius=5)
                badge_txt = f"[KHÓA · {step_badge}]" if step_badge else "[KHÓA]"
                bs_lk = fonts["sm"].render(badge_txt, True, (235, 110, 105))
                screen.blit(bs_lk, (row_rect.right - bs_lk.get_width() - 10, item_y + 8))
            elif hover_row:
                pygame.draw.rect(screen, (40, 60, 52), row_rect, border_radius=5)
            else:
                pygame.draw.rect(screen, (25, 38, 35), row_rect, border_radius=5)

            # Logo từng luật thật trong modal cải cách!
            m_ic = _load_law_icon(law_name, category, size=(38, 38))
            m_ic_r = pygame.Rect(row_rect.x + 10, item_y + 10, 40, 40)
            pygame.draw.rect(screen, (16, 24, 22), m_ic_r, border_radius=5)
            if m_ic is not None:
                screen.blit(m_ic, (m_ic_r.x + 1, m_ic_r.y + 1))

            tx_m = m_ic_r.right + 10
            title_lbl = f"{vi_name} ({law_name})" if vi_name != law_name else law_name
            text(screen, fonts, "med", title_lbl[:34], tx_m, item_y + 6, C_GOLD if is_active else (law_col if prog_ok else C_GREY))
            if not is_active and not is_enacting_this and prog_ok:
                od_str = f"Thông qua: {odds['success_chance']}% | Phản đối: {odds['stall_chance']}% | ~{odds['turns_needed']}L"
                od_col = (110, 225, 145) if odds["success_chance"] >= 50 else ((235, 195, 85) if odds["success_chance"] >= 30 else (240, 115, 110))
                ods = fonts["sm"].render(od_str, True, od_col)
                screen.blit(ods, (row_rect.right - ods.get_width() - 10, item_y + 8))

            text(screen, fonts, "sm", f"+ Lợi: {pros_s}", tx_m, item_y + 29, (105, 220, 135) if prog_ok else C_GREY)
            if not prog_ok:
                text(screen, fonts, "sm", f"Điều kiện: {prog_reason}", tx_m, item_y + 48, (240, 125, 115))
            else:
                text(screen, fonts, "sm", f"- Hại: {cons_s}", tx_m, item_y + 47, (235, 120, 110))
            sup_str = ", ".join(odds["supporters"][:3]) if odds["supporters"] else "Không"
            opp_str = ", ".join(odds["opposers"][:3]) if odds["opposers"] else "Không"
            text(screen, fonts, "sm", f"Ủng hộ: {sup_str}   |   Phản đối: {opp_str}", tx_m, item_y + 66, (185, 195, 210))

            if hover_row and modal_click and not is_active and not is_enacting_this and prog_ok:
                start_law_enactment(country, category, law_name)
                _selected_law_category = None
                break
    elif hovered_law_tip:
        # Tooltip Điểm lợi (+) / Bất lợi (-) khi di chuột vào thẻ luật
        vi_l, raw_l, pros_l, cons_l = hovered_law_tip
        tip_w = 410
        tip_h = 84
        tx = min(mx + 14, sw - tip_w - 10)
        ty = min(my + 14, sh - tip_h - 10)
        pygame.draw.rect(screen, (20, 28, 25), (tx, ty, tip_w, tip_h), border_radius=5)
        text(screen, fonts, "med", f"{vi_l} ({raw_l})", tx + 10, ty + 6, C_GOLD)
        text(screen, fonts, "sm", f"+ {pros_l}", tx + 10, ty + 32, (105, 220, 135))
        text(screen, fonts, "sm", f"- {cons_l}", tx + 10, ty + 54, (235, 120, 110))

    return False

def draw_projects_panel(screen, fonts, game_state):
    """Vẽ bảng Dự án Quốc gia (National Projects) — cá nhân hóa theo Quốc gia/Khu vực + phân trang."""
    global show_projects_panel, _projects_page
    sw, sh = screen.get_size()
    panel_w, panel_h = 1000, 565
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, (sh - panel_h) // 2)
    
    panel(screen, panel_x, panel_y, panel_w, panel_h, 250)
    pygame.draw.rect(screen, C_GOLD, (panel_x, panel_y, panel_w, panel_h), 2, border_radius=6)
    
    country = game_state.player_country
    if not country:
        return False
        
    from engine.projects import ensure_project_attrs, get_available_projects, start_project, cancel_project
    ensure_project_attrs(country)
    avail_list = get_available_projects(country, game_state)
    special_cnt = sum(1 for _, pd in avail_list if pd.get("scope") != "Chung")

    text(screen, fonts, "med", f"DỰ ÁN QUỐC GIA ({len(avail_list)} khả dụng · {special_cnt} đặc thù)", panel_x + 20, panel_y + 12, C_GOLD)
    text(screen, fonts, "sm", "Các dự án [Đặc thù] chỉ mở cho quốc gia / khu vực sở hữu vùng đất lịch sử tương ứng.", panel_x + 20, panel_y + 38, (185, 198, 190))
    
    mx, my = pygame.mouse.get_pos()
    m_clicked = pygame.mouse.get_pressed()[0]
    
    # Nút đóng
    close_btn = pygame.Rect(panel_x + panel_w - 35, panel_y + 8, 28, 28)
    if draw_button(screen, fonts, close_btn, "X", (120, 40, 40), C_GOLD, C_WHITE, (mx, my), "med"):
        if m_clicked:
            pygame.time.wait(200)
            return True # Close panel

    # Phân trang (6 dự án / trang)
    per_page = 6
    total_pages = max(1, (len(avail_list) + per_page - 1) // per_page)
    _projects_page = max(0, min(_projects_page, total_pages - 1))

    if total_pages > 1:
        prev_r = pygame.Rect(panel_x + panel_w - 236, panel_y + 12, 68, 26)
        next_r = pygame.Rect(panel_x + panel_w - 114, panel_y + 12, 68, 26)
        if draw_button(screen, fonts, prev_r, "< Trước", (36, 48, 42), C_GOLD_DIM, C_GOLD, (mx, my), "sm") and m_clicked:
            _projects_page = (_projects_page - 1) % total_pages
            pygame.time.wait(160)
        if draw_button(screen, fonts, next_r, "Sau >", (36, 48, 42), C_GOLD_DIM, C_GOLD, (mx, my), "sm") and m_clicked:
            _projects_page = (_projects_page + 1) % total_pages
            pygame.time.wait(160)
        pg_s = fonts["sm"].render(f"{_projects_page + 1}/{total_pages}", True, C_GOLD)
        screen.blit(pg_s, pg_s.get_rect(centerx=(prev_r.right + next_r.left) // 2, centery=prev_r.centery))

    page_slice = avail_list[_projects_page * per_page : (_projects_page + 1) * per_page]
    col_w = 298
    row_h = 216
    col_gap = 18
    row_gap = 16
    
    for idx, (pk, p_data) in enumerate(page_slice):
        col = idx % 3
        row = idx // 3
        
        card_x = panel_x + 34 + col * (col_w + col_gap)
        card_y = panel_y + 72 + row * (row_h + row_gap)
        
        is_completed = (pk in country.completed_projects)
        is_active = (country.active_project == pk)
        is_special = (p_data.get("scope", "Chung") != "Chung")
        
        req = p_data.get("requirements", {})
        req_tech = req.get("tech")
        has_tech = (req_tech in getattr(country, "technologies", [])) if req_tech else True
        req_gdp = req.get("gdp")
        has_gdp = (country.gdp >= req_gdp) if req_gdp else True
        req_met = has_tech and has_gdp
        has_money = (country.treasury >= p_data["cost"])
        
        card_bg = (36, 32, 24) if is_special else (28, 32, 30)
        card_border = C_GOLD if is_active else (C_GREEN if is_completed else ((186, 148, 64) if is_special else C_BORDER))
            
        pygame.draw.rect(screen, card_bg, (card_x, card_y, col_w, row_h), border_radius=5)
        pygame.draw.rect(screen, card_border, (card_x, card_y, col_w, row_h), 2 if (is_active or is_special) else 1, border_radius=5)
        
        # Badge phạm vi ([Đặc thù] vàng / [Chung] xanh ngọc)
        scope_lbl = f"[{p_data.get('scope', 'Chung')}]"
        sc_bg = (92, 66, 22) if is_special else (32, 62, 56)
        sc_fg = (255, 226, 130) if is_special else (145, 220, 200)
        sc_s = fonts["sm"].render(scope_lbl, True, sc_fg)
        sc_r = pygame.Rect(card_x + col_w - sc_s.get_width() - 20, card_y + 8, sc_s.get_width() + 10, 18)
        pygame.draw.rect(screen, sc_bg, sc_r, border_radius=3)
        screen.blit(sc_s, sc_s.get_rect(center=sc_r.center))

        # Tiêu đề
        title_color = C_GOLD if not is_completed else C_GREY
        text(screen, fonts, "med", p_data["name"][:24], card_x + 12, card_y + 10, title_color)
        
        # Mô tả (tự động xuống dòng 2 dòng)
        desc_words = p_data["desc"].split()
        line1, line2 = "", ""
        for w in desc_words:
            if len(line1) + len(w) < 34:
                line1 += w + " "
            elif len(line2) + len(w) < 34:
                line2 += w + " "
        text(screen, fonts, "sm", line1.strip(), card_x + 12, card_y + 38, C_WHITE)
        text(screen, fonts, "sm", line2.strip(), card_x + 12, card_y + 56, C_WHITE)
        
        # Hiệu ứng
        text(screen, fonts, "sm", f"Hiệu ứng: {p_data['effects_desc'][:34]}", card_x + 12, card_y + 82, (145, 225, 175))
        
        # Chi phí & Thời gian
        text(screen, fonts, "sm", f"Chi phí: £{p_data['cost']:,}  |  Thời gian: {p_data['time']} lượt", card_x + 12, card_y + 106, C_GOLD_DIM)
        
        # Yêu cầu
        req_text = "Yêu cầu: "
        if not req_tech and not req_gdp:
            req_text += "Không"
            req_color = C_WHITE
        else:
            req_parts = []
            if req_tech:
                tech_names = {
                    "steam_engine": "Động cơ hơi nước",
                    "railway": "Đường sắt",
                    "medicine": "Y học",
                    "education": "Giáo dục",
                    "bureaucracy": "Hành chính",
                    "nationalism": "Dân tộc",
                    "electricity": "Điện khí hóa",
                }
                tech_disp = tech_names.get(req_tech, req_tech)
                req_parts.append(f"{tech_disp} ({'Có' if has_tech else 'Chưa'})")
            if req_gdp:
                req_parts.append(f"GDP≥{req_gdp}M ({'Đạt' if has_gdp else 'Chưa'})")
            req_text += ", ".join(req_parts)
            req_color = C_GREEN if req_met else C_RED
            
        text(screen, fonts, "sm", req_text[:38], card_x + 12, card_y + 130, req_color)
        
        # Vẽ nút / Trạng thái
        btn_rect = pygame.Rect(card_x + 12, card_y + 170, col_w - 24, 32)
        
        if is_completed:
            pygame.draw.rect(screen, (25, 45, 30), btn_rect, border_radius=4)
            pygame.draw.rect(screen, C_GREEN, btn_rect, 1, border_radius=4)
            cs_p = fonts["sm"].render("ĐÃ HOÀN THÀNH", True, C_GREEN)
            screen.blit(cs_p, cs_p.get_rect(center=btn_rect.center))
        elif is_active:
            bar_w = col_w - 94
            pygame.draw.rect(screen, C_BORDER, (card_x + 12, card_y + 180, bar_w, 12), border_radius=3)
            pct = country.project_progress / max(1, country.project_time_needed)
            w_bar = int(bar_w * max(0.0, min(1.0, pct)))
            if w_bar > 0:
                pygame.draw.rect(screen, C_GOLD, (card_x + 12, card_y + 180, w_bar, 12), border_radius=3)
            text(screen, fonts, "sm", f"{country.project_progress}/{country.project_time_needed}L", card_x + bar_w + 18, card_y + 176, C_WHITE)
            cancel_rect = pygame.Rect(card_x + col_w - 42, card_y + 173, 30, 24)
            if draw_button(screen, fonts, cancel_rect, "X", (120, 40, 40), C_GOLD, C_WHITE, (mx, my), "sm"):
                if m_clicked:
                    cancel_project(country)
                    pygame.time.wait(200)
        else:
            can_start = req_met and has_money and (country.active_project is None)
            btn_bg = (42, 138, 78) if can_start else (52, 48, 44)
            btn_text = "KÍCH HOẠT DỰ ÁN" if can_start else ("ĐANG CHẠY DỰ ÁN KHÁC" if country.active_project else ("CHƯA ĐỦ ĐIỀU KIỆN" if not req_met else "THIẾU NGÂN KHỐ"))
            btn_border = C_GOLD if can_start else C_BORDER
            btn_txt_color = C_WHITE if can_start else C_GREY
            
            if draw_button(screen, fonts, btn_rect, btn_text, btn_bg, btn_border, btn_txt_color, (mx, my), "sm"):
                if m_clicked and can_start:
                    start_project(country, pk, game_state=game_state)
                    pygame.time.wait(200)
                    
    return False

def draw_research_panel(screen, fonts, game_state):
    """Bảng Nghiên cứu Công nghệ 3 Nhánh (Công nghiệp · Quân sự Lục/Hải/Không · Xã hội) — không border thô!"""
    global show_research_panel, _research_branch, _research_prev_click
    from engine.technology import (
        TECH_BRANCHES, TECH_TREE, TECH_BY_ID, TOTAL_TECH_COUNT,
        ensure_tech_attrs, is_tech_available, calculate_monthly_research_rate,
        select_research, get_effective_tech_cost,
    )

    pc = game_state.player_country
    if not pc:
        return False
    ensure_tech_attrs(pc)

    sw, sh = screen.get_size()
    panel_w = min(1140, sw - 32)
    panel_h = min(636, sh - 80)
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, (sh - panel_h) // 2)

    panel(screen, panel_x, panel_y, panel_w, panel_h, 250)
    pygame.draw.rect(screen, (86, 24, 32), (panel_x, panel_y, panel_w, 46), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, (110, 88, 52), (panel_x + 12, panel_y + 46), (panel_x + panel_w - 12, panel_y + 46), 1)

    done_cnt = len(set(pc.technologies) & set(TECH_BY_ID.keys()))
    hdr_s = fonts["title"].render(f"NGHIÊN CỨU CÔNG NGHỆ ({done_cnt}/{TOTAL_TECH_COUNT})", True, (240, 224, 185))
    screen.blit(hdr_s, hdr_s.get_rect(centerx=panel_x + panel_w // 2, y=panel_y + 11))

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]
    m_click = m_down and (not _research_prev_click)
    _research_prev_click = m_down

    close_r = pygame.Rect(panel_x + panel_w - 36, panel_y + 9, 28, 28)
    if draw_close_button(screen, fonts, close_r, (mx, my)) and m_click:
        return True

    # Thanh 3 Nhánh Nghiên cứu + Thanh Tiến độ công nghệ đang nghiên cứu
    rate_info = calculate_monthly_research_rate(pc, game_state)
    rate_m = rate_info["total"]
    tab_y = panel_y + 54
    tab_w = 186
    _br_short = {"production": "Công nghiệp", "military": "Quân sự", "society": "Xã hội"}
    for bi, (bid, blbl, bcol) in enumerate(TECH_BRANCHES):
        tr = pygame.Rect(panel_x + 16 + bi * (tab_w + 8), tab_y, tab_w, 30)
        bsel = (_research_branch == bid)
        bhv = tr.collidepoint(mx, my)
        pygame.draw.rect(screen, (78, 28, 36) if bsel else ((36, 52, 46) if bhv else (25, 38, 34)), tr, border_radius=4)
        if bsel:
            pygame.draw.rect(screen, bcol, (tr.x + 8, tr.bottom - 2, tr.width - 16, 2))
        br_done = sum(1 for t in TECH_TREE if t["branch"] == bid and t["id"] in pc.technologies)
        ts = fonts["sm"].render(f"{_br_short.get(bid, blbl)} ({br_done}/10)", True, bcol if bsel else C_WHITE)
        screen.blit(ts, ts.get_rect(center=tr.center))
        if bhv and m_click and not bsel:
            _research_branch = bid

    # Thanh Đang nghiên cứu bên phải thanh tab
    act_id = pc.active_research
    act_box = pygame.Rect(panel_x + 16 + 3 * (tab_w + 8) + 4, tab_y, panel_w - (3 * (tab_w + 8) + 36), 30)
    pygame.draw.rect(screen, (24, 38, 36), act_box, border_radius=4)
    if act_id and act_id in TECH_BY_ID:
        at = TECH_BY_ID[act_id]
        acost = get_effective_tech_cost(at, game_state)
        aprog = max(0.0, min(1.0, pc.research_points / max(1.0, acost)))
        fw_a = int((act_box.width - 4) * aprog)
        if fw_a > 0:
            pygame.draw.rect(screen, (42, 108, 138), (act_box.x + 2, act_box.y + 2, fw_a, act_box.height - 4), border_radius=3)
        eta_m = max(1, int((acost - pc.research_points) / max(0.5, rate_m) + 0.99))
        a_txt = f"Đang nghiên cứu: {at['name']} ({int(aprog*100)}%) · +{rate_m:.1f}đ/th · ~{eta_m}L"
        text(screen, fonts, "sm", a_txt[:62], act_box.x + 8, act_box.y + 6, C_WHITE)
    else:
        text(screen, fonts, "sm", f"Tốc độ nghiên cứu: +{rate_m:.1f} điểm/tháng  |  Click vào công nghệ khả dụng để chọn!", act_box.x + 8, act_box.y + 6, (145, 218, 250))

    # Dòng tóm tắt nguồn điểm nghiên cứu
    info_y = tab_y + 36
    text(
        screen, fonts, "sm",
        f"Tốc độ: +{rate_m:.1f}đ/th (Học thức +{rate_info['from_lit']} · Đại học/Trường +{rate_info['from_uni']} · Hệ số x{rate_info['mult']})  |  Bấm vào công nghệ sáng để nghiên cứu!",
        panel_x + 18, info_y, (185, 202, 194),
    )

    # Lưới 2 cột x 5 Thời kỳ (Era I..V) cho nhánh đang chọn
    br_techs = [t for t in TECH_TREE if t["branch"] == _research_branch]
    br_col = dict((b[0], b[2]) for b in TECH_BRANCHES).get(_research_branch, C_GOLD)
    grid_y = info_y + 24
    cols = 2
    rows = 5
    gap_x = 14
    gap_y = 8
    card_w = (panel_w - 32 - gap_x) // cols
    avail_h = (panel_y + panel_h - 16) - grid_y
    card_h = max(84, min(98, (avail_h - gap_y * (rows - 1)) // rows))

    done_set = set(pc.technologies)
    for ti, tdef in enumerate(br_techs):
        col_i = ti % cols
        row_i = ti // cols
        cx = panel_x + 16 + col_i * (card_w + gap_x)
        cy = grid_y + row_i * (card_h + gap_y)
        cr = pygame.Rect(cx, cy, card_w, card_h)

        is_done = tdef["id"] in done_set
        is_active = (pc.active_research == tdef["id"])
        can_start, missing_pre = is_tech_available(pc, tdef["id"])
        hv = cr.collidepoint(mx, my)
        tcost = int(get_effective_tech_cost(tdef, game_state))

        if is_done:
            cbg = (26, 52, 38)
            acc = (95, 215, 130)
        elif is_active:
            cbg = (30, 56, 74)
            acc = (115, 210, 250)
        elif can_start:
            cbg = (36, 54, 48) if hv else (26, 40, 36)
            acc = br_col
        else:
            cbg = (24, 29, 28)
            acc = (72, 80, 78)

        pygame.draw.rect(screen, cbg, cr, border_radius=5)
        pygame.draw.rect(screen, acc, (cr.x, cr.y + 2, 5, cr.height - 4), border_radius=2)

        # Thanh tiến độ nhỏ nền dưới nếu đang nghiên cứu
        if is_active:
            ap = max(0.0, min(1.0, pc.research_points / max(1.0, float(tcost))))
            pygame.draw.rect(screen, (18, 28, 36), (cr.x + 14, cr.bottom - 10, cr.width - 24, 5), border_radius=3)
            if ap > 0:
                pygame.draw.rect(screen, (110, 215, 250), (cr.x + 14, cr.bottom - 10, int((cr.width - 24) * ap), 5), border_radius=3)

        # Dòng 1: Thời kỳ + Tên + Trạng thái góc phải
        era_lbl = f"TK {tdef['era']}"
        text(screen, fonts, "sm", era_lbl, cr.x + 14, cr.y + 8, acc)
        text(screen, fonts, "med", tdef["name"], cr.x + 54, cr.y + 6, C_GOLD if is_done else (C_WHITE if (can_start or is_active) else C_GREY))

        if is_done:
            st_lbl, st_col = "ĐÃ NGHIÊN CỨU", (105, 230, 145)
        elif is_active:
            pct = int(min(100, (pc.research_points / max(1.0, float(tcost))) * 100))
            st_lbl, st_col = f"ĐANG NGHIÊN CỨU ({pct}%)", (120, 220, 255)
        elif can_start:
            eta_t = max(1, int(tcost / max(0.5, rate_m) + 0.99))
            st_lbl, st_col = f"{tcost}đ (~{eta_t}L) · Chọn »", C_GOLD if hv else (210, 215, 195)
        else:
            st_lbl, st_col = f"KHÓA · {tcost}đ", (225, 125, 115)
        ss = fonts["sm"].render(st_lbl, True, st_col)
        screen.blit(ss, (cr.right - ss.get_width() - 12, cr.y + 8))

        # Dòng 2: Hiệu ứng
        text(screen, fonts, "sm", tdef["effect_short"], cr.x + 14, cr.y + 32, (130, 225, 165) if (is_done or is_active or can_start) else C_GREY)
        # Dòng 3: Mô tả hoặc Công nghệ tiên quyết còn thiếu
        if not is_done and not can_start and missing_pre:
            req_s = "Cần nghiên cứu trước: " + ", ".join(missing_pre)
            text(screen, fonts, "sm", req_s[:64], cr.x + 14, cr.y + 54, (235, 130, 120))
        else:
            text(screen, fonts, "sm", tdef["desc"][:68], cr.x + 14, cr.y + 54, (175, 188, 182))

        if hv and can_start and not is_active and m_click:
            select_research(pc, tdef["id"])

    return False


def draw_focus_panel(screen, fonts, game_state):
    """Bảng Cây Trọng tâm Quốc gia (National Focus Tree kiểu HOI4) — hỗ trợ nhiều Thời kỳ, Khóa năm, Chi phí & Loại trừ nhau."""
    global show_focus_panel, _focus_prev_click, _focus_era_id
    from engine.focus_tree import (
        FOCUS_BRANCH_META, get_country_focus_tree, get_country_focus_eras,
        ensure_focus_attrs, is_focus_available, start_focus, format_focus_cost,
    )

    pc = game_state.player_country
    if not pc:
        return False
    ensure_focus_attrs(pc)
    tree = get_country_focus_tree(pc)
    eras = get_country_focus_eras(pc)
    tree_map = {f["id"]: f for f in tree}
    cur_yr = getattr(getattr(game_state, "current_date", None), "year", 1836)

    sw, sh = screen.get_size()
    panel_w = min(1140, sw - 32)
    panel_h = min(636, sh - 76)
    panel_x = (sw - panel_w) // 2
    panel_y = max(72, (sh - panel_h) // 2)

    panel(screen, panel_x, panel_y, panel_w, panel_h, 250)
    pygame.draw.rect(screen, (86, 24, 32), (panel_x, panel_y, panel_w, 46), border_top_left_radius=6, border_top_right_radius=6)
    pygame.draw.line(screen, (110, 88, 52), (panel_x + 12, panel_y + 46), (panel_x + panel_w - 12, panel_y + 46), 1)

    c_disp = get_country_display_name(pc.tag, pc.tag)
    done_cnt = len(pc.completed_focuses & set(tree_map.keys()))
    fl_s = get_flag(pc.tag, getattr(game_state, "player_mode", "default"), size=(34, 24), game_state=game_state)
    if fl_s:
        screen.blit(fl_s, (panel_x + 16, panel_y + 11))
    hdr_s = fonts["title"].render(f"TRỌNG TÂM QUỐC GIA: {c_disp.upper()} ({done_cnt}/{len(tree)})", True, (240, 224, 185))
    screen.blit(hdr_s, hdr_s.get_rect(centerx=panel_x + panel_w // 2, y=panel_y + 11))

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]
    m_click = m_down and (not _focus_prev_click)
    _focus_prev_click = m_down

    close_r = pygame.Rect(panel_x + panel_w - 36, panel_y + 9, 28, 28)
    if draw_close_button(screen, fonts, close_r, (mx, my)) and m_click:
        return True

    # Thanh trạng thái Trọng tâm đang thực hiện
    bar_y = panel_y + 52
    bar_r = pygame.Rect(panel_x + 16, bar_y, panel_w - 32, 32)
    pygame.draw.rect(screen, (24, 38, 35), bar_r, border_radius=5)
    act = pc.active_focus
    if act and act.get("id") in tree_map:
        af = tree_map[act["id"]]
        td = int(act.get("turns_done", 0))
        tn = max(1, int(act.get("turns_needed", af.get("turns", 4))))
        prog = max(0.0, min(1.0, td / float(tn)))
        fw_p = int((bar_r.width - 4) * prog)
        if fw_p > 0:
            pygame.draw.rect(screen, (48, 108, 78), (bar_r.x + 2, bar_r.y + 2, fw_p, bar_r.height - 4), border_radius=4)
        text(screen, fonts, "med", f"Đang làm: {af['name']} ({td}/{tn} lượt)", bar_r.x + 12, bar_r.y + 6, C_GOLD)
        es = fonts["sm"].render(f"Thưởng: {af['effect_short']}", True, (150, 235, 175))
        screen.blit(es, (bar_r.right - es.get_width() - 12, bar_r.y + 8))
    else:
        text(screen, fonts, "sm", f"Năm {cur_yr} · Chọn 1 Trọng tâm sáng dưới đây để định hướng phát triển quốc gia.", bar_r.x + 12, bar_r.y + 8, (220, 205, 145))

    # Thanh Tab Thời kỳ (nếu quốc gia có nhiều Thời kỳ như USA 1836–2025+)
    cols_y = bar_y + 38
    if eras:
        era_ids = [e["id"] for e in eras]
        if _focus_era_id not in era_ids:
            _focus_era_id = era_ids[0]
        per_row = 6 if len(eras) <= 6 else 5
        ew = (panel_w - 32 - (per_row - 1) * 6) // per_row
        eh = 26
        for ei, edef in enumerate(eras):
            er_row = ei // per_row
            er_col = ei % per_row
            er_r = pygame.Rect(panel_x + 16 + er_col * (ew + 6), cols_y + er_row * (eh + 4), ew, eh)
            esel = (_focus_era_id == edef["id"])
            ehv = er_r.collidepoint(mx, my)
            era_nodes = [f for f in tree if f.get("era") == edef["id"]]
            era_done = sum(1 for f in era_nodes if f["id"] in pc.completed_focuses)
            era_locked = (cur_yr < edef["min_year"])
            ebg = (84, 30, 38) if esel else ((36, 52, 46) if ehv else ((22, 26, 25) if era_locked else (26, 38, 35)))
            pygame.draw.rect(screen, ebg, er_r, border_radius=4)
            if esel:
                pygame.draw.rect(screen, C_GOLD, (er_r.x + 6, er_r.bottom - 2, er_r.width - 12, 2))
            tcol = C_GOLD if esel else (C_GREY if era_locked else C_WHITE)
            elbl = f"{edef['short']} ({era_done}/{len(era_nodes)})"
            es_s = fonts["sm"].render(elbl, True, tcol)
            screen.blit(es_s, es_s.get_rect(center=er_r.center))
            if ehv and m_click and not esel:
                _focus_era_id = edef["id"]
        n_era_rows = (len(eras) + per_row - 1) // per_row
        cols_y += n_era_rows * (eh + 4) + 4
        view_tree = [f for f in tree if f.get("era") == _focus_era_id]
    else:
        view_tree = tree

    # Lưới 3 cột (Kinh tế | Chính trị | Quân sự)
    col_gap = 14
    col_w = (panel_w - 32 - col_gap * 2) // 3
    avail_h = (panel_y + panel_h - 12) - (cols_y + 32)
    conn_h = 12

    for bi, (bid, blbl, bcol) in enumerate(FOCUS_BRANCH_META):
        bx = panel_x + 16 + bi * (col_w + col_gap)
        hr = pygame.Rect(bx, cols_y, col_w, 26)
        pygame.draw.rect(screen, (30, 44, 40), hr, border_radius=4)
        pygame.draw.rect(screen, bcol, (hr.x, hr.y + 2, 4, hr.height - 4), border_radius=2)
        br_nodes = sorted([f for f in view_tree if f["branch"] == bid], key=lambda x: (x["tier"], x.get("min_year", 1836)))
        br_done = sum(1 for f in br_nodes if f["id"] in pc.completed_focuses)
        hs = fonts["med"].render(f"{blbl} ({br_done}/{len(br_nodes)})", True, bcol)
        screen.blit(hs, hs.get_rect(center=hr.center))

        if not br_nodes:
            empty_r = pygame.Rect(bx, cols_y + 34, col_w, 60)
            pygame.draw.rect(screen, (22, 30, 28), empty_r, border_radius=5)
            text(screen, fonts, "sm", "Không có trọng tâm ở thời kỳ này.", empty_r.x + 14, empty_r.y + 20, C_GREY)
            continue

        n_cards = len(br_nodes)
        card_h = max(92, min(144, (avail_h - conn_h * max(0, n_cards - 1)) // n_cards))
        cy = cols_y + 32
        for ni, fdef in enumerate(br_nodes):
            if ni > 0:
                mid_x = bx + col_w // 2
                prev_done = all(p in pc.completed_focuses for p in fdef.get("prereq", []))
                line_c = (105, 215, 135) if prev_done else (78, 92, 86)
                pygame.draw.line(screen, line_c, (mid_x, cy - conn_h + 1), (mid_x, cy - 2), 2)
                pygame.draw.polygon(screen, line_c, [(mid_x - 4, cy - 5), (mid_x + 4, cy - 5), (mid_x, cy - 1)])

            cr = pygame.Rect(bx, cy, col_w, card_h)
            fid = fdef["id"]
            is_done = fid in pc.completed_focuses
            is_active = bool(act and act.get("id") == fid)
            can_start, missing_reasons = is_focus_available(pc, fdef, game_state=game_state)
            hv = cr.collidepoint(mx, my)

            if is_done:
                cbg, acc = (26, 54, 38), (105, 225, 140)
            elif is_active:
                cbg, acc = (30, 56, 72), (120, 215, 250)
            elif can_start:
                cbg, acc = ((38, 56, 49) if hv else (26, 40, 36)), bcol
            else:
                cbg, acc = (22, 27, 26), (70, 78, 76)

            pygame.draw.rect(screen, cbg, cr, border_radius=6)
            pygame.draw.rect(screen, acc, (cr.x, cr.y + 3, 5, cr.height - 6), border_radius=2)
            if hv and can_start and not is_active:
                pygame.draw.rect(screen, C_GOLD, cr, 1, border_radius=6)

            # Dòng 1: Năm mở / Cấp + Chi phí + Trạng thái
            yr_tag = f"{fdef['min_year']}+ · " if fdef.get("min_year") else ""
            cost_s = format_focus_cost(fdef.get("cost"))
            meta_l = f"{yr_tag}C{fdef['tier']}" + (f" · {cost_s}" if cost_s else "")
            text(screen, fonts, "sm", meta_l[:26], cr.x + 12, cr.y + 6, acc)

            if is_done:
                st_lbl, st_col = "XONG", (110, 235, 150)
            elif is_active:
                td_a = int(act.get("turns_done", 0))
                tn_a = max(1, int(act.get("turns_needed", fdef.get("turns", 4))))
                st_lbl, st_col = f"{td_a}/{tn_a}L", (125, 220, 255)
            elif can_start:
                st_lbl, st_col = f"{fdef['turns']}L · Chọn »", C_GOLD if hv else (215, 218, 198)
            else:
                st_lbl, st_col = f"{fdef['turns']}L · KHÓA", (220, 120, 112)
            ss = fonts["sm"].render(st_lbl, True, st_col)
            screen.blit(ss, (cr.right - ss.get_width() - 10, cr.y + 6))

            # Dòng 2: Tên Trọng tâm
            text(screen, fonts, "med" if card_h >= 106 else "sm", fdef["name"][:34], cr.x + 12, cr.y + 24,
                 C_GOLD if is_done else (C_WHITE if (can_start or is_active) else C_GREY))

            # Dòng 3: Phần thưởng ngắn gọn
            eff_s = fdef["effect_short"]
            max_ew = cr.width - 22
            if fonts["sm"].size(eff_s)[0] > max_ew:
                while len(eff_s) > 10 and fonts["sm"].size(eff_s + "…")[0] > max_ew:
                    eff_s = eff_s[:-1].rstrip(" ·")
                eff_s += "…"
            text(screen, fonts, "sm", eff_s, cr.x + 12, cr.y + (48 if card_h >= 106 else 44),
                 (135, 230, 168) if (is_done or is_active or can_start) else C_GREY)

            # Dòng 4: Mô tả hoặc Điều kiện khóa
            if card_h >= 94:
                desc_str = fdef["desc"] if (is_done or can_start or is_active or not missing_reasons) else f"Cần: {', '.join(missing_reasons)}"
                desc_col = (178, 192, 185) if (is_done or can_start or is_active) else (220, 130, 120)
                if fonts["sm"].size(desc_str)[0] > max_ew:
                    while len(desc_str) > 10 and fonts["sm"].size(desc_str + "…")[0] > max_ew:
                        desc_str = desc_str[:-1]
                    desc_str += "…"
                text(screen, fonts, "sm", desc_str, cr.x + 12, cr.y + (69 if card_h >= 106 else 64), desc_col)

            if is_active:
                td_a = int(act.get("turns_done", 0))
                tn_a = max(1, int(act.get("turns_needed", fdef.get("turns", 4))))
                ap = max(0.0, min(1.0, td_a / float(tn_a)))
                pygame.draw.rect(screen, (16, 26, 34), (cr.x + 12, cr.bottom - 9, cr.width - 24, 4), border_radius=2)
                if ap > 0:
                    pygame.draw.rect(screen, (115, 215, 250), (cr.x + 12, cr.bottom - 9, int((cr.width - 24) * ap), 4), border_radius=2)

            if hv and can_start and not is_active and m_click:
                ok_f, msg_f = start_focus(pc, fid, game_state=game_state)
                if ok_f:
                    push_toast("Bắt đầu Trọng tâm", fdef["name"], color=(120, 215, 250), action="show_focus_panel")

            cy += card_h + conn_h

    return False


def _draw_navy_view(screen, fonts, game_state, px, py, pw, ph, mx, my, m_down):
    """Giao diện Hải quân (Naval Warfare): Tàu Chiến Chủ lực & Hộ tống / Tàu ngầm + Phong tỏa biển."""
    from engine.army_system import (
        NAVY_CAPITAL_TYPES, NAVY_ESCORT_TYPES,
        ensure_navy_and_air, calculate_navy_stats, is_unit_unlocked,
        recruit_ships, disband_ships, upgrade_navy_type,
    )
    pc = game_state.player_country
    if not pc:
        return
    nc, _ = ensure_navy_and_air(pc)
    ns = calculate_navy_stats(pc)

    y = py
    pygame.draw.rect(screen, (22, 36, 42), (px + 12, y, pw - 24, 68), border_radius=5)
    grid_n = [
        ("Hạm đội", f"{ns['total_ships']}/{ns['max_ships']} tàu", (125, 210, 250)),
        ("Lực chiến biển", f"{ns['naval_power']:.0f}", C_GOLD),
        ("Phong tỏa biển", f"{ns['blockade_power']:.1f}", (240, 165, 115)),
        ("Bảo trì/tháng", f"-£{ns['upkeep']:.0f}", (240, 125, 120)),
    ]
    cw_n = (pw - 36) // 2
    for gi, (gl, gv, gc) in enumerate(grid_n):
        gx = px + 20 + (gi % 2) * cw_n
        gy = y + 8 + (gi // 2) * 28
        text(screen, fonts, "sm", f"{gl}:", gx, gy, (170, 188, 195))
        vs = fonts["sm"].render(gv, True, gc)
        screen.blit(vs, (gx + cw_n - vs.get_width() - 12, gy))
    y += 76
    text(screen, fonts, "sm", "Hải quân áp đảo giúp +25% Yểm trợ Bờ biển & Phong tỏa kho bạc địch khi chiến tranh!", px + 14, y, (145, 205, 230))
    y += 24

    branches = [
        ("cap", "TÀU CHIẾN CHỦ LỰC (Hỏa lực biển)", NAVY_CAPITAL_TYPES, "cap_type", "cap_count", (95, 175, 235)),
        ("esc", "HỘ TỐNG & TÀU NGẦM (Phong tỏa)",   NAVY_ESCORT_TYPES,  "esc_type", "esc_count", (85, 200, 175)),
    ]
    for b_key, b_title, u_list, t_attr, c_attr, b_acc in branches:
        cur_id = nc[t_attr]
        cur_idx = next((i for i, u in enumerate(u_list) if u["id"] == cur_id), 0)
        cur_u = u_list[cur_idx]
        nxt_u = u_list[cur_idx + 1] if (cur_idx + 1 < len(u_list)) else None

        card_h = 98
        cr = pygame.Rect(px + 12, y, pw - 24, card_h)
        pygame.draw.rect(screen, (24, 38, 40), cr, border_radius=5)
        pygame.draw.rect(screen, b_acc, (cr.x, cr.y + 2, 4, card_h - 4), border_radius=2)

        text(screen, fonts, "sm", f"{b_title} — {nc[c_attr]} tàu", cr.x + 14, cr.y + 8, b_acc)
        text(screen, fonts, "med", cur_u["name"], cr.x + 14, cr.y + 28, C_WHITE)
        text(screen, fonts, "sm", f"Lực chiến {cur_u['power']} | Phong tỏa {cur_u['blockade']} | Phí £{cur_u['upkeep']}/tàu", cr.x + 14, cr.y + 56, C_GREY)

        # Nút Đóng +2 Tàu | Giải biên -2
        rec_r = pygame.Rect(cr.right - 150, cr.y + 8, 96, 28)
        dis_r = pygame.Rect(cr.right - 48, cr.y + 8, 38, 28)
        can_r = pc.treasury >= cur_u["cost"] and (ns["total_ships"] + 2 <= ns["max_ships"])
        rhv = rec_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (42, 98, 72) if (can_r and rhv) else ((30, 72, 54) if can_r else (38, 42, 42)), rec_r, border_radius=4)
        rs = fonts["sm"].render(f"+2 Tàu £{cur_u['cost']}", True, C_WHITE if can_r else C_GREY)
        screen.blit(rs, rs.get_rect(center=rec_r.center))
        if rhv and can_r and m_down:
            recruit_ships(pc, b_key, count=2, game_state=game_state)
            pygame.time.wait(160)

        can_d = nc[c_attr] > 0
        dhv = dis_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (118, 44, 44) if (can_d and dhv) else ((78, 34, 34) if can_d else (36, 38, 38)), dis_r, border_radius=4)
        ds = fonts["sm"].render("-2", True, C_WHITE if can_d else C_GREY)
        screen.blit(ds, ds.get_rect(center=dis_r.center))
        if dhv and can_d and m_down:
            disband_ships(pc, b_key, count=2)
            pygame.time.wait(150)

        # Nút Lên cấp tàu
        upg_r = pygame.Rect(cr.right - 150, cr.y + 44, 140, 28)
        if nxt_u:
            u_ok, u_why = is_unit_unlocked(pc, nxt_u, game_state)
            u_cost = int(nxt_u["cost"] * 0.8)
            can_u = u_ok and pc.treasury >= u_cost
            uhv = upg_r.collidepoint(mx, my)
            pygame.draw.rect(screen, (84, 62, 28) if (can_u and uhv) else ((58, 44, 22) if can_u else (34, 36, 38)), upg_r, border_radius=4)
            ulbl = f"Lên cấp (£{u_cost})" if u_ok else "Khóa CN (Phím T)"
            us = fonts["sm"].render(ulbl, True, C_GOLD if can_u else C_GREY)
            screen.blit(us, us.get_rect(center=upg_r.center))
            if uhv:
                tip = f"Nâng lên {nxt_u['name']} (Lực chiến {nxt_u['power']})" if u_ok else u_why
                draw_build_tooltip(screen, fonts, tip, mx, my)
                if can_u and m_down:
                    upgrade_navy_type(pc, b_key, nxt_u["id"], game_state)
                    pygame.time.wait(170)
        else:
            pygame.draw.rect(screen, (26, 48, 36), upg_r, border_radius=4)
            us = fonts["sm"].render("Hạm đội Tối tân", True, C_GREEN)
            screen.blit(us, us.get_rect(center=upg_r.center))

        y += card_h + 10

    text(screen, fonts, "sm", "Xây thêm Cảng biển / Xưởng đóng tàu để tăng trần Hạm đội.", px + 14, y + 4, C_GREY)


def _draw_air_view(screen, fonts, game_state, px, py, pw, ph, mx, my, m_down):
    """Giao diện Không quân (Air Warfare): Khinh khí cầu -> Tiêm kích Biplane -> Phản lực & Ném bom."""
    from engine.army_system import (
        AIR_FIGHTER_TYPES, AIR_BOMBER_TYPES,
        ensure_navy_and_air, calculate_air_stats, is_unit_unlocked,
        recruit_aircraft, disband_aircraft, upgrade_air_type,
    )
    pc = game_state.player_country
    if not pc:
        return
    _, ac = ensure_navy_and_air(pc)
    ast = calculate_air_stats(pc)

    y = py
    pygame.draw.rect(screen, (24, 34, 44), (px + 12, y, pw - 24, 68), border_radius=5)
    grid_a = [
        ("Phi đội", f"{ast['total_wings']}/{ast['max_wings']} phi đội", (150, 210, 255)),
        ("Lực chiến không", f"{ast['air_power']:.0f}", C_GOLD),
        ("Yểm trợ Không kích", f"+{int(ast['strike_bonus']*100)}% Công", (245, 145, 115)),
        ("Trinh sát / Phí", f"+{int(ast['recon_bonus']*100)}% · £{ast['upkeep']:.0f}", (135, 225, 165)),
    ]
    cw_a = (pw - 36) // 2
    for gi, (gl, gv, gc) in enumerate(grid_a):
        gx = px + 20 + (gi % 2) * cw_a
        gy = y + 8 + (gi // 2) * 28
        text(screen, fonts, "sm", f"{gl}:", gx, gy, (175, 188, 200))
        vs = fonts["sm"].render(gv, True, gc)
        screen.blit(vs, (gx + cw_a - vs.get_width() - 12, gy))
    y += 76
    text(screen, fonts, "sm", "Mở khóa qua Nghiên cứu Quân sự (Phím T): Khinh khí cầu -> Không quân -> Phản lực!", px + 14, y, (155, 205, 245))
    y += 24

    branches = [
        ("ftr", "TRINH SÁT & TIÊM KÍCH", AIR_FIGHTER_TYPES, "ftr_type", "ftr_count", (115, 195, 245)),
        ("bmb", "PHI ĐỘI NÉM BOM",       AIR_BOMBER_TYPES,  "bmb_type", "bmb_count", (240, 145, 95)),
    ]
    for b_key, b_title, u_list, t_attr, c_attr, b_acc in branches:
        cur_id = ac[t_attr]
        cur_idx = next((i for i, u in enumerate(u_list) if u["id"] == cur_id), 0)
        cur_u = u_list[cur_idx]
        nxt_u = u_list[cur_idx + 1] if (cur_idx + 1 < len(u_list)) else None
        cur_unlocked, cur_why = is_unit_unlocked(pc, cur_u, game_state)

        card_h = 98
        cr = pygame.Rect(px + 12, y, pw - 24, card_h)
        pygame.draw.rect(screen, (25, 36, 42) if cur_unlocked else (28, 28, 32), cr, border_radius=5)
        pygame.draw.rect(screen, b_acc if cur_unlocked else (90, 65, 65), (cr.x, cr.y + 2, 4, card_h - 4), border_radius=2)

        text(screen, fonts, "sm", f"{b_title[:34]} — {ac[c_attr]} phi đội", cr.x + 14, cr.y + 8, b_acc if cur_unlocked else C_GREY)
        text(screen, fonts, "med", cur_u["name"], cr.x + 14, cr.y + 28, C_WHITE if cur_unlocked else C_GREY)
        if cur_unlocked:
            text(screen, fonts, "sm", f"Lực chiến {cur_u['power']} | Phí £{cur_u['upkeep']}/phi đội", cr.x + 14, cr.y + 56, C_GREY)
        else:
            text(screen, fonts, "sm", f"[CHƯA MỞ KHÓA] {cur_why}", cr.x + 14, cr.y + 56, (240, 125, 115))

        rec_r = pygame.Rect(cr.right - 150, cr.y + 8, 96, 28)
        dis_r = pygame.Rect(cr.right - 48, cr.y + 8, 38, 28)
        can_r = cur_unlocked and pc.treasury >= cur_u["cost"] and (ast["total_wings"] + 2 <= ast["max_wings"])
        rhv = rec_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (42, 98, 72) if (can_r and rhv) else ((30, 72, 54) if can_r else (38, 40, 42)), rec_r, border_radius=4)
        rs = fonts["sm"].render(f"+2 PĐ £{cur_u['cost']}" if cur_unlocked else "Khóa CN", True, C_WHITE if can_r else C_GREY)
        screen.blit(rs, rs.get_rect(center=rec_r.center))
        if rhv and can_r and m_down:
            recruit_aircraft(pc, b_key, count=2, game_state=game_state)
            pygame.time.wait(160)

        can_d = ac[c_attr] > 0
        dhv = dis_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (118, 44, 44) if (can_d and dhv) else ((78, 34, 34) if can_d else (36, 38, 38)), dis_r, border_radius=4)
        ds = fonts["sm"].render("-2", True, C_WHITE if can_d else C_GREY)
        screen.blit(ds, ds.get_rect(center=dis_r.center))
        if dhv and can_d and m_down:
            disband_aircraft(pc, b_key, count=2)
            pygame.time.wait(150)

        upg_r = pygame.Rect(cr.right - 150, cr.y + 44, 140, 28)
        if nxt_u:
            u_ok, u_why = is_unit_unlocked(pc, nxt_u, game_state)
            u_cost = int(nxt_u["cost"] * 0.8)
            can_u = u_ok and pc.treasury >= u_cost
            uhv = upg_r.collidepoint(mx, my)
            pygame.draw.rect(screen, (84, 62, 28) if (can_u and uhv) else ((58, 44, 22) if can_u else (34, 36, 38)), upg_r, border_radius=4)
            ulbl = f"Lên cấp (£{u_cost})" if u_ok else "Khóa CN (Phím T)"
            us = fonts["sm"].render(ulbl, True, C_GOLD if can_u else C_GREY)
            screen.blit(us, us.get_rect(center=upg_r.center))
            if uhv:
                tip = f"Nâng lên {nxt_u['name']} (Lực chiến {nxt_u['power']})" if u_ok else u_why
                draw_build_tooltip(screen, fonts, tip, mx, my)
                if can_u and m_down:
                    upgrade_air_type(pc, b_key, nxt_u["id"], game_state)
                    pygame.time.wait(170)
        else:
            pygame.draw.rect(screen, (26, 48, 36), upg_r, border_radius=4)
            us = fonts["sm"].render("Không quân Tối tân", True, C_GREEN)
            screen.blit(us, us.get_rect(center=upg_r.center))

        y += card_h + 10

    text(screen, fonts, "sm", "Xây thêm Nhà máy Thép, Nhà máy Điện & Vũ khí để tăng trần Không quân.", px + 14, y + 4, C_GREY)


def _draw_land_army_view(screen, fonts, game_state, px, py, pw, ph, mx, my, m_down):
    """Giao diện Lục quân (Land Warfare) chuẩn Victoria 3 + Học thuyết Chính quy Tinh nhuệ & Giải ngũ tối ưu quân số!"""
    from engine.army_system import (
        INFANTRY_TYPES, ARTILLERY_TYPES, CAVALRY_TYPES, MOBILIZATION_OPTIONS, ARMY_DOCTRINES,
        ensure_army_composition, calculate_formation_stats, get_army_force_limit,
        set_army_doctrine, demobilize_army, optimize_army_to_doctrine,
        is_unit_unlocked, is_mob_option_unlocked,
        recruit_battalion, upgrade_branch_type,
    )

    pc = game_state.player_country
    if not pc:
        return
    comp = ensure_army_composition(pc)
    fl = get_army_force_limit(pc)
    fstats = calculate_formation_stats(pc, stance="advance", mobilized=bool(pc.at_war_with))

    # 0. THANH HỌC THUYẾT QUÂN ĐỘI (CHÍNH QUY TINH NHUỆ / CÂN BẰNG / ĐẠI CHÚNG) & TINH GIẢN QUÂN DƯ!
    y = py
    doc_w = (pw - 36) // 3
    for di, did in enumerate(("elite", "balanced", "mass")):
        ddef = ARMY_DOCTRINES[did]
        dr = pygame.Rect(px + 12 + di * (doc_w + 6), y, doc_w, 26)
        dsel = (fl["doctrine_id"] == did)
        dhv = dr.collidepoint(mx, my)
        pygame.draw.rect(screen, (42, 86, 56) if dsel else ((36, 52, 46) if dhv else (24, 36, 33)), dr, border_radius=4)
        if dsel:
            pygame.draw.rect(screen, C_GOLD, (dr.x + 6, dr.bottom - 2, dr.width - 12, 2))
        ds = fonts["sm"].render(ddef["short"], True, C_GOLD if dsel else C_WHITE)
        screen.blit(ds, ds.get_rect(center=dr.center))
        if dhv:
            draw_build_tooltip(screen, fonts, f"{ddef['name']}: {ddef['desc']}", mx, my)
            if m_down and not dsel:
                set_army_doctrine(pc, did)
                pygame.time.wait(150)
    y += 32

    # Thanh Trần quân số + công tắc Tự tuyển quân + Giải ngũ & Tối ưu Tinh nhuệ!
    over = fl["over_cap"]
    at_cap = (pc.army_size >= fl["target_cap"])
    auto_rec_on = getattr(pc, "auto_recruit_enabled", True)
    cap_col = (245, 110, 105) if over else ((238, 198, 78) if at_cap else (115, 225, 150))
    status_cap = " [ĐỦ TRẦN]" if at_cap and not over else (" [DƯ TRẦN]" if over else "")
    _a_cur_s = f"{pc.army_size // 1000}k" if pc.army_size >= 1000 else f"{int(pc.army_size)}"
    text(screen, fonts, "sm", f"Quân: {_a_cur_s} / {fl['target_cap'] // 1000}k{status_cap}", px + 14, y + 4, cap_col)

    b_auto  = pygame.Rect(px + pw - 332, y, 86, 24)
    b_dep   = pygame.Rect(px + pw - 242, y, 82, 24)
    b_demob = pygame.Rect(px + pw - 156, y, 66, 24)
    b_opt   = pygame.Rect(px + pw - 86,  y, 74, 24)

    ahv_a = b_auto.collidepoint(mx, my)
    pygame.draw.rect(screen, (42, 92, 62) if auto_rec_on else (78, 44, 44), b_auto, border_radius=4)
    as_a = fonts["sm"].render("Tuyển: BẬT" if auto_rec_on else "Tuyển: TẮT", True, C_GOLD if ahv_a else C_WHITE)
    screen.blit(as_a, as_a.get_rect(center=b_auto.center))
    if ahv_a:
        draw_build_tooltip(screen, fonts, "BẬT: Tự bù quân đến đúng Trần rồi TỰ DỪNG. TẮT: Dừng hẳn mọi nguồn tự tuyển quân!", mx, my)
        if m_down:
            pc.auto_recruit_enabled = not auto_rec_on
            pygame.time.wait(150)

    auto_dep_on = getattr(pc, "auto_deploy_armies", False)
    dhv_dep = b_dep.collidepoint(mx, my)
    pygame.draw.rect(screen, (42, 88, 118) if auto_dep_on else (38, 48, 44), b_dep, border_radius=4)
    ds_dep = fonts["sm"].render("Bố trí: TỰ" if auto_dep_on else "Bố trí: TAY", True, C_GOLD if dhv_dep else C_WHITE)
    screen.blit(ds_dep, ds_dep.get_rect(center=b_dep.center))
    if dhv_dep:
        draw_build_tooltip(screen, fonts, "TỰ ĐỘNG BỐ TRÍ (Auto-Deploy): BẬT để AI tự điều quân đoàn ra biên giới/mặt trận; TẮT để điều khiển tay!", mx, my)
        if m_down:
            pc.auto_deploy_armies = not auto_dep_on
            pygame.time.wait(150)

    dhv_d = b_demob.collidepoint(mx, my)
    can_d = pc.army_size > 5000
    pygame.draw.rect(screen, (118, 44, 44) if (can_d and dhv_d) else ((82, 34, 34) if can_d else (36, 38, 38)), b_demob, border_radius=4)
    ds_d = fonts["sm"].render("-20k", True, C_WHITE if can_d else C_GREY)
    screen.blit(ds_d, ds_d.get_rect(center=b_demob.center))
    if dhv_d and can_d and m_down:
        demobilize_army(pc, 20000)
        pygame.time.wait(140)

    ohv_o = b_opt.collidepoint(mx, my)
    pygame.draw.rect(screen, (52, 118, 74) if ohv_o else ((44, 96, 62) if over else (32, 62, 48)), b_opt, border_radius=4)
    os_o = fonts["sm"].render("Tối ưu", True, C_GOLD if over else C_WHITE)
    screen.blit(os_o, os_o.get_rect(center=b_opt.center))
    if ohv_o:
        draw_build_tooltip(screen, fonts, "Chuyển sang Chính quy Tinh nhuệ (+45% Công/Thủ, -32% Phí) và cắt gọn quân dư về đúng trần!", mx, my)
        if m_down:
            optimize_army_to_doctrine(pc)
            pygame.time.wait(160)
    y += 30

    # 1. Hộp Chỉ số Tổng hợp Đạo quân (Offense / Defense / Morale / Org / Capture / Kill)
    pygame.draw.rect(screen, (24, 36, 32), (px + 12, y, pw - 24, 60), border_radius=5)
    stat_grid = [
        ("Công (Off)", f"{fstats['offense']:.1f}", (240, 155, 115)),
        ("Thủ (Def)", f"{fstats['defense']:.1f}", (115, 205, 240)),
        ("Sĩ khí", f"{fstats['morale']:.0f}%", (110, 225, 145) if fstats['morale'] >= 60 else C_RED),
        ("Tổ chức", f"{fstats['organization']:.0f}%", C_GOLD if fstats['organization'] >= 75 else (235, 145, 95)),
        ("Chiếm đất", f"x{fstats['capture_speed']:.2f}", (160, 225, 170)),
        ("Sát thương", f"x{fstats['kill_rate']:.2f}", (240, 125, 120)),
    ]
    cw_s = (pw - 36) // 3
    for si, (slbl, sval, scol) in enumerate(stat_grid):
        sx_s = px + 18 + (si % 3) * cw_s
        sy_s = y + 6 + (si // 3) * 26
        text(screen, fonts, "sm", f"{slbl}:", sx_s, sy_s, (165, 178, 170))
        vs = fonts["sm"].render(sval, True, scol)
        screen.blit(vs, (sx_s + cw_s - vs.get_width() - 10, sy_s))
    y += 66

    # 2. 3 Thẻ Binh chủng Lục quân (Bộ binh / Pháo binh / Kỵ binh)
    branches = [
        ("inf", "BỘ BINH (Phòng thủ)", INFANTRY_TYPES, "inf_type", "inf_count", (95, 185, 130)),
        ("art", "PHÁO BINH (Tấn công)", ARTILLERY_TYPES, "art_type", "art_count", (225, 135, 85)),
        ("cav", "KỴ BINH / CƠ GIỚI", CAVALRY_TYPES, "cav_type", "cav_count", (215, 185, 85)),
    ]
    for b_key, b_title, u_list, t_attr, c_attr, b_acc in branches:
        cur_id = comp[t_attr]
        cur_idx = next((i for i, u in enumerate(u_list) if u["id"] == cur_id), 0)
        cur_u = u_list[cur_idx]
        nxt_u = u_list[cur_idx + 1] if (cur_idx + 1 < len(u_list)) else None

        card_h = 68
        cr = pygame.Rect(px + 12, y, pw - 24, card_h)
        pygame.draw.rect(screen, (25, 37, 33), cr, border_radius=5)
        pygame.draw.rect(screen, b_acc, (cr.x, cr.y + 2, 4, card_h - 4), border_radius=2)

        ic_u = _load_army_icon(cur_id, size=(32, 32))
        ic_r = pygame.Rect(cr.x + 10, cr.y + 10, 34, 34)
        pygame.draw.rect(screen, (16, 24, 22), ic_r, border_radius=4)
        if ic_u is not None:
            screen.blit(ic_u, (ic_r.x + 1, ic_r.y + 1))

        tx = ic_r.right + 10
        text(screen, fonts, "sm", f"{b_title} — {comp[c_attr]} TĐ", tx, cr.y + 5, b_acc)
        text(screen, fonts, "med", cur_u["name"], tx, cr.y + 21, C_WHITE)
        text(screen, fonts, "sm", f"Công {cur_u['off']} | Thủ {cur_u['def']} | Chiếm x{cur_u['cap']:.2f}", tx, cr.y + 45, C_GREY)

        rec_r = pygame.Rect(cr.right - 134, cr.y + 6, 124, 24)
        rec_cost = int(cur_u["cost"])
        can_r = pc.treasury >= rec_cost and (pc.army_size + 2000 <= fl["target_cap"])
        rhv = rec_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (42, 92, 58) if (can_r and rhv) else ((30, 68, 44) if can_r else (38, 38, 38)), rec_r, border_radius=4)
        rs = fonts["sm"].render(f"+2 TĐ (£{rec_cost})" if pc.army_size < fl["target_cap"] else "Đủ Trần Quân", True, C_WHITE if can_r else C_GREY)
        screen.blit(rs, rs.get_rect(center=rec_r.center))
        if rhv and can_r and m_down:
            recruit_battalion(pc, b_key, count=2)
            pygame.time.wait(160)

        upg_r = pygame.Rect(cr.right - 134, cr.y + 36, 124, 24)
        if nxt_u:
            u_ok, u_why = is_unit_unlocked(pc, nxt_u, game_state)
            u_cost = int(nxt_u["cost"] * 0.8)
            can_u = u_ok and pc.treasury >= u_cost
            uhv = upg_r.collidepoint(mx, my)
            pygame.draw.rect(screen, (78, 56, 26) if (can_u and uhv) else ((56, 42, 22) if can_u else (34, 34, 36)), upg_r, border_radius=4)
            ulbl = f"Lên cấp (£{u_cost})" if u_ok else "Khóa CN"
            us = fonts["sm"].render(ulbl, True, C_GOLD if can_u else C_GREY)
            screen.blit(us, us.get_rect(center=upg_r.center))
            if uhv:
                tip_u = f"Nâng lên {nxt_u['name']} (Công {nxt_u['off']} / Thủ {nxt_u['def']})" if u_ok else u_why
                draw_build_tooltip(screen, fonts, tip_u, mx, my)
                if can_u and m_down:
                    upgrade_branch_type(pc, b_key, nxt_u["id"], game_state)
                    pygame.time.wait(170)
        else:
            pygame.draw.rect(screen, (26, 46, 34), upg_r, border_radius=4)
            us = fonts["sm"].render("Cấp tối đa", True, C_GREEN)
            screen.blit(us, us.get_rect(center=upg_r.center))

        y += card_h + 6

    # 3. 6 Tùy chọn Động viên (Mobilization Options — gọn gàng)
    text(screen, fonts, "sm", f"ĐỘNG VIÊN (Phí chiến tranh: £{fstats['mob_cost']}/th)", px + 14, y, C_GOLD)
    y += 18
    mw2 = (pw - 32) // 2
    mh2 = max(36, min(42, (py + ph - y - 16) // 3))
    for mi, mdef in enumerate(MOBILIZATION_OPTIONS):
        mx_m = px + 12 + (mi % 2) * (mw2 + 8)
        my_m = y + (mi // 2) * (mh2 + 5)
        if my_m + mh2 > py + ph - 4:
            break
        mr = pygame.Rect(mx_m, my_m, mw2, mh2)
        m_on = mdef["id"] in comp["mob_options"]
        m_ok, m_why = is_mob_option_unlocked(pc, mdef)
        mhv = mr.collidepoint(mx, my)
        mbg = (36, 76, 52) if m_on else ((34, 48, 42) if (mhv and m_ok) else (24, 34, 31))
        pygame.draw.rect(screen, mbg, mr, border_radius=4)

        mic = _load_army_icon(mdef["id"], size=(22, 22))
        tx_m = mr.x + 8
        if mic is not None:
            screen.blit(mic, (mr.x + 6, mr.y + (mh2 - 22) // 2))
            tx_m = mr.x + 32
        text(screen, fonts, "sm", mdef["name"][:18], tx_m, mr.y + 3, C_GOLD if m_on else (C_WHITE if m_ok else C_GREY))
        sub_m = f"£{mdef['cost']}/th · {'BẬT' if m_on else 'Tắt'}" if m_ok else m_why[:20]
        text(screen, fonts, "sm", sub_m, tx_m, mr.y + 19, (125, 225, 155) if m_on else (C_GREY if m_ok else C_RED))
        if mhv:
            draw_build_tooltip(screen, fonts, f"{mdef['name']}: {mdef['desc']} (Phí chiến tranh: £{mdef['cost']}/th)", mx, my)
            if m_ok and m_down:
                if m_on:
                    comp["mob_options"].discard(mdef["id"])
                else:
                    comp["mob_options"].add(mdef["id"])
                comp["organization"] = max(60.0, comp["organization"] - 5.0)
                pygame.time.wait(150)


def _draw_three_forces_view(screen, fonts, game_state, px, py, pw, ph, mx, my, m_down):
    """Thanh chuyển đổi 3 Quân chủng (Lục quân | Hải quân | Không quân) dùng chung cho thời bình & thời chiến!"""
    global _war_force_tab
    fw3 = (pw - 36) // 3
    for fi, (fid, flbl) in enumerate([("land", "Lục quân (Army)"), ("navy", "Hải quân (Navy)"), ("air", "Không quân (Air)")]):
        fr = pygame.Rect(px + 12 + fi * (fw3 + 6), py, fw3, 26)
        fsel = (_war_force_tab == fid)
        fhv = fr.collidepoint(mx, my)
        pygame.draw.rect(screen, (72, 28, 34) if fsel else ((34, 48, 44) if fhv else (24, 36, 33)), fr, border_radius=4)
        if fsel:
            pygame.draw.rect(screen, C_GOLD, (fr.x + 8, fr.bottom - 2, fr.width - 16, 2))
        fs = fonts["sm"].render(flbl, True, C_GOLD if fsel else C_WHITE)
        screen.blit(fs, fs.get_rect(center=fr.center))
        if fhv and m_down and not fsel:
            _war_force_tab = fid
            pygame.time.wait(130)

    sub_y = py + 32
    sub_h = ph - 32
    if _war_force_tab == "navy":
        _draw_navy_view(screen, fonts, game_state, px, sub_y, pw, sub_h, mx, my, m_down)
    elif _war_force_tab == "air":
        _draw_air_view(screen, fonts, game_state, px, sub_y, pw, sub_h, mx, my, m_down)
    else:
        _draw_land_army_view(screen, fonts, game_state, px, sub_y, pw, sub_h, mx, my, m_down)


def draw_war_panel(screen, fonts, game_state):
    """Bảng Chiến tranh & Lục quân chuẩn Victoria 3 (3 Tab: Mặt trận | Lục quân Army | Nhật ký).
    Hoạt động cả thời bình (quản lý Biên chế & Động viên Lục quân) lẫn thời chiến!
    """
    global show_war_panel
    import game_ui as _gui_m

    sw, sh = screen.get_size()
    pw = 480
    ph = sh - 70
    px, py = 0, 70

    # Nền xanh ngọc trầm không viền thô + tiêu đề đỏ rượu vang
    bg_w = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg_w.fill((20, 30, 27, 250))
    screen.blit(bg_w, (px, py))
    pygame.draw.rect(screen, (88, 24, 30), (px, py, pw, 46))

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    # Nút đóng dùng ảnh gốc button_close.png
    close_btn = pygame.Rect(px + pw - 36, py + 9, 28, 28)
    if draw_close_button(screen, fonts, close_btn, (mx, my)) and m_down:
        pygame.time.wait(180)
        show_war_panel = False
        return

    player_tag = game_state.player_tag
    player_war_pair = None
    player_war_info = None
    for pair, w_info in game_state.active_wars.items():
        if player_tag in pair:
            player_war_pair = pair
            player_war_info = w_info
            break

    if not player_war_info or not player_war_pair:
        t_s = fonts["title"].render("BỘ TỔNG THAM MƯU · 3 QUÂN CHỦNG", True, (240, 224, 185))
        screen.blit(t_s, t_s.get_rect(centerx=px + pw // 2 - 14, y=py + 11))
        _draw_three_forces_view(screen, fonts, game_state, px, py + 52, pw, ph - 56, mx, my, m_down)
        return

    # Khởi tạo các trường Victoria 3
    for k, dv in [("war_support_a", 100.0), ("war_support_b", 100.0), ("front_progress", 0.0),
                  ("stance_a", "advance"), ("stance_b", "advance"), ("mobilized_a", False), ("mobilized_b", False),
                  ("war_goal_a", "conquer_state"), ("war_goal_b", "conquer_state"),
                  ("occupied_by_a", []), ("occupied_by_b", [])]:
        player_war_info.setdefault(k, dv)

    leader_us, leader_them = player_war_pair[0], player_war_pair[1]
    player_is_side_a = (leader_us == player_tag)
    if player_is_side_a:
        allies_us, allies_them = player_war_info.get("allies_a", set()), player_war_info.get("allies_b", set())
        dead_us, dead_them = player_war_info.get("dead_a", 0), player_war_info.get("dead_b", 0)
        ws_us, ws_them = player_war_info["war_support_a"], player_war_info["war_support_b"]
        front_prog = player_war_info["front_progress"]
        stance_key, mob_key, goal_key = "stance_a", "mobilized_a", "war_goal_a"
        occ_us = player_war_info["occupied_by_a"]
        war_score = player_war_info.get("score", 0.0)
    else:
        leader_us, leader_them = leader_them, leader_us
        allies_us, allies_them = player_war_info.get("allies_b", set()), player_war_info.get("allies_a", set())
        dead_us, dead_them = player_war_info.get("dead_b", 0), player_war_info.get("dead_a", 0)
        ws_us, ws_them = player_war_info["war_support_b"], player_war_info["war_support_a"]
        front_prog = -player_war_info["front_progress"]
        stance_key, mob_key, goal_key = "stance_b", "mobilized_b", "war_goal_b"
        occ_us = player_war_info["occupied_by_b"]
        war_score = -player_war_info.get("score", 0.0)

    us_c = game_state.countries[leader_us]
    them_c = game_state.countries[leader_them]
    power_us = us_c.army_size + sum(game_state.countries[t].army_size for t in allies_us if t in game_state.countries)
    power_them = them_c.army_size + sum(game_state.countries[t].army_size for t in allies_them if t in game_state.countries)

    # Tiêu đề chiến tranh
    us_nm = get_country_display_name(leader_us, leader_us)[:13]
    th_nm = get_country_display_name(leader_them, leader_them)[:13]
    wt_s = fonts["med"].render(f"CHIẾN TRANH: {us_nm} vs {th_nm}", True, (242, 226, 188))
    screen.blit(wt_s, wt_s.get_rect(centerx=px + pw // 2 - 14, y=py + 13))

    # 3 Tab Victoria 3: Mặt trận | Quân lực (Lục·Hải·Không) | Nhật ký
    tab_y = py + 52
    tw_w = (pw - 36) // 3
    for idx_t, (tid, tlbl) in enumerate([("front", "Mặt trận"), ("army", "Quân lực (3 nhánh)"), ("battles", "Nhật ký")]):
        tr = pygame.Rect(px + 12 + idx_t * (tw_w + 6), tab_y, tw_w, 28)
        tsel = (_gui_m.active_war_tab == tid)
        thv = tr.collidepoint(mx, my)
        pygame.draw.rect(screen, (66, 30, 34) if tsel else ((36, 52, 46) if thv else (26, 38, 34)), tr, border_radius=4)
        if tsel:
            pygame.draw.rect(screen, C_GOLD, (tr.x + 8, tr.bottom - 2, tr.width - 16, 2))
        ts = fonts["sm"].render(tlbl, True, C_GOLD if tsel else C_WHITE)
        screen.blit(ts, ts.get_rect(center=tr.center))
        if thv and m_down:
            _gui_m.active_war_tab = tid
            pygame.time.wait(130)

    if _gui_m.active_war_tab == "army":
        _draw_three_forces_view(screen, fonts, game_state, px, tab_y + 34, pw, ph - 90, mx, my, m_down)
        return

    if _gui_m.active_war_tab != "battles":
        # ── BANNER CHIẾN TUYẾN KIỂU VICTORIA 3 (THANH KÉO CO ĐỘT PHÁ + LỢI THẾ MẶT TRẬN) ──
        by0 = tab_y + 34
        adv_pct = int(round((power_us / max(1, power_us + power_them)) * 100))
        pygame.draw.rect(screen, (62, 20, 24), (px + 12, by0, pw - 24, 42), border_radius=4)
        pygame.draw.rect(screen, (118, 62, 58), (px + 12, by0, pw - 24, 42), 1, border_radius=4)
        st_lbl = f"Điểm Chiến tranh: {war_score:+.0f}%  |  Lợi thế: {adv_pct}% vs {100-adv_pct}%  |  Đột phá: {front_prog:+.0f}%"
        sts = fonts["sm"].render(st_lbl, True, (242, 226, 190))
        screen.blit(sts, sts.get_rect(centerx=px + pw // 2, y=by0 + 4))
        # Thanh kéo co Mặt trận (Frontline Tug-of-War Bar -100 .. +100)
        fb_x, fb_y, fb_w = px + 24, by0 + 26, pw - 48
        pygame.draw.rect(screen, (130, 40, 42), (fb_x, fb_y, fb_w, 10), border_radius=4)
        our_fill = int(fb_w * max(0.0, min(1.0, (front_prog + 100.0) / 200.0)))
        if our_fill > 0:
            pygame.draw.rect(screen, (52, 158, 92), (fb_x, fb_y, our_fill, 10), border_radius=4)
        pygame.draw.line(screen, C_GOLD, (fb_x + fb_w // 2, fb_y - 2), (fb_x + fb_w // 2, fb_y + 12), 2)
        pygame.draw.rect(screen, C_GOLD_DIM, (fb_x, fb_y, fb_w, 10), 1, border_radius=4)

        # Khu vực 2 phe (Trái = Ta, Phải = Địch, Giữa = Ảnh tròn chiến tuyến)
        mid_y = by0 + 48
        half_w = (pw - 32) // 2
        pygame.draw.rect(screen, (25, 38, 34), (px + 12, mid_y, pw - 24, 198), border_radius=5)
        pygame.draw.rect(screen, (62, 78, 72), (px + 12, mid_y, pw - 24, 198), 1, border_radius=5)
        pygame.draw.line(screen, (52, 68, 62), (px + pw // 2, mid_y + 8), (px + pw // 2, mid_y + 190), 1)

        # Vòng tròn chiến tuyến ở giữa trên cùng (giống ảnh #6!)
        circ_c = (px + pw // 2, mid_y + 34)
        t_img = _load_vic2_tex("terrain_plains.png", size=(56, 56), alpha=False, folder="hud")
        pygame.draw.circle(screen, (18, 26, 24), circ_c, 31)
        if t_img is not None:
            screen.blit(t_img, (circ_c[0] - 28, circ_c[1] - 28))
        pygame.draw.circle(screen, C_GOLD, circ_c, 30, 2)

        def _draw_leader_side(sx, is_left, l_tag, l_c, allies_s, p_val, ws_v, dead_v):
            col_hdr = (105, 220, 140) if is_left else (240, 110, 105)
            role_txt = "PHE TA (Lãnh đạo)" if is_left else "PHE ĐỊCH (Lãnh đạo)"
            text(screen, fonts, "sm", role_txt, sx, mid_y + 8, col_hdr)
            text(screen, fonts, "med", get_country_display_name(l_tag, l_tag)[:14], sx, mid_y + 26, C_WHITE)

            # CỜ TO CHO LEADER (90x56)
            fl_big = get_flag(l_tag, getattr(l_c, "government", "default"), (90, 56), game_state=game_state)
            fr = pygame.Rect(sx, mid_y + 52, 90, 56)
            if fl_big:
                screen.blit(fl_big, fr.topleft)
            else:
                pygame.draw.rect(screen, (100, 100, 100), fr)
            pygame.draw.rect(screen, C_GOLD, fr, 1)

            # Chỉ số ngay cạnh cờ to
            ix = sx + 98
            text(screen, fonts, "sm", f"Quân: {p_val // 1000}k", ix, mid_y + 54, C_WHITE)
            ws_col = (100, 220, 135) if ws_v >= 20 else ((235, 190, 75) if ws_v >= -30 else C_RED)
            text(screen, fonts, "sm", f"WS: {ws_v:+.0f}", ix, mid_y + 74, ws_col)
            text(screen, fonts, "sm", f"Tổn: {dead_v // 1000}k", ix, mid_y + 94, (220, 130, 125))

            # HÀNG CỜ NHỎ CHO CÁC NƯỚC ĐỒNG MINH THAM GIA (26x17)
            text(screen, fonts, "sm", f"Tham chiến ({len(allies_s)}):", sx, mid_y + 116, C_GREY)
            ax = sx
            ay = mid_y + 136
            if not allies_s:
                text(screen, fonts, "sm", "Chưa có đồng minh", ax, ay, (110, 122, 118))
            else:
                for a_i, a_tag in enumerate(sorted(list(allies_s))[:6]):
                    a_c = game_state.countries.get(a_tag)
                    fl_sm = get_flag(a_tag, getattr(a_c, "government", "default") if a_c else "default", (26, 17), game_state=game_state)
                    ar = pygame.Rect(ax, ay, 26, 17)
                    if fl_sm:
                        screen.blit(fl_sm, ar.topleft)
                    else:
                        pygame.draw.rect(screen, (90, 90, 90), ar)
                    pygame.draw.rect(screen, C_GOLD_DIM, ar, 1)
                    if ar.collidepoint(mx, my):
                        is_v = a_tag in getattr(l_c, "subjects", set())
                        role_s = "Chư hầu & Liên minh" if is_v else "Đồng minh"
                        draw_build_tooltip(screen, fonts, f"{role_s}: {get_country_display_name(a_tag, a_tag)}", mx, my)
                    ax += 30

            # Thanh War Support dưới đáy mỗi bên
            bar_w = half_w - 18
            pygame.draw.rect(screen, (42, 34, 32), (sx, mid_y + 170, bar_w, 10), border_radius=3)
            wp = max(0.0, min(1.0, (ws_v + 100.0) / 200.0))
            if wp > 0:
                pygame.draw.rect(screen, ws_col, (sx, mid_y + 170, int(bar_w * wp), 10), border_radius=3)
            pygame.draw.rect(screen, C_GOLD_DIM, (sx, mid_y + 170, bar_w, 10), 1, border_radius=3)

        _draw_leader_side(px + 20, True, leader_us, us_c, allies_us, power_us, ws_us, dead_us)
        _draw_leader_side(px + pw // 2 + 12, False, leader_them, them_c, allies_them, power_them, ws_them, dead_them)

        # ── THANH MỆNH LỆNH TƯỚNG LĨNH VICTORIA 3 (4 MỆNH LỆNH MẶT TRẬN + ĐỘNG VIÊN/HÒA ƯỚC) ──
        cmd_y = mid_y + 206
        cur_st = player_war_info[stance_key]
        is_mob = player_war_info[mob_key]
        from engine.army_system import get_army_force_limit as _gfl_wr, add_army_respecting_cap as _add_wr
        _wr_cap = _gfl_wr(us_c)["target_cap"]
        can_rec = (us_c.treasury >= 150) and (us_c.army_size < _wr_cap)
        can_peace = (len(occ_us) >= 1 or ws_them <= 30.0 or war_score >= 25.0)

        row1 = [
            ("Tấn công",      (44, 96, 58)  if cur_st == "advance"         else (28, 42, 38), C_GOLD if cur_st == "advance"         else (64, 80, 74), True, "advance"),
            ("Tổng tiến công",(115, 72, 28) if cur_st == "rapid_advance"   else (28, 42, 38), C_GOLD if cur_st == "rapid_advance"   else (64, 80, 74), True, "rapid_advance"),
            ("Phòng ngự",     (36, 72, 110) if cur_st == "defend"          else (28, 42, 38), C_GOLD if cur_st == "defend"          else (64, 80, 74), True, "defend"),
            ("Tử thủ",        (48, 56, 98)  if cur_st == "adamant_defense" else (28, 42, 38), C_GOLD if cur_st == "adamant_defense" else (64, 80, 74), True, "adamant_defense"),
        ]
        bw1 = (pw - 42) // 4
        for i_b, (bl, bbg, bbd, ben, bact) in enumerate(row1):
            br = pygame.Rect(px + 12 + i_b * (bw1 + 6), cmd_y, bw1, 30)
            bhv = br.collidepoint(mx, my)
            pygame.draw.rect(screen, tuple(min(255, v + 16) for v in bbg) if (bhv and ben) else bbg, br, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if (bhv and ben) else bbd, br, 1, border_radius=4)
            bs = fonts["sm"].render(bl, True, C_WHITE if ben else C_GREY)
            screen.blit(bs, bs.get_rect(center=br.center))
            if bhv and ben and m_down:
                player_war_info[stance_key] = bact
                pygame.time.wait(160)

        row2 = [
            ("Đã Động viên" if is_mob else "Tổng động viên", (112, 74, 26) if is_mob else (38, 46, 40), C_GOLD if is_mob else C_GOLD_DIM, True, "mobilize"),
            ("+5k Quân (£150)" if us_c.army_size < _wr_cap else "Đã Đủ Trần Quân", (36, 74, 48) if can_rec else (38, 38, 38), C_GOLD if can_rec else C_BORDER, can_rec, "recruit"),
            (f"Hòa ước ({max(0, int(war_score))}đ)", (125, 86, 26) if can_peace else (38, 38, 38), C_GOLD if can_peace else C_BORDER, can_peace, "peace"),
        ]
        bw2 = (pw - 36) // 3
        for i_b, (bl, bbg, bbd, ben, bact) in enumerate(row2):
            br = pygame.Rect(px + 12 + i_b * (bw2 + 6), cmd_y + 36, bw2, 32)
            bhv = br.collidepoint(mx, my)
            pygame.draw.rect(screen, tuple(min(255, v + 16) for v in bbg) if (bhv and ben) else bbg, br, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if (bhv and ben) else bbd, br, 1, border_radius=4)
            bs = fonts["sm"].render(bl, True, C_WHITE if ben else C_GREY)
            screen.blit(bs, bs.get_rect(center=br.center))
            if bhv and ben and m_down:
                if bact == "mobilize":
                    player_war_info[mob_key] = not player_war_info[mob_key]
                    if player_war_info[mob_key] and not player_war_info.get(f"mob_bonus_{mob_key}"):
                        barracks_lvl = sum(b.level for st in getattr(us_c, "states", {}).values() for b in getattr(st, "buildings", []) if b.type == "barracks")
                        _add_wr(us_c, 3000 + barracks_lvl * 1500, is_auto=False, allow_mobilize_overflow=True)
                        player_war_info[f"mob_bonus_{mob_key}"] = True
                elif bact == "recruit":
                    added_r = _add_wr(us_c, 5000, is_auto=False, allow_mobilize_overflow=False)
                    if added_r > 0:
                        us_c.treasury -= 150
                elif bact == "peace":
                    earned_pts = max(int(round(war_score)), len(occ_us) * 20, 25 if ws_them <= 30.0 else 0)
                    earned_pts = min(100, max(15, earned_pts))
                    init_p_terms = set()
                    if leader_us in getattr(them_c, "subjects", set()) and earned_pts >= 25:
                        init_p_terms.add("grant_independence")
                    game_state.pending_peace_conference = {
                        "victor_tag": leader_us,
                        "target_tag": leader_them,
                        "war_score": earned_pts,
                        "occupied_states": list(occ_us),
                        "pair": player_war_pair,
                        "forced": False,
                        "selected_states": set(occ_us),
                        "selected_terms": init_p_terms,
                    }
                    show_war_panel = False
                    pygame.time.wait(180)
                    return
                pygame.time.wait(160)

        # ── BANG ĐÃ CHIẾM & KHUNG 3 CỘT ĐÁY (PHE TA | TRUNG LẬP CỜ NHỎ LÔI KÉO | PHE ĐỊCH) GIỐNG ẢNH #6 ──
        bot_y = cmd_y + 78
        occ_str = ", ".join(game_state.states[s].display_name if s in game_state.states else s for s in occ_us[:3]) if occ_us else "Chưa chiếm bang nào (Đẩy Đột phá đạt 35%)"
        text(screen, fonts, "sm", f"Bang chiếm đóng ({len(occ_us)}): {occ_str[:46]}", px + 14, bot_y, (130, 220, 150) if occ_us else C_GREY)

        tri_y = bot_y + 24
        tri_h = max(86, py + ph - tri_y - 12)
        pygame.draw.rect(screen, (24, 36, 32), (px + 12, tri_y, pw - 24, tri_h), border_radius=5)
        pygame.draw.rect(screen, (62, 78, 72), (px + 12, tri_y, pw - 24, tri_h), 1, border_radius=5)
        c1_w, c2_w, c3_w = 110, pw - 24 - 220, 110
        pygame.draw.line(screen, (52, 68, 62), (px + 12 + c1_w, tri_y + 6), (px + 12 + c1_w, tri_y + tri_h - 6), 1)
        pygame.draw.line(screen, (52, 68, 62), (px + 12 + c1_w + c2_w, tri_y + 6), (px + 12 + c1_w + c2_w, tri_y + tri_h - 6), 1)

        text(screen, fonts, "sm", "Phe Ta", px + 22, tri_y + 6, (110, 215, 140))
        text(screen, fonts, "sm", f"{power_us // 1000}k quân", px + 22, tri_y + 26, C_WHITE)
        text(screen, fonts, "sm", "Trung lập (Click lôi kéo -£150)", px + 18 + c1_w, tri_y + 6, C_GOLD)
        text(screen, fonts, "sm", "Phe Địch", px + 18 + c1_w + c2_w, tri_y + 6, (235, 110, 105))
        text(screen, fonts, "sm", f"{power_them // 1000}k quân", px + 18 + c1_w + c2_w, tri_y + 26, C_WHITE)

        # Hàng cờ nhỏ các nước trung lập có thể lôi kéo nhanh ngay tại đáy!
        neutrals = [
            (t, c) for t, c in game_state.countries.items()
            if t != player_tag and not c.is_colonizable and not c.at_war_with and t not in allies_us and t not in allies_them
        ]
        neutrals.sort(key=lambda it: us_c.relations.get(it[0], 0), reverse=True)
        nx_f = px + 18 + c1_w
        ny_f = tri_y + 28
        for n_i, (n_tag, n_c) in enumerate(neutrals[:12]):
            col_i = n_i % 6
            row_i = n_i // 6
            fr_n = pygame.Rect(nx_f + col_i * 33, ny_f + row_i * 22, 28, 18)
            fl_n = get_flag(n_tag, getattr(n_c, "government", "default"), (28, 18), game_state=game_state)
            if fl_n:
                screen.blit(fl_n, fr_n.topleft)
            else:
                pygame.draw.rect(screen, (95, 95, 95), fr_n)
            nhv = fr_n.collidepoint(mx, my)
            pygame.draw.rect(screen, C_GOLD if nhv else C_BORDER, fr_n, 1)
            if nhv:
                rel_n = us_c.relations.get(n_tag, 0)
                ch_n = max(0, min(100, int(50 + rel_n * 0.5)))
                draw_build_tooltip(screen, fonts, f"Lôi kéo {get_country_display_name(n_tag, n_tag)} ({n_c.army_size//1000}k quân) - Tỷ lệ {ch_n}% (£150)", mx, my)
                if m_down and us_c.treasury >= 150:
                    import random
                    us_c.treasury -= 150
                    if random.randint(1, 100) <= ch_n:
                        if player_is_side_a:
                            player_war_info["allies_a"].add(n_tag)
                        else:
                            player_war_info["allies_b"].add(n_tag)
                        us_c.relations[n_tag] = min(100, rel_n + 15)
                        game_state.needs_map_update = True
                    else:
                        us_c.relations[n_tag] = max(-100, rel_n - 10)
                    pygame.time.wait(180)
                    break
    else:
        # Tab 2: Nhật ký Chiến trận gọn
        by = tab_y + 40
        battles = player_war_info.get("battles", [])
        if not battles:
            text(screen, fonts, "sm", "Chưa có trận đánh nào. Hãy bấm 'Lượt kế »' để chiến tuyến giao tranh.", px + 18, by + 20, C_GREY)
        else:
            for b_info in reversed(battles[-9:]):
                rr = pygame.Rect(px + 12, by, pw - 24, 48)
                pygame.draw.rect(screen, (26, 38, 34), rr, border_radius=4)
                pygame.draw.rect(screen, (56, 72, 66), rr, 1, border_radius=4)
                wt, lt = b_info["winner"], b_info["loser"]
                w_fl = get_flag(wt, size=(24, 16), game_state=game_state)
                if w_fl:
                    screen.blit(w_fl, (rr.x + 8, by + 7))
                sc_disp = b_info["score_change"] if wt == player_tag else -b_info["score_change"]
                text(screen, fonts, "sm", f"{get_country_display_name(wt, wt)[:16]} thắng — {b_info['name'][:22]}", rr.x + 38, by + 6, (115, 220, 145) if wt == player_tag else (235, 115, 110))
                text(screen, fonts, "sm", f"Tổn thất: -{b_info['winner_c']:,} | -{b_info['loser_c']:,}   ({sc_disp:+d}%)", rr.x + 38, by + 26, C_GREY)
                by += 52


def draw_peace_conference_modal(screen, fonts, game_state):
    """Hội nghị Hòa ước dạng thanh bên trái gọn (460px) — CHO PHÉP CLICK TRỰC TIẾP ĐẤT ĐỊCH TRÊN BẢN ĐỒ ĐỂ ĐÒI ĐẤT!"""
    conf = getattr(game_state, "pending_peace_conference", None)
    if not conf:
        return

    from engine.game_state import (
        execute_peace_conference, get_country_owned_states,
        compute_peace_conference_budget_and_costs,
    )
    victor_tag = conf["victor_tag"]
    target_tag = conf["target_tag"]
    c_vic = game_state.countries.get(victor_tag)
    c_def = game_state.countries.get(target_tag)
    if not c_vic or not c_def:
        game_state.pending_peace_conference = None
        return

    sw, sh = screen.get_size()
    pw, ph = 460, sh - 70
    px, py = 0, 70
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    # Chỉ vẽ thanh bên trái (KHÔNG phủ tối bản đồ để người chơi xem và click thẳng lãnh thổ địch trên bản đồ!)
    bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg.fill((20, 30, 27, 250))
    screen.blit(bg, (px, py))
    pygame.draw.line(screen, C_GOLD, (px + pw - 1, py), (px + pw - 1, py + ph), 2)
    pygame.draw.rect(screen, (88, 24, 30), (px, py, pw - 1, 48))
    pygame.draw.line(screen, C_GOLD, (px, py + 48), (px + pw - 1, py + 48), 1)

    t_name = get_country_display_name(target_tag, target_tag)
    hdr = fonts["med"].render(f"HỘI NGHỊ HÒA ƯỚC: {t_name.upper()[:18]}", True, (242, 226, 188))
    screen.blit(hdr, hdr.get_rect(centerx=px + pw // 2, y=py + 6))
    sub_h = fonts["sm"].render("Click trực tiếp đất địch trên BẢN ĐỒ bên phải để chọn!", True, (140, 235, 165))
    screen.blit(sub_h, sub_h.get_rect(centerx=px + pw // 2, y=py + 27))

    base_ws = int(conf.get("war_score", 100))
    occ_set = set(conf.get("occupied_states", []))
    sel_states = conf.setdefault("selected_states", set())
    sel_terms = conf.setdefault("selected_terms", set())

    enemy_states = get_country_owned_states(game_state, target_tag)
    enemy_states.sort(key=lambda s: (0 if s.name in occ_set else 1, s.name))

    pc_budget = compute_peace_conference_budget_and_costs(c_vic, c_def, enemy_states, occ_set, base_ws)
    max_pts = pc_budget["max_pts"]
    _state_cost = pc_budget["state_cost_fn"]
    conf["_state_cost_fn"] = _state_cost

    can_full_annex_prestige = (c_vic.prestige >= 40 or len(enemy_states) <= 2)
    is_fighting_overlord = (victor_tag in getattr(c_def, "subjects", set()))
    peace_terms = [
        ("reparations",   "Bồi thường 50% kho bạc",    15, True, "Nhận 50% kho bạc (+12 UT)"),
        (
            ("grant_independence", "Giành Độc lập!", 25, True, "Thoát khỏi chư hầu (+25 UT)")
            if is_fighting_overlord
            else ("vassal", "Ép làm Chư hầu (+LM)", 55, True, "Chư hầu · giải phóng thuộc địa cũ")
        ),
        ("disarm",        "Giải giáp (-60% quân)",     20, True, "Cắt giảm 60% quân địch"),
        ("regime_change", "Đổi Thể chế theo ta",       25, True, "Đổi chính thể & +35 QH"),
        ("open_market",   "Mở cửa Thị trường",         15, True, "HT Thương mại, +£120"),
        ("full_annex",    "Sáp nhập Toàn bộ",          85, can_full_annex_prestige,
                          "Lấy hết đất địch" if can_full_annex_prestige else "KHÓA: Cần Uy tín >= 40!"),
    ]

    used_pts = 0
    if "full_annex" in sel_terms:
        used_pts += 85
    else:
        for sn in list(sel_states):
            if any(s.name == sn for s in enemy_states):
                used_pts += _state_cost(sn)
            else:
                sel_states.discard(sn)
    for tid, _, tcost, _, _ in peace_terms:
        if tid != "full_annex" and tid in sel_terms:
            used_pts += tcost
    remain_pts = max_pts - used_pts
    conf["_remain_pts"] = remain_pts  # chia sẻ cho click bản đồ!

    # Thanh điểm chiến tranh hiện có (hiện rõ thưởng Uy tín + giá 1 bang!)
    bar_y = py + 54
    pygame.draw.rect(screen, (26, 38, 34), (px + 12, bar_y, pw - 24, 30), border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, (px + 12, bar_y, pw - 24, 30), 1, border_radius=4)
    rem_col = (110, 225, 145) if remain_pts >= 0 else C_RED
    b_txt = f"Điểm: {used_pts}/{max_pts}đ (Còn {remain_pts}đ) | Giá bang: {pc_budget['occ_cost']}/{pc_budget['unocc_cost']}đ"
    text(screen, fonts, "sm", b_txt, px + 18, bar_y + 6, rem_col)

    # 1. Danh sách Bang địch có phân trang + nút Chọn tất cả bang chiếm đóng!
    st_y = bar_y + 38
    st_box_h = 204
    pygame.draw.rect(screen, (17, 26, 23), (px + 12, st_y, pw - 24, st_box_h), border_radius=5)
    pygame.draw.rect(screen, (56, 72, 66), (px + 12, st_y, pw - 24, st_box_h), 1, border_radius=5)
    pygame.draw.rect(screen, (62, 24, 30), (px + 13, st_y + 1, pw - 26, 24), border_radius=4)
    text(screen, fonts, "sm", f"ĐẤT ĐÒI SÁP NHẬP ({len(sel_states)}/{len(enemy_states)} bang)", px + 20, st_y + 4, C_GOLD)

    # Nút chọn nhanh + phân trang bang khi đánh nước lớn (như Nga 61 bang!)
    per_page = 8
    total_pg = max(1, (len(enemy_states) + per_page - 1) // per_page)
    cur_pg = max(0, min(total_pg - 1, int(conf.get("_st_page", 0))))
    conf["_st_page"] = cur_pg

    q_occ_r = pygame.Rect(px + pw - 196, st_y + 3, 108, 20)
    qhv = q_occ_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (48, 96, 62) if qhv else (32, 68, 46), q_occ_r, border_radius=3)
    qs = fonts["sm"].render("Chọn tối đa »", True, C_WHITE)
    screen.blit(qs, qs.get_rect(center=q_occ_r.center))
    if qhv and m_down and "full_annex" not in sel_terms:
        rem_tmp = remain_pts
        for st_auto in enemy_states:
            if st_auto.name in sel_states:
                continue
            sc_a = _state_cost(st_auto.name)
            if rem_tmp >= sc_a:
                sel_states.add(st_auto.name)
                rem_tmp -= sc_a
        pygame.time.wait(150)

    if total_pg > 1:
        prev_r = pygame.Rect(px + pw - 84, st_y + 3, 24, 20)
        next_r = pygame.Rect(px + pw - 38, st_y + 3, 24, 20)
        pygame.draw.rect(screen, (42, 58, 52), prev_r, border_radius=3)
        pygame.draw.rect(screen, (42, 58, 52), next_r, border_radius=3)
        screen.blit(fonts["sm"].render("<", True, C_GOLD), (prev_r.x + 8, prev_r.y + 1))
        screen.blit(fonts["sm"].render(">", True, C_GOLD), (next_r.x + 8, next_r.y + 1))
        pg_s = fonts["sm"].render(f"{cur_pg+1}/{total_pg}", True, C_WHITE)
        screen.blit(pg_s, (prev_r.right + 2, st_y + 3))
        if prev_r.collidepoint(mx, my) and m_down:
            conf["_st_page"] = (cur_pg - 1) % total_pg
            pygame.time.wait(140)
        elif next_r.collidepoint(mx, my) and m_down:
            conf["_st_page"] = (cur_pg + 1) % total_pg
            pygame.time.wait(140)

    sy = st_y + 30
    st_cw = (pw - 44) // 2
    page_states = enemy_states[cur_pg * per_page:(cur_pg + 1) * per_page]
    for idx_s, st in enumerate(page_states):
        sr = pygame.Rect(px + 18 + (idx_s % 2) * (st_cw + 8), sy + (idx_s // 2) * 31, st_cw, 27)
        is_occ = st.name in occ_set
        scost = _state_cost(st.name)
        is_sel = (st.name in sel_states) or ("full_annex" in sel_terms)
        shv = sr.collidepoint(mx, my)
        can_tog = is_sel or (remain_pts >= scost and "full_annex" not in sel_terms)
        sbg = (36, 86, 54) if is_sel else ((36, 52, 46) if (shv and can_tog) else (25, 36, 33))
        pygame.draw.rect(screen, sbg, sr, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if is_sel else (56, 72, 66), sr, 1, border_radius=4)
        st_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
        prefix = "[x] " if is_sel else ("* " if is_occ else "")
        text(screen, fonts, "sm", f"{prefix}{st_disp[:14]}", sr.x + 6, sr.y + 5, C_WHITE if can_tog else C_GREY)
        cs_st = fonts["sm"].render(f"{scost}đ", True, C_GOLD if can_tog else C_RED)
        screen.blit(cs_st, (sr.right - cs_st.get_width() - 6, sr.y + 5))
        if shv and m_down and "full_annex" not in sel_terms:
            if st.name in sel_states:
                sel_states.discard(st.name)
                pygame.time.wait(140)
            elif remain_pts >= scost:
                sel_states.add(st.name)
                pygame.time.wait(140)

    # 2. 6 Điều khoản chiến lược (lưới 2x3 gọn gàng)
    tm_y = st_y + st_box_h + 10
    text(screen, fonts, "sm", "ĐIỀU KHOẢN CHIẾN LƯỢC (CHỌN KẾT HỢP)", px + 14, tm_y, C_GOLD)
    tm_y += 20
    tw_m = (pw - 32) // 2
    th_m = 56
    for ti_p, (tid, tlbl, tcost, tok, tdesc) in enumerate(peace_terms):
        tr = pygame.Rect(px + 12 + (ti_p % 2) * (tw_m + 8), tm_y + (ti_p // 2) * (th_m + 6), tw_m, th_m)
        is_sel = tid in sel_terms
        thv = tr.collidepoint(mx, my)
        eff_rem = remain_pts + (sum(_state_cost(sn) for sn in sel_states) if tid == "full_annex" else 0)
        can_pick = tok and (is_sel or eff_rem >= tcost)
        tbg = (82, 42, 46) if (is_sel and tid == "full_annex") else ((36, 82, 54) if is_sel else ((36, 52, 46) if (thv and can_pick) else (25, 36, 33)))
        pygame.draw.rect(screen, tbg, tr, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if is_sel else ((140, 60, 60) if not tok else (56, 72, 66)), tr, 1, border_radius=4)
        text(screen, fonts, "sm", tlbl[:20], tr.x + 7, tr.y + 6, C_WHITE if can_pick else C_GREY)
        cs_t = fonts["sm"].render(f"{tcost}đ", True, C_GOLD if can_pick else C_RED)
        screen.blit(cs_t, (tr.right - cs_t.get_width() - 6, tr.y + 6))
        text(screen, fonts, "sm", tdesc[:26], tr.x + 7, tr.y + 30, (165, 195, 178) if tok else (235, 115, 110))
        if thv and can_pick and m_down:
            if is_sel:
                sel_terms.discard(tid)
            else:
                if tid == "full_annex":
                    sel_states.clear()
                    sel_terms.discard("vassal")
                elif tid == "vassal":
                    sel_terms.discard("full_annex")
                sel_terms.add(tid)
            pygame.time.wait(150)

    # 3. Hàng nút xác nhận đáy
    bot_y = py + ph - 88
    ok_r = pygame.Rect(px + 12, bot_y, pw - 24, 38)
    can_sign = (remain_pts >= 0) and (len(sel_states) > 0 or len(sel_terms) > 0)
    ohv = ok_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (44, 108, 66) if (can_sign and ohv) else ((32, 78, 48) if can_sign else (42, 42, 42)), ok_r, border_radius=5)
    pygame.draw.rect(screen, C_GOLD if can_sign else C_BORDER, ok_r, 1, border_radius=5)
    os1 = fonts["med"].render("Ký Hòa ước & Thực thi »", True, C_WHITE if can_sign else C_GREY)
    screen.blit(os1, os1.get_rect(center=ok_r.center))

    b2_y = bot_y + 44
    b2_w = (pw - 32) // 2 if not conf.get("forced", False) else (pw - 24)
    wp_r = pygame.Rect(px + 12, b2_y, b2_w, 32)
    whv = wp_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (52, 72, 96) if whv else (36, 52, 72), wp_r, border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, wp_r, 1, border_radius=4)
    ws1 = fonts["sm"].render("Hòa bình Trắng", True, C_WHITE)
    screen.blit(ws1, ws1.get_rect(center=wp_r.center))

    if not conf.get("forced", False):
        back_r = pygame.Rect(px + 20 + b2_w, b2_y, b2_w, 32)
        bhv = back_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (112, 42, 42) if bhv else (78, 32, 32), back_r, border_radius=4)
        pygame.draw.rect(screen, C_GOLD_DIM, back_r, 1, border_radius=4)
        bs1 = fonts["sm"].render("Đóng (Đánh tiếp)", True, C_WHITE)
        screen.blit(bs1, bs1.get_rect(center=back_r.center))
        if bhv and m_down:
            game_state.pending_peace_conference = None
            pygame.time.wait(160)
            return

    if ohv and can_sign and m_down:
        summary = execute_peace_conference(game_state, victor_tag, target_tag, sel_states, sel_terms, pair=conf.get("pair"))
        game_state.pending_peace_conference = None
        game_state.last_event = {
            "title": "HÒA ƯỚC ĐÃ ĐƯỢC KÝ KẾT!",
            "desc": f"Hội nghị Hòa ước với {t_name} đã hoàn tất!\n\nCác điều khoản được thực thi:\n- " + "\n- ".join(summary),
            "effect_text": "Chiến tranh kết thúc!",
        }
        pygame.time.wait(200)
    elif whv and m_down:
        execute_peace_conference(game_state, victor_tag, target_tag, set(), set(), pair=conf.get("pair"))
        game_state.pending_peace_conference = None
        game_state.last_event = {
            "title": "HÒA BÌNH TRẮNG!",
            "desc": f"Ta và {t_name} đã đồng ý đình chiến không điều kiện.",
            "effect_text": "Đình chiến",
        }
        pygame.time.wait(200)


def draw_colonize_panel(screen, fonts, game_state):
    """Bảng bên trái Khai phá Đất hoang (Wasteland / Decentralized Colonization) theo Luật & Điều kiện."""
    global _colonize_state, show_politics_panel
    st = _colonize_state
    player = game_state.player_country
    if not st or not player:
        return

    from engine.colonization import is_colonizable_state, check_colonization_requirements, start_colonization
    if not is_colonizable_state(st, game_state):
        _colonize_state = None
        return

    sw, sh = screen.get_size()
    pw, ph = 460, sh - 70
    px, py = 0, 70
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg.fill((20, 30, 27, 250))
    screen.blit(bg, (px, py))
    pygame.draw.line(screen, C_GOLD, (px + pw - 1, py), (px + pw - 1, py + ph), 2)
    pygame.draw.rect(screen, (84, 24, 32), (px, py, pw - 1, 52))
    pygame.draw.line(screen, C_GOLD, (px, py + 52), (px + pw - 1, py + 52), 1)

    st_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
    ts = fonts["title"].render(f"KHAI PHÁ: {st_disp.upper()[:18]}", True, (242, 226, 188))
    screen.blit(ts, ts.get_rect(centerx=px + pw // 2 - 12, y=py + 8))
    own_lbl = get_country_display_name(st.owner, st.owner) if st.owner else "Đất vô chủ"
    ss = fonts["sm"].render(f"Vùng đất hoang / Bộ lạc bản địa ({own_lbl})", True, (210, 198, 175))
    screen.blit(ss, ss.get_rect(centerx=px + pw // 2 - 12, y=py + 32))

    # Nút đóng
    cl_r = pygame.Rect(px + pw - 36, py + 11, 28, 28)
    cl_h = cl_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (165, 45, 45) if cl_h else (105, 32, 32), cl_r, border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, cl_r, 1, border_radius=4)
    xs = fonts["med"].render("X", True, C_WHITE)
    screen.blit(xs, xs.get_rect(center=cl_r.center))
    if cl_h and m_down:
        _colonize_state = None
        pygame.time.wait(180)
        return

    req = check_colonization_requirements(player, st, game_state)
    y = py + 66

    # Thông tin vùng đất
    pygame.draw.rect(screen, (25, 37, 33), (px + 14, y, pw - 28, 72), border_radius=5)
    pygame.draw.rect(screen, (58, 74, 68), (px + 14, y, pw - 28, 72), 1, border_radius=5)
    text(screen, fonts, "sm", f"Tên bang: {st_disp}   |   Số tỉnh: {len(getattr(st, 'provinces', []))}", px + 24, y + 10, C_WHITE)
    text(screen, fonts, "sm", f"Dân số bản địa: {getattr(st, 'population', 0.2):.2f}M   |   Thời gian khai phá: {req['turns']} lượt", px + 24, y + 30, C_GOLD_DIM)
    text(screen, fonts, "sm", f"Chi phí: £{req['init_cost']} khởi động + £{req['turn_cost']}/lượt", px + 24, y + 50, (165, 220, 180))
    y += 86

    # Danh sách Điều kiện Khai phá
    text(screen, fonts, "med", "ĐIỀU KIỆN KHAI PHÁ ĐẤT HOANG", px + 16, y, C_GOLD)
    y += 26
    for ok, msg in req["checks"]:
        cr = pygame.Rect(px + 14, y, pw - 28, 34)
        pygame.draw.rect(screen, (24, 46, 34) if ok else (48, 28, 28), cr, border_radius=4)
        pygame.draw.rect(screen, C_GREEN if ok else C_RED, cr, 1, border_radius=4)
        prefix = "[ĐẠT] " if ok else "[THIẾU] "
        text(screen, fonts, "sm", prefix + msg[:52], cr.x + 10, cr.y + 8, (130, 235, 160) if ok else (240, 130, 125))
        y += 40

    y += 8
    colonies = getattr(player, "active_colonies", {})
    if st.name in colonies:
        ci = colonies[st.name]
        pct = min(1.0, ci.get("progress", 0) / max(1, ci.get("needed", 5)))
        pygame.draw.rect(screen, (24, 40, 34), (px + 14, y, pw - 28, 66), border_radius=5)
        pygame.draw.rect(screen, C_GOLD, (px + 14, y, pw - 28, 66), 1, border_radius=5)
        text(screen, fonts, "med", f"ĐANG TRIỂN KHAI KHAI PHÁ ({ci['progress']}/{ci['needed']} lượt)", px + 24, y + 10, C_GOLD)
        pygame.draw.rect(screen, (36, 44, 40), (px + 24, y + 40, pw - 48, 14), border_radius=4)
        if pct > 0:
            pygame.draw.rect(screen, C_GREEN, (px + 24, y + 40, int((pw - 48) * pct), 14), border_radius=4)
        y += 78
    else:
        btn_r = pygame.Rect(px + 14, y, pw - 28, 40)
        bhv = btn_r.collidepoint(mx, my)
        can_s = req["can_start"]
        pygame.draw.rect(screen, (44, 108, 66) if (can_s and bhv) else ((32, 78, 48) if can_s else (42, 42, 42)), btn_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD if can_s else C_BORDER, btn_r, 1, border_radius=5)
        bs = fonts["med"].render(f"Bắt đầu Khai phá Vùng đất này (-£{req['init_cost']})", True, C_WHITE if can_s else C_GREY)
        screen.blit(bs, bs.get_rect(center=btn_r.center))
        if bhv and can_s and m_down:
            start_colonization(player, st, game_state)
            pygame.time.wait(180)
        y += 50

        if not req["law_ok"]:
            pol_r = pygame.Rect(px + 14, y, pw - 28, 34)
            phv = pol_r.collidepoint(mx, my)
            pygame.draw.rect(screen, (78, 52, 28) if phv else (56, 38, 22), pol_r, border_radius=4)
            pygame.draw.rect(screen, C_GOLD, pol_r, 1, border_radius=4)
            ps = fonts["sm"].render("Mở bảng Chính trị để ban hành Luật Thuộc địa »", True, C_GOLD)
            screen.blit(ps, ps.get_rect(center=pol_r.center))
            if phv and m_down:
                _colonize_state = None
                show_politics_panel = True
                pygame.time.wait(160)
                return
            y += 44

    # Danh sách tất cả vùng đất ta đang khai phá
    if colonies:
        y += 12
        text(screen, fonts, "sm", f"CÁC CHIẾN DỊCH KHAI PHÁ ĐANG CHẠY ({len(colonies)}):", px + 16, y, C_GOLD_DIM)
        y += 22
        for sn, ci in list(colonies.items())[:5]:
            text(screen, fonts, "sm", f"• {ci.get('display_name', sn)}: {ci['progress']}/{ci['needed']} lượt (-£{ci['turn_cost']}/lượt)", px + 22, y, C_WHITE)
            y += 20


def get_state_hover_outline(original_map, state, owner_filter=None, fill_rgba=(255, 240, 175, 38), edge_rgba=(255, 228, 120, 235)):
    """Tạo và cache viền sáng (glow border) xung quanh đúng phần lãnh thổ của `owner_filter` trong bang `state`!
    Tránh lỗi viền vàng trùm sang nước khác khi bang bị chia (như Laos: Siam/Luang Prabang/Champassak, hay Malaya)!
    """
    if state is None:
        return None
    cache_key = (state.name, owner_filter, fill_rgba, edge_rgba)
    if cache_key in _state_outline_cache:
        return _state_outline_cache[cache_key]

    global _cached_u32_map
    if _cached_u32_map is None:
        arr = pygame.surfarray.array3d(original_map).transpose(1, 0, 2)
        _cached_u32_map = (arr[:, :, 0].astype(np.uint32) << 16) | (arr[:, :, 1].astype(np.uint32) << 8) | arr[:, :, 2].astype(np.uint32)

    prov_keys = []
    for p in getattr(state, "provinces", []):
        if owner_filter is not None and getattr(p, "owner", None) != owner_filter:
            continue
        r, g, b = p.color[:3]
        prov_keys.append((int(r) << 16) | (int(g) << 8) | int(b))
    if not prov_keys:
        _state_outline_cache[cache_key] = None
        return None

    mask = np.isin(_cached_u32_map, np.array(prov_keys, dtype=np.uint32))
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        _state_outline_cache[cache_key] = None
        return None

    pad = 2
    h_map, w_map = mask.shape
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(w_map, int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(h_map, int(ys.max()) + pad + 1)
    sub = mask[y0:y1, x0:x1]

    edge = np.zeros_like(sub, dtype=bool)
    edge[1:, :] |= sub[1:, :] & (~sub[:-1, :])
    edge[:-1, :] |= sub[:-1, :] & (~sub[1:, :])
    edge[:, 1:] |= sub[:, 1:] & (~sub[:, :-1])
    edge[:, :-1] |= sub[:, :-1] & (~sub[:, 1:])
    edge2 = edge.copy()
    edge2[1:, :] |= edge[:-1, :]
    edge2[:-1, :] |= edge[1:, :]
    edge2[:, 1:] |= edge[:, :-1]
    edge2[:, :-1] |= edge[:, 1:]

    bh, bw = sub.shape
    rgba = np.zeros((bh, bw, 4), dtype=np.uint8)
    rgba[sub] = fill_rgba
    rgba[edge2] = edge_rgba

    surf = pygame.image.frombuffer(rgba.tobytes(), (bw, bh), "RGBA").convert_alpha()
    res = (surf, (x0, y0))
    if len(_state_outline_cache) > 96:
        _state_outline_cache.clear()
    _state_outline_cache[cache_key] = res
    return res


def draw_state_inspector(screen, fonts, game_state):
    """Bảng Thông tin Tỉnh / Bang khi bấm chuột trái trên bản đồ (hỗ trợ ĐÚNG từng phần sở hữu của Bang bị chia như Malaya/Laos!):
    Cho phép Lập Quốc gia Chư hầu ngay cả khi bạn chỉ sở hữu 1 phần bang!
    """
    global _inspected_state, show_build_panel, _selected_build_state, _profile_tag, _profile_tab
    raw_insp: Any = _inspected_state
    if not raw_insp:
        return
    if isinstance(raw_insp, tuple) and len(raw_insp) >= 2:
        st, clicked_owner = raw_insp[0], raw_insp[1]
    else:
        st, clicked_owner = raw_insp, getattr(raw_insp, "owner", None)
    if not st:
        return

    owner_tag = clicked_owner or getattr(st, "owner", None)
    owner_c = game_state.countries.get(owner_tag) if owner_tag else None
    player = game_state.player_country
    is_mine = (owner_tag == game_state.player_tag)
    my_prov_cnt = sum(1 for p in getattr(st, "provinces", []) if getattr(p, "owner", None) == owner_tag)
    tot_prov_cnt = len(getattr(st, "provinces", []))
    is_split_st = (my_prov_cnt < tot_prov_cnt)

    sw, sh = screen.get_size()
    pw, ph = 460, sh - 70
    px, py = 0, 70
    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg.fill((20, 30, 27, 250))
    screen.blit(bg, (px, py))
    pygame.draw.line(screen, C_GOLD, (px + pw - 1, py), (px + pw - 1, py + ph), 2)
    pygame.draw.rect(screen, (84, 24, 32), (px, py, pw - 1, 52))
    pygame.draw.line(screen, C_GOLD, (px, py + 52), (px + pw - 1, py + 52), 1)

    st_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
    ts = fonts["title"].render(f"BANG: {st_disp.upper()[:20]}", True, (242, 226, 188))
    screen.blit(ts, ts.get_rect(centerx=px + pw // 2 - 12, y=py + 6))
    own_name = get_country_display_name(owner_tag, owner_tag) if owner_tag else "Vô chủ"
    split_lbl = f" ({my_prov_cnt}/{tot_prov_cnt} tỉnh)" if is_split_st else f" ({tot_prov_cnt} tỉnh)"
    sub_s = fonts["sm"].render(f"Chủ quyền: {own_name}{split_lbl}", True, (215, 204, 182))
    screen.blit(sub_s, sub_s.get_rect(centerx=px + pw // 2 - 12, y=py + 32))

    # Nút đóng
    cl_r = pygame.Rect(px + pw - 36, py + 11, 28, 28)
    cl_h = cl_r.collidepoint(mx, my)
    pygame.draw.rect(screen, (165, 45, 45) if cl_h else (105, 32, 32), cl_r, border_radius=4)
    pygame.draw.rect(screen, C_GOLD_DIM, cl_r, 1, border_radius=4)
    xs = fonts["med"].render("X", True, C_WHITE)
    screen.blit(xs, xs.get_rect(center=cl_r.center))
    if cl_h and m_down:
        _inspected_state = None
        pygame.time.wait(170)
        return

    y = py + 62
    # 1. Quốc kỳ chủ quyền + 3 chỉ số chính: Dân số | Hạnh phúc | Công trình
    fl_r = pygame.Rect(px + 14, y, 76, 50)
    if owner_tag:
        draw_flag_or_tag(screen, fonts, owner_tag, fl_r, game_state=game_state, mode=getattr(owner_c, "government", "default") if owner_c else "default")
    pygame.draw.rect(screen, C_GOLD, fl_r, 1, border_radius=3)

    hap = float(getattr(st, "happiness", 72.0))
    hap_col = (105, 225, 145) if hap >= 65 else ((235, 195, 80) if hap >= 45 else C_RED)
    tot_b = sum(b.level for b in getattr(st, "buildings", []))
    sx_i = fl_r.right + 12
    text(screen, fonts, "med", f"Dân số: {getattr(st, 'population', 0.0):.2f}M", sx_i, y + 2, C_WHITE)
    text(screen, fonts, "sm", f"Hạnh phúc: {hap:.0f}%   |   Công trình: {tot_b}", sx_i, y + 26, hap_col)
    # Thanh Hạnh phúc
    hb_w = pw - sx_i - 16
    pygame.draw.rect(screen, (34, 38, 40), (sx_i, y + 44, hb_w, 8), border_radius=3)
    pygame.draw.rect(screen, hap_col, (sx_i, y + 44, int(hb_w * max(0.0, min(1.0, hap / 100.0))), 8), border_radius=3)

    y += 64

    # 2. TRẠNG THÁI CORE & ĐỒNG HÓA (ASSIMILATION)
    core_set = getattr(st, "core_owners", None)
    if not isinstance(core_set, set):
        core_set = {owner_tag} if owner_tag else set()
        st.core_owners = core_set
    is_core = bool(owner_tag and owner_tag in core_set)
    is_assim = bool(getattr(st, "assimilating", False))
    assim_p = int(getattr(st, "assimilation_progress", 100 if is_core else 0))

    core_h = 84 if (is_mine and not is_core) else 52
    pygame.draw.rect(screen, (22, 42, 32) if is_core else (46, 30, 26), (px + 14, y, pw - 28, core_h), border_radius=5)
    pygame.draw.rect(screen, C_GREEN if is_core else C_GOLD, (px + 14, y, pw - 28, core_h), 1, border_radius=5)
    if is_core:
        text(screen, fonts, "med", "LÃNH THỔ LÕI (CORE)", px + 24, y + 6, (115, 230, 150))
        text(screen, fonts, "sm", "Dân cư trung thành · Hiệu quả thu thuế 100% · Ổn định cao", px + 24, y + 28, (185, 215, 195))
    else:
        text(screen, fonts, "med", "ĐẤT CHIẾM ĐÓNG (CHƯA ĐỒNG HÓA · NON-CORE)", px + 24, y + 6, (240, 175, 95))
        if is_mine:
            if is_assim:
                text(screen, fonts, "sm", f"Đang đồng hóa hành chính & văn hóa: {assim_p}% (+18%/lượt, -£20/th)", px + 24, y + 30, C_GOLD)
                pygame.draw.rect(screen, (32, 36, 38), (px + 24, y + 54, pw - 48, 14), border_radius=4)
                if assim_p > 0:
                    pygame.draw.rect(screen, (75, 195, 125), (px + 24, y + 54, int((pw - 48) * (assim_p / 100.0)), 14), border_radius=4)
            else:
                text(screen, fonts, "sm", "Chưa phải lãnh thổ lõi: Hạnh phúc thấp, cần đồng hóa thành Core!", px + 24, y + 28, (225, 175, 160))
                ab_r = pygame.Rect(px + 24, y + 48, pw - 48, 28)
                can_as = bool(player and player.treasury >= 120)
                ahv = ab_r.collidepoint(mx, my)
                pygame.draw.rect(screen, (42, 98, 62) if (can_as and ahv) else ((30, 74, 48) if can_as else (42, 40, 40)), ab_r, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if can_as else C_BORDER, ab_r, 1, border_radius=4)
                as_s = fonts["sm"].render("Bắt đầu Đồng hóa thành Core (-£120, ~6 lượt)", True, C_WHITE if can_as else C_GREY)
                screen.blit(as_s, as_s.get_rect(center=ab_r.center))
                if ahv and can_as and m_down:
                    player.treasury -= 120
                    st.assimilating = True
                    st.assimilation_progress = max(5, getattr(st, "assimilation_progress", 0))
                    pygame.time.wait(170)
        else:
            text(screen, fonts, "sm", "Vùng đất chiếm đóng chưa được nước chủ quản đồng hóa.", px + 24, y + 28, C_GREY)

    y += core_h + 10

    # 3. Cơ cấu Dân cư trong Bang (3x2)
    text(screen, fonts, "sm", "CƠ CẤU DÂN CƯ TRONG BANG", px + 16, y, C_GOLD)
    y += 20
    POP_INFO = [
        ("farmers", "Nông Dân", (105, 205, 115)), ("laborers", "Công Nhân", (105, 165, 225)),
        ("machinists", "Thợ Máy", (220, 185, 95)), ("aristocrats", "Quý Tộc", (200, 120, 215)),
        ("clergymen", "Giáo Sĩ", (238, 205, 115)), ("bureaucrats", "Quan Chức", (115, 210, 230)),
    ]
    st_pop = max(0.01, getattr(st, "population", 0.1))
    own_pop = max(0.01, getattr(owner_c, "population", st_pop) if owner_c else st_pop)
    share = min(1.0, st_pop / own_pop)
    pops_map = {p.type: p.size for p in getattr(owner_c, "pops", [])} if owner_c else {}
    cw_p = (pw - 36) // 2
    for pi, (pk, pn, pcol) in enumerate(POP_INFO):
        px_p = px + 14 + (pi % 2) * (cw_p + 8)
        py_p = y + (pi // 2) * 32
        sz = int(pops_map.get(pk, 0) * share)
        sz_s = f"{sz/1e6:.2f}M" if sz >= 1e6 else (f"{sz/1e3:.0f}k" if sz >= 1e3 else str(sz))
        pygame.draw.rect(screen, (25, 37, 33), (px_p, py_p, cw_p, 27), border_radius=4)
        pygame.draw.rect(screen, (50, 66, 60), (px_p, py_p, cw_p, 27), 1, border_radius=4)
        pygame.draw.rect(screen, pcol, (px_p + 1, py_p + 1, 3, 25))
        text(screen, fonts, "sm", pn, px_p + 10, py_p + 5, C_WHITE)
        vs = fonts["sm"].render(sz_s, True, C_GOLD_DIM)
        screen.blit(vs, (px_p + cw_p - vs.get_width() - 8, py_p + 5))

    y += 3 * 32 + 10

    # 4. Danh sách Công trình đã xây trong Bang
    text(screen, fonts, "sm", f"CÔNG TRÌNH ĐÃ XÂY TRONG BANG ({tot_b})", px + 16, y, C_GOLD)
    y += 20
    from engine.law_effects import AOH3_BUILDINGS
    b_name_map = {b["btype"]: b["name"] for b in AOH3_BUILDINGS}
    b_list = getattr(st, "buildings", [])
    box_h = max(90, py + ph - y - 58)
    pygame.draw.rect(screen, (16, 24, 22), (px + 14, y, pw - 28, box_h), border_radius=5)
    pygame.draw.rect(screen, (56, 72, 66), (px + 14, y, pw - 28, box_h), 1, border_radius=5)
    if not b_list:
        text(screen, fonts, "sm", "Chưa có công trình nào được xây trong bang này.", px + 24, y + 14, C_GREY)
    else:
        by_i = y + 8
        for b in b_list[:max(1, (box_h - 14) // 24)]:
            bn = b_name_map.get(b.type, b.type)
            text(screen, fonts, "sm", f"• {bn}", px + 24, by_i, C_WHITE)
            ls = fonts["sm"].render(f"Cấp {b.level}", True, C_GOLD)
            screen.blit(ls, (px + pw - 26 - ls.get_width(), by_i))
            by_i += 24

    # 5. Nút hành động nhanh ở đáy (Xây dựng + Lập Quốc gia Chư hầu + Khai phá phần đất hoang còn lại nếu có!)
    from engine.colonization import get_colonizable_provinces_in_state
    uncol_left = get_colonizable_provinces_in_state(st, game_state)
    if uncol_left:
        col_r = pygame.Rect(px + 14, py + ph - 88, pw - 28, 34)
        chv_c = col_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (112, 76, 28) if chv_c else (84, 58, 22), col_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD, col_r, 1, border_radius=5)
        sc_c = fonts["sm"].render(f"Khai phá {len(uncol_left)} tỉnh đất hoang còn lại trong Bang này »", True, C_GOLD)
        screen.blit(sc_c, sc_c.get_rect(center=col_r.center))
        if chv_c and m_down:
            import game_ui as _g_c
            _g_c._colonize_state = st
            _inspected_state = None
            pygame.time.wait(170)
            return

    if is_mine:
        bw_a = (pw - 36) // 2
        act_r = pygame.Rect(px + 14, py + ph - 46, bw_a, 36)
        rel_r = pygame.Rect(px + 22 + bw_a, py + ph - 46, bw_a, 36)
        ahv2 = act_r.collidepoint(mx, my)
        rhv2 = rel_r.collidepoint(mx, my)

        pygame.draw.rect(screen, (44, 102, 62) if ahv2 else (32, 74, 46), act_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD, act_r, 1, border_radius=5)
        s_a = fonts["sm"].render("Xây dựng tại Bang này »", True, C_WHITE)
        screen.blit(s_a, s_a.get_rect(center=act_r.center))

        pygame.draw.rect(screen, (88, 56, 106) if rhv2 else (64, 40, 82), rel_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD, rel_r, 1, border_radius=5)
        s_r = fonts["sm"].render("Lập Quốc gia Chư hầu »", True, C_WHITE)
        screen.blit(s_r, s_r.get_rect(center=rel_r.center))

        if ahv2 and m_down:
            _selected_build_state = st
            _inspected_state = None
            show_build_panel = True
            pygame.time.wait(170)
        elif rhv2 and m_down:
            p_name, p_ftag, p_revive, p_all_hl = draw_puppet_creator_modal(screen, fonts, st, game_state)
            if p_name:
                from engine.game_state import release_puppet_from_state
                ok_p, msg_p = release_puppet_from_state(
                    game_state, game_state.player_tag, st, p_name,
                    flag_tag=p_ftag, revive_tag=p_revive, release_all_homeland=p_all_hl
                )
                _inspected_state = None
                game_state.last_event = {
                    "title": "THIẾT LẬP QUỐC GIA MỚI!" if ok_p else "KHÔNG THỂ THIẾT LẬP",
                    "desc": msg_p,
                    "effect_text": "Chư hầu & Liên minh mới" if ok_p else "Đóng",
                }
            pygame.time.wait(180)
    elif owner_tag and owner_tag in game_state.countries:
        act_r = pygame.Rect(px + 14, py + ph - 46, pw - 28, 36)
        ahv2 = act_r.collidepoint(mx, my)
        pygame.draw.rect(screen, (52, 82, 112) if ahv2 else (34, 58, 84), act_r, border_radius=5)
        pygame.draw.rect(screen, C_GOLD, act_r, 1, border_radius=5)
        s_a = fonts["med"].render(f"Mở Hồ sơ & Ngoại giao {own_name[:18]} »", True, C_WHITE)
        screen.blit(s_a, s_a.get_rect(center=act_r.center))
        if ahv2 and m_down:
            _inspected_state = None
            _profile_tag = owner_tag
            _profile_tab = "diplomacy"
            pygame.time.wait(170)

_event_dim_cache = {}
_event_shadow_cache = {}
_event_wrap_cache = {}


def draw_event_popup(screen, fonts, game_state):
    """Vẽ hộp thoại sự kiện chuẩn giấy cổ Victoria (đã cache overlay/shadow/text-wrap chạy 60FPS không lag!)."""
    ev = game_state.last_event
    if not ev:
        return

    sw, sh = screen.get_size()
    panel_w = min(540, sw - 40)
    panel_h = min(585, sh - 40)
    panel_x = (sw - panel_w) // 2
    panel_y = (sh - panel_h) // 2

    # Cache overlay & shadow (không tạo Surface SRCALPHA mới mỗi frame nữa!)
    ov_k = (sw, sh)
    overlay = _event_dim_cache.get(ov_k)
    if overlay is None:
        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        _event_dim_cache[ov_k] = overlay
    screen.blit(overlay, (0, 0))

    sh_k = (panel_w, panel_h)
    shadow = _event_shadow_cache.get(sh_k)
    if shadow is None:
        shadow = pygame.Surface((panel_w + 16, panel_h + 16), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 110), (0, 0, panel_w + 16, panel_h + 16), border_radius=10)
        _event_shadow_cache[sh_k] = shadow
    screen.blit(shadow, (panel_x - 8, panel_y - 4))

    # Nền cuộn giấy cổ chuẩn Victoria II (event_country_background.png, đã cache)
    bg_img = _load_vic2_tex(os.path.join("panels", "event_country_background.png"), size=(panel_w, panel_h), alpha=True)
    if bg_img is None:
        bg_img = _load_vic2_tex("event_country_background.png", size=(panel_w, panel_h), alpha=True, folder="hud")
    has_bg = False
    if bg_img is not None:
        pygame.draw.rect(screen, (214, 206, 185), (panel_x + 10, panel_y + 10, panel_w - 20, panel_h - 20), border_radius=4)
        screen.blit(bg_img, (panel_x, panel_y))
        has_bg = True

    if not has_bg:
        panel(screen, panel_x, panel_y, panel_w, panel_h, 255)
        pygame.draw.rect(screen, C_GOLD, (panel_x, panel_y, panel_w, panel_h), 2, border_radius=4)

    title_color = (28, 18, 10) if has_bg else C_GOLD
    line_color = (120, 98, 72) if has_bg else C_GOLD_DIM
    text_color = (34, 26, 18) if has_bg else C_WHITE

    # 1. Tiêu đề sự kiện + Ngày tháng kiểu Victoria II
    title_str = ev.get("title", "SỰ KIỆN QUỐC GIA")
    title_s = fonts["title"].render(title_str, True, title_color)
    if title_s.get_width() > panel_w - 60:
        title_s = fonts["med"].render(title_str, True, title_color)
    screen.blit(title_s, title_s.get_rect(centerx=panel_x + panel_w // 2, y=panel_y + 20))

    cur_m = MONTH_FULL[(getattr(game_state, "month", 1) - 1) % 12]
    cur_y = getattr(game_state, "year", 1836)
    date_s = fonts["sm"].render(f"{cur_m}, {cur_y}", True, (75, 58, 40) if has_bg else C_GREY)
    screen.blit(date_s, (panel_x + panel_w - date_s.get_width() - 34, panel_y + 52))
    pygame.draw.line(screen, line_color, (panel_x + 30, panel_y + 72), (panel_x + panel_w - 30, panel_y + 72), 1)

    # 2. Tranh minh họa sự kiện Victoria II (khung viền gỗ cổ điển)
    pic_w = panel_w - 76
    pic_h = 166
    pic_x = panel_x + (panel_w - pic_w) // 2
    pic_y = panel_y + 80
    ev_pic = _pick_vic2_event_picture(ev, size=(pic_w, pic_h))
    if ev_pic is not None:
        screen.blit(ev_pic, (pic_x, pic_y))
        pygame.draw.rect(screen, (62, 46, 30), (pic_x - 2, pic_y - 2, pic_w + 4, pic_h + 4), 2)
        pygame.draw.rect(screen, (165, 138, 86), (pic_x, pic_y, pic_w, pic_h), 1)
        desc_start_y = pic_y + pic_h + 14
    else:
        desc_start_y = panel_y + 84

    # Tính vùng nút trước để mô tả không bao giờ tràn đè nút
    options = ev.get("options", [])
    opt_count = len(options) if options else 1
    btn_h = 34 if opt_count >= 3 else 36
    btn_gap = 6
    total_opt_h = opt_count * btn_h + (opt_count - 1) * btn_gap
    btn_area_top = panel_y + panel_h - total_opt_h - 24
    pygame.draw.line(screen, line_color, (panel_x + 32, btn_area_top - 10), (panel_x + panel_w - 32, btn_area_top - 10), 1)

    # 3. Nội dung mô tả sự kiện (đã cache text-wrap theo nội dung -> 0 lag!)
    desc_str = ev.get("desc", "")
    desc_font = fonts["sm"] if opt_count >= 3 else fonts["med"]
    max_text_w = panel_w - 72
    wk = (desc_str, opt_count >= 3, max_text_w)
    lines = _event_wrap_cache.get(wk)
    if lines is None:
        lines = []
        for p in desc_str.split("\n"):
            if not p.strip():
                lines.append("")
                continue
            words = p.split(" ")
            curr_line = []
            for w in words:
                test_line = " ".join(curr_line + [w])
                if desc_font.size(test_line)[0] <= max_text_w:
                    curr_line.append(w)
                else:
                    if curr_line:
                        lines.append(" ".join(curr_line))
                    curr_line = [w]
            if curr_line:
                lines.append(" ".join(curr_line))
        if len(_event_wrap_cache) > 32:
            _event_wrap_cache.clear()
        _event_wrap_cache[wk] = lines

    dy = desc_start_y
    line_step = desc_font.get_height() + 3
    max_y = btn_area_top - 16
    for line in lines:
        if dy + line_step > max_y:
            break
        if line == "":
            dy += line_step // 2
            continue
        s = desc_font.render(line, True, text_color)
        screen.blit(s, s.get_rect(centerx=panel_x + panel_w // 2, y=dy))
        dy += line_step

    country = game_state.player_country
    mx, my = pygame.mouse.get_pos()

    def _draw_vic2_event_btn(rect, label_main, label_sub="", hover=False):
        btn_tex = _load_vic2_tex(os.path.join("panels", "event_country_button.png"), size=(rect.width, rect.height), alpha=True)
        if btn_tex is not None and has_bg:
            screen.blit(btn_tex, rect.topleft)
            if hover:
                glow = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                glow.fill((212, 175, 55, 65))
                screen.blit(glow, rect.topleft)
                pygame.draw.rect(screen, (140, 95, 25), rect, 2, border_radius=2)
            else:
                pygame.draw.rect(screen, (95, 78, 56), rect, 1, border_radius=2)
            main_col = (25, 16, 8)
            sub_col = (105, 42, 18)
        else:
            pygame.draw.rect(screen, (70, 50, 30) if hover else (40, 30, 20), rect, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if hover else C_BORDER, rect, 1, border_radius=4)
            main_col = C_WHITE
            sub_col = (210, 195, 140)

        ns = fonts["sm"].render(label_main, True, main_col)
        es = fonts["sm"].render(label_sub, True, sub_col) if label_sub else None
        total_w = ns.get_width() + (es.get_width() if es else 0)
        if total_w > rect.width - 20 and es is not None:
            combined = f"{label_main}{label_sub}"
            while fonts["sm"].size(combined + "...")[0] > rect.width - 20 and len(combined) > 10:
                combined = combined[:-1]
            ns = fonts["sm"].render(combined + "...", True, main_col)
            screen.blit(ns, ns.get_rect(center=rect.center))
        else:
            start_x = rect.x + (rect.width - total_w) // 2
            screen.blit(ns, (start_x, rect.y + (rect.height - ns.get_height()) // 2))
            if es is not None:
                screen.blit(es, (start_x + ns.get_width(), rect.y + (rect.height - es.get_height()) // 2))

    # 4. Vẽ các nút lựa chọn chuẩn Victoria II
    if not options:
        btn_r = pygame.Rect(panel_x + 40, btn_area_top, panel_w - 80, btn_h)
        effect_text = ev.get("effect_text", "Tiếp tục")
        hover = btn_r.collidepoint(mx, my)
        _draw_vic2_event_btn(btn_r, f"Xác nhận ({effect_text})", "", hover=hover)

        if hover and pygame.mouse.get_pressed()[0]:
            from engine.events import apply_event
            apply_event(ev, country)
            if ev.get("is_game_over"):
                game_state.force_exit_to_lobby = True
            game_state.last_event = None
            pygame.time.wait(200)
    else:
        btn_y = btn_area_top
        for opt in options:
            btn_r = pygame.Rect(panel_x + 34, btn_y, panel_w - 68, btn_h)
            hover = btn_r.collidepoint(mx, my)
            opt_name = opt["name"]
            opt_effect = opt.get("effect_desc", "")
            sub_str = f" ({opt_effect})" if opt_effect else ""
            _draw_vic2_event_btn(btn_r, opt_name, sub_str, hover=hover)

            if hover and pygame.mouse.get_pressed()[0]:
                event_obj = ev.get("event_obj")
                if event_obj:
                    event_obj.execute_option(country, game_state, opt["index"])
                else:
                    action_type = opt.get("action_type")
                    if action_type:
                        from engine.game_state import execute_custom_peace_action
                        execute_custom_peace_action(game_state, opt)
                    elif "effect" in opt and opt["effect"]:
                        try:
                            opt["effect"](country, game_state)
                        except TypeError:
                            opt["effect"](country)

                if ev.get("is_game_over"):
                    game_state.force_exit_to_lobby = True

                game_state.last_event = None
                pygame.time.wait(200)
                break
            btn_y += btn_h + btn_gap
                
_save_meta_cache = {}


def _get_save_meta(filepath):
    """Đọc metadata tiến trình cực nhanh từ file .meta.json (cache trong RAM — không bao giờ pickle.load 60 lần/giây!)."""
    import json, pickle
    if filepath in _save_meta_cache:
        return _save_meta_cache[filepath]
    if not os.path.exists(filepath):
        _save_meta_cache[filepath] = None
        return None
    meta_path = filepath + ".meta.json"
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as mf:
                data = json.load(mf)
            _save_meta_cache[filepath] = data
            return data
        except Exception:
            pass
    # Fallback đọc 1 lần duy nhất từ .sav cũ rồi lưu .meta.json cho các lần sau
    try:
        with open(filepath, "rb") as f:
            gs = pickle.load(f)
        c_name = get_country_display_name(gs.player_tag, gs.player_tag)
        date_str = gs.current_date.short
        custom_nm = getattr(gs, "save_name", None) or f"{c_name} ({date_str})"
        data = {"name": custom_nm, "country": c_name, "date": date_str}
        try:
            with open(meta_path, "w", encoding="utf-8") as mf:
                json.dump(data, mf, ensure_ascii=False)
        except Exception:
            pass
        _save_meta_cache[filepath] = data
        return data
    except Exception:
        data = {"name": "File lỗi", "country": "?", "date": "?"}
        _save_meta_cache[filepath] = data
        return data


def save_game(game_state, filepath, custom_name=None):
    import pickle, json
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    c_name = get_country_display_name(game_state.player_tag, game_state.player_tag)
    date_str = game_state.current_date.short
    sname = custom_name or getattr(game_state, "save_name", None) or f"{c_name} ({date_str})"
    game_state.save_name = sname
    with open(filepath, 'wb') as f:
        pickle.dump(game_state, f)
    meta = {"name": sname, "country": c_name, "date": date_str}
    try:
        with open(filepath + ".meta.json", "w", encoding="utf-8") as mf:
            json.dump(meta, mf, ensure_ascii=False)
    except Exception:
        pass
    _save_meta_cache[filepath] = meta


def delete_save_slot(filepath):
    for p in (filepath, filepath + ".meta.json"):
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass
    _save_meta_cache.pop(filepath, None)


def rename_save_slot(filepath, new_name):
    import json
    meta = _get_save_meta(filepath)
    if not meta:
        return
    meta = dict(meta)
    meta["name"] = new_name
    try:
        with open(filepath + ".meta.json", "w", encoding="utf-8") as mf:
            json.dump(meta, mf, ensure_ascii=False)
    except Exception:
        pass
    _save_meta_cache[filepath] = meta

def draw_in_game_menu(screen, fonts, game_state):
    global _menu_open, _menu_mode
    import pickle
    import os
    import sys
    from engine.country_names import get_country_display_name
    from game_ui import build_province_state_lookup, draw_button

    sw, sh = screen.get_size()
    mx, my = pygame.mouse.get_pos()
    
    # 1. Overlay làm mờ màn hình game sau lưng
    overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    screen.blit(overlay, (0, 0))
    
    # 2. Left-aligned Panel (rộng 440px cho đủ nút Lưu đè / Đổi tên / Xóa!)
    pw, ph = 440, sh
    px, py = 0, 0
    
    panel_surf = pygame.Surface((pw, ph), pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (20, 30, 27, 248), (0, 0, pw, ph))
    screen.blit(panel_surf, (px, py))
    pygame.draw.line(screen, C_GOLD, (pw - 1, 0), (pw - 1, ph), 2)
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    saves_dir = os.path.join(base_dir, "data", "saves")
    os.makedirs(saves_dir, exist_ok=True)
    
    bx = 24
    btn_w, btn_h = pw - 48, 44
    
    if _menu_mode == "main":
        # Title
        title_s = fonts["title"].render("TRÌNH ĐƠN CHÍNH", True, C_GOLD)
        screen.blit(title_s, title_s.get_rect(centerx=px + pw // 2, y=py + 40))
        pygame.draw.line(screen, C_GOLD_DIM, (px + 20, py + 85), (px + pw - 20, py + 85), 2)
        
        by = py + 120
        
        # Resume
        resume_rect = pygame.Rect(bx, by, btn_w, btn_h)
        resume_hov = draw_button(screen, fonts, resume_rect, "TIẾP TỤC CHƠI", (30, 45, 35), C_GOLD, C_WHITE, (mx, my), "med")
        if resume_hov and pygame.mouse.get_pressed()[0]:
            _menu_open = False
            pygame.time.wait(200)
            
        # Save Game
        save_rect = pygame.Rect(bx, by + 65, btn_w, btn_h)
        save_hov = draw_button(screen, fonts, save_rect, "LƯU TIẾN TRÌNH", (30, 40, 50), C_GOLD, C_WHITE, (mx, my), "med")
        if save_hov and pygame.mouse.get_pressed()[0]:
            _menu_mode = "save"
            pygame.time.wait(200)
            
        # Load Game
        load_rect = pygame.Rect(bx, by + 130, btn_w, btn_h)
        load_hov = draw_button(screen, fonts, load_rect, "TẢI TIẾN TRÌNH", (30, 40, 50), C_GOLD, C_WHITE, (mx, my), "med")
        if load_hov and pygame.mouse.get_pressed()[0]:
            _menu_mode = "load"
            pygame.time.wait(200)
            
        # Switch Country
        switch_rect = pygame.Rect(bx, by + 210, btn_w, btn_h)
        switch_hov = draw_button(screen, fonts, switch_rect, "CHUYỂN QUỐC GIA", (50, 40, 60), C_GOLD, C_WHITE, (mx, my), "med")
        if switch_hov and pygame.mouse.get_pressed()[0]:
            _menu_open = False
            _menu_mode = "main"
            pygame.time.wait(200)
            return "exit_lobby"
            
        # Exit to Desktop
        exit_rect = pygame.Rect(bx, by + 275, btn_w, btn_h)
        exit_hov = draw_button(screen, fonts, exit_rect, "THOÁT GAME", (70, 30, 30), C_GOLD, C_WHITE, (mx, my), "med")
        if exit_hov and pygame.mouse.get_pressed()[0]:
            pygame.quit()
            sys.exit()
            
    elif _menu_mode in ("save", "load"):
        is_save = (_menu_mode == "save")
        title_text = "QUẢN LÝ LƯU TIẾN TRÌNH" if is_save else "TẢI TIẾN TRÌNH ĐÃ LƯU"
        title_s = fonts["title"].render(title_text, True, C_GOLD)
        screen.blit(title_s, title_s.get_rect(centerx=px + pw // 2, y=py + 32))
        hint_s = fonts["sm"].render("Hỗ trợ Lưu đè, Đổi tên và Xóa tiến trình", True, C_GREY)
        screen.blit(hint_s, hint_s.get_rect(centerx=px + pw // 2, y=py + 62))
        pygame.draw.line(screen, C_GOLD_DIM, (px + 20, py + 86), (px + pw - 20, py + 86), 2)
        
        by = py + 102
        slot_h = 54
        m_pressed = pygame.mouse.get_pressed()[0]
        
        for i in range(1, 7):
            sy_s = by + (i - 1) * (slot_h + 12)
            filepath = os.path.join(saves_dir, f"slot_{i}.sav")
            meta = _get_save_meta(filepath)
            exists = meta is not None

            # Khung thẻ slot
            card_r = pygame.Rect(bx, sy_s, btn_w, slot_h)
            pygame.draw.rect(screen, (25, 38, 34) if exists else (20, 28, 26), card_r, border_radius=5)
            pygame.draw.rect(screen, C_GOLD_DIM if exists else (54, 66, 62), card_r, 1, border_radius=5)

            # Vùng nút chính (Lưu đè / Tải) bên trái
            main_w = btn_w - (136 if exists else 12)
            main_r = pygame.Rect(bx + 6, sy_s + 6, main_w, slot_h - 12)
            mhv = main_r.collidepoint(mx, my)
            can_main = is_save or exists
            mbg = (40, 82, 56) if (mhv and can_main and is_save) else ((40, 68, 96) if (mhv and can_main) else ((28, 46, 40) if exists else (24, 34, 31)))
            pygame.draw.rect(screen, mbg, main_r, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if (mhv and can_main) else (58, 74, 68), main_r, 1, border_radius=4)

            if exists:
                sn_disp = str(meta.get("name", f"Slot {i}"))[:26]
                sub_disp = f"{'Click để LƯU ĐÈ' if is_save else 'Click để TẢI'} · {meta.get('date', '')}"
                text(screen, fonts, "sm", f"#{i} {sn_disp}", main_r.x + 8, main_r.y + 3, C_WHITE)
                text(screen, fonts, "sm", sub_disp, main_r.x + 8, main_r.y + 21, C_GOLD if is_save else (140, 220, 170))
            else:
                text(screen, fonts, "sm", f"Slot #{i}: Trống", main_r.x + 8, main_r.y + 3, C_GREY)
                text(screen, fonts, "sm", "Click để Lưu mới..." if is_save else "Chưa có dữ liệu", main_r.x + 8, main_r.y + 21, (115, 130, 125))

            if mhv and can_main and m_pressed:
                if is_save:
                    default_nm = str(meta.get("name") or "") if exists else f"{get_country_display_name(game_state.player_tag)} - {game_state.current_date.short}"
                    prompt_t = f"Lưu đè Slot #{i} (Đặt tên tiến trình)" if exists else f"Lưu mới Slot #{i} (Đặt tên tiến trình)"
                    chosen_nm = draw_text_input_modal(screen, fonts, prompt_t, default_nm)
                    if chosen_nm:
                        try:
                            save_game(game_state, filepath, custom_name=chosen_nm)
                            print(f"Saved game to slot {i}: {chosen_nm}")
                        except Exception as ex_err:
                            print(f"Failed to save game to slot {i}: {ex_err}")
                    pygame.time.wait(220)
                elif exists:
                    try:
                        with open(filepath, 'rb') as f:
                            loaded_state = pickle.load(f)
                        if hasattr(loaded_state, "ensure_compat_attrs"):
                            loaded_state.ensure_compat_attrs()
                        game_state.__dict__.update(loaded_state.__dict__)
                        invalidate_flag_caches()
                        game_state.needs_map_update = True
                        game_state.full_map_rebuild = True
                        build_province_state_lookup(game_state)
                        print(f"Loaded game from slot {i}")
                        _menu_open = False
                        _menu_mode = "main"
                        pygame.time.wait(250)
                        return "loaded"
                    except Exception as ex_err:
                        print(f"Failed to load game from slot {i}: {ex_err}")

            # 2 Nút Đổi tên & Xóa (khi slot có dữ liệu)
            if exists:
                ren_r = pygame.Rect(main_r.right + 6, sy_s + 8, 66, slot_h - 16)
                del_r = pygame.Rect(ren_r.right + 6, sy_s + 8, 50, slot_h - 16)
                rhv = ren_r.collidepoint(mx, my)
                dhv = del_r.collidepoint(mx, my)
                pygame.draw.rect(screen, (66, 86, 112) if rhv else (42, 58, 78), ren_r, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if rhv else C_GOLD_DIM, ren_r, 1, border_radius=4)
                rs_b = fonts["sm"].render("Đổi tên", True, C_WHITE)
                screen.blit(rs_b, rs_b.get_rect(center=ren_r.center))

                pygame.draw.rect(screen, (158, 45, 45) if dhv else (102, 32, 32), del_r, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if dhv else (140, 62, 62), del_r, 1, border_radius=4)
                ds_b = fonts["sm"].render("Xóa", True, C_WHITE)
                screen.blit(ds_b, ds_b.get_rect(center=del_r.center))

                if rhv and m_pressed:
                    new_nm = draw_text_input_modal(screen, fonts, f"Đổi tên tiến trình Slot #{i}", str(meta.get("name", "")))
                    if new_nm:
                        rename_save_slot(filepath, new_nm)
                    pygame.time.wait(200)
                elif dhv and m_pressed:
                    delete_save_slot(filepath)
                    pygame.time.wait(200)
                            
        # Quay lại
        back_rect = pygame.Rect(bx, py + ph - 74, btn_w, btn_h)
        back_hov = draw_button(screen, fonts, back_rect, "QUAY LẠI", (45, 28, 12), C_GOLD, C_GOLD, (mx, my), "sm")
        if back_hov and pygame.mouse.get_pressed()[0]:
            _menu_mode = "main"
            pygame.time.wait(200)

    return None


# ── Leaderboard ─────────────────────────────────────
_RANK_MEDALS = ["🥇", "🥈", "🥉"]
_RANK_COLORS = [
    (255, 215, 0),    # Gold
    (192, 192, 192),  # Silver
    (205, 127, 50),   # Bronze
    (180, 200, 220),  # 4th
    (160, 185, 210),  # 5th
    (140, 170, 200),  # 6th
    (120, 155, 185),  # 7th
    (100, 140, 170),  # 8th
]

def draw_leaderboard(screen, fonts, game_state, x=12, y=12, width=290, max_rows=8, mouse_pos=(0, 0)):
    """BXH Uy tính: nút lớn hiển thị Rank Logo -> click mở panel sổ cái đầy đủ bên tay trái (Victoria 3 style).
    Returns the toggle button Rect.
    """
    global _leaderboard_open, _profile_tag, _focus_country_tag, _leaderboard_row_held, _leaderboard_btn_held, _leaderboard_sort_by, _leaderboard_header_held
    
    country = game_state.player_country
    if not country:
        return pygame.Rect(x, y, 0, 0)
        
    rank_num, rank_class, rank_name = get_country_rank(country, game_state)
    rank_img = _ranks.get(rank_class)

    # ─────────────────────────────────────────
    # HỢP NHẤT HUY HIỆU HẠNG #1 LÊN NGAY THANH HUD (x=76, y=13) — KHÔNG CÒN 2 CÁI TOP 1 TRÙNG NHAU!
    # ─────────────────────────────────────────
    btn_w, btn_h = 36, 44
    btn = pygame.Rect(76, 13, btn_w, btn_h)
    hov = btn.collidepoint(mouse_pos)

    if rank_img:
        scaled = pygame.transform.smoothscale(rank_img, (btn_w, btn_h))
        screen.blit(scaled, btn.topleft)
    else:
        pygame.draw.rect(screen, (30, 30, 30), btn, border_radius=6)
        pygame.draw.rect(screen, C_GOLD_DIM, btn, 1, border_radius=6)

    rk_s = fonts["sm"].render(str(rank_num), True, C_GOLD if hov else C_WHITE)
    text_rect = rk_s.get_rect(center=(btn.centerx, btn.y + btn_h // 2 + 2))
    shadow_s = fonts["sm"].render(str(rank_num), True, (0, 0, 0))
    screen.blit(shadow_s, (text_rect.x + 1, text_rect.y + 1))
    screen.blit(rk_s, text_rect.topleft)

    if hov and not _leaderboard_open:
        mx, my = mouse_pos
        tooltip_surf = fonts["sm"].render(f"Hạng #{rank_num} ({rank_name}) — Click mở Sổ Cái Thế Giới", True, C_GOLD)
        tw, th = tooltip_surf.get_width() + 16, tooltip_surf.get_height() + 10
        tx = max(0, min(screen.get_width() - tw, mx + 12))
        ty = max(74, min(screen.get_height() - th, my + 12))
        pygame.draw.rect(screen, (20, 30, 27), (tx, ty, tw, th), border_radius=4)
        pygame.draw.rect(screen, C_GOLD, (tx, ty, tw, th), 1, border_radius=4)
        screen.blit(tooltip_surf, (tx + 8, ty + 5))

    if not _leaderboard_open:
        return btn

    # ─────────────────────────────────────────
    # EXPANDED PANEL (Left-aligned, Full height scrollable ledger)
    # ─────────────────────────────────────────
    sw, sh = screen.get_size()
    px = 12
    py = 76
    pw = 480
    ph = sh - py - 20 

    # Semi-transparent panel
    bg_surf = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg_surf.fill((*C_PANEL, 245))
    screen.blit(bg_surf, (px, py))
    pygame.draw.rect(screen, C_GOLD, (px, py, pw, ph), 1, border_radius=8)
    pygame.draw.rect(screen, (180, 140, 30), (px+1, py+1, pw-2, 2))  # top accent line

    # Title: SỔ CÁI QUỐC GIA - UY TÍN
    title_s = fonts["med"].render("SỔ CÁI QUỐC GIA - UY TÍN", True, C_GOLD)
    screen.blit(title_s, (px + 15, py + 12))
    
    # Close button 'X' inside the panel
    close_rect = pygame.Rect(px + pw - 30, py + 10, 20, 20)
    close_hov = close_rect.collidepoint(mouse_pos)
    pygame.draw.rect(screen, (160, 45, 45) if close_hov else (90, 30, 30), close_rect, border_radius=4)
    cx_s = fonts["sm"].render("X", True, C_WHITE)
    screen.blit(cx_s, cx_s.get_rect(center=close_rect.center))
    
    if close_hov and pygame.mouse.get_pressed()[0]:
        import game_ui as _gui_m
        _gui_m._leaderboard_open = False
        pygame.time.wait(200)

    # Column titles header line
    header_y = py + 40
    pygame.draw.rect(screen, (30, 40, 50), (px + 1, header_y, pw - 2, 24))
    pygame.draw.line(screen, C_BORDER, (px, header_y), (px + pw, header_y))
    pygame.draw.line(screen, C_BORDER, (px, header_y + 24), (px + pw, header_y + 24))

    # Click collision areas for sortable headers
    rect_hang = pygame.Rect(px + 5, header_y, 40, 24)
    rect_uytin = pygame.Rect(px + 220, header_y, 60, 24)
    rect_gdp = pygame.Rect(px + 280, header_y, 70, 24)
    rect_sol = pygame.Rect(px + 350, header_y, 50, 24)
    rect_dancu = pygame.Rect(px + 400, header_y, 75, 24)
    
    m_clicked = pygame.mouse.get_pressed()[0]
    if m_clicked:
        if not _leaderboard_header_held:
            mx, my = mouse_pos
            if rect_hang.collidepoint(mx, my) or rect_uytin.collidepoint(mx, my):
                _leaderboard_sort_by = "prestige"
                pygame.time.wait(100)
            elif rect_gdp.collidepoint(mx, my):
                _leaderboard_sort_by = "gdp"
                pygame.time.wait(100)
            elif rect_sol.collidepoint(mx, my):
                _leaderboard_sort_by = "sol"
                pygame.time.wait(100)
            elif rect_dancu.collidepoint(mx, my):
                _leaderboard_sort_by = "population"
                pygame.time.wait(100)
            _leaderboard_header_held = True
    else:
        _leaderboard_header_held = False

    # Headers text with highlighting
    headers = [
        ("Hạng", px + 10, "prestige"),
        ("Cờ", px + 50, None),
        ("Quốc gia", px + 85, None),
        ("Uy tín", px + 225, "prestige"),
        ("GDP", px + 285, "gdp"),
        ("SoL", px + 355, "sol"),
        ("Dân cư", px + 405, "population")
    ]
    for h_txt, h_x, sort_key in headers:
        is_active = (sort_key is not None and _leaderboard_sort_by == sort_key)
        if sort_key:
            col_color = C_GOLD if is_active else C_GOLD_DIM
            # Hover check
            mx, my = mouse_pos
            rect_h = pygame.Rect(h_x - 5, header_y, 45, 24)
            if rect_h.collidepoint(mx, my) and not is_active:
                col_color = C_WHITE
        else:
            col_color = C_GOLD_DIM
            
        text_s = fonts["sm"].render(h_txt, True, col_color)
        screen.blit(text_s, (h_x, header_y + 4))

    # Scrollable rows area
    list_y = header_y + 25
    list_h = ph - 40 - 25 - 10
    
    # Sort all countries based on _leaderboard_sort_by
    if _leaderboard_sort_by == "gdp":
        sorted_countries = sorted(game_state.countries.values(), key=lambda c: c.gdp, reverse=True)
    elif _leaderboard_sort_by == "sol":
        sorted_countries = sorted(
            game_state.countries.values(),
            key=lambda c: 10.0 + c.literacy * 15.0 + (c.gdp / max(0.1, c.population)) * 2.0,
            reverse=True
        )
    elif _leaderboard_sort_by == "population":
        sorted_countries = sorted(game_state.countries.values(), key=lambda c: c.population, reverse=True)
    else:
        sorted_countries = sorted(game_state.countries.values(), key=lambda c: c.prestige, reverse=True)
    
    # Max scroll calculation for mouse wheel scroll limits
    total_h = len(sorted_countries) * 32
    max_scroll = max(0, total_h - list_h)
    import game_ui as _gui_m
    _gui_m._leaderboard_scroll = max(0, min(max_scroll, _gui_m._leaderboard_scroll))

    # Set clipping region
    old_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(px, list_y, pw, list_h))

    ry = list_y - _gui_m._leaderboard_scroll
    for idx, c_obj in enumerate(sorted_countries):
        is_player = (c_obj.tag == game_state.player_tag)
        row_rect = pygame.Rect(px + 4, ry, pw - 8, 30)
        
        # Row click detection: chặn click xuyên nếu bảng Hồ sơ / Chiến tranh / Khai phá / Chi tiết Bang đang đè lên!
        is_covered = bool(_gui_m._profile_tag or _gui_m.show_war_panel or _gui_m._colonize_state or _gui_m._inspected_state)
        row_hover = (not is_covered) and row_rect.collidepoint(mouse_pos)
        if row_hover and pygame.mouse.get_pressed()[0]:
            if not _leaderboard_row_held:
                _gui_m._leaderboard_open = False
                _gui_m._inspected_state = None
                _gui_m._colonize_state = None
                _gui_m._profile_tag = c_obj.tag
                _gui_m._profile_tab = "info"
                _gui_m._focus_country_tag = c_obj.tag
                _leaderboard_row_held = True
                pygame.time.wait(200)
        else:
            # reset row held if mouse not pressed
            if not pygame.mouse.get_pressed()[0]:
                _leaderboard_row_held = False
        
        # Draw alternate backgrounds or player highlight
        if is_player:
            pygame.draw.rect(screen, (30, 60, 40, 150), row_rect, border_radius=4)
            pygame.draw.rect(screen, C_GREEN, row_rect, 1, border_radius=4)
        elif row_hover:
            pygame.draw.rect(screen, (40, 45, 55, 120), row_rect, border_radius=4)
        elif idx % 2 == 0:
            pygame.draw.rect(screen, (22, 30, 40, 100), row_rect, border_radius=4)
            
        # Draw Rank
        rank_num, rank_class, rank_name = get_country_rank(c_obj, game_state)
        rank_img = _ranks.get(rank_class)
        if rank_img:
            scaled_emblem = pygame.transform.smoothscale(rank_img, (24, 28))
            screen.blit(scaled_emblem, (px + 12, ry + 1))
        else:
            pygame.draw.rect(screen, (30, 30, 30), (px + 12, ry + 1, 24, 28), border_radius=3)
            
        rk_text = str(idx + 1)
        rk_s = fonts["sm"].render(rk_text, True, C_GOLD if is_player else C_WHITE)
        text_rect = rk_s.get_rect(center=(px + 12 + 12, ry + 15))
        
        # Shadow for readability
        shadow_s = fonts["sm"].render(rk_text, True, (0, 0, 0))
        screen.blit(shadow_s, (text_rect.x + 1, text_rect.y + 1))
        screen.blit(rk_s, text_rect.topleft)
        
        # Draw Flag
        flag_box = pygame.Rect(px + 50, ry + 4, 30, 22)
        draw_flag_or_tag(screen, fonts, c_obj.tag, flag_box, game_state=game_state)
        
        # Draw Country Name
        cname = get_country_display_name(c_obj.tag, c_obj.tag)
        max_n_w = 135
        while cname and fonts["sm"].size(cname)[0] > max_n_w:
            cname = cname[:-1]
        cname_s = fonts["sm"].render(cname, True, C_WHITE)
        screen.blit(cname_s, (px + 85, ry + 6))
        
        # Draw Prestige
        prestige_s = fonts["sm"].render(str(int(c_obj.prestige)), True, C_GOLD)
        screen.blit(prestige_s, (px + 225, ry + 6))
        
        # Draw GDP
        gdp_val = c_obj.gdp
        gdp_str = f"£{gdp_val/1000:.1f}B" if gdp_val >= 1000 else f"£{int(gdp_val)}M"
        gdp_s = fonts["sm"].render(gdp_str, True, (150, 220, 150))
        screen.blit(gdp_s, (px + 285, ry + 6))
        
        # Draw SoL
        sol_val = 10.0 + c_obj.literacy * 15.0 + (c_obj.gdp / max(0.1, c_obj.population)) * 2.0
        sol_s = fonts["sm"].render(f"{sol_val:.1f}", True, C_GOLD)
        screen.blit(sol_s, (px + 355, ry + 6))
        
        # Draw Population
        pop_str = f"{c_obj.population:.1f}M"
        pop_s = fonts["sm"].render(pop_str, True, C_GREY)
        screen.blit(pop_s, (px + 405, ry + 6))
        
        ry += 32
        
    # Restore clipping
    screen.set_clip(old_clip)

    # Draw Scrollbar
    if max_scroll > 0:
        sb_w = 4
        sb_h = int(list_h * (list_h / total_h))
        sb_y = list_y + int((list_h - sb_h) * (_gui_m._leaderboard_scroll / max_scroll))
        pygame.draw.rect(screen, C_BORDER, (px + pw - 6, list_y, sb_w, list_h), border_radius=2)
        pygame.draw.rect(screen, C_GOLD, (px + pw - 6, sb_y, sb_w, sb_h), border_radius=2)

    return btn

def draw_country_profile(screen, fonts, game_state, tag, mouse_pos):
    """Bảng 1 Quốc gia gọn chuẩn Victoria 3 (Ảnh #3 & #5):
    - Xóa vòng tròn ảnh Leader cho siêu gọn
    - Tích hợp 3 Tab ngay trong cùng 1 cửa sổ: [Thông tin] | [Ngoại giao] | [Thương lượng (Trade kiểu Vic3/AoH2)]
    """
    global _profile_tag, _profile_tab, _trade_offer, _trade_demand, _trade_target_tag

    if not tag:
        return
    c_obj = game_state.countries.get(tag)
    if not c_obj:
        return
    player = game_state.player_country
    is_self = (tag == game_state.player_tag)

    # Reset gói thương lượng khi đổi sang quốc gia khác
    if _trade_target_tag != tag:
        _trade_target_tag = tag
        _trade_offer = set()
        _trade_demand = set()
        if is_self:
            _profile_tab = "info"

    sw, sh = screen.get_size()
    pw, ph = 460, sh - 70
    px, py = 0, 70
    mx, my = mouse_pos
    m_down = pygame.mouse.get_pressed()[0]

    # Nền xanh ngọc trầm chuẩn Victoria 3 + tiêu đề đỏ rượu vang
    bg_surf = pygame.Surface((pw, ph), pygame.SRCALPHA)
    bg_surf.fill((20, 30, 27, 250))
    screen.blit(bg_surf, (px, py))
    pygame.draw.line(screen, C_GOLD, (px + pw - 1, py), (px + pw - 1, py + ph), 2)
    pygame.draw.rect(screen, (84, 24, 32), (px, py, pw, 52))

    # Tên quốc gia + Thị trường
    cname = get_country_display_name(tag, tag)
    title_s = fonts["title"].render(cname.upper()[:22], True, (242, 226, 188))
    screen.blit(title_s, title_s.get_rect(centerx=px + pw // 2, y=py + 6))

    overlord_tag = None
    for k, v in game_state.countries.items():
        if tag in getattr(v, "subjects", set()):
            overlord_tag = k
            break
    mkt_nm = get_country_display_name(overlord_tag, overlord_tag) if overlord_tag else cname
    sub_s = fonts["sm"].render(f"Thị trường {mkt_nm}", True, (205, 195, 175))
    screen.blit(sub_s, sub_s.get_rect(centerx=px + pw // 2, y=py + 32))

    # Nút quay lại Danh sách Ngoại giao + Nút đóng button_close.png
    if not is_self:
        back_r = pygame.Rect(px + 10, py + 12, 82, 26)
        bhv_p = back_r.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (62, 24, 30) if bhv_p else (44, 18, 24), back_r, border_radius=4)
        bs_p = fonts["sm"].render("« Danh sách", True, C_GOLD if bhv_p else C_WHITE)
        screen.blit(bs_p, bs_p.get_rect(center=back_r.center))
        if bhv_p and m_down:
            _profile_tag = None
            import game_ui as _g_bk
            _g_bk.show_diplomacy = True
            _g_bk._diplo_prev_click = True
            pygame.time.wait(150)
            return

    close_btn = pygame.Rect(px + pw - 36, py + 11, 28, 28)
    if draw_close_button(screen, fonts, close_btn, mouse_pos) and m_down:
        _profile_tag = None
        pygame.time.wait(180)
        return

    # ── 3 TABS NGAY TRÊN ĐẦU: Thông tin | Ngoại giao | Thương lượng ──
    tab_y = py + 58
    if is_self:
        tabs = [("info", "Thông tin Quốc gia")]
        _profile_tab = "info"
    else:
        tabs = [("info", "Thông tin"), ("diplomacy", "Ngoại giao"), ("trade", "Thương lượng (Trade)")]

    tw = (pw - 24 - 6 * (len(tabs) - 1)) // len(tabs)
    for ti, (tid, tlbl) in enumerate(tabs):
        tr = pygame.Rect(px + 12 + ti * (tw + 6), tab_y, tw, 28)
        tsel = (_profile_tab == tid)
        thv = tr.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (72, 28, 34) if tsel else ((36, 52, 46) if thv else (26, 38, 34)), tr, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if tsel else (62, 78, 72), tr, 1, border_radius=4)
        ts = fonts["sm"].render(tlbl, True, C_GOLD if tsel else C_WHITE)
        screen.blit(ts, ts.get_rect(center=tr.center))
        if thv and m_down and not tsel:
            _profile_tab = tid
            pygame.time.wait(130)

    body_y = tab_y + 36
    pygame.draw.line(screen, (62, 78, 72), (px + 12, body_y - 4), (px + pw - 12, body_y - 4), 1)

    # ================================================================
    # TAB 1: THÔNG TIN QUỐC GIA GỌN (KHÔNG CÒN ẢNH LEADER!)
    # ================================================================
    if _profile_tab == "info":
        lx = px + 16
        flag_r = pygame.Rect(lx, body_y + 4, 144, 94)
        draw_flag_or_tag(screen, fonts, tag, flag_r, game_state=game_state,
                         mode=getattr(c_obj, "government", "default"))
        pygame.draw.rect(screen, C_GOLD, flag_r, 1, border_radius=2)

        gov_val = GOVT_LABELS.get(c_obj.government, "Quân chủ")
        rel_map = {"DAI": "Nho Giáo", "CHI": "Nho Giáo", "TUR": "Hồi giáo",
                   "GBR": "Cơ đốc giáo", "USA": "Cơ đốc giáo", "FRA": "Cơ đốc giáo",
                   "PRU": "Cơ đốc giáo", "AUS": "Cơ đốc giáo", "RUS": "Chính thống giáo"}
        cult_map = {"DAI": "Việt Nam", "GBR": "Anh", "USA": "Mỹ", "FRA": "Pháp",
                    "PRU": "Đức", "AUS": "Đức", "RUS": "Nga", "CHI": "Trung Hoa"}
        left_info = [
            ("Chính phủ", gov_val),
            ("Tôn giáo",  rel_map.get(tag, "Bản địa")),
            ("Văn hóa",   cult_map.get(tag, "Bản địa")),
            ("Bang sở hữu", f"{len(getattr(c_obj, 'states', {}))} bang"),
        ]
        ly = body_y + 108
        for l_lbl, l_val in left_info:
            pygame.draw.rect(screen, (26, 38, 34), (lx, ly, 144, 42), border_radius=4)
            pygame.draw.rect(screen, (54, 70, 64), (lx, ly, 144, 42), 1, border_radius=4)
            text(screen, fonts, "sm", l_lbl, lx + 8, ly + 4, (145, 160, 152))
            text(screen, fonts, "sm", l_val[:17], lx + 8, ly + 21, C_WHITE)
            ly += 47

        rx = px + 174
        rw = pw - 190
        ry = body_y + 4
        rank_num, rank_class, rank_name = get_country_rank(c_obj, game_state)
        sol_val = 10.0 + c_obj.literacy * 15.0 + (c_obj.gdp / max(0.1, c_obj.population)) * 2.0
        sol_col = C_RED if sol_val < 10 else (C_WHITE if sol_val < 15 else (C_GREEN if sol_val < 20 else C_GOLD))
        gdp_str = f"£{c_obj.gdp/1000:.2f}B" if c_obj.gdp >= 1000 else f"£{int(c_obj.gdp)}M"
        allies_set = getattr(c_obj, "allies", set()) | getattr(c_obj, "subjects", set())
        allies_cnt = len(allies_set)
        subj_cnt = len(getattr(c_obj, "subjects", set()))
        ally_str = f"{allies_cnt} ({subj_cnt} chư hầu)" if subj_cnt else (f"{allies_cnt} quốc gia" if allies_cnt else "Chưa có")

        from engine.infamy import ensure_infamy_attr, get_infamy_tier
        inf_c = ensure_infamy_attr(c_obj)
        _, inf_nm, inf_col, _, _ = get_infamy_tier(inf_c)
        right_rows = [
            ("Xếp hạng",   f"{rank_name} (#{rank_num})",       C_GOLD),
            ("Uy tín",     f"{int(c_obj.prestige)}",           C_GOLD),
            ("Tai tiếng",  f"{inf_c:.1f} ({inf_nm})",          inf_col),
            ("Quân đội",   f"{c_obj.army_size // 1000} tiểu đoàn ({c_obj.army_size:,})", C_WHITE),
            ("GDP",        gdp_str,                            (125, 225, 150)),
            ("Dân số",     f"{c_obj.population:.2f}M",         C_WHITE),
            ("Học thức",   f"{c_obj.literacy*100:.1f}%",       (235, 215, 145)),
            ("Liên minh",  ally_str,                           C_WHITE),
        ]
        for r_lbl, r_val, r_col in right_rows:
            pygame.draw.rect(screen, (25, 37, 33), (rx, ry, rw, 34), border_radius=4)
            pygame.draw.rect(screen, (50, 66, 60), (rx, ry, rw, 34), 1, border_radius=4)
            text(screen, fonts, "sm", r_lbl, rx + 8, ry + 8, (150, 165, 158))
            vs = fonts["sm"].render(r_val, True, r_col)
            screen.blit(vs, (rx + rw - vs.get_width() - 8, ry + 8))
            ry += 38

        if not is_self:
            qa_y = max(ly, ry) + 6
            for qi, (qlbl, qtab, qbg) in enumerate([("Mở Ngoại giao »", "diplomacy", (38, 68, 52)), ("Đàm phán Trade »", "trade", (78, 56, 28))]):
                qr = pygame.Rect(px + 16 + qi * 218, qa_y, 210, 32)
                qhv = qr.collidepoint(mouse_pos)
                pygame.draw.rect(screen, tuple(min(255, c + 18) for c in qbg) if qhv else qbg, qr, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if qhv else C_GOLD_DIM, qr, 1, border_radius=4)
                qs = fonts["sm"].render(qlbl, True, C_WHITE)
                screen.blit(qs, qs.get_rect(center=qr.center))
                if qhv and m_down:
                    _profile_tab = qtab
                    pygame.time.wait(140)
        else:
            # Hồ sơ chính mình: Hiển thị Khối Liên minh & nút Tạo Khối (Chỉ Rank Vàng / Bạc mới tạo được!)
            from engine.economy import compute_bloc_bonuses
            qa_y = max(ly, ry) + 4
            bb = compute_bloc_bonuses(c_obj, game_state)
            can_lead_rank = rank_class in ("great_power", "major_power")
            if bb["is_leader"]:
                bname = getattr(c_obj, "power_bloc_name", f"Liên minh {cname}")
                pygame.draw.rect(screen, (32, 54, 42), (px + 16, qa_y, pw - 32, 36), border_radius=4)
                pygame.draw.rect(screen, C_GOLD, (px + 16, qa_y, pw - 32, 36), 1, border_radius=4)
                text(screen, fonts, "sm", f"Chủ Khối: {bname[:18]} (+£{int(bb['treasury_bonus'])}/th, +{(bb['gdp_mult']-1)*100:.0f}% GDP, +{(bb['army_mult']-1)*100:.0f}% Quân)", px + 24, qa_y + 9, C_GOLD)
            else:
                br_bl = pygame.Rect(px + 16, qa_y, pw - 32, 34)
                bhv_bl = br_bl.collidepoint(mouse_pos)
                can_mk = can_lead_rank and c_obj.treasury >= 200
                pygame.draw.rect(screen, (78, 58, 28) if (can_mk and bhv_bl) else ((58, 44, 24) if can_mk else (36, 38, 38)), br_bl, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if can_mk else C_BORDER, br_bl, 1, border_radius=4)
                bl_lbl = "Thành lập Khối Liên minh (-£200 | Thưởng GDP, Quân & Tiền)" if can_lead_rank else "Cần Rank Vàng (Cường quốc) hoặc Bạc (Đại cường) để lập Khối!"
                bs_bl = fonts["sm"].render(bl_lbl, True, C_GOLD if can_mk else C_GREY)
                screen.blit(bs_bl, bs_bl.get_rect(center=br_bl.center))
                if bhv_bl and can_mk and m_down:
                    c_obj.treasury -= 200
                    c_obj.leads_bloc = True
                    c_obj.power_bloc_name = f"Khối {cname}"
                    if not hasattr(c_obj, "power_bloc"):
                        c_obj.power_bloc = set()
                    c_obj.power_bloc |= set(getattr(c_obj, "subjects", set()))
                    game_state.last_event = {
                        "title": "THÀNH LẬP KHỐI LIÊN MINH!",
                        "desc": f"Bạn đã thành lập {c_obj.power_bloc_name}!\n\nThưởng Chủ Khối đang kích hoạt:\n- +£25/tháng mỗi thành viên & chư hầu\n- Tăng GDP, Uy tín và Sức mạnh Quân đội theo quy mô Khối!",
                        "effect_text": "Chủ Khối Liên minh!",
                    }
                    pygame.time.wait(180)

        mod_y = py + ph - 114
        pygame.draw.rect(screen, (16, 24, 22), (px + 12, mod_y, pw - 24, 102), border_radius=5)
        pygame.draw.rect(screen, (62, 78, 72), (px + 12, mod_y, pw - 24, 102), 1, border_radius=5)
        pygame.draw.rect(screen, (58, 22, 28), (px + 13, mod_y + 1, pw - 26, 24), border_radius=4)
        text(screen, fonts, "sm", "CHỈ SỐ & TRẠNG THÁI (MODIFIERS)", px + 22, mod_y + 4, C_GOLD)

        mod_map = {
            "GBR": [("Đế quốc không bao giờ lặn", "+15% Uy tín", "20 năm"), ("Bá chủ Hải quân", "+20% Thương mại biển", "Thường trực")],
            "DAI": [("Dư chấn Tây Sơn", "-5% Ổn định ngắn hạn", "10 năm"), ("Vương triều Nguyễn", "+10% Quyền lực", "Thường trực")],
            "FRA": [("Di sản Cách mạng Pháp", "+10% Học thức", "15 năm"), ("Cường quốc Lục địa", "+15% Sức mạnh quân", "Thường trực")],
            "USA": [("Miền đất Hứa", "+20% Nhập cư", "30 năm"), ("Tiên phong Công nghiệp", "+15% GDP", "Thường trực")],
        }
        mods_list = mod_map.get(tag, [("Ổn định Kinh tế", "+5% Tăng trưởng GDP", "5 năm"), ("Hành chính Cơ bản", "+5% Thuế nội địa", "Thường trực")])
        my2 = mod_y + 32
        for mt, md, mtime in mods_list[:2]:
            text(screen, fonts, "sm", f"• {mt}: {md}", px + 22, my2, C_WHITE)
            ts_m = fonts["sm"].render(mtime, True, C_GOLD_DIM)
            screen.blit(ts_m, (px + pw - ts_m.get_width() - 22, my2))
            my2 += 30
        return

    # ================================================================
    # TAB 2: NGOẠI GIAO TÍCH HỢP NGAY TRONG CỬA SỔ 1 QUỐC GIA
    # ================================================================
    if _profile_tab == "diplomacy" and player:
        rel = player.relations.get(tag, 0)
        rel_col = get_relations_color(rel)
        at_war = tag in player.at_war_with
        allied = tag in player.allies
        has_trade = tag in player.trade_agreements
        has_nap = tag in player.non_aggression_pacts
        has_def = tag in player.defense_pacts
        is_subj = tag in player.subjects
        is_my_overlord = player.tag in getattr(c_obj, "subjects", set())

        fl_sm = get_flag(tag, getattr(c_obj, "government", "default"), (48, 30), game_state=game_state)
        if fl_sm:
            screen.blit(fl_sm, (px + 16, body_y + 4))
        text(screen, fonts, "med", f"Quan hệ: {rel:+d}", px + 74, body_y + 4, rel_col)
        status_txt = (
            "Đang CHIẾN TRANH ĐỘC LẬP" if (at_war and is_my_overlord)
            else ("Đang CHIẾN TRANH" if at_war
            else ("MẪU QUỐC (CHỦ THỂ)" if is_my_overlord
            else ("CHƯ HẦU & LIÊN MINH" if (is_subj and allied)
            else ("CHƯ HẦU" if is_subj
            else ("ĐỒNG MINH" if allied else "Trung lập")))))
        )
        text(screen, fonts, "sm", f"Trạng thái: {status_txt}  |  Quân địch: {c_obj.army_size // 1000}k", px + 74, body_y + 24, C_GOLD if is_my_overlord else C_GREY)

        bw_rel = pw - 32
        pygame.draw.rect(screen, (32, 36, 40), (px + 16, body_y + 44, bw_rel, 10), border_radius=4)
        fw_rel = int(bw_rel * max(0.0, min(1.0, (rel + 100) / 200.0)))
        if fw_rel > 0:
            pygame.draw.rect(screen, rel_col, (px + 16, body_y + 44, fw_rel, 10), border_radius=4)
        pygame.draw.rect(screen, C_GOLD_DIM, (px + 16, body_y + 44, bw_rel, 10), 1, border_radius=4)

        if not hasattr(player, "improving_relations") or not isinstance(player.improving_relations, set):
            player.improving_relations = set()
        if not hasattr(player, "damaging_relations") or not isinstance(player.damaging_relations, set):
            player.damaging_relations = set()
        is_improving = tag in player.improving_relations
        is_damaging = tag in player.damaging_relations

        def _do_improve():
            if tag in player.improving_relations:
                player.improving_relations.discard(tag)
            else:
                player.improving_relations.add(tag)
                player.damaging_relations.discard(tag)
        def _do_decrease():
            if tag in player.damaging_relations:
                player.damaging_relations.discard(tag)
            else:
                player.damaging_relations.add(tag)
                player.improving_relations.discard(tag)
        def _do_trade_ag():
            player.trade_agreements.add(tag); c_obj.trade_agreements.add(player.tag)
            player.relations[tag] = min(100, rel + 10)
            player.treasury += 25; c_obj.treasury += 25
        def _do_nap():
            player.non_aggression_pacts.add(tag); c_obj.non_aggression_pacts.add(player.tag)
            player.relations[tag] = min(100, rel + 5)
        def _do_def():
            player.defense_pacts.add(tag); c_obj.defense_pacts.add(player.tag)
            player.relations[tag] = min(100, rel + 15)
        def _do_ally():
            if allied:
                player.allies.discard(tag); c_obj.allies.discard(player.tag)
                player.relations[tag] = max(-100, rel - 15)
            else:
                player.allies.add(tag); c_obj.allies.add(player.tag)
                player.relations[tag] = min(100, rel + 20)
        def _do_bribe():
            player.treasury -= 50
            player.relations[tag] = min(100, rel + 25)
        def _do_invest():
            player.treasury -= 100
            c_obj.gdp += 5; player.gdp += 2
            player.relations[tag] = min(100, rel + 10)
        def _do_war():
            import game_ui as _g_wc
            _g_wc._pending_war_confirm = {"target_tag": tag, "is_independence": is_my_overlord}
        def _do_peace():
            from engine.infamy import handle_post_war_infamy_reset
            player.at_war_with.discard(tag); c_obj.at_war_with.discard(player.tag)
            pair = tuple(sorted((player.tag, tag)))
            ended_w = game_state.active_wars.pop(pair, None)
            handle_post_war_infamy_reset(
                game_state, is_white_peace=True, war_info=ended_w, involved_tags=(player.tag, tag)
            )
            game_state.needs_map_update = True
            game_state.full_map_rebuild = True
        def _do_vassal():
            from engine.diplomacy import can_diplomatically_vassalize
            from engine.game_state import make_vassal
            from engine.infamy import add_infamy
            ok_v, msg_v = can_diplomatically_vassalize(player, c_obj, game_state, eff_rel=eff_rel, infl_avail=infl_avail)
            if not ok_v:
                push_toast("Không thể Ép Chư hầu", msg_v, color=(235, 110, 100))
                return
            _, freed_subs = make_vassal(game_state, player.tag, tag, rel_boost=20)
            add_infamy(player, 8.0, f"Bảo hộ chư hầu {cname}", game_state)
            sub_txt = f" ({', '.join(freed_subs[:2])} độc lập!)" if freed_subs else " (+8 Tai tiếng)"
            push_toast(f"Chư hầu mới: {cname}", f"Đã vào Khối & Liên minh{sub_txt}", color=(230, 195, 78))
        def _do_bloc_action():
            p_rank_cls = get_country_rank(player, game_state)[1]
            if not getattr(player, "leads_bloc", False):
                if p_rank_cls in ("great_power", "major_power") and player.treasury >= 200:
                    player.treasury -= 200
                    player.leads_bloc = True
                    player.power_bloc_name = f"Khối {get_country_display_name(player.tag, player.tag)}"
                    if not hasattr(player, "power_bloc"):
                        player.power_bloc = set()
                    player.power_bloc |= set(getattr(player, "subjects", set()))
            else:
                if not hasattr(player, "power_bloc"):
                    player.power_bloc = set()
                player.power_bloc.add(tag)
                player.allies.add(tag); c_obj.allies.add(player.tag)
                player.relations[tag] = min(100, rel + 15)

        from engine.ai import get_ai_diplomacy_bonus
        from engine.influence import calculate_influence, INFLUENCE_COSTS
        ai_bonus = get_ai_diplomacy_bonus(game_state)
        eff_rel = rel + ai_bonus
        infl_info = calculate_influence(player, game_state)
        infl_avail = infl_info["available"]
        p_rank_cls_d = get_country_rank(player, game_state)[1]
        can_rank_bloc = p_rank_cls_d in ("great_power", "major_power")
        in_my_bloc = tag in getattr(player, "power_bloc", set())
        bloc_cost_inf = INFLUENCE_COSTS["bloc"]
        bloc_btn_lbl = ("Đã trong Khối [OK]" if in_my_bloc else f"Mời vào Khối ({bloc_cost_inf} NG)") if getattr(player, "leads_bloc", False) else ("Tạo Khối (-£200)" if can_rank_bloc else "Cần Rank Vàng/Bạc")
        bloc_btn_ok = (not in_my_bloc and eff_rel >= 20 and not at_war and infl_avail >= bloc_cost_inf) if getattr(player, "leads_bloc", False) else (can_rank_bloc and player.treasury >= 200)

        def _do_annex_vassal():
            from engine.game_state import annex_vassal
            if player.treasury < 200:
                return
            player.treasury -= 200
            ok_a, msg_a = annex_vassal(game_state, player.tag, tag)
            if ok_a:
                import game_ui as _g_av
                _g_av._profile_tag = None
                game_state.last_event = {
                    "title": f"SÁP NHẬP CHƯ HẦU {cname.upper()}!",
                    "desc": msg_a,
                    "effect_text": "Lãnh thổ đã hợp nhất!",
                }
        def _do_release_vassal():
            from engine.game_state import grant_independence
            ok_r, _ = grant_independence(game_state, player.tag, tag, keep_ally=False)
            if ok_r:
                player.relations[tag] = min(100, rel + 25)
                game_state.last_event = {
                    "title": f"TRAO TRẢ ĐỘC LẬP CHO {cname.upper()}!",
                    "desc": f"Bạn đã chính thức trao trả độc lập hoàn toàn cho {cname}.\nQuan hệ ngoại giao tăng +25 và quốc kỳ/biên giới đã được cập nhật.",
                    "effect_text": "Trao trả độc lập thành công!",
                }

        def _do_ask_independence():
            from engine.game_state import grant_independence
            ov_power = max(1.0, float(c_obj.army_size) + c_obj.prestige * 500.0)
            my_power = float(player.army_size) + player.prestige * 500.0
            ratio_p = my_power / ov_power
            ov_busy = bool(getattr(c_obj, "at_war_with", None))
            score_ind = eff_rel + (25 if ov_busy else 0) + int(min(45, ratio_p * 55))
            if score_ind >= 80:
                grant_independence(game_state, tag, player.tag, keep_ally=True)
                player.relations[tag] = min(100, rel + 10)
                player.prestige += 15
                game_state.last_event = {
                    "title": "ĐỘC LẬP HÒA BÌNH!",
                    "desc": f"{cname} đã chấp thuận trao trả độc lập hòa bình cho quốc gia bạn!\n\nBạn đã chính thức trở thành quốc gia độc lập (+15 Uy tín), gỡ cờ thuộc địa và giữ quan hệ đồng minh hữu hảo.",
                    "effect_text": "Hoan hô Độc lập!",
                }
            else:
                player.relations[tag] = max(-100, rel - 15)
                game_state.last_event = {
                    "title": f"{cname.upper()} TỪ CHỐI TRAO TRẢ ĐỘC LẬP!",
                    "desc": (
                        f"{cname} đã khước từ yêu cầu độc lập của bạn (Điểm thuyết phục: {score_ind}/80).\n\n"
                        f"Gợi ý để giành Độc lập:\n"
                        f"- Tăng quan hệ (>= +60) và xây dựng Quân đội/Uy tín mạnh hơn rồi xin lại\n"
                        f"- Hoặc vào tab [Thương lượng] -> [Đất đai & Khối] để mua/đàm phán 'Trao trả Độc lập'\n"
                        f"- Hoặc phát động [Chiến tranh Độc lập!] và chọn điều khoản 'Giành Độc lập' khi thắng trận!"
                    ),
                    "effect_text": "Quan hệ -15",
                }

        war_vassal_btns = [
            ("Chiến tranh Độc lập!" if is_my_overlord else "Tuyên Chiến!", not at_war, _do_war, (152, 34, 34) if is_my_overlord else (142, 34, 34)),
            ("Đề nghị Hòa bình", at_war, _do_peace, (44, 88, 62)),
        ]
        vassal_tip = None
        if is_subj:
            war_vassal_btns.extend([
                ("Sáp nhập Chư hầu (-£200)", eff_rel >= 50 and not at_war and player.treasury >= 200, _do_annex_vassal, (118, 72, 26)),
                ("Trao trả Độc lập", not at_war, _do_release_vassal, (52, 74, 92)),
            ])
        elif is_my_overlord:
            war_vassal_btns.append(
                ("Xin Trao trả Độc lập", not at_war, _do_ask_independence, (46, 98, 72))
            )
        else:
            from engine.diplomacy import can_diplomatically_vassalize
            v_inf_c = INFLUENCE_COSTS["vassalize"]
            can_vass, vassal_tip = can_diplomatically_vassalize(
                player, c_obj, game_state, eff_rel=eff_rel, infl_avail=infl_avail
            )
            war_vassal_btns.append(
                (f"Ép Chư hầu ({v_inf_c} NG)", can_vass, _do_vassal, (78, 50, 92))
            )

        c_imp = INFLUENCE_COSTS["improve"]
        c_dmg = INFLUENCE_COSTS["damage"]
        c_trd = INFLUENCE_COSTS["trade"]
        c_nap = INFLUENCE_COSTS["nap"]
        c_def = INFLUENCE_COSTS["defense"]
        c_aly = INFLUENCE_COSTS["ally"]

        sections = [
            (f"QUAN HỆ  (Ảnh hưởng còn: {infl_avail:+d} / {infl_info['max']})", [
                ("Ngừng Cải thiện (+2/L)" if is_improving else f"Cải thiện (+2/L · {c_imp} NG)", not at_war and (is_improving or infl_avail >= c_imp), _do_improve, (46, 114, 68) if is_improving else (34, 78, 52)),
                ("Ngừng Làm xấu (-2/L)" if is_damaging else f"Làm xấu (-2/L · {c_dmg} NG)",     not at_war and (is_damaging or infl_avail >= c_dmg), _do_decrease, (124, 52, 42) if is_damaging else (86, 48, 38)),
                ("Hối lộ (-£50, +25 QH)", player.treasury >= 50 and not at_war, _do_bribe, (62, 68, 34)),
                ("Đầu tư (-£100, +GDP)",  player.treasury >= 100 and eff_rel >= 10 and not at_war, _do_invest, (38, 68, 86)),
            ]),
            ("HIỆP ƯỚC & KHỐI LIÊN MINH", [
                (f"HT Thương mại ({c_trd} NG)" + (" [OK]" if has_trade else ""), eff_rel >= 0 and not at_war and not has_trade and infl_avail >= c_trd, _do_trade_ag, (34, 76, 56)),
                (f"Không Xâm lược ({c_nap} NG)" + (" [OK]" if has_nap else ""), eff_rel >= 0 and not at_war and not has_nap and infl_avail >= c_nap, _do_nap, (46, 62, 86)),
                (f"Phòng thủ ({c_def} NG)" + (" [OK]" if has_def else ""), eff_rel >= 25 and not at_war and not has_def and infl_avail >= c_def, _do_def, (44, 76, 54)),
                ("Hủy Liên minh" if allied else f"Liên minh ({c_aly} NG)", allied or (eff_rel >= 45 and not at_war and infl_avail >= c_aly), _do_ally, (86, 68, 28)),
                (bloc_btn_lbl, bloc_btn_ok, _do_bloc_action, (72, 54, 96)),
                ("Mở Thương lượng »", True, lambda: None, (84, 62, 26)),
            ]),
            ("CHIẾN TRANH & CHƯ HẦU", war_vassal_btns),
        ]

        dy = body_y + 64
        col_bw = (pw - 40) // 2
        btn_hover_tip = None
        for sec_title, btns in sections:
            text(screen, fonts, "sm", f"— {sec_title} —", px + 16, dy, C_GOLD)
            dy += 20
            for bi, (blbl, ben, bcb, bcol) in enumerate(btns):
                bx_b = px + 16 + (bi % 2) * (col_bw + 8)
                by_b = dy + (bi // 2) * 36
                br = pygame.Rect(bx_b, by_b, col_bw, 30)
                bhv = br.collidepoint(mouse_pos)
                bg = (tuple(min(255, c + 20) for c in bcol) if bhv else bcol) if ben else (34, 38, 38)
                pygame.draw.rect(screen, bg, br, border_radius=4)
                pygame.draw.rect(screen, C_GOLD if (bhv and ben) else (62, 74, 68), br, 1, border_radius=4)
                bs = fonts["sm"].render(blbl, True, C_WHITE if ben else C_GREY)
                screen.blit(bs, bs.get_rect(center=br.center))
                if bhv and blbl.startswith("Ép Chư hầu") and vassal_tip:
                    btn_hover_tip = vassal_tip
                if bhv and ben and m_down:
                    if blbl.startswith("Mở Thương lượng"):
                        _profile_tab = "trade"
                    else:
                        bcb()
                    pygame.time.wait(180)
            dy += ((len(btns) + 1) // 2) * 36 + 8
        if btn_hover_tip:
            draw_build_tooltip(screen, fonts, btn_hover_tip, mouse_pos[0], mouse_pos[1])
        return

    # ================================================================
    # TAB 3: ĐÀM PHÁN THƯƠNG MẠI / HIỆP ƯỚC ĐA DẠNG + CHỌN ĐÚNG BANG NHƯỢNG / MUA TRỰC TIẾP TRÊN BẢN ĐỒ!
    # ================================================================
    if _profile_tab == "trade" and player:
        global _trade_cat, _trade_give_states, _trade_buy_states, _trade_land_scroll
        if "_trade_give_states" not in globals():
            _trade_give_states = set()
        if "_trade_buy_states" not in globals():
            _trade_buy_states = set()
        if "_trade_land_target" not in globals() or globals().get("_trade_land_target") != tag:
            globals()["_trade_land_target"] = tag
            _trade_give_states.clear()
            _trade_buy_states.clear()
            _trade_land_scroll = 0
        if "_trade_land_scroll" not in globals():
            _trade_land_scroll = 0

        from engine.game_state import transfer_owner_provinces_in_state, get_country_owned_states
        from engine.infamy import ensure_infamy_attr, get_infamy_tier, add_infamy

        rel = player.relations.get(tag, 0)
        my_owned_sts = get_country_owned_states(game_state, player.tag)
        en_owned_sts = get_country_owned_states(game_state, tag)
        my_owned_names = {s.name for s in my_owned_sts}
        en_owned_names = {s.name for s in en_owned_sts}
        _trade_give_states &= my_owned_names
        _trade_buy_states &= en_owned_names

        p_rank_t = get_country_rank(player, game_state)[1]
        can_bloc_inv = getattr(player, "leads_bloc", False) and (p_rank_t in ("great_power", "major_power")) and tag not in getattr(player, "power_bloc", set())

        all_offers = [
            # Nhóm 1: Tài chính & Hàng hóa
            ("econ",  "gold_150",  "Tặng £150 tiền mặt",      +20, player.treasury >= 150),
            ("econ",  "gold_400",  "Tặng £400 tiền mặt",      +46, player.treasury >= 400),
            ("econ",  "gold_1000", "Tặng £1,000 viện trợ",    +95, player.treasury >= 1000),
            ("econ",  "goods_raw", "Xuất Lúa/Nông (+GDP họ)", +20, True),
            ("econ",  "goods_ind", "Xuất Thép/Công nghiệp",   +28, player.gdp >= 15),
            ("econ",  "tech_share","Chia sẻ Công nghệ (+RP)", +32, len(getattr(player, "technologies", [])) >= 1 or getattr(player, "literacy", 0) >= 0.25),
            # Nhóm 2: Ngoại giao & Quân sự
            ("diplo", "nap_offer", "Cam kết Không xâm lược",  +16, tag not in player.at_war_with),
            ("diplo", "guar_offer","Đảm bảo Độc lập",         +22, tag not in player.at_war_with),
            ("diplo", "def_offer", "Ký Phòng thủ Chung",      +26, tag not in player.at_war_with),
            ("diplo", "trd_offer", "Mở Hiệp ước Thương mại",  +18, tag not in player.trade_agreements),
            ("diplo", "mil_aid",   "Viện trợ 5,000 Quân",     +42, player.army_size >= 10000),
            # Nhóm 3: Lãnh thổ & Khối (Bang nhượng chọn trực tiếp bên dưới / trên bản đồ!)
            ("land",  "pay_debt",  "Bảo lãnh Nợ & Đầu tư",    +35, player.treasury >= 250),
        ]

        all_demands = [
            # Nhóm 1: Tài chính & Hàng hóa
            ("econ",  "req_g150",  "Nhận £150 tiền mặt",      -22, c_obj.treasury >= 150),
            ("econ",  "req_g400",  "Nhận £400 tiền mặt",      -52, c_obj.treasury >= 400),
            ("econ",  "req_g1000", "Nhận £1,000 chiến phí",  -105, c_obj.treasury >= 1000),
            ("econ",  "req_food",  "Nhập Nông sản (+Dân)",    -20, True),
            ("econ",  "req_goods", "Nhập Thép/Hàng (+4 GDP)", -26, True),
            ("econ",  "req_tech",  "Mua Công nghệ (+25% RP)", -34, True),
            # Nhóm 2: Ngoại giao & Quân sự
            ("diplo", "req_trd",   "Ký Hiệp ước Thương mại",  -16, tag not in player.trade_agreements),
            ("diplo", "req_nap",   "Ký Không xâm lược",       -15, tag not in player.non_aggression_pacts),
            ("diplo", "req_def",   "Ký Phòng thủ Chung",      -26, tag not in player.defense_pacts and tag not in player.at_war_with),
            ("diplo", "req_ally",  "Ký Liên minh Quân sự",    -36, tag not in player.allies and tag not in player.at_war_with),
            ("diplo", "req_troop", "Điều 5,000 Quân hỗ trợ",  -44, c_obj.army_size >= 8000),
            # Nhóm 3: Lãnh thổ & Chư hầu (Bang mua chọn trực tiếp bên dưới / trên bản đồ!)
            ("land",  "req_bloc",  "Gia nhập Khối Liên minh",    -42, can_bloc_inv),
            (
                ("land", "req_indep", "Trao trả Độc lập", -65, True)
                if player.tag in getattr(c_obj, "subjects", set())
                else ("land", "req_vassal", "Trở thành Chư hầu của ta", -78, tag not in player.subjects)
            ),
        ]

        # 3 Tab lọc nhóm điều khoản gọn ngay đầu tab Thương lượng!
        if _trade_cat not in ("econ", "diplo", "land"):
            _trade_cat = "econ"
        cat_tabs = [("econ", "Tài chính & Hàng"), ("diplo", "Ngoại giao & Quân"), ("land", "Đất đai & Khối")]
        cw_t = (pw - 36) // 3
        for ci_t, (cid_t, clbl_t) in enumerate(cat_tabs):
            cr_t = pygame.Rect(px + 12 + ci_t * (cw_t + 6), body_y + 2, cw_t, 26)
            csel_t = (_trade_cat == cid_t)
            chv_t = cr_t.collidepoint(mouse_pos)
            pygame.draw.rect(screen, (72, 30, 36) if csel_t else ((36, 52, 46) if chv_t else (24, 36, 32)), cr_t, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if csel_t else (58, 72, 66), cr_t, 1, border_radius=4)
            cs_t = fonts["sm"].render(clbl_t, True, C_GOLD if csel_t else C_WHITE)
            screen.blit(cs_t, cs_t.get_rect(center=cr_t.center))
            if chv_t and m_down:
                _trade_cat = cid_t
                pygame.time.wait(120)

        vis_offers = [x for x in all_offers if x[0] == _trade_cat]
        vis_demands = [x for x in all_demands if x[0] == _trade_cat]

        col_w2 = (pw - 34) // 2
        lx_t = px + 12
        rx_t = px + 22 + col_w2
        hdr_y = body_y + 34

        tot_off_cnt = len(_trade_offer) + len(_trade_give_states)
        tot_dem_cnt = len(_trade_demand) + len(_trade_buy_states)
        pygame.draw.rect(screen, (32, 62, 46), (lx_t, hdr_y, col_w2, 24), border_radius=3)
        text(screen, fonts, "sm", f"TA ĐƯA RA ({tot_off_cnt} đã chọn)", lx_t + 8, hdr_y + 4, (140, 235, 165))
        pygame.draw.rect(screen, (72, 34, 38), (rx_t, hdr_y, col_w2, 24), border_radius=3)
        text(screen, fonts, "sm", f"TA YÊU CẦU ({tot_dem_cnt} đã chọn)", rx_t + 8, hdr_y + 4, (245, 165, 155))

        ty0 = hdr_y + 30
        for idx_o, (_, aid, albl, aval, aok) in enumerate(vis_offers):
            r = pygame.Rect(lx_t, ty0 + idx_o * 36, col_w2, 30)
            sel = aid in _trade_offer
            hv = r.collidepoint(mouse_pos)
            bg = (36, 78, 52) if sel else ((36, 52, 46) if (hv and aok) else (26, 36, 33))
            pygame.draw.rect(screen, bg, r, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if sel else (58, 72, 66), r, 1, border_radius=4)
            text(screen, fonts, "sm", ("• " if sel else "") + albl[:22], r.x + 6, r.y + 6, C_WHITE if aok else C_GREY)
            sc_s = fonts["sm"].render(f"+{aval}", True, (115, 225, 145))
            screen.blit(sc_s, (r.right - sc_s.get_width() - 6, r.y + 6))
            if hv and aok and m_down:
                if sel: _trade_offer.discard(aid)
                else: _trade_offer.add(aid)
                pygame.time.wait(140)

        for idx_d, (_, aid, albl, aval, aok) in enumerate(vis_demands):
            r = pygame.Rect(rx_t, ty0 + idx_d * 36, col_w2, 30)
            sel = aid in _trade_demand
            hv = r.collidepoint(mouse_pos)
            bg = (88, 42, 46) if sel else ((44, 38, 40) if (hv and aok) else (26, 36, 33))
            pygame.draw.rect(screen, bg, r, border_radius=4)
            pygame.draw.rect(screen, C_GOLD if sel else (58, 72, 66), r, 1, border_radius=4)
            text(screen, fonts, "sm", ("• " if sel else "") + albl[:22], r.x + 6, r.y + 6, C_WHITE if aok else C_GREY)
            sc_s = fonts["sm"].render(f"{aval}", True, (240, 125, 115))
            screen.blit(sc_s, (r.right - sc_s.get_width() - 6, r.y + 6))
            if hv and aok and m_down:
                if sel: _trade_demand.discard(aid)
                else: _trade_demand.add(aid)
                pygame.time.wait(140)

        # CHỌN ĐÚNG BANG NHƯỢNG / MUA TRỰC TIẾP (CẢ TRONG DANH SÁCH LẪN CLICK THẲNG TRÊN BẢN ĐỒ!)
        if _trade_cat == "land":
            ly_pick = ty0 + 74
            pygame.draw.rect(screen, (22, 42, 36), (px + 12, ly_pick, pw - 24, 24), border_radius=4)
            pygame.draw.rect(screen, C_GOLD_DIM, (px + 12, ly_pick, pw - 24, 24), 1, border_radius=4)
            text(screen, fonts, "sm", "Click thẳng BẢN ĐỒ bên phải để chọn bang nhượng (XANH) / mua (VÀNG)!", px + 18, ly_pick + 4, (140, 235, 165))

            my_sorted = sorted(my_owned_sts, key=lambda s: (0 if s.name in _trade_give_states else 1, s.name))
            en_sorted = sorted(en_owned_sts, key=lambda s: (0 if s.name in _trade_buy_states else 1, s.name))
            max_rows_l = 4
            max_sc_l = max(0, max(len(my_sorted), len(en_sorted)) - max_rows_l)
            _trade_land_scroll = max(0, min(_trade_land_scroll, max_sc_l))

            list_y_l = ly_pick + 28
            text(screen, fonts, "sm", f"Nhượng bang ta (+65/bang · {len(_trade_give_states)}):", lx_t, list_y_l, (130, 225, 155))
            text(screen, fonts, "sm", f"Mua bang họ (-60/bang · {len(_trade_buy_states)}):", rx_t, list_y_l, C_GOLD)
            if max_sc_l > 0:
                up_l = pygame.Rect(px + pw - 56, list_y_l - 2, 20, 18)
                dn_l = pygame.Rect(px + pw - 32, list_y_l - 2, 20, 18)
                for rb_l, lb_l, dl_l in [(up_l, "^", -2), (dn_l, "v", 2)]:
                    hv_l = rb_l.collidepoint(mouse_pos)
                    pygame.draw.rect(screen, (62, 46, 36) if hv_l else (34, 42, 38), rb_l, border_radius=3)
                    screen.blit(fonts["sm"].render(lb_l, True, C_GOLD), fonts["sm"].render(lb_l, True, C_GOLD).get_rect(center=rb_l.center))
                    if hv_l and m_down:
                        _trade_land_scroll = max(0, min(max_sc_l, _trade_land_scroll + dl_l))
                        pygame.time.wait(110)

            ry_l = list_y_l + 20
            for ri in range(max_rows_l):
                idx_st = _trade_land_scroll + ri
                # Cột trái: Bang của ta để nhượng
                if idx_st < len(my_sorted):
                    st_m = my_sorted[idx_st]
                    is_g = st_m.name in _trade_give_states
                    can_g = is_g or (len(my_sorted) - len(_trade_give_states) > 1)
                    rm = pygame.Rect(lx_t, ry_l + ri * 26, col_w2, 23)
                    hm = rm.collidepoint(mouse_pos)
                    pygame.draw.rect(screen, (36, 92, 56) if is_g else ((34, 52, 46) if (hm and can_g) else (22, 34, 30)), rm, border_radius=3)
                    pygame.draw.rect(screen, C_GOLD if is_g else (54, 70, 64), rm, 1, border_radius=3)
                    dn_m = st_m.display_name if not callable(getattr(st_m, "display_name", None)) else st_m.display_name()
                    text(screen, fonts, "sm", ("[x] " if is_g else "") + dn_m[:18], rm.x + 6, rm.y + 3, C_WHITE if can_g else C_GREY)
                    if hm and can_g and m_down:
                        if is_g: _trade_give_states.discard(st_m.name)
                        else: _trade_give_states.add(st_m.name)
                        pygame.time.wait(130)
                # Cột phải: Bang của họ để mua
                if idx_st < len(en_sorted):
                    st_e = en_sorted[idx_st]
                    is_b = st_e.name in _trade_buy_states
                    can_b = is_b or (len(en_sorted) - len(_trade_buy_states) > 1)
                    re_r = pygame.Rect(rx_t, ry_l + ri * 26, col_w2, 23)
                    he = re_r.collidepoint(mouse_pos)
                    pygame.draw.rect(screen, (96, 74, 28) if is_b else ((46, 42, 34) if (he and can_b) else (22, 34, 30)), re_r, border_radius=3)
                    pygame.draw.rect(screen, C_GOLD if is_b else (54, 70, 64), re_r, 1, border_radius=3)
                    dn_e = st_e.display_name if not callable(getattr(st_e, "display_name", None)) else st_e.display_name()
                    text(screen, fonts, "sm", ("[x] " if is_b else "") + dn_e[:18], re_r.x + 6, re_r.y + 3, C_WHITE if can_b else C_GREY)
                    if he and can_b and m_down:
                        if is_b: _trade_buy_states.discard(st_e.name)
                        else: _trade_buy_states.add(st_e.name)
                        pygame.time.wait(130)

        # Tổng hợp điểm từ TẤT CẢ 3 nhóm + Bang đã chọn + Phạt Tai tiếng (Infamy)!
        offer_score = sum(v for _, aid, _, v, _ in all_offers if aid in _trade_offer) + len(_trade_give_states) * 65
        demand_score = sum(v for _, aid, _, v, _ in all_demands if aid in _trade_demand) - len(_trade_buy_states) * 60
        rel_bonus = int(rel * 0.35)
        prestige_bonus = 12 if player.prestige > c_obj.prestige * 1.5 else 0
        inf_pen = get_infamy_tier(ensure_infamy_attr(player))[4]
        total_accept = offer_score + demand_score + rel_bonus + prestige_bonus + inf_pen

        sum_y = py + ph - 110
        pygame.draw.rect(screen, (16, 24, 22), (px + 12, sum_y, pw - 24, 98), border_radius=5)
        pygame.draw.rect(screen, C_GOLD_DIM, (px + 12, sum_y, pw - 24, 98), 1, border_radius=5)

        acc_ok = (tot_off_cnt + tot_dem_cnt > 0) and (total_accept >= 0)
        acc_col = (105, 225, 140) if total_accept >= 0 else (240, 110, 105)
        acc_lbl = "CHẤP NHẬN!" if total_accept >= 0 else "TỪ CHỐI (Cần đề nghị thêm)"
        inf_s_t = f" + Tai tiếng({inf_pen:+d})" if inf_pen < 0 else ""
        text(screen, fonts, "sm", f"QH({rel_bonus:+d}) + UT({prestige_bonus:+d}) + Đưa({offer_score:+d}) + Đòi({demand_score:+d}){inf_s_t}", px + 20, sum_y + 8, C_GREY)
        text(screen, fonts, "med", f"Điểm chấp thuận: {total_accept:+d} — {acc_lbl}", px + 20, sum_y + 28, acc_col)

        send_r = pygame.Rect(px + 20, sum_y + 58, 282, 32)
        clr_r = pygame.Rect(px + 310, sum_y + 58, 128, 32)
        shv = send_r.collidepoint(mouse_pos)
        chv2 = clr_r.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (44, 102, 62) if (acc_ok and shv) else ((32, 74, 46) if acc_ok else (40, 42, 42)), send_r, border_radius=4)
        pygame.draw.rect(screen, C_GOLD if acc_ok else C_BORDER, send_r, 1, border_radius=4)
        ss = fonts["med"].render("Gửi Đề Nghị Hiệp Ước", True, C_WHITE if acc_ok else C_GREY)
        screen.blit(ss, ss.get_rect(center=send_r.center))

        pygame.draw.rect(screen, (62, 42, 42) if chv2 else (42, 34, 34), clr_r, border_radius=4)
        pygame.draw.rect(screen, C_GOLD_DIM, clr_r, 1, border_radius=4)
        cs2 = fonts["sm"].render("Xóa chọn", True, C_WHITE)
        screen.blit(cs2, cs2.get_rect(center=clr_r.center))

        if chv2 and m_down:
            _trade_offer.clear(); _trade_demand.clear()
            _trade_give_states.clear(); _trade_buy_states.clear()
            pygame.time.wait(150)
        elif shv and acc_ok and m_down:
            summary_parts = []
            for gk, gval in [("gold_150", 150), ("gold_400", 400), ("gold_1000", 1000)]:
                if gk in _trade_offer and player.treasury >= gval:
                    player.treasury -= gval; c_obj.treasury += gval; summary_parts.append(f"-£{gval}")
            if "goods_raw" in _trade_offer:
                c_obj.gdp += 3; player.treasury += 35; summary_parts.append("Xuất Nông sản")
            if "goods_ind" in _trade_offer:
                c_obj.gdp += 5; player.treasury += 55; summary_parts.append("Xuất Công nghiệp")
            if "tech_share" in _trade_offer:
                c_obj.research_points = getattr(c_obj, "research_points", 0) + 25; summary_parts.append("Chia sẻ Công nghệ")
            if "nap_offer" in _trade_offer:
                player.non_aggression_pacts.add(tag); c_obj.non_aggression_pacts.add(player.tag); summary_parts.append("Không xâm lược")
            if "guar_offer" in _trade_offer:
                player.guarantees.add(tag); summary_parts.append("Đảm bảo Độc lập")
            if "def_offer" in _trade_offer:
                player.defense_pacts.add(tag); c_obj.defense_pacts.add(player.tag); summary_parts.append("Phòng thủ Chung")
            if "trd_offer" in _trade_offer:
                player.trade_agreements.add(tag); c_obj.trade_agreements.add(player.tag); summary_parts.append("HT Thương mại")
            if "mil_aid" in _trade_offer and player.army_size >= 10000:
                player.army_size -= 5000; c_obj.army_size += 5000; summary_parts.append("Viện trợ 5k Quân")
            if "pay_debt" in _trade_offer and player.treasury >= 250:
                player.treasury -= 250; c_obj.treasury += 250; c_obj.gdp += 4; summary_parts.append("Đầu tư £250")

            # Chuyển ĐÚNG các bang mà người chơi đã chọn nhượng!
            for sn_g in list(_trade_give_states):
                if len(get_country_owned_states(game_state, player.tag)) <= 1:
                    break
                so = game_state.states.get(sn_g)
                if so and transfer_owner_provinces_in_state(game_state, so, player.tag, tag) > 0:
                    game_state.needs_map_update = True
                    dn_s = so.display_name if not callable(getattr(so, "display_name", None)) else so.display_name()
                    summary_parts.append(f"Nhượng {dn_s}")

            for rk, rval in [("req_g150", 150), ("req_g400", 400), ("req_g1000", 1000)]:
                if rk in _trade_demand:
                    amt = min(rval, max(0, int(c_obj.treasury)))
                    c_obj.treasury -= amt; player.treasury += amt; summary_parts.append(f"+£{amt}")
            if "req_food" in _trade_demand:
                player.population = round(player.population * 1.015, 2); summary_parts.append("+1.5% Dân số")
            if "req_goods" in _trade_demand:
                player.gdp += 4; summary_parts.append("+4 GDP Hàng nhập")
            if "req_tech" in _trade_demand:
                player.research_points = getattr(player, "research_points", 0) + 25; summary_parts.append("+25% Điểm Nghiên cứu")
            if "req_trd" in _trade_demand:
                player.trade_agreements.add(tag); c_obj.trade_agreements.add(player.tag); summary_parts.append("HT Thương mại")
            if "req_nap" in _trade_demand:
                player.non_aggression_pacts.add(tag); c_obj.non_aggression_pacts.add(player.tag); summary_parts.append("Không xâm lược")
            if "req_def" in _trade_demand:
                player.defense_pacts.add(tag); c_obj.defense_pacts.add(player.tag); summary_parts.append("Phòng thủ Chung")
            if "req_ally" in _trade_demand:
                player.allies.add(tag); c_obj.allies.add(player.tag); summary_parts.append("Liên minh")
            if "req_troop" in _trade_demand and c_obj.army_size >= 8000:
                c_obj.army_size -= 5000; player.army_size += 5000; summary_parts.append("+5k Quân viện trợ")
            if "req_bloc" in _trade_demand and can_bloc_inv:
                player.power_bloc.add(tag); player.allies.add(tag); c_obj.allies.add(player.tag); summary_parts.append("Gia nhập Khối Liên minh")
            if "req_indep" in _trade_demand and player.tag in getattr(c_obj, "subjects", set()):
                from engine.game_state import grant_independence
                grant_independence(game_state, tag, player.tag, keep_ally=False)
                player.prestige += 15
                summary_parts.append("Chính thức Độc lập! (+15 Uy tín)")
            if "req_vassal" in _trade_demand:
                from engine.game_state import make_vassal
                _, freed_subs = make_vassal(game_state, player.tag, tag, rel_boost=10)
                add_infamy(player, 8.0, f"Thu phục chư hầu {cname}", game_state)
                summary_parts.append("Chư hầu & Liên minh (Cờ Canton)")
                if freed_subs:
                    summary_parts.append(f"Thuộc địa cũ độc lập: {', '.join(freed_subs[:3])}")

            # Chuyển ĐÚNG các bang mà người chơi đã chọn mua!
            bought_n = 0
            for sn_b in list(_trade_buy_states):
                if len(get_country_owned_states(game_state, tag)) <= 1:
                    break
                st_obj = game_state.states.get(sn_b)
                if st_obj and transfer_owner_provinces_in_state(game_state, st_obj, tag, player.tag) > 0:
                    bought_n += 1
                    game_state.needs_map_update = True
                    dn_b = st_obj.display_name if not callable(getattr(st_obj, "display_name", None)) else st_obj.display_name()
                    summary_parts.append(f"Mua {dn_b}")
            if bought_n > 0:
                add_infamy(player, bought_n * 3.0, f"Mua {bought_n} bang từ {cname}", game_state)

            player.relations[tag] = min(100, rel + 12)
            _trade_offer.clear(); _trade_demand.clear()
            _trade_give_states.clear(); _trade_buy_states.clear()
            game_state.last_event = {
                "title": "HIỆP ƯỚC THƯƠNG MẠI ĐÃ KÝ!",
                "desc": f"{cname} đã chấp thuận gói hiệp ước của bạn!\nNội dung: {', '.join(summary_parts) if summary_parts else 'Hiệp ước hữu nghị'}.",
                "effect_text": "Quan hệ +12"
            }
            pygame.time.wait(200)

def is_ui_blocking_click(pos, game_state=None):
    """Kiểm tra xem click chuột có đè lên bất kỳ panel UI nào hay không."""
    global game_state_ref
    if game_state is None:
        game_state = game_state_ref
    if not game_state:
        return False
        
    ex, ey = pos
    # pygame.display.get_surface() may be None if no display initialized; fall back to configured screen size
    surf = pygame.display.get_surface()
    if surf is None:
        sw, sh = SCREEN_W, SCREEN_H
    else:
        sw, sh = surf.get_size()
    import game_ui as _gui
    
    # 1. Hộp thoại sự kiện chặn hoàn toàn click trên map; Hội nghị Hòa ước CHỈ chặn thanh bên trái (460px) để click đất trên bản đồ!
    if game_state.last_event:
        return True
    if getattr(game_state, "pending_peace_conference", None):
        if ex <= 468 and ey >= 70:
            return True
        
    if getattr(_gui, "_active_letter_modal", False) or getattr(_gui, "_pending_war_confirm", None) or getattr(_gui, "_active_battle_report_modal", False) or getattr(_gui, "_search_open", False):
        return True

    # 2. ESC Menu chặn hoàn toàn click trên map
    if getattr(_gui, "_menu_open", False):
        return True
        
    # 3. Bảng Luật pháp & Chính trị (modal giữa màn hình -> chặn click xuyên bản đồ!)
    if getattr(_gui, "show_politics_panel", False):
        if getattr(_gui, "_selected_law_category", None):
            return True
        pw_p, ph_p = min(1140, sw - 32), min(600, sh - 114)
        px, py = (sw - pw_p) // 2, max(72, min(sh - ph_p - 38, (sh - ph_p) // 2))
        if pygame.Rect(px, py, pw_p, ph_p).collidepoint(ex, ey):
            return True

    # 3.5. Bảng Nghiên cứu Công nghệ 3 nhánh & Cây Trọng tâm Quốc gia
    if getattr(_gui, "show_research_panel", False):
        pw_r, ph_r = min(1140, sw - 32), min(636, sh - 80)
        px, py = (sw - pw_r) // 2, max(72, (sh - ph_r) // 2)
        if pygame.Rect(px, py, pw_r, ph_r).collidepoint(ex, ey):
            return True

    if getattr(_gui, "show_focus_panel", False):
        pw_f, ph_f = min(1140, sw - 32), min(624, sh - 80)
        px, py = (sw - pw_f) // 2, max(72, (sh - ph_f) // 2)
        if pygame.Rect(px, py, pw_f, ph_f).collidepoint(ex, ey):
            return True

    # 4. Bảng Xây dựng công trình (khớp kích thước 1140x640 -> chặn click xuyên bản đồ!)
    if getattr(_gui, "show_build_panel", False):
        pw_b, ph_b = min(1140, sw - 32), min(640, sh - 80)
        px, py = (sw - pw_b) // 2, max(72, (sh - ph_b) // 2)
        if pygame.Rect(px, py, pw_b, ph_b).collidepoint(ex, ey):
            return True

    # 5. Bảng Chiến tranh & Lục quân (Panel bên trái 480px chuẩn Vic3)
    if getattr(_gui, "show_war_panel", False):
        if ex <= 488 and ey >= 70:
            return True

    # Bảng Dự án Quốc gia
    if getattr(_gui, "show_projects_panel", False):
        px, py = (sw - 1000) // 2, max(72, (sh - 530) // 2)
        if pygame.Rect(px, py, 1000, 530).collidepoint(ex, ey):
            return True

    # 6. Bảng Ngoại giao (Hợp nhất dạng Drawer cánh trái 460px không che bản đồ!)
    if getattr(_gui, "show_diplomacy", False):
        if ex <= 468 and ey >= 70:
            return True

    # 7. Hồ sơ quốc gia / Khai phá Đất hoang / Chi tiết Bang (Panel bên trái 460px)
    if getattr(_gui, "_profile_tag", None) or getattr(_gui, "_colonize_state", None) or getattr(_gui, "_inspected_state", None):
        if ex <= 468 and ey >= 70:
            return True

    # 8. Bảng xếp hạng (Leaderboard collapsible — huy hiệu nằm trong HUD)
    if getattr(_gui, "_leaderboard_open", False):
        if pygame.Rect(12, 76, 480, sh - 96).collidepoint(ex, ey):
            return True

    # 9. Thanh HUD + Alerts strip (icon tròn) + Toast góc phải trên
    if ey <= 72:
        return True
    if 72 <= ey <= 118 and ex <= 340:
        return True
    if getattr(_gui, "_toast_queue", None) and ex >= sw - 322 and ey <= 76 + len(_gui._toast_queue) * 60:
        return True

    # Chế độ bản đồ icon cạnh Minimap (góc dưới phải)
    if pygame.Rect(sw - 240, sh - 156, 46, 114).collidepoint(ex, ey):
        return True
        
    # Bảng Thị trường (1100x640 chuẩn Victoria 3)
    if getattr(_gui, "show_market_panel", False):
        pw_m, ph_m = min(1100, sw - 40), min(640, sh - 80)
        px, py = (sw - pw_m) // 2, max(72, (sh - ph_m) // 2)
        if pygame.Rect(px, py, pw_m, ph_m).collidepoint(ex, ey):
            return True



    # Minimap
    if pygame.Rect(sw - 192, sh - 152, 180, 100).collidepoint(ex, ey):
        return True

    # 10. Nút Menu góc dưới cùng bên phải
    if pygame.Rect(sw - 110, sh - 40, 100, 30).collidepoint(ex, ey):
        return True
        
    return False

def push_toast(title, subtitle="", color=(110, 215, 145), action=None, ttl_ms=7500):
    """Đẩy thông báo nổi góc phải trên kiểu HOI4 (không chặn màn hình giữa game!)."""
    global _toast_queue
    try:
        now = pygame.time.get_ticks()
    except Exception:
        now = 0
    _toast_queue.append({
        "title": str(title),
        "subtitle": str(subtitle),
        "color": color,
        "action": action,
        "created_ms": now,
        "ttl_ms": ttl_ms,
    })
    if len(_toast_queue) > 4:
        _toast_queue = _toast_queue[-4:]


def _open_exclusive_panel(panel_name):
    """Đóng toàn bộ panel khác và mở duy nhất 1 panel được yêu cầu (hoặc mở tab Formables)."""
    import game_ui as _g
    for attr in ("show_politics_panel", "show_focus_panel", "show_research_panel", "show_build_panel",
                 "show_diplomacy", "show_market_panel", "show_war_panel", "show_projects_panel"):
        setattr(_g, attr, False)
    _g._selected_law_category = None
    _g._profile_tag = None
    _g._colonize_state = None
    _g._inspected_state = None
    _g._leaderboard_open = False
    _g._pol_prev_mouse_down = True
    _g._research_prev_click = True
    _g._focus_prev_click = True
    _g._diplo_prev_click = True
    if panel_name == "formables":
        _g.show_politics_panel = True
        _g._politics_tab = "formables"
    elif panel_name == "army_land":
        _g.show_war_panel = True
        _g.active_war_tab = "army"
        _g._war_force_tab = "land"
    elif panel_name == "letter_modal":
        _g._active_letter_modal = True
    elif panel_name == "battle_report":
        _g._active_battle_report_modal = True
    elif panel_name:
        setattr(_g, panel_name, True)


def draw_toasts(screen, fonts, sw):
    """Vẽ tối đa 4 thẻ thông báo nổi ở góc phải trên dưới Topbar (click để mở panel liên quan / đóng)."""
    global _toast_queue, _toast_prev_click
    if not _toast_queue:
        return []
    try:
        now = pygame.time.get_ticks()
    except Exception:
        now = 0
    _toast_queue = [t for t in _toast_queue if (now - t["created_ms"]) < t["ttl_ms"]]
    if not _toast_queue:
        return []

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]
    m_click = m_down and (not _toast_prev_click)
    _toast_prev_click = m_down

    rects = []
    tx = sw - 318
    ty = 76
    tw = 306
    th = 54
    for idx in range(len(_toast_queue) - 1, -1, -1):
        t = _toast_queue[idx]
        r = pygame.Rect(tx, ty, tw, th)
        hv = r.collidepoint(mx, my)
        bg = pygame.Surface((tw, th), pygame.SRCALPHA)
        bg.fill((28, 42, 38, 240) if hv else (20, 30, 27, 232))
        screen.blit(bg, r.topleft)
        pygame.draw.rect(screen, t["color"], (r.x, r.y + 3, 4, th - 6), border_radius=2)

        text(screen, fonts, "med", t["title"][:32], r.x + 12, r.y + 7, t["color"])
        if t.get("subtitle"):
            text(screen, fonts, "sm", t["subtitle"][:42], r.x + 12, r.y + 29, C_WHITE)
        close_r = pygame.Rect(r.right - 22, r.y + 6, 16, 16)
        text(screen, fonts, "sm", "x", close_r.x + 4, close_r.y - 1, C_GOLD if close_r.collidepoint(mx, my) else C_GREY)

        rects.append(r)
        if m_click and hv:
            if close_r.collidepoint(mx, my):
                _toast_queue.pop(idx)
            else:
                act = t.get("action")
                _toast_queue.pop(idx)
                if act:
                    _open_exclusive_panel(act)
            break
        ty += th + 6
    return rects


def _compute_hoi4_alerts(country, game_state):
    """Sinh danh sách Cảnh báo Thông minh theo Hàng đợi Ưu tiên (Đỏ khẩn cấp -> Vàng quan trọng -> Xám nhẹ)."""
    prioritized = []  # [(prio, tuple5)]
    if not country or not game_state:
        return []

    from engine.technology import TECH_BY_ID, get_available_techs
    from engine.army_system import get_army_force_limit
    from engine.formables import FORMABLE_NATIONS, check_formable_status, is_formable_relevant

    # TIER 1 (Đỏ — khẩn cấp): Chiến tranh, Nợ công, Dư quân vượt trần
    if getattr(country, "at_war_with", None):
        prioritized.append((1, ("WAR", "Đang Chiến tranh", (168, 42, 42), "show_war_panel", "[KHẨN] Đang có chiến tranh! Click để mở Bảng Mặt trận.")))

    if country.treasury < 0:
        prioritized.append((1, ("NỢ CÔNG", f"-£{abs(int(country.treasury))}", (152, 42, 48), "show_build_panel", "[KHẨN] Ngân khố đang âm! Click để mở Xây dựng phát triển kinh tế hoặc giảm quân.")))

    fl = get_army_force_limit(country)
    if fl["over_cap"] and fl["excess"] >= 20_000:
        prioritized.append((1, ("QUÂN", f"Dư {fl['excess']//1000}k", (156, 68, 36), "army_land", f"[KHẨN] Quân số ({country.army_size//1000}k) vượt trần Tinh nhuệ ({fl['target_cap']//1000}k). Click để tối ưu!")))

    # TIER 2 (Vàng / Xanh dương — quan trọng): Quốc thư AI, Formable, Trọng tâm, Công nghệ
    if getattr(game_state, "diplomatic_letters", None):
        n_l = len(game_state.diplomatic_letters)
        prioritized.append((2, ("THƯ", str(n_l), (46, 98, 138), "letter_modal", f"Có {n_l} Quốc thư Ngoại giao từ các nước gửi tới! Click để đọc & phản hồi.")))

    can_form_names = []
    for fdef in FORMABLE_NATIONS:
        if is_formable_relevant(country, fdef, game_state):
            fst = check_formable_status(country, fdef, game_state)
            if fst["can_form"]:
                can_form_names.append(fdef.get("tag_title") or fdef["name"])
    if can_form_names:
        prioritized.append((2, ("HỢP NHẤT", f"{len(can_form_names)}", (138, 102, 28), "formables", f"Đã đủ điều kiện thành lập: {', '.join(can_form_names[:3])}! Click để hợp nhất.")))

    from engine.focus_tree import get_country_focus_tree, ensure_focus_attrs, is_focus_available
    ensure_focus_attrs(country)
    if not getattr(country, "active_focus", None):
        f_tree = get_country_focus_tree(country)
        if any(is_focus_available(country, f, game_state=game_state)[0] for f in f_tree):
            prioritized.append((2, ("TRỌNG TÂM", "", (124, 88, 34), "show_focus_panel", "Chưa chọn Trọng tâm Quốc gia! Click hoặc nhấn [J] để mở Cây Trọng tâm.")))

    act_r = getattr(country, "active_research", None)
    if (not act_r or act_r not in TECH_BY_ID) and get_available_techs(country):
        prioritized.append((2, ("KHOA HỌC", "Trống", (42, 88, 128), "show_research_panel", "Chưa chọn Nghiên cứu Công nghệ! Click để mở Cây Công nghệ.")))

    # TIER 3 (Xám/Xanh nhẹ — gợi ý): Nghị viện rỗi (chỉ hiện khi ít cảnh báo đỏ/vàng)
    if not getattr(country, "enacting_law", None) and len(prioritized) < 4:
        prioritized.append((3, ("LUẬT", "Trống", (54, 78, 66), "show_politics_panel", "Nghị viện đang rỗi — Click để chọn trình dự luật cải cách mới.")))

    prioritized.sort(key=lambda item: item[0])
    return [item[1] for item in prioritized[:5]]


_ALERT_ICON_MAP = {
    "WAR":       "alert_war.png",
    "QUÂN":      "alert_army.png",
    "HỢP NHẤT":  "alert_formable.png",
    "TRỌNG TÂM": "alert_focus.png",
    "KHOA HỌC":  "alert_tech.png",
    "NỢ CÔNG":   "alert_debt.png",
    "THƯ":       "nav_diplo.png",
    "LUẬT":      "alert_law.png",
}


def draw_alerts_and_mapmodes(screen, fonts, game_state, sw, sh):
    """Vẽ Thanh Cảnh báo Icon Victoria 3 dưới Topbar (trái) & Thanh Chế độ Bản đồ dạng Logo (cạnh Minimap)."""
    global _alert_prev_click, _mapmode_prev_click, current_map_mode
    pc = game_state.player_country
    if not pc:
        return

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    # Chỉ hiện Alert strip khi không có drawer/modal bên trái che nó
    import game_ui as _g
    left_occupied = any([
        getattr(_g, "_profile_tag", None), getattr(_g, "_colonize_state", None),
        getattr(_g, "_inspected_state", None), getattr(_g, "show_diplomacy", False),
        getattr(_g, "show_war_panel", False), getattr(_g, "_leaderboard_open", False),
        getattr(game_state, "pending_peace_conference", None),
    ])
    center_modal = any([
        getattr(_g, "show_politics_panel", False), getattr(_g, "show_research_panel", False),
        getattr(_g, "show_focus_panel", False), getattr(_g, "show_build_panel", False),
        getattr(_g, "show_market_panel", False), getattr(_g, "show_projects_panel", False),
    ])

    a_click = m_down and (not _alert_prev_click)
    _alert_prev_click = m_down

    if not left_occupied and not center_modal:
        alerts = _compute_hoi4_alerts(pc, game_state)
        ax = 12
        ay = 75
        a_sz = 38
        bg_tex = _load_vic2_tex("alert_bg.png", size=(a_sz, a_sz), alpha=True, folder="hud")
        rim_tex = _load_vic2_tex("alert_rim.png", size=(a_sz, a_sz), alpha=True, folder="hud")
        hovered_tip = None

        for akind, albl, acol, aact, atip in alerts:
            ar = pygame.Rect(ax, ay, a_sz, a_sz)
            hv = ar.collidepoint(mx, my)
            # Nền tròn Victoria 3 (hoặc hình tròn màu nếu thiếu texture)
            if bg_tex is not None:
                screen.blit(bg_tex, ar.topleft)
            else:
                pygame.draw.circle(screen, acol, ar.center, a_sz // 2)

            # Tint màu nhận diện mức độ cảnh báo nhẹ ở giữa
            tint = pygame.Surface((a_sz, a_sz), pygame.SRCALPHA)
            pygame.draw.circle(tint, (*acol, 145 if hv else 105), (a_sz // 2, a_sz // 2), a_sz // 2 - 4)
            screen.blit(tint, ar.topleft)

            ic_fn = _ALERT_ICON_MAP.get(akind)
            ic_s = _load_vic2_tex(ic_fn, size=(24, 24), alpha=True, folder="hud") if ic_fn else None
            if ic_s is not None:
                screen.blit(ic_s, ic_s.get_rect(center=ar.center))
            else:
                lbl_s = fonts["sm"].render(akind[:2], True, C_WHITE)
                screen.blit(lbl_s, lbl_s.get_rect(center=ar.center))

            if rim_tex is not None:
                screen.blit(rim_tex, ar.topleft)
            if hv:
                pygame.draw.circle(screen, C_GOLD, ar.center, a_sz // 2, 2)

            # Huy hiệu nhỏ góc dưới phải nếu có số đếm (vd số nước Formable hoặc cảnh báo Chiến tranh)
            if akind == "HỢP NHẤT" and albl:
                bs = fonts["sm"].render(albl, True, C_WHITE)
                br = pygame.Rect(ar.right - 15, ar.bottom - 15, 16, 15)
                pygame.draw.rect(screen, (165, 118, 28), br, border_radius=7)
                screen.blit(bs, bs.get_rect(center=br.center))
            elif akind == "WAR":
                pygame.draw.circle(screen, (235, 58, 52), (ar.right - 6, ar.top + 6), 5)

            if hv:
                hovered_tip = (atip, mx, my)
                if a_click:
                    _open_exclusive_panel(aact)
                    break
            ax += a_sz + 8

        if hovered_tip:
            draw_build_tooltip(screen, fonts, hovered_tip[0], hovered_tip[1], hovered_tip[2])

    # Thanh Chế độ Bản đồ (Map Modes) dạng Logo gọn gàng ngay cạnh Minimap — ẩn khi mở modal giữa màn hình!
    mm_click = m_down and (not _mapmode_prev_click)
    _mapmode_prev_click = m_down
    if not center_modal:
        mm_modes = [
            (MAP_MODE_POLITICAL, "mm_political.png",  "Bản đồ Chính trị [1]"),
            (MAP_MODE_DIPLOMACY, "mm_diplomatic.png", "Bản đồ Ngoại giao [2]"),
            (MAP_MODE_EPIDEMIC,  "mm_epidemic.png",   "Bản đồ Dịch bệnh [3]"),
        ]
        mm_sz = 34
        mm_x = sw - 192 - mm_sz - 8
        mm_y = sh - 152
        mm_tip = None
        for mi, (mid_m, m_ic, mtip_m) in enumerate(mm_modes):
            mr = pygame.Rect(mm_x, mm_y + mi * (mm_sz + 4), mm_sz, mm_sz)
            msel = (current_map_mode == mid_m)
            mhv = mr.collidepoint(mx, my)
            bg_c = (86, 30, 38) if msel else ((36, 54, 48) if mhv else (20, 30, 27))
            pygame.draw.rect(screen, bg_c, mr, border_radius=6)
            if msel:
                pygame.draw.rect(screen, C_GOLD, (mr.x, mr.y + 4, 3, mr.height - 8), border_radius=2)
            ic_m = _load_vic2_tex(m_ic, size=(24, 24), alpha=True, folder="hud")
            if ic_m is not None:
                screen.blit(ic_m, ic_m.get_rect(center=mr.center))
            else:
                ms = fonts["sm"].render(str(mi + 1), True, C_GOLD if msel else C_WHITE)
                screen.blit(ms, ms.get_rect(center=mr.center))
            if mhv:
                mm_tip = (mtip_m, mr)
                if mm_click and not msel:
                    current_map_mode = mid_m
                    game_state._mode_switch_only = True
                    game_state.needs_map_update = True
        if mm_tip:
            tip_txt, tr_m = mm_tip
            ts = fonts["sm"].render(tip_txt, True, C_GOLD)
            tw_t = ts.get_width() + 16
            th_t = 24
            tx_t = tr_m.left - tw_t - 6
            ty_t = tr_m.centery - th_t // 2
            tb = pygame.Surface((tw_t, th_t), pygame.SRCALPHA)
            tb.fill((18, 28, 25, 242))
            screen.blit(tb, (tx_t, ty_t))
            pygame.draw.rect(screen, C_GOLD_DIM, (tx_t, ty_t, tw_t, th_t), 1, border_radius=4)
            screen.blit(ts, (tx_t + 8, ty_t + 3))


def draw_hud_tooltip(screen, fonts):
    """Vẽ Tooltip phân tích tăng/giảm chi tiết kiểu Victoria 3 & Tooltip gọn dưới Icon Topbar."""
    global _hud_hover_tooltip, _hud_nav_tooltip
    sw, sh = screen.get_size()

    if _hud_nav_tooltip:
        nlbl, ncx = _hud_nav_tooltip
        ns = fonts["sm"].render(nlbl, True, C_GOLD)
        tw_n = ns.get_width() + 16
        th_n = 24
        tx_n = max(8, min(sw - tw_n - 8, ncx - tw_n // 2))
        ty_n = 74
        nb = pygame.Surface((tw_n, th_n), pygame.SRCALPHA)
        nb.fill((18, 28, 25, 246))
        screen.blit(nb, (tx_n, ty_n))
        pygame.draw.rect(screen, C_GOLD_DIM, (tx_n, ty_n, tw_n, th_n), 1, border_radius=4)
        screen.blit(ns, (tx_n + 8, ty_n + 3))

    if not _hud_hover_tooltip:
        return
    title, sections, footer, anchor_x = _hud_hover_tooltip

    line_h = 20
    total_rows = sum(1 + len(items) for _, items in sections)
    tw = 340
    th = 44 + total_rows * line_h + (28 if footer else 8)
    tx = max(8, min(sw - tw - 8, anchor_x))
    ty = 74

    bg = pygame.Surface((tw, th), pygame.SRCALPHA)
    bg.fill((18, 28, 25, 250))
    screen.blit(bg, (tx, ty))
    pygame.draw.rect(screen, C_GOLD, (tx, ty, tw, th), 1, border_radius=5)
    pygame.draw.rect(screen, (74, 24, 30), (tx + 1, ty + 1, tw - 2, 28), border_radius=4)
    text(screen, fonts, "med", title, tx + 10, ty + 4, C_GOLD)

    cy = ty + 34
    for sec_lbl, items in sections:
        if sec_lbl:
            text(screen, fonts, "sm", sec_lbl, tx + 10, cy, C_GOLD_DIM)
            cy += line_h
        for lbl, val_s, col in items:
            text(screen, fonts, "sm", f"• {lbl[:27]}", tx + 14, cy, C_WHITE)
            vs = fonts["sm"].render(val_s, True, col)
            screen.blit(vs, (tx + tw - vs.get_width() - 12, cy))
            cy += line_h
    if footer:
        pygame.draw.line(screen, (56, 72, 66), (tx + 10, cy + 2), (tx + tw - 10, cy + 2), 1)
        text(screen, fonts, "sm", footer, tx + 10, cy + 7, C_GOLD)


# ── HUD ──────────────────────────────────────────────
def draw_hud(screen, fonts, game_state, screen_w, screen_h):
    """Top HUD gọn đẹp với icon Victoria 3 gốc, Huy hiệu Hạng hợp nhất & Hover Tooltip phân tích Thu/Chi chi tiết."""
    global _hud_flag_held, _hud_hover_tooltip, _hud_nav_tooltip
    import game_ui as _gui
    from engine.economy import calculate_budget_breakdown, compute_bloc_bonuses, get_country_top1_goods

    _hud_hover_tooltip = None
    _hud_nav_tooltip = None
    tag = game_state.player_tag
    mode = getattr(game_state, "player_mode", "default")
    country = game_state.player_country
    if not country:
        return pygame.Rect(0, 0, 0, 0)

    mx, my = pygame.mouse.get_pos()
    m_down = pygame.mouse.get_pressed()[0]

    hud_h = 70
    tb_surf = pygame.Surface((screen_w, hud_h), pygame.SRCALPHA)
    tb_surf.fill((18, 25, 22, 250))
    screen.blit(tb_surf, (0, 0))
    pygame.draw.line(screen, (95, 78, 42), (0, 0), (screen_w, 0), 1)
    pygame.draw.line(screen, C_GOLD, (0, hud_h - 2), (screen_w, hud_h - 2), 2)

    # ── CỤM 1 (TRÁI): Quốc kỳ + Huy hiệu Hạng #1 (được vẽ bởi draw_leaderboard ở x=76) + Tên Quốc gia ──
    flag_r = pygame.Rect(10, 13, 60, 42)
    fl = get_flag(tag, mode, size=(60, 42), game_state=game_state)
    if fl:
        screen.blit(fl, flag_r.topleft)
    else:
        raw = game_state.countries_data.get(tag, [100, 100, 100])
        pygame.draw.rect(screen, tuple(int(v) for v in raw[:3]), flag_r, border_radius=3)
    pygame.draw.rect(screen, C_GOLD if flag_r.collidepoint(mx, my) else C_GOLD_DIM, flag_r, 1, border_radius=3)

    if m_down and flag_r.collidepoint(mx, my):
        if not _hud_flag_held:
            _gui._profile_tag = None if _gui._profile_tag == tag else tag
            _gui._colonize_state = None
            _hud_flag_held = True
    else:
        _hud_flag_held = False

    # Tên nước đặt bên phải Huy hiệu Hạng (x=116)
    c_disp = get_country_display_name(tag, tag)
    if len(c_disp) > 8:
        c_disp = c_disp[:7] + "."
    text(screen, fonts, "med", c_disp, 116, 12, C_GOLD)
    rank_info = get_country_rank(country, game_state)
    r_cls = rank_info[1] if isinstance(rank_info, tuple) else "minor_power"
    tier_vi = {"great_power": "Cường quốc", "major_power": "Đại cường", "minor_power": "Hạng trung", "insignificant_power": "Nhược tiểu"}.get(r_cls, "Quốc gia")
    text(screen, fonts, "sm", tier_vi, 116, 36, (185, 195, 185))

    # ── CỤM 2 (CHỈ SỐ CỐT LÕI VỚI ICON VICTORIA 3 GỐC + HOVER TOOLTIP PHÂN TÍCH TĂNG/GIẢM) ──
    bd = calculate_budget_breakdown(country, game_state=game_state, player_tag=tag)
    t_delta = bd["delta"]
    t_val = int(country.treasury)
    t_main = f"£{t_val/1000:.1f}k" if abs(t_val) >= 10000 else f"£{t_val:,}"
    d_s = f"{t_delta/1000:+.1f}k" if abs(t_delta) >= 1000 else f"{t_delta:+.0f}"
    t_str = f"{t_main} ({d_s})"
    t_col = C_GREEN if t_delta >= 0 else C_RED

    tech_cnt = len(getattr(country, "technologies", []))
    rp_val = int(getattr(country, "research_points", 0))
    gdp_s = (
        f"£{country.gdp/1_000_000:.1f}T" if country.gdp >= 1_000_000
        else (f"£{country.gdp/1000:.1f}B" if country.gdp >= 1000 else f"£{int(country.gdp)}M")
    )

    from engine.infamy import ensure_infamy_attr, get_infamy_tier, get_monthly_infamy_decay
    from engine.influence import calculate_influence
    from engine.technology import (
        TECH_BY_ID, TOTAL_TECH_COUNT, ensure_tech_attrs,
        calculate_monthly_research_rate, get_effective_tech_cost,
    )
    ensure_tech_attrs(country)
    tech_cnt = len(set(country.technologies) & set(TECH_BY_ID.keys()))
    inf_v = ensure_infamy_attr(country)
    _, inf_tier_vi, inf_col_h, inf_desc_h, _ = get_infamy_tier(inf_v)
    infl_d = calculate_influence(country, game_state)
    infl_av = infl_d["available"]
    infl_str = f"{infl_av/1000:.1f}k" if abs(infl_av) >= 1000 else f"{infl_av}"
    infl_col = (115, 230, 145) if infl_av >= 100 else ((238, 198, 78) if infl_av >= 0 else (245, 95, 90))
    tech_str = f"{tech_cnt}/{TOTAL_TECH_COUNT}"

    # HUD GỌN KHÔNG BORDER — CHỈ ICON GỐC + SỐ ĐỒNG NHẤT (di chuột vào xem bảng phân tích chi tiết!)
    # Format: (sid, icon_fn, main_val, sub_val_or_None, val_color, width)
    _army_disp = f"{country.army_size // 1000}k" if country.army_size >= 1000 else f"{int(country.army_size)}"
    stats_pills = [
        ("treasury",  "icon_money_big.png",          t_main,                         d_s,       t_col,            82),
        ("influence", "Hud_influence.png",           infl_str,                       None,      infl_col,         54),
        ("gdp",       "politics_finance_reform.png", gdp_s,                          None,      (155, 220, 255),  68),
        ("pop",       "Hud_population.png",          f"{country.population:.1f}M",   None,      C_WHITE,          60),
        ("lit",       "Hud_literacy.png",            f"{country.literacy*100:.0f}%", None,      (235, 215, 140),  48),
        ("army",      "politics_army_training.png",  _army_disp,                     None,      (240, 145, 135),  54),
        ("tech",      "Hud_bureaucracy.png",         tech_str,                       None,      (145, 218, 250),  58),
        ("infamy",    "politics_revanchism.png",     f"{inf_v:.1f}",                 None,      inf_col_h,        56),
    ]

    sx = 186
    pygame.draw.line(screen, (52, 64, 58), (sx - 5, 14), (sx - 5, hud_h - 14), 1)
    for sid, ic_fn, val, sub_val, vcol, pw_i in stats_pills:
        prect = pygame.Rect(sx, 8, pw_i, 52)
        phov = prect.collidepoint(mx, my)
        if phov:
            pygame.draw.rect(screen, (30, 44, 39), prect, border_radius=4)

        ic_s = _load_vic2_tex(ic_fn, size=(18, 18), alpha=True, folder="hud") if ic_fn else None
        if sub_val is not None:
            # Kho bạc: Icon + số tổng dòng trên, +/- biến động dòng dưới
            if ic_s is not None:
                screen.blit(ic_s, (sx + 2, 14))
            vs = fonts["med"].render(val, True, C_WHITE)
            screen.blit(vs, (sx + 22, 12))
            ds_sub = fonts["sm"].render(sub_val, True, vcol)
            screen.blit(ds_sub, (sx + 22, 34))
        else:
            # Chỉ số đơn thuần đồng nhất (Điểm Ngoại giao, GDP, Dân số, Học thức, Quân đội, Công nghệ, Tai tiếng): Icon + số!
            if ic_s is not None:
                screen.blit(ic_s, (sx + 2, 24))
            vs = fonts["med"].render(val, True, vcol)
            screen.blit(vs, (sx + 22, 24))

        # Tooltip chi tiết khi di chuột vào từng chỉ số!
        if phov:
            if sid == "influence":
                src_rows = [(k, f"+{v}", (110, 225, 145)) for k, v in infl_d["sources"]]
                upk_rows = [(k, f"-{v}", (240, 125, 115)) for k, v in infl_d["upkeeps"]]
                _hud_hover_tooltip = (
                    f"ĐIỂM NGOẠI GIAO / ẢNH HƯỞNG ({infl_av})",
                    [
                        ("NĂNG LỰC NGOẠI GIAO (+)", src_rows or [("Cơ bản", "+220", C_GREY)]),
                        ("ĐANG SỬ DỤNG (-)", upk_rows or [("Chưa ký hiệp ước nào", "0", C_GREY)]),
                    ],
                    f"Tổng năng lực: {infl_d['max']}  |  Đang dùng: {infl_d['used']}  |  Xây Hành chính/Cảng để tăng!",
                    sx,
                )
            elif sid == "treasury":
                inc_rows = [(k, f"+£{v:,.0f}", (110, 225, 145)) for k, v in bd["income_items"] if v > 0.05]
                exp_rows = [(k, f"-£{v:,.0f}", (240, 115, 110)) for k, v in bd["expense_items"] if v > 0.05]
                _hud_hover_tooltip = (
                    f"NGÂN SÁCH HÀNG THÁNG ({bd['delta']:+,.0f}£)",
                    [("NGUỒN THU (+)", inc_rows or [("Thuế cơ bản", "+£0", C_GREY)]),
                     ("CHI TIÊU (-)", exp_rows or [("Không đáng kể", "-£0", C_GREY)])],
                    f"Tổng thu: +£{bd['income']:,.0f}  |  Tổng chi: -£{bd['expense']:,.0f}",
                    sx,
                )
            elif sid == "gdp":
                bb = compute_bloc_bonuses(country, game_state)
                rep = game_state.economy_report.get(tag, {})
                dgdp = rep.get("new_gdp", country.gdp) - rep.get("old_gdp", country.gdp)
                _hud_hover_tooltip = (
                    f"TỔNG SẢN PHẨM QUỐC NỘI (GDP: {gdp_s})",
                    [("CẤU THÀNH TĂNG TRƯỞNG", [
                        ("Biến động lượt trước", f"{dgdp:+.1f}M", C_GREEN if dgdp >= 0 else C_RED),
                        ("Học thức hỗ trợ GDP", f"+{country.literacy*50:.1f}%", (130, 220, 160)),
                        ("Công nghệ hỗ trợ", f"+{tech_cnt*5}%", (145, 218, 250)),
                        ("Thưởng Chủ Khối Liên minh", f"+{(bb['gdp_mult']-1)*100:.1f}%", C_GOLD),
                    ])],
                    "Xây Nhà máy, Mỏ, Chợ & Ngân hàng để tăng GDP nhanh!",
                    sx,
                )
            elif sid == "pop":
                age = getattr(game_state, "current_age", "Age of Industrialisation")
                has_grain = getattr(country, "production", {}).get("grain", 0) > 0
                _hud_hover_tooltip = (
                    f"DÂN SỐ QUỐC GIA ({country.population:.2f}M)",
                    [("YẾU TỐ TĂNG TRƯỞNG", [
                        (f"Thời đại ({age[:18]})", "+0.15%/tháng", C_GREEN),
                        ("Sản lượng Lương thực", "+0.05%" if has_grain else "Thiếu", C_GREEN if has_grain else C_RED),
                        ("Chiến tranh ảnh hưởng", "-0.02%" if country.at_war_with else "Hòa bình", C_RED if country.at_war_with else C_GREEN),
                        ("Tổng số bang sở hữu", f"{len(getattr(country, 'states', {}))} bang", C_WHITE),
                    ])],
                    "Xây Trang trại, Bệnh viện & giữ hòa bình để tăng dân!",
                    sx,
                )
            elif sid == "lit":
                edu_law = getattr(country, "active_laws", {}).get("Education System", "No Schools")
                unis = sum(b.level for st in getattr(country, "states", {}).values() for b in getattr(st, "buildings", []) if b.type in ("school", "university"))
                _hud_hover_tooltip = (
                    f"TỶ LỆ HỌC THỨC ({country.literacy*100:.1f}%)",
                    [("NGUỒN TĂNG HỌC THỨC", [
                        ("Luật Giáo dục hiện tại", edu_law[:22], C_GOLD),
                        ("Số Trường học & Đại học", f"{unis} cấp", (130, 225, 160)),
                        ("Ảnh hưởng Nghiên cứu", f"+{country.literacy*5:.1f} điểm/tháng", (145, 218, 250)),
                    ])],
                    "Xây Trường học, Đại học & ban hành Trường Công lập!",
                    sx,
                )
            elif sid == "army":
                army_law = getattr(country, "active_laws", {}).get("Army Model", "Professional Army")
                bb = compute_bloc_bonuses(country, game_state)
                acost = next((v for k, v in bd["expense_items"] if k.startswith("Lục quân") or k.startswith("Nuôi quân")), 0)
                _hud_hover_tooltip = (
                    f"LỰC LƯỢNG QUÂN ĐỘI ({country.army_size:,} quân · Click / Phím W)",
                    [("CHỈ SỐ QUÂN SỰ", [
                        ("Chi phí nuôi quân/tháng", f"-£{acost:,.0f}", (240, 115, 110)),
                        ("Mô hình Quân đội", army_law[:22], C_GOLD),
                        ("Thưởng Khối Liên minh", f"+{(bb['army_mult']-1)*100:.0f}% sức mạnh", (130, 225, 160)),
                        ("Trạng thái", "Đang Chiến tranh (x1.4 phí)" if country.at_war_with else "Thời bình", C_RED if country.at_war_with else C_GREEN),
                    ])],
                    "CLICK để mở Bộ Tổng Tham mưu (Lục · Hải · Không quân & Học thuyết Tinh nhuệ)!",
                    sx,
                )
                if m_down:
                    target_w = not getattr(_gui, "show_war_panel", False)
                    _open_exclusive_panel("show_war_panel" if target_w else None)
                    pygame.time.wait(170)
            elif sid == "tech":
                rate_d = calculate_monthly_research_rate(country, game_state)
                act_id = getattr(country, "active_research", None)
                act_def = TECH_BY_ID.get(act_id) if act_id else None
                if act_def:
                    acost_h = get_effective_tech_cost(act_def, game_state)
                    apct_h = int(min(100, (country.research_points / max(1.0, acost_h)) * 100))
                    eta_h = max(1, int((acost_h - country.research_points) / max(0.5, rate_d["total"]) + 0.99))
                    act_lbl = f"{act_def['name']} ({apct_h}%, ~{eta_h}L)"
                else:
                    act_lbl = "Chưa chọn — Click để chọn!"
                _hud_hover_tooltip = (
                    f"NGHIÊN CỨU CÔNG NGHỆ ({tech_cnt}/{TOTAL_TECH_COUNT} · Click / Phím T)",
                    [("TIẾN ĐỘ NGHIÊN CỨU", [
                        ("Đang nghiên cứu", act_lbl[:34], C_GOLD),
                        ("Tốc độ hiện tại", f"+{rate_d['total']:.1f} điểm/tháng (x{rate_d['mult']})", (145, 218, 250)),
                        ("Từ Học thức", f"+{rate_d['from_lit']:.1f} điểm", C_WHITE),
                        ("Từ Đại học & Trường", f"+{rate_d['from_uni']:.1f} điểm ({rate_d['uni_lvl']} ĐH)", (130, 225, 160)),
                    ])],
                    "CLICK vào chỉ số này hoặc nhấn phím [T] để mở Cây Công nghệ 3 nhánh!",
                    sx,
                )
                if m_down:
                    target_r = not getattr(_gui, "show_research_panel", False)
                    _gui.show_politics_panel = False
                    _gui.show_build_panel = False
                    _gui.show_diplomacy = False
                    _gui.show_market_panel = False
                    _gui.show_war_panel = False
                    _gui.show_projects_panel = False
                    _gui._selected_law_category = None
                    _gui._research_prev_click = True
                    if target_r:
                        _gui._profile_tag = None
                        _gui._colonize_state = None
                        _gui._inspected_state = None
                        _gui._leaderboard_open = False
                    _gui.show_research_panel = target_r
                    pygame.time.wait(170)
            elif sid == "infamy":
                dec_m = get_monthly_infamy_decay(country)
                log_rows = [(ln[:34], "", (235, 165, 155)) for ln in getattr(country, "infamy_log", [])[:4]]
                _hud_hover_tooltip = (
                    f"DANH TIẾNG XẤU — INFAMY: {inf_v:.1f} ({inf_tier_vi})",
                    [
                        ("MỨC ĐỘ & TÁC ĐỘNG", [
                            ("Cấp độ hiện tại", inf_tier_vi, inf_col_h),
                            ("Giảm tự nhiên mỗi tháng", f"-{dec_m:.2f} / tháng", (115, 225, 150)),
                            ("Mốc cảnh báo Vic3", "25 Tai tiếng · 50 Khét tiếng · 100 Trừng phạt", C_GOLD),
                        ]),
                        ("BIẾN ĐỘNG GẦN ĐÂY", log_rows or [("Chưa có hành động gây tai tiếng", "", C_GREY)]),
                    ],
                    inf_desc_h,
                    sx,
                )
        sx += pw_i + 3

    # ── CỤM 3 (THANH LOGO ĐIỀU HƯỚNG VICTORIA 3 / HOI4 · 7 ICON GỌN ĐẸP): Không đè lên ngày tháng! ──
    date_str = game_state.current_date.short
    ds = fonts["date"].render(date_str, True, C_GOLD)
    bw, bh = 102, 36
    bx = screen_w - bw - 10
    by = 16
    btn = pygame.Rect(bx, by, bw, bh)
    date_x = bx - ds.get_width() - 10
    date_y = by + (bh - ds.get_height()) // 2

    nav_start_x = sx + 6
    nav_avail_w = max(220, (date_x - 10) - nav_start_x)
    at_war_now = bool(getattr(country, "at_war_with", None))
    no_focus_now = not getattr(country, "active_focus", None)

    nav_btns = [
        ("Chính trị [P]",          "show_politics_panel", "nav_politics.png", (30, 44, 40)),
        ("Trọng tâm Quốc gia [J]", "show_focus_panel",    "nav_focus.png",    (30, 44, 40)),
        ("Nghiên cứu [T]",         "show_research_panel", "nav_research.png", (30, 44, 40)),
        ("Xây dựng [B]",           "show_build_panel",    "nav_build.png",    (30, 44, 40)),
        ("Ngoại giao [V]",         "show_diplomacy",      "nav_diplo.png",    (30, 44, 40)),
        ("Thị trường [M]",         "show_market_panel",   "nav_market.png",   (30, 44, 40)),
        ("Quân sự [W]",            "show_war_panel",      "nav_military.png", (138, 32, 32) if at_war_now else (30, 44, 40)),
    ]
    n_gap = 6
    nb_w = max(36, min(44, (nav_avail_w - n_gap * (len(nav_btns) - 1)) // len(nav_btns)))
    nb_h = 40
    total_nav_w = len(nav_btns) * nb_w + (len(nav_btns) - 1) * n_gap
    nx = nav_start_x + max(4, (nav_avail_w - total_nav_w) // 2)
    pygame.draw.line(screen, (68, 56, 36), (nav_start_x - 2, 10), (nav_start_x - 2, hud_h - 10), 1)

    for ntip, flag_attr, icon_fn, base_bg in nav_btns:
        nrect = pygame.Rect(nx, 14, nb_w, nb_h)
        is_open = bool(getattr(_gui, flag_attr, False))
        nhov = nrect.collidepoint(mx, my)

        if flag_attr == "show_war_panel" and at_war_now and not is_open:
            pygame.draw.rect(screen, (154, 38, 38) if nhov else (126, 28, 28), nrect, border_radius=6)
        elif is_open:
            pygame.draw.rect(screen, (88, 30, 38), nrect, border_radius=6)
        elif nhov:
            pygame.draw.rect(screen, (38, 56, 50), nrect, border_radius=6)
        else:
            pygame.draw.rect(screen, (24, 36, 33), nrect, border_radius=6)

        if is_open:
            pygame.draw.rect(screen, C_GOLD, (nrect.x + 5, nrect.bottom - 3, nrect.width - 10, 3), border_radius=1)

        ic_sz = min(30, nb_w - 8)
        ic_nav = _load_vic2_tex(icon_fn, size=(ic_sz, ic_sz), alpha=True, folder="hud")
        if ic_nav is not None:
            screen.blit(ic_nav, ic_nav.get_rect(center=nrect.center))
        else:
            ns = fonts["sm"].render(ntip[:3], True, C_GOLD if is_open else C_WHITE)
            screen.blit(ns, ns.get_rect(center=nrect.center))

        # Chấm vàng nhỏ báo khi Trọng tâm Quốc gia đang trống
        if flag_attr == "show_focus_panel" and no_focus_now and not is_open:
            pygame.draw.circle(screen, C_GOLD, (nrect.right - 6, nrect.top + 6), 4)

        if nhov:
            _hud_nav_tooltip = (ntip, nrect.centerx)
            if m_down:
                target_state = not is_open
                _open_exclusive_panel(flag_attr if target_state else None)
                pygame.time.wait(180)
        nx += nb_w + n_gap

    # ── CỤM 4 (PHẢI): Ngày tháng + Nút Lượt kế » dùng texture gốc frontend_play_button.png! ──
    pygame.draw.line(screen, (52, 64, 58), (date_x - 10, 14), (date_x - 10, hud_h - 14), 1)
    screen.blit(ds, (date_x, date_y))

    nt_hov = btn.collidepoint(mx, my)
    play_tex = _load_vic2_tex("frontend_play_button.png", size=(btn.width, btn.height), alpha=True, folder="hud")
    if play_tex is not None:
        screen.blit(play_tex, btn.topleft)
        if nt_hov:
            ov_p = pygame.Surface((btn.width, btn.height), pygame.SRCALPHA)
            ov_p.fill((255, 255, 220, 34))
            screen.blit(ov_p, btn.topleft)
    else:
        pygame.draw.rect(screen, (45, 118, 68) if nt_hov else (30, 82, 48), btn, border_radius=5)
    nt_s = fonts["med"].render("Lượt kế »", True, (240, 252, 240))
    screen.blit(nt_s, nt_s.get_rect(center=btn.center))

    return btn


# ── Cache helpers ───────────────────────────────────
_closest_cache = {}

def find_closest_province(rgb, color_to_province, tolerance=10):
    r, g, b = rgb
    key = (r, g, b, tolerance)
    if key in _closest_cache:
        return _closest_cache[key]
    
    best_prov = None
    best_dist = float('inf')
    
    for color, prov in color_to_province.items():
        cr, cg, cb = color
        dist = ((r-cr)**2 + (g-cg)**2 + (b-cb)**2) ** 0.5
        if dist < best_dist:
            best_dist = dist
            best_prov = prov
    
    result = best_prov if best_dist <= tolerance else None
    _closest_cache[key] = result
    return result


# ── Diplomacy Panel ───────────────────────────────────────
_diplo_detail_tag = None
_diplo_filter_tab = "all"   # "all" | "active" | "near" | "powers"
_diplo_prev_click = False

def draw_diplomacy_panel(screen, fonts, game_state, mouse_pos):
    """Nghị trình Ngoại giao thống nhất dạng Drawer Cánh Trái (460px, không che bản đồ, 4 bộ lọc thông minh)."""
    global diplomacy_selected_tag, show_diplomacy, _diplo_detail_tag, _diplo_scroll, _diplo_list_scroll, _diplo_filter_tab, _diplo_prev_click

    sw, sh = screen.get_size()
    PW, PH = 460, sh - 70
    px, py = 0, 70

    bg_d = pygame.Surface((PW, PH), pygame.SRCALPHA)
    bg_d.fill((20, 30, 27, 250))
    screen.blit(bg_d, (px, py))
    pygame.draw.rect(screen, (84, 24, 32), (px, py, PW, 50))
    pygame.draw.line(screen, (110, 88, 52), (px + 10, py + 50), (px + PW - 10, py + 50), 1)

    m_down = pygame.mouse.get_pressed()[0]
    m_click = m_down and (not _diplo_prev_click)
    _diplo_prev_click = m_down

    close_btn = pygame.Rect(px + PW - 36, py + 11, 28, 28)
    if draw_close_button(screen, fonts, close_btn, mouse_pos) and m_click:
        show_diplomacy = False
        _diplo_detail_tag = None
        _diplo_scroll = 0
        _diplo_list_scroll = 0
        return close_btn

    country = game_state.player_country
    if not country:
        return close_btn

    # Nếu có _diplo_detail_tag -> chuyển thẳng sang Hồ sơ Quốc gia (cùng vị trí cánh trái 460px!)
    if _diplo_detail_tag and _diplo_detail_tag in game_state.countries:
        import game_ui as _g_unify
        _g_unify._profile_tag = _diplo_detail_tag
        _g_unify._profile_tab = "diplomacy" if _diplo_detail_tag != game_state.player_tag else "info"
        _g_unify._leaderboard_open = False
        _g_unify._colonize_state = None
        _diplo_detail_tag = None
        show_diplomacy = False
        return close_btn

    ts = fonts["title"].render("NGOẠI GIAO THẾ GIỚI", True, (242, 226, 188))
    screen.blit(ts, ts.get_rect(centerx=px + PW // 2 - 10, y=py + 6))
    sub = fonts["sm"].render("Chọn nước để mở Hồ sơ & Thương lượng (hoặc Chuột phải trên bản đồ)", True, (205, 198, 178))
    screen.blit(sub, sub.get_rect(centerx=px + PW // 2 - 8, y=py + 30))

    # 4 Tab lọc nhanh kiểu HOI4
    tab_y = py + 56
    ftabs = [("all", "Tất cả"), ("active", "Chiến & Chư hầu"), ("near", "Lân cận"), ("powers", "Cường quốc")]
    ftw = (PW - 24 - 12) // 4
    for fi, (fid, flbl) in enumerate(ftabs):
        fr = pygame.Rect(px + 12 + fi * (ftw + 4), tab_y, ftw, 26)
        fsel = (_diplo_filter_tab == fid)
        fhv = fr.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (78, 28, 36) if fsel else ((36, 52, 46) if fhv else (26, 38, 34)), fr, border_radius=4)
        if fsel:
            pygame.draw.rect(screen, C_GOLD, (fr.x + 6, fr.bottom - 2, fr.width - 12, 2))
        fs = fonts["sm"].render(flbl, True, C_GOLD if fsel else C_WHITE)
        screen.blit(fs, fs.get_rect(center=fr.center))
        if fhv and m_click and not fsel:
            _diplo_filter_tab = fid
            _diplo_list_scroll = 0

    list_top = tab_y + 34
    list_h = PH - (list_top - py) - 24
    list_clip = pygame.Rect(px + 4, list_top, PW - 8, list_h)
    screen.set_clip(list_clip)

    player_center = _country_centers.get(country.tag) if '_country_centers' in globals() else None

    def _dist_key(t_tag):
        tc = _country_centers.get(t_tag) if '_country_centers' in globals() else None
        if player_center and tc:
            return (player_center[0] - tc[0]) ** 2 + (player_center[1] - tc[1]) ** 2
        return 999999999

    # Lấy toàn bộ quốc gia còn sống (kể cả nước chưa từng giao thiệp!)
    all_tags = [t for t, c in game_state.countries.items() if t != country.tag and not getattr(c, "is_colonizable", False)]
    if _diplo_filter_tab == "active":
        all_tags = [
            t for t in all_tags
            if t in country.at_war_with or t in country.subjects or t in country.allies
            or t in getattr(country, "defense_pacts", set()) or t in getattr(country, "power_bloc", set())
            or country.tag in getattr(game_state.countries[t], "subjects", set())
        ]
    elif _diplo_filter_tab == "near":
        all_tags.sort(key=_dist_key)
        all_tags = all_tags[:22]
    elif _diplo_filter_tab == "powers":
        all_tags.sort(key=lambda t: getattr(game_state.countries[t], "prestige", 0.0), reverse=True)
        all_tags = all_tags[:18]

    if _diplo_filter_tab == "all":
        all_tags.sort(key=lambda t: (
            0 if t in country.at_war_with else (1 if (t in country.subjects or t in country.allies) else 2),
            _dist_key(t),
            -getattr(game_state.countries[t], "prestige", 0.0),
        ))

    row_h = 40
    max_scroll = max(0, len(all_tags) * row_h - list_h)
    _diplo_list_scroll = max(0, min(_diplo_list_scroll, max_scroll))

    y = list_top - _diplo_list_scroll
    for tag in all_tags:
        if y + row_h < list_top:
            y += row_h
            continue
        if y > list_top + list_h:
            break
        ct_obj = game_state.countries.get(tag)
        if not ct_obj:
            continue
        relation = country.relations.get(tag, 0)
        rel_color = get_relations_color(relation)
        rel_name = get_country_display_name(tag, tag) or tag

        row_rect = pygame.Rect(px + 8, y, PW - 16, row_h - 4)
        hov = row_rect.collidepoint(mouse_pos) and list_clip.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (34, 52, 46) if hov else (24, 36, 33), row_rect, border_radius=4)

        flag_box = pygame.Rect(px + 14, y + 6, 32, 22)
        draw_flag_or_tag(screen, fonts, tag, flag_box, game_state=game_state)

        badge = ""
        b_col = C_WHITE
        if tag in country.at_war_with:
            badge, b_col = "[CHIẾN] ", C_RED
        elif country.tag in getattr(ct_obj, "subjects", set()):
            badge, b_col = "[CHỦ] ", C_GOLD
        elif tag in country.subjects:
            badge, b_col = "[CHƯ HẦU] ", (125, 225, 195)
        elif tag in country.allies:
            badge, b_col = "[ĐM] ", (120, 195, 245)

        ns2 = fonts["sm"].render(f"{badge}{rel_name[:20]}", True, b_col if badge else C_WHITE)
        screen.blit(ns2, (px + 54, y + 8))

        bx4 = px + 258
        pygame.draw.rect(screen, (16, 22, 22), (bx4, y + 12, 74, 9), border_radius=4)
        fw2 = int(74 * max(0.0, min(1.0, (relation + 100) / 200.0)))
        if fw2 > 0:
            pygame.draw.rect(screen, rel_color, (bx4, y + 12, fw2, 9), border_radius=4)
        rs2 = fonts["sm"].render(f"{relation:+d}", True, rel_color)
        screen.blit(rs2, (bx4 + 79, y + 8))

        det_btn = pygame.Rect(px + PW - 84, y + 5, 70, 25)
        dh = det_btn.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (52, 86, 68) if (dh or hov) else (34, 54, 46), det_btn, border_radius=4)
        ds3 = fonts["sm"].render("Mở »", True, C_GOLD if (dh or hov) else C_WHITE)
        screen.blit(ds3, ds3.get_rect(center=det_btn.center))
        if (dh or hov) and m_click:
            import game_ui as _gui_focus
            _gui_focus._profile_tag = tag
            _gui_focus._profile_tab = "diplomacy" if tag != game_state.player_tag else "info"
            _gui_focus._focus_country_tag = tag
            _gui_focus._leaderboard_open = False
            _gui_focus._colonize_state = None
            _diplo_detail_tag = None
            show_diplomacy = False
            break

        y += row_h

    screen.set_clip(None)
    if max_scroll > 0:
        scroll_hint = fonts["sm"].render("Cuộn chuột để xem thêm quốc gia", True, C_GREY)
        screen.blit(scroll_hint, scroll_hint.get_rect(centerx=px + PW // 2, y=py + PH - 20))
    elif len(all_tags) == 0:
        empty = fonts["sm"].render("Không có quốc gia nào trong bộ lọc này", True, C_GREY)
        screen.blit(empty, empty.get_rect(centerx=px + PW // 2, y=list_top + 40))

    return close_btn




# ── LOBBY ────────────────────────────────────────────
def run_lobby(screen, fonts, original_map, pol_map, color_to_province, zoom_level):
    global game_state_ref
    sw, sh = screen.get_size()
    map_w, map_h = original_map.get_size()
    zoom = zoom_level
    cam_x = cam_y = 0.0
    is_pan = False
    last_pos = (0, 0)
    sel_tag = None
    sel_mode = "default"
    mode_idx = 0
    PANEL_H = 110
    panel_y = sh - PANEL_H
    btn_st = pygame.Rect(sw - 200, panel_y + 32, 180, 46)
    btn_exit = pygame.Rect(sw - 390, panel_y + 32, 180, 46)
    btn_prev = pygame.Rect(0, 0, 1, 1)
    btn_next = pygame.Rect(0, 0, 1, 1)
    
    diff_val = "normal"
    cheat_val = False
    
    diff_x = sw // 2 - 120
    diff_buttons = [
        ("De", "easy", pygame.Rect(diff_x + 80, panel_y + 10, 50, 26)),
        ("BT", "normal", pygame.Rect(diff_x + 135, panel_y + 10, 50, 26)),
        ("Kho", "hard", pygame.Rect(diff_x + 190, panel_y + 10, 50, 26))
    ]
    cheat_buttons = [
        ("Bat", True, pygame.Rect(diff_x + 80, panel_y + 50, 60, 26)),
        ("Tat", False, pygame.Rect(diff_x + 145, panel_y + 50, 60, 26))
    ]

    def clamp(cx, cy):
        sw2 = int(map_w * zoom)
        sh2 = int(map_h * zoom)
        return cx % sw2, max(panel_y - sh2, min(0.0, cy))

    sc = pygame.transform.scale(pol_map, (int(map_w * zoom), int(map_h * zoom)))
    clock = pygame.time.Clock()

    while True:
        _country_rank_cache.clear()
        _cached_overlord_map.clear()
        m_clicked = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            elif event.type == pygame.MOUSEWHEEL:
                oz = zoom
                zoom = max(zoom_level, min(zoom * (1.15 if event.y > 0 else 1 / 1.15), 8.0))
                if oz != zoom:
                    ex, ey = pygame.mouse.get_pos()
                    cam_x = ex - (ex - cam_x) * (zoom / oz)
                    cam_y = ey - (ey - cam_y) * (zoom / oz)
                    cam_x, cam_y = clamp(cam_x, cam_y)
                    sc = pygame.transform.scale(pol_map, (int(map_w * zoom), int(map_h * zoom)))

            elif event.type == pygame.MOUSEBUTTONDOWN:
                ex, ey = event.pos
                if event.button == 1:
                    m_clicked = True
                    # Check difficulty buttons
                    for label, val, rect in diff_buttons:
                        if rect.collidepoint(ex, ey):
                            diff_val = val
                            pygame.time.wait(100)
                    # Check cheat buttons
                    for label, val, rect in cheat_buttons:
                        if rect.collidepoint(ex, ey):
                            cheat_val = val
                            pygame.time.wait(100)
                            
                    if btn_exit.collidepoint(ex, ey):
                        pygame.time.wait(150)
                        return None, None, None, None
                    elif btn_st.collidepoint(ex, ey) and sel_tag:
                        pygame.time.wait(150)
                        return sel_tag, sel_mode, diff_val, cheat_val
                    elif btn_prev.collidepoint(ex, ey) and sel_tag:
                        av = avail_modes(sel_tag)
                        mode_idx = (mode_idx - 1) % len(av)
                        sel_mode = av[mode_idx]
                    elif btn_next.collidepoint(ex, ey) and sel_tag:
                        av = avail_modes(sel_tag)
                        mode_idx = (mode_idx + 1) % len(av)
                        sel_mode = av[mode_idx]
                    elif ey < panel_y:
                        scaled_w = int(map_w * zoom)
                        scaled_h = int(map_h * zoom)

                        map_x = ex - cam_x
                        map_y = ey - cam_y

                        while map_x < 0:
                            map_x += scaled_w
                        while map_x >= scaled_w:
                            map_x -= scaled_w

                        if 0 <= map_x < scaled_w and 0 <= map_y < scaled_h:
                            rx = int(map_x / zoom)
                            ry = int(map_y / zoom)

                            if 0 <= rx < map_w and 0 <= ry < map_h:
                                rgb = original_map.get_at((rx, ry))[:3]
                                prov = color_to_province.get(rgb)
                                if not prov:
                                    prov = find_closest_province(rgb, color_to_province, tolerance=5)

                                if prov:
                                    owner = getattr(prov, "owner", None)
                                    if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
                                        if sel_tag != owner:
                                            sel_tag = owner
                                            mode_idx = 0
                                            sel_mode = "default"
                                        try:
                                            sys.stdout.buffer.write((f"✓ Chọn: {owner} tại ({rx},{ry}) RGB={rgb}\n").encode("utf-8"))
                                        except Exception:
                                            print("Chosen:", owner, "at", f"({rx},{ry})", "RGB=", rgb)
                        is_pan = True
                        last_pos = event.pos
                elif event.button == 3:
                    is_pan = True
                    last_pos = event.pos

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button in (1, 3):
                    is_pan = False
            elif event.type == pygame.MOUSEMOTION and is_pan:
                ex, ey = event.pos
                cam_x += ex - last_pos[0]
                cam_y += ey - last_pos[1]
                last_pos = event.pos
                cam_x, cam_y = clamp(cam_x, cam_y)

        mx, my = pygame.mouse.get_pos()
        screen.fill(C_SEA)
        sw2 = int(map_w * zoom)
        for ox in (0, -sw2, sw2):
            screen.blit(sc, (int(cam_x) + ox, int(cam_y)))

        ov = pygame.Surface((sw, PANEL_H), pygame.SRCALPHA)
        ov.fill((*C_PANEL, 240))
        screen.blit(ov, (0, panel_y))

        if sel_tag:
            name = get_country_display_name(sel_tag, sel_tag)
            av = avail_modes(sel_tag)
            fl = get_flag(sel_tag, sel_mode, (90, 60))
            fr = pygame.Rect(30, panel_y + 10, 90, 60)
            if fl:
                screen.blit(fl, fr.topleft)
            else:
                raw = game_state_ref.countries_data.get(sel_tag, [80, 80, 80]) if game_state_ref else [80, 80, 80]
                pygame.draw.rect(screen, raw, fr)
            screen.blit(fonts["title"].render(name, True, C_WHITE), (fr.right + 15, panel_y + 10))

            # Display stats in lobby
            c_obj = game_state_ref.countries.get(sel_tag) if (game_state_ref and hasattr(game_state_ref, 'countries')) else None
            if c_obj:
                gdp_val = getattr(c_obj, 'gdp', 0.0)
                pop_val = getattr(c_obj, 'population', 0.0)
                tier_val = getattr(c_obj, 'country_tier', 'City-State')
                cap_val = getattr(c_obj, 'capital', 'Không rõ')
                
                tier_names = {
                    'Empire': 'Đế chế', 'Kingdom': 'Vương quốc', 'Principality': 'Thân vương quốc',
                    'Grand Princ.': 'Đại thân vương quốc', 'City-State': 'Thành bang', 'Hegemony': 'Bá chủ'
                }
                tier_viet = tier_names.get(tier_val, tier_val)
                
                stats_str1 = f"Thủ đô: {cap_val}  |  Cấp: {tier_viet}"
                stats_str2 = f"GDP: £{gdp_val:.0f}M  |  Dân số: {pop_val:.1f}M"
                screen.blit(fonts["sm"].render(stats_str1, True, C_GOLD), (fr.right + 15, panel_y + 42))
                screen.blit(fonts["sm"].render(stats_str2, True, C_GREY), (fr.right + 15, panel_y + 62))

            btn_prev = btn_next = pygame.Rect(0, 0, 1, 1)
        else:
            hs = fonts["hud"].render("Click vao mot quoc gia tren ban do...", True, C_GREY)
            screen.blit(hs, (30, panel_y + 40))
            btn_prev = btn_next = pygame.Rect(0, 0, 1, 1)

        # Draw Difficulty
        text(screen, fonts, "sm", "Do kho:", diff_x, panel_y + 15, C_GREY)
        for label, val, rect in diff_buttons:
            is_active = (diff_val == val)
            hov = rect.collidepoint(mx, my)
            if is_active:
                bg = (35, 65, 45)
                border = C_GOLD
                text_col = C_WHITE
            elif hov:
                bg = (30, 45, 60)
                border = C_GOLD
                text_col = C_WHITE
            else:
                bg = (20, 26, 35)
                border = C_BORDER
                text_col = C_GREY
            pygame.draw.rect(screen, bg, rect, border_radius=4)
            pygame.draw.rect(screen, border, rect, 1, border_radius=4)
            lbl_s = fonts["sm"].render(label, True, text_col)
            screen.blit(lbl_s, lbl_s.get_rect(center=rect.center))

        # Draw Cheat Mode
        text(screen, fonts, "sm", "Cheat mode:", diff_x, panel_y + 55, C_GREY)
        for label, val, rect in cheat_buttons:
            is_active = (cheat_val == val)
            hov = rect.collidepoint(mx, my)
            if is_active:
                bg = (35, 65, 45)
                border = C_GOLD
                text_col = C_WHITE
            elif hov:
                bg = (30, 45, 60)
                border = C_GOLD
                text_col = C_WHITE
            else:
                bg = (20, 26, 35)
                border = C_BORDER
                text_col = C_GREY
            pygame.draw.rect(screen, bg, rect, border_radius=4)
            pygame.draw.rect(screen, border, rect, 1, border_radius=4)
            lbl_s = fonts["sm"].render(label, True, text_col)
            screen.blit(lbl_s, lbl_s.get_rect(center=rect.center))

        # Draw Exit Button
        exit_hov = btn_exit.collidepoint(mx, my)
        exit_bg = (100, 40, 40) if exit_hov else (60, 25, 25)
        exit_border = C_GOLD if exit_hov else C_BORDER
        pygame.draw.rect(screen, exit_bg, btn_exit, border_radius=8)
        pygame.draw.rect(screen, exit_border, btn_exit, 1, border_radius=8)
        exit_lbl = fonts["hud"].render("THOAT", True, C_WHITE)
        screen.blit(exit_lbl, exit_lbl.get_rect(center=btn_exit.center))

        ac = bool(sel_tag)
        bc = (55, 150, 75) if btn_st.collidepoint(mx, my) and ac else ((40, 120, 60) if ac else (40, 48, 58))
        pygame.draw.rect(screen, bc, btn_st, border_radius=8)
        if ac:
            gold_border(screen, btn_st.x, btn_st.y, btn_st.w, btn_st.h, 8)
        else:
            pygame.draw.rect(screen, C_BORDER, btn_st, 1, border_radius=8)
        bs = fonts["hud"].render("VAO GAME  >", True, C_WHITE if ac else C_GREY)
        screen.blit(bs, bs.get_rect(center=btn_st.center))

        pygame.display.flip()
        clock.tick(60)

        pygame.display.flip(); clock.tick(60)


# ── GAME ─────────────────────────────────────────────
def run_game(screen, fonts, game_state, original_map, pol_map,
             color_to_province, init_zoom, combined_political, combined_province):
    global show_diplomacy, diplomacy_selected_tag, current_map_mode, _leaderboard_btn_held, _leaderboard_open, country_name_surface, _menu_btn_held_global, show_projects_panel, show_market_panel, show_build_panel, show_politics_panel, show_war_panel, show_research_panel, show_focus_panel, _build_tab, _map_topology_ver, _selected_army_id, _pending_war_confirm, _active_battle_report_modal, _active_letter_modal, _search_open, _search_query
   
    sw, sh = screen.get_size()
    map_w, map_h = original_map.get_size()
    zoom = init_zoom
    cam_x = cam_y = 0.0
    is_pan = False
    last_pos = (0, 0)
    sel_tag = game_state.player_tag
    cur_map = combined_political  # Dùng bản đồ phím 1 cũ làm mặc định
    next_turn_cooldown = 0
    show_diplomacy = False
    diplomacy_selected_tag = None
    current_map_mode = MAP_MODE_POLITICAL
    show_build_panel = False
    show_politics_panel = False
    show_war_panel = False
    show_research_panel = False
    show_focus_panel = False
    selected_state = None
    selected_province = None
    minimap_surf = pygame.transform.scale(pol_map, (180, 100))

    def clamp(cx, cy):
        sw2 = int(map_w * zoom)
        sh2 = int(map_h * zoom)
        return cx % sw2, max(sh - sh2, min(float(HUD_H), cy))

    def center_camera_on_country(tag):
        nonlocal cam_x, cam_y, zoom, sc, sel_tag
        center = _country_centers.get(tag)
        if not center:
            return False

        target_zoom = min(ZOOM_MAX, max(zoom, init_zoom * 3.0))
        if target_zoom != zoom:
            zoom = target_zoom
            sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))

        focus_x = sw // 2 + (170 if sw > 900 else 0)
        focus_y = HUD_H + (sh - HUD_H) // 2
        cam_x = focus_x - center[0] * zoom
        cam_y = focus_y - center[1] * zoom
        cam_x, cam_y = clamp(cam_x, cam_y)
        sel_tag = tag
        return True

    sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
    clock = pygame.time.Clock()

    import pygame_gui
    ui_manager = pygame_gui.UIManager((sw, sh), 'data/themes/vic3_theme.json')
    market_panel_container = None
    last_market_date = ""

    while True:
        time_delta = clock.tick(FPS) / 1000.0
        
        # Market panel đã chuyển sang native Pygame Victoria 3 (không dùng pygame_gui container cũ nữa)
        if market_panel_container is not None:
            market_panel_container.kill()
            market_panel_container = None

        ui_manager.update(time_delta)

        _country_rank_cache.clear()
        _cached_overlord_map.clear()
        if getattr(game_state, 'force_exit_to_lobby', False):
            game_state.force_exit_to_lobby = False
            show_diplomacy = False
            return

        if next_turn_cooldown > 0:
            next_turn_cooldown -= 1

        for event in pygame.event.get():
            ui_manager.process_events(event)
            
            # Xử lý sự kiện click nút đóng của pygame-gui
            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if market_panel_container is not None and event.ui_element == market_panel_container.close_btn:
                    show_market_panel = False
            
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # Nếu menu đang mở, chỉ nhận phím ESC để tắt menu, bỏ qua tất cả các sự kiện khác
            import game_ui as _gui_m
            if _gui_m._menu_open:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    _gui_m._menu_open = False
                    pygame.time.wait(150)
                continue

            # Nếu có sự kiện đang mở -> cho phép bấm SPACE/ENTER để đóng nhanh event 1 lựa chọn!
            if game_state.last_event is not None:
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                    opts_ev = game_state.last_event.get("options", [])
                    if len(opts_ev) <= 1:
                        game_state.last_event = None
                continue

            elif event.type == pygame.KEYDOWN:
                if getattr(_gui_m, "_search_open", False):
                    if event.key == pygame.K_ESCAPE:
                        _gui_m._search_open = False
                        _gui_m._search_query = ""
                    elif event.key == pygame.K_BACKSPACE:
                        _gui_m._search_query = _gui_m._search_query[:-1]
                    elif event.key == pygame.K_RETURN:
                        res_s = _search_countries_and_states(_gui_m._search_query, game_state)
                        if res_s:
                            kind_j, key_j = res_s[0][0], res_s[0][1]
                            if kind_j == "country":
                                center_camera_on_country(key_j)
                                _gui_m._profile_tag = key_j
                            elif kind_j == "state":
                                pt_s = getattr(game_state, "_state_centers", {}).get(key_j)
                                if pt_s:
                                    zoom = max(zoom, 0.75)
                                    cam_x, cam_y = clamp(sw / 2 - pt_s[0] * zoom, sh / 2 - pt_s[1] * zoom)
                                    sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                                st_obj_j = game_state.states.get(key_j)
                                if st_obj_j:
                                    _gui_m._inspected_state = (st_obj_j, st_obj_j.owner)
                        _gui_m._search_open = False
                        _gui_m._search_query = ""
                    elif event.unicode and len(_gui_m._search_query) < 36 and event.unicode.isprintable():
                        _gui_m._search_query += event.unicode
                    continue

                if event.key == pygame.K_f and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                    _gui_m._search_open = True
                    _gui_m._search_query = ""
                    continue

                if event.key == pygame.K_ESCAPE:
                    if getattr(_gui_m, "_pending_war_confirm", None):
                        _gui_m._pending_war_confirm = None
                    elif getattr(_gui_m, "_active_battle_report_modal", False):
                        _gui_m._active_battle_report_modal = False
                    elif getattr(_gui_m, "_active_letter_modal", False):
                        _gui_m._active_letter_modal = False
                    elif getattr(_gui_m, "_selected_army_id", None):
                        _gui_m._selected_army_id = None
                    elif getattr(_gui_m, "_selected_law_category", None):
                        _gui_m._selected_law_category = None
                    elif show_build_panel or show_politics_panel or show_war_panel or show_diplomacy or show_projects_panel or show_market_panel or show_research_panel or show_focus_panel or _gui_m._profile_tag or _gui_m._colonize_state or _gui_m._inspected_state:
                        show_build_panel = False
                        show_politics_panel = False
                        show_war_panel = False
                        show_diplomacy = False
                        show_projects_panel = False
                        show_market_panel = False
                        show_research_panel = False
                        show_focus_panel = False
                        _gui_m._selected_law_category = None
                        _gui_m._profile_tag = None
                        _gui_m._colonize_state = None
                        _gui_m._inspected_state = None
                    else:
                        _gui_m._menu_open = not _gui_m._menu_open
                        _gui_m._menu_mode = "main"
                elif event.key == pygame.K_c:
                    if getattr(game_state, 'cheat_mode', False):
                        player_country = game_state.player_country
                        if player_country:
                            player_country.treasury += 1000
                            game_state.last_event = {
                                "title": "CHEAT MODE KÍCH HOẠT",
                                "desc": "Bạn đã sử dụng phím tắt Cheat (C) để nhận thêm ngân khố:\n\n+£1,000 Ngân khố\n(Đã bỏ cộng Uy tín để giữ cân bằng chiến tranh & sáp nhập)",
                                "effect_text": "Xác nhận"
                            }
                elif event.key == pygame.K_SPACE and next_turn_cooldown == 0:
                    game_state.next_turn()
                    next_turn_cooldown = 10
                elif event.key == pygame.K_v:
                    _open_exclusive_panel(None if show_diplomacy else "show_diplomacy")
                elif event.key == pygame.K_1:
                    if current_map_mode != MAP_MODE_POLITICAL:
                        current_map_mode = MAP_MODE_POLITICAL
                        game_state._mode_switch_only = True
                        game_state.needs_map_update = True
                    print("Map mode: Political (Key 1)")
                elif event.key == pygame.K_2:
                    if current_map_mode != MAP_MODE_DIPLOMACY:
                        current_map_mode = MAP_MODE_DIPLOMACY
                        game_state._mode_switch_only = True
                        game_state.needs_map_update = True
                    print("Map mode: Diplomacy (Key 2)")
                elif event.key == pygame.K_3:
                    if current_map_mode != MAP_MODE_EPIDEMIC:
                        current_map_mode = MAP_MODE_EPIDEMIC
                        game_state._mode_switch_only = True
                        game_state.needs_map_update = True
                    print("Map mode: Epidemic (Key 3)")
                elif event.key == pygame.K_b:
                    _open_exclusive_panel(None if show_build_panel else "show_build_panel")
                elif event.key == pygame.K_p:
                    _open_exclusive_panel(None if show_politics_panel else "show_politics_panel")
                elif event.key == pygame.K_w:
                    _open_exclusive_panel(None if show_war_panel else "show_war_panel")
                elif event.key == pygame.K_f:
                    # Phím F mở thẳng Tab Dự án Quốc gia tích hợp ngay trong Bảng Xây dựng!
                    if show_build_panel and _build_tab == "projects":
                        show_build_panel = False
                    else:
                        _open_exclusive_panel("show_build_panel")
                        _build_tab = "projects"
                elif event.key == pygame.K_m:
                    _open_exclusive_panel(None if show_market_panel else "show_market_panel")
                elif event.key == pygame.K_t:
                    _open_exclusive_panel(None if show_research_panel else "show_research_panel")
                elif event.key == pygame.K_j:
                    _open_exclusive_panel(None if show_focus_panel else "show_focus_panel")

            elif event.type == pygame.MOUSEWHEEL:
                # Scroll diplomacy / politics law modal if open, else zoom map
                if show_politics_panel or show_research_panel or show_focus_panel:
                    import game_ui as _gui_ref
                    if show_politics_panel and getattr(_gui_ref, "_selected_law_category", None):
                        _gui_ref._law_scroll = max(0, getattr(_gui_ref, "_law_scroll", 0) - event.y)
                elif show_diplomacy and _diplo_detail_tag:
                    import game_ui as _gui_ref
                    _gui_ref._diplo_scroll = max(0, _gui_ref._diplo_scroll - event.y * 30)
                elif show_diplomacy:
                    import game_ui as _gui_ref
                    _gui_ref._diplo_list_scroll = max(0, _gui_ref._diplo_list_scroll - event.y * 40)
                elif _leaderboard_open:
                    import game_ui as _gui_ref
                    sorted_countries = sorted(game_state.countries.values(), key=lambda c: c.prestige, reverse=True)
                    total_h = len(sorted_countries) * 32
                    list_h = sh - (HUD_H + 12) - 58 - 32 - 44
                    max_scroll = max(0, total_h - list_h)
                    _gui_ref._leaderboard_scroll = max(0, min(max_scroll, _gui_ref._leaderboard_scroll - event.y * 30))
                else:
                    oz = zoom
                    zoom = max(init_zoom, min(zoom * (1.2 if event.y > 0 else 1 / 1.2), ZOOM_MAX))
                    if oz != zoom:
                        mx, my = pygame.mouse.get_pos()
                        cam_x = mx - (mx - cam_x) * (zoom / oz)
                        cam_y = my - (my - cam_y) * (zoom / oz)
                        cam_x, cam_y = clamp(cam_x, cam_y)
                        sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))

            elif event.type == pygame.MOUSEBUTTONDOWN:
                ex, ey = event.pos
                is_panel_clicked = is_ui_blocking_click((ex, ey), game_state)
                    
                if event.button == 1:  # Left click - chọn quốc gia / bắt đầu pan
                    if not is_panel_clicked:
                        is_pan = True
                        last_pos = event.pos
                        _click_start = event.pos  # sẽ dùng ở MOUSEBUTTONUP
                elif event.button == 3:  # Right click - mở Hồ sơ Quốc gia hợp nhất (tab Ngoại giao) hoặc Khai phá Đất hoang!
                    if not is_panel_clicked:
                        scaled_w = int(map_w * zoom)
                        map_x = ex - cam_x
                        while map_x < 0:
                            map_x += scaled_w
                        while map_x >= scaled_w:
                            map_x -= scaled_w
                        rx = int(map_x / zoom)
                        ry = int((ey - cam_y) / zoom)
                        if 0 <= rx < map_w and 0 <= ry < map_h:
                            rgb = original_map.get_at((rx, ry))[:3]
                            prov = color_to_province.get(rgb)
                            if not prov:
                                prov = find_closest_province(rgb, color_to_province, tolerance=5)
                            if prov and not getattr(prov, "is_sea", False) and not getattr(prov, "is_lake", False):
                                selected_province = prov
                                selected_state = _province_to_state_fast.get(prov.color)
                                owner = getattr(prov, "owner", None)
                                import game_ui as _gui
                                from engine.colonization import is_colonizable_state
                                # Nếu đang chọn 1 Quân đoàn trên bản đồ -> Click phải vào Bang đích để ra lệnh hành quân!
                                if getattr(_gui, "_selected_army_id", None) and selected_state:
                                    from engine.armies_map import order_army_move
                                    ok_mv, msg_mv = order_army_move(game_state.player_country, _gui._selected_army_id, selected_state.name, game_state)
                                    push_toast("Lệnh Hành quân" if ok_mv else "Không thể hành quân", msg_mv, color=(120, 225, 145) if ok_mv else (235, 110, 100))
                                elif selected_state and is_colonizable_state(selected_state, game_state, clicked_prov=prov):
                                    _gui._colonize_state = selected_state
                                    _gui._inspected_state = None
                                    _gui._profile_tag = None
                                    _gui._leaderboard_open = False
                                    show_diplomacy = False
                                    show_war_panel = False
                                elif owner and owner not in ("SEA", "LAKE", "Không có / Đất trống") and owner in game_state.countries:
                                    sel_tag = owner
                                    show_diplomacy = False
                                    show_war_panel = False
                                    _gui._leaderboard_open = False
                                    _gui._colonize_state = None
                                    _gui._inspected_state = None
                                    _gui._profile_tag = owner
                                    _gui._profile_tab = "info" if owner == game_state.player_tag else "diplomacy"
                                    player = game_state.player_country
                                    if player and owner != game_state.player_tag and owner not in player.relations:
                                        player.relations[owner] = 0
                                    print(f"Selected: {owner} (right click) -> Unified Profile Diplomacy")

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    # Nếu khoảng cách di chuyển nhỏ (<= 5px) → đây là click thật, chọn tỉnh/bang
                    ex, ey = event.pos
                    sx, sy = last_pos
                    if abs(ex - sx) <= 5 and abs(ey - sy) <= 5:
                        is_panel_clicked = is_ui_blocking_click((ex, ey), game_state)

                        # Click trực tiếp vào Quân đoàn trên bản đồ -> Chọn / Bỏ chọn để điều quân bằng Click phải!
                        army_clicked = False
                        if not is_panel_clicked and _army_token_rects:
                            for ar_rect, ar_obj in _army_token_rects:
                                if ar_rect.collidepoint(ex, ey):
                                    if _selected_army_id == ar_obj["id"]:
                                        _selected_army_id = None
                                    else:
                                        _selected_army_id = ar_obj["id"]
                                        push_toast(
                                            f"Đã chọn {ar_obj['name']} ({ar_obj['men']//1000}k)",
                                            "Click PHẢI vào Bang đích để hành quân · ESC để bỏ chọn",
                                            color=(235, 200, 82), ttl_ms=4500,
                                        )
                                    army_clicked = True
                                    break

                        # Click trực tiếp vào Biểu tượng Mặt trận Kiếm chéo trên bản đồ -> Mở Bảng Chiến tranh!
                        front_clicked = False
                        if not is_panel_clicked and not army_clicked and _frontline_click_rects:
                            for fr_rect, _fr_pair in _frontline_click_rects:
                                if fr_rect.collidepoint(ex, ey):
                                    show_war_panel = True
                                    front_clicked = True
                                    break
                            
                        if not is_panel_clicked and not front_clicked and not army_clicked:
                            scaled_w = int(map_w * zoom)
                            map_x = ex - cam_x
                            while map_x < 0:
                                map_x += scaled_w
                            while map_x >= scaled_w:
                                map_x -= scaled_w
                            rx = int(map_x / zoom)
                            ry = int((ey - cam_y) / zoom)
                            if 0 <= rx < map_w and 0 <= ry < map_h:
                                rgb = original_map.get_at((rx, ry))[:3]
                                prov = color_to_province.get(rgb)
                                if not prov:
                                    prov = find_closest_province(rgb, color_to_province, tolerance=5)
                                if prov and not getattr(prov, "is_sea", False) and not getattr(prov, "is_lake", False):
                                    selected_province = prov
                                    selected_state = _province_to_state_fast.get(prov.color)
                                    owner = getattr(prov, "owner", None)
                                    import game_ui as _gui
                                    from engine.colonization import is_colonizable_state
                                    # CHẾ ĐỘ HỘI NGHỊ HÒA ƯỚC: Click thẳng vào đất địch trên bản đồ để chọn/bỏ đòi đất!
                                    p_conf = getattr(game_state, "pending_peace_conference", None)
                                    in_trade_land = bool(_gui._profile_tag and _gui._profile_tag != game_state.player_tag and _gui._profile_tab == "trade" and _gui._trade_cat == "land")
                                    if p_conf is not None and selected_state:
                                        if owner == p_conf["target_tag"] and "full_annex" not in p_conf.get("selected_terms", set()):
                                            sel_s = p_conf.setdefault("selected_states", set())
                                            occ_s = set(p_conf.get("occupied_states", []))
                                            _sc_fn = p_conf.get("_state_cost_fn")
                                            scost = _sc_fn(selected_state.name) if callable(_sc_fn) else (18 if selected_state.name in occ_s else 30)
                                            if selected_state.name in sel_s:
                                                sel_s.discard(selected_state.name)
                                            elif p_conf.get("_remain_pts", 0) >= scost:
                                                sel_s.add(selected_state.name)
                                    elif in_trade_land and selected_state:
                                        from engine.game_state import get_country_owned_states
                                        if not hasattr(_gui, "_trade_give_states"):
                                            _gui._trade_give_states = set()
                                        if not hasattr(_gui, "_trade_buy_states"):
                                            _gui._trade_buy_states = set()
                                        if owner == game_state.player_tag:
                                            if selected_state.name in _gui._trade_give_states:
                                                _gui._trade_give_states.discard(selected_state.name)
                                            elif len(get_country_owned_states(game_state, game_state.player_tag)) - len(_gui._trade_give_states) > 1:
                                                _gui._trade_give_states.add(selected_state.name)
                                        elif owner == _gui._profile_tag:
                                            if selected_state.name in _gui._trade_buy_states:
                                                _gui._trade_buy_states.discard(selected_state.name)
                                            elif len(get_country_owned_states(game_state, _gui._profile_tag)) - len(_gui._trade_buy_states) > 1:
                                                _gui._trade_buy_states.add(selected_state.name)
                                    elif selected_state and is_colonizable_state(selected_state, game_state, clicked_prov=prov):
                                        _gui._colonize_state = selected_state
                                        _gui._inspected_state = None
                                        _gui._profile_tag = None
                                        _gui._leaderboard_open = False
                                        show_war_panel = False
                                    elif selected_state and owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
                                        sel_tag = owner
                                        _gui._colonize_state = None
                                        _gui._profile_tag = None
                                        _gui._leaderboard_open = False
                                        show_war_panel = False
                                        # Lưu (state, clicked_owner) để hỗ trợ Bang bị chia như Malaya / Laos!
                                        _gui._inspected_state = (selected_state, owner)
                                        if owner == game_state.player_tag:
                                            _gui._selected_build_state = selected_state
                                    sname = selected_state.name if selected_state else "None"
                                    print(f"Selected Province: {prov.id}, State: {sname}, Owner: {owner}")
                    is_pan = False

            elif event.type == pygame.MOUSEMOTION and is_pan:
                ex, ey = event.pos
                cam_x += ex - last_pos[0]
                cam_y += ey - last_pos[1]
                last_pos = event.pos
                cam_x, cam_y = clamp(cam_x, cam_y)

        # Check if map needs update (VÁ BẢN ĐỒ CỤC BỘ & CHUYỂN CHẾ ĐỘ BẢN ĐỒ TỨC THÌ TỪ CACHE!)
        if getattr(game_state, 'needs_map_update', False):
            game_state.needs_map_update = False
            mode_switch_only = bool(getattr(game_state, '_mode_switch_only', False))
            game_state._mode_switch_only = False
            is_political = (cur_map is combined_political)
            dirty_provs = set(getattr(game_state, 'dirty_provinces', set()) or set())
            if hasattr(game_state, 'dirty_provinces'):
                game_state.dirty_provinces.clear()
            if hasattr(game_state, 'dirty_tags'):
                game_state.dirty_tags.clear()
            force_full = bool(getattr(game_state, 'full_map_rebuild', False))
            game_state.full_map_rebuild = False

            if mode_switch_only and not dirty_provs and not force_full:
                # Chuyển chế độ bản đồ 1/2/3: KHÔNG vẽ lại tên nước & dùng cache bề mặt / cache biên giới!
                pol_map_new = generate_political_map(
                    original_map, color_to_province,
                    game_state.countries_data, countries_full, mode=current_map_mode
                )
                pol_map.blit(pol_map_new, (0, 0))
                combined_political.fill((0, 0, 0, 0))
                combined_political.blit(pol_map, (0, 0))
                if country_name_surface is not None:
                    combined_political.blit(country_name_surface, (0, 0))
                cur_map = combined_political if is_political else combined_province
                sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                minimap_surf = pygame.transform.scale(pol_map, (180, 100))
            else:
                _state_outline_cache.clear()
                _war_front_cache.clear()
                patched_rect = None
                if dirty_provs and not force_full and current_map_mode == MAP_MODE_POLITICAL:
                    patched_rect = patch_political_map_dirty(
                        pol_map, color_to_province,
                        game_state.countries_data, countries_full,
                        dirty_provs, mode=current_map_mode
                    )

                if patched_rect is not None:
                    _map_topology_ver += 1
                    _map_mode_cache.pop(MAP_MODE_DIPLOMACY, None)
                    _map_mode_cache.pop(MAP_MODE_EPIDEMIC, None)
                    _map_mode_cache[MAP_MODE_POLITICAL] = (_compute_map_mode_sig(MAP_MODE_POLITICAL), pol_map.copy())
                    country_name_surface = generate_country_name_map(
                        original_map, color_to_province, game_state.countries_data, fonts
                    )
                    combined_political.blit(pol_map, (0, 0))
                    if country_name_surface is not None:
                        combined_political.blit(country_name_surface, (0, 0))
                    cur_map = combined_political if is_political else combined_province
                    sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                    minimap_surf = pygame.transform.scale(pol_map, (180, 100))
                    print(f"[Fast Map Patch] Patched {patched_rect.w}x{patched_rect.h}px at ({patched_rect.x},{patched_rect.y})!")
                else:
                    _map_topology_ver += 1
                    _map_mode_cache.clear()
                    print("Regenerating map surfaces dynamically...")
                    country_name_surface = generate_country_name_map(original_map, color_to_province,
                                                                     game_state.countries_data, fonts)
                    pol_map_new = generate_political_map(original_map, color_to_province,
                                                         game_state.countries_data, countries_full, mode=current_map_mode)
                    pol_map.blit(pol_map_new, (0, 0))
                    combined_political.fill((0, 0, 0, 0))
                    combined_political.blit(pol_map, (0, 0))
                    if country_name_surface is not None:
                        combined_political.blit(country_name_surface, (0, 0))
                    cur_map = combined_political if is_political else combined_province
                    sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                    minimap_surf = pygame.transform.scale(pol_map, (180, 100))

        import game_ui as _gui_focus
        if _gui_focus._focus_country_tag:
            if center_camera_on_country(_gui_focus._focus_country_tag):
                print(f"Focused country: {_gui_focus._focus_country_tag}")
            _gui_focus._focus_country_tag = None

        # Render
        mx, my = pygame.mouse.get_pos()
        screen.fill(C_SEA)
        sw2 = int(map_w * zoom)
        for ox in (0, -sw2, sw2):
            screen.blit(sc, (int(cam_x) + ox, int(cam_y)))

        # Vẽ tuyến Mặt trận Chiến tranh kiểu Victoria 3 & Quân đoàn di chuyển trên bản đồ (HOI4/AoH3!)
        draw_war_frontlines_on_map(screen, fonts, original_map, color_to_province, game_state, cam_x, cam_y, zoom, sw2)
        draw_armies_and_battles_on_map(screen, fonts, original_map, color_to_province, game_state, cam_x, cam_y, zoom, sw2)

        # Vẽ vùng sáng XANH / ĐỎ các bang địch trực tiếp trên bản đồ khi đang mở Hội nghị Hòa ước!
        p_conf_vis = getattr(game_state, "pending_peace_conference", None)
        if p_conf_vis is not None:
            from engine.game_state import get_country_owned_states
            t_tag_pc = p_conf_vis["target_tag"]
            sel_s_pc = p_conf_vis.get("selected_states", set())
            full_pc = "full_annex" in p_conf_vis.get("selected_terms", set())
            for est in get_country_owned_states(game_state, t_tag_pc):
                is_picked = full_pc or (est.name in sel_s_pc)
                f_c = (70, 230, 125, 95) if is_picked else (230, 75, 75, 55)
                e_c = (115, 255, 160, 245) if is_picked else (245, 115, 110, 215)
                ov_p = get_state_hover_outline(original_map, est, owner_filter=t_tag_pc, fill_rgba=f_c, edge_rgba=e_c)
                if ov_p is not None:
                    ov_s, (ox0, oy0) = ov_p
                    sc_ov = pygame.transform.scale(ov_s, (max(1, int(ov_s.get_width() * zoom)), max(1, int(ov_s.get_height() * zoom))))
                    for ox_w in (0, -sw2, sw2):
                        screen.blit(sc_ov, (int(cam_x + ox0 * zoom) + ox_w, int(cam_y + oy0 * zoom)))

        # Vẽ vùng sáng XANH (bang nhượng) & VÀNG (bang mua) trên bản đồ khi đang mở Trade -> Đất đai & Khối!
        if _profile_tag and _profile_tag != game_state.player_tag and _profile_tab == "trade" and _trade_cat == "land":
            for sn_tr in globals().get("_trade_give_states", set()):
                st_tr = game_state.states.get(sn_tr)
                if st_tr:
                    ov_tr = get_state_hover_outline(original_map, st_tr, owner_filter=game_state.player_tag, fill_rgba=(70, 230, 125, 95), edge_rgba=(115, 255, 160, 245))
                    if ov_tr:
                        ov_s, (ox0, oy0) = ov_tr
                        sc_ov = pygame.transform.scale(ov_s, (max(1, int(ov_s.get_width() * zoom)), max(1, int(ov_s.get_height() * zoom))))
                        for ox_w in (0, -sw2, sw2):
                            screen.blit(sc_ov, (int(cam_x + ox0 * zoom) + ox_w, int(cam_y + oy0 * zoom)))
            for sn_tr in globals().get("_trade_buy_states", set()):
                st_tr = game_state.states.get(sn_tr)
                if st_tr:
                    ov_tr = get_state_hover_outline(original_map, st_tr, owner_filter=_profile_tag, fill_rgba=(245, 205, 65, 95), edge_rgba=(255, 230, 110, 245))
                    if ov_tr:
                        ov_s, (ox0, oy0) = ov_tr
                        sc_ov = pygame.transform.scale(ov_s, (max(1, int(ov_s.get_width() * zoom)), max(1, int(ov_s.get_height() * zoom))))
                        for ox_w in (0, -sw2, sw2):
                            screen.blit(sc_ov, (int(cam_x + ox0 * zoom) + ox_w, int(cam_y + oy0 * zoom)))

        # Vẽ viền sáng (Hover Highlight) CHỈ quanh đúng phần lãnh thổ của chủ sở hữu tỉnh đang trỏ chuột!
        hovered_label_info = None
        if not is_pan and not is_ui_blocking_click((mx, my), game_state):
            map_x_h = (mx - cam_x) % sw2
            rx_h = int(map_x_h / zoom)
            ry_h = int((my - cam_y) / zoom)
            if 0 <= rx_h < map_w and 0 <= ry_h < map_h:
                rgb_h = original_map.get_at((rx_h, ry_h))[:3]
                prov_h = color_to_province.get(rgb_h)
                if prov_h and not getattr(prov_h, "is_sea", False) and not getattr(prov_h, "is_lake", False):
                    st_h = _province_to_state_fast.get(prov_h.color)
                    if st_h:
                        own_h = getattr(prov_h, "owner", None) or getattr(st_h, "owner", None)
                        ov_data = get_state_hover_outline(original_map, st_h, owner_filter=own_h)
                        if ov_data is not None:
                            ov_surf, (ox0, oy0) = ov_data
                            ow_s = max(1, int(ov_surf.get_width() * zoom))
                            oh_s = max(1, int(ov_surf.get_height() * zoom))
                            scaled_ov = pygame.transform.scale(ov_surf, (ow_s, oh_s))
                            for ox_w in (0, -sw2, sw2):
                                screen.blit(scaled_ov, (int(cam_x + ox0 * zoom) + ox_w, int(cam_y + oy0 * zoom)))
                        st_dn = st_h.display_name if not callable(getattr(st_h, "display_name", None)) else st_h.display_name()
                        from engine.colonization import is_colonizable_province
                        own_dn = get_country_display_name(own_h, own_h) if own_h else "Đất hoang"
                        if p_conf_vis is not None and own_h == p_conf_vis["target_tag"]:
                            col_sfx = " (Click để chọn/bỏ đòi đất!)"
                        elif is_colonizable_province(prov_h, game_state):
                            col_sfx = " (Đất hoang · Click khai phá)"
                        else:
                            col_sfx = ""
                        hovered_label_info = f"{st_dn} · {own_dn}{col_sfx}"

        draw_map_vignette(screen)
        if hovered_label_info:
            hs_m = fonts["sm"].render(hovered_label_info, True, (245, 232, 185))
            hw_m, hh_m = hs_m.get_width() + 14, hs_m.get_height() + 8
            hx_m = min(sw - hw_m - 10, mx + 16)
            hy_m = min(sh - hh_m - 10, my + 16)
            pygame.draw.rect(screen, (18, 28, 25), (hx_m, hy_m, hw_m, hh_m), border_radius=4)
            pygame.draw.rect(screen, C_GOLD, (hx_m, hy_m, hw_m, hh_m), 1, border_radius=4)
            screen.blit(hs_m, (hx_m + 7, hy_m + 4))

        # Handle Mini-map click/drag interaction
        if pygame.mouse.get_pressed()[0]:
            minimap_rect = pygame.Rect(sw - 192, sh - 152, 180, 100)
            if minimap_rect.collidepoint(mx, my):
                # Calculate relative coordinates
                click_x = mx - (sw - 192)
                click_y = my - (sh - 152)
                
                # Convert to map coordinates
                scale_w = 180.0 / map_w
                scale_h = 100.0 / map_h
                target_map_x = click_x / scale_w
                target_map_y = click_y / scale_h
                
                # Center camera on target_map_x, target_map_y
                center_screen_x = sw // 2
                center_screen_y = HUD_H + (sh - HUD_H) // 2
                
                cam_x = center_screen_x - target_map_x * zoom
                cam_y = center_screen_y - target_map_y * zoom
                cam_x, cam_y = clamp(cam_x, cam_y)

        # Render Mini-map
        if minimap_surf is not None:
            mx_pos = sw - 192
            my_pos = sh - 152
            
            # Backing panel
            pygame.draw.rect(screen, (20, 20, 20), (mx_pos - 4, my_pos - 4, 188, 108), border_radius=6)
            
            # Draw scaled political map
            screen.blit(minimap_surf, (mx_pos, my_pos))
            
            # Viewport calculation
            map_w_zoom = map_w * zoom
            view_x_wrapped = (-cam_x) % map_w_zoom
            scale_w = 180.0 / map_w
            scale_h = 100.0 / map_h
            
            rx = (view_x_wrapped / zoom) * scale_w
            ry = ((HUD_H - cam_y) / zoom) * scale_h
            rw = (sw / zoom) * scale_w
            rh = ((sh - HUD_H) / zoom) * scale_h
            
            # Draw camera red box with clipping
            old_clip = screen.get_clip()
            screen.set_clip(pygame.Rect(mx_pos, my_pos, 180, 100))
            pygame.draw.rect(screen, (255, 60, 60), (mx_pos + rx, my_pos + ry, rw, rh), 1)
            pygame.draw.rect(screen, (255, 60, 60), (mx_pos + rx - 180, my_pos + ry, rw, rh), 1)
            pygame.draw.rect(screen, (255, 60, 60), (mx_pos + rx + 180, my_pos + ry, rw, rh), 1)
            screen.set_clip(old_clip)
            
            # Gold frame
            pygame.draw.rect(screen, C_GOLD_DIM, (mx_pos - 2, my_pos - 2, 184, 104), 2, border_radius=4)

        # draw_sidebar disabled to maximize map view space
        pass
        btn = draw_hud(screen, fonts, game_state, sw, sh)

        # BXH collapsible: draw + get toggle button rect
        ldb_btn = draw_leaderboard(screen, fonts, game_state,
                                   x=12, y=HUD_H + 12, width=290, max_rows=8,
                                   mouse_pos=(mx, my))
        # Handle toggle click (simple press check)
        if pygame.mouse.get_pressed()[0] and ldb_btn.collidepoint(mx, my):
            if not _leaderboard_btn_held:
                import game_ui as _gui_m
                _gui_m._leaderboard_open = not _gui_m._leaderboard_open
                _leaderboard_btn_held = True
        else:
            _leaderboard_btn_held = False

        # Draw country profile, wasteland colonization, or left-click state inspector sidebar
        import game_ui as _gui
        if _gui._profile_tag:
            draw_country_profile(screen, fonts, game_state, _gui._profile_tag, (mx, my))
        elif _gui._colonize_state:
            draw_colonize_panel(screen, fonts, game_state)
        elif _gui._inspected_state:
            draw_state_inspector(screen, fonts, game_state)

        if show_build_panel:
            if selected_state is None and game_state.player_country and getattr(game_state.player_country, "states", None):
                selected_state = next(iter(game_state.player_country.states.values()), None)
            should_close = draw_build_panel(screen, fonts, game_state, selected_state)
            if should_close:
                show_build_panel = False

        if show_politics_panel:
            should_close = draw_politics_panel(screen, fonts, game_state)
            if should_close:
                show_politics_panel = False

        if show_research_panel:
            should_close = draw_research_panel(screen, fonts, game_state)
            if should_close:
                show_research_panel = False

        if show_focus_panel:
            should_close = draw_focus_panel(screen, fonts, game_state)
            if should_close:
                show_focus_panel = False

        if show_war_panel:
            draw_war_panel(screen, fonts, game_state)

        if show_projects_panel:
            should_close = draw_projects_panel(screen, fonts, game_state)
            if should_close:
                show_projects_panel = False

        if show_market_panel:
            draw_market_panel(screen, fonts, game_state)

        # Xử lý click nút Next Turn
        if pygame.mouse.get_pressed()[0] and next_turn_cooldown == 0:
            if btn.collidepoint(mx, my):
                game_state.next_turn()
                next_turn_cooldown = 10

        # Nút MENU
        menu_r = pygame.Rect(sw - 110, sh - 40, 100, 30)
        mh = draw_button(screen, fonts, menu_r, "< MENU", (45, 28, 12), C_GOLD, C_GOLD, (mx, my), "sm")
        if pygame.mouse.get_pressed()[0] and mh:
            if not _menu_btn_held_global:
                import game_ui as _gui_m
                _gui_m._menu_open = not _gui_m._menu_open
                _gui_m._menu_mode = "main"
                _menu_btn_held_global = True
                pygame.time.wait(150)
        else:
            _menu_btn_held_global = False

        help_text = fonts["sm"].render(
            "SPACE: Lượt kế | P: Chính trị | J: Trọng tâm | T: Nghiên cứu | B: Xây dựng | V: Ngoại giao | M: Thị trường | W: Quân sự | 1-3: Bản đồ",
            True, C_GOLD_DIM)
        screen.blit(help_text, (10, sh - help_text.get_height() - 5))

        # Thanh Cảnh báo Thông minh HOI4 + Chế độ Bản đồ (góc dưới phải cạnh Minimap)
        draw_alerts_and_mapmodes(screen, fonts, game_state, sw, sh)

        # Diplomacy Panel
        if show_diplomacy:
            close_btn = draw_diplomacy_panel(screen, fonts, game_state, (mx, my))
            if close_btn.collidepoint(mx, my) and pygame.mouse.get_pressed()[0]:
                show_diplomacy = False
                pygame.time.wait(200)

        # Draw menu popup if open
        import game_ui as _gui_m
        if _gui_m._menu_open:
            menu_res = draw_in_game_menu(screen, fonts, game_state)
            if menu_res == "exit_lobby":
                show_diplomacy = False
                return
            elif menu_res == "loaded":
                sel_tag = game_state.player_tag
                selected_state = None
                selected_province = None
                show_diplomacy = False
                diplomacy_selected_tag = None
                _gui_m._profile_tag = None
                color_to_province.clear()
                for p in game_state.provinces.values():
                    color_to_province[p.color] = p
                
                # Force map regeneration immediately on load
                _map_topology_ver += 1
                _map_mode_cache.clear()
                print("Force regenerating map on load...")
                country_name_surface = generate_country_name_map(original_map, color_to_province,
                                                                 game_state.countries_data, fonts)
                pol_map_new = generate_political_map(original_map, color_to_province,
                                                     game_state.countries_data, countries_full, mode=current_map_mode)
                pol_map.blit(pol_map_new, (0, 0))
                combined_political.fill((0, 0, 0, 0))
                combined_political.blit(pol_map, (0, 0))
                if country_name_surface is not None:
                    combined_political.blit(country_name_surface, (0, 0))
                
                is_political = (cur_map is combined_political or cur_map is combined_province)
                cur_map = combined_political if is_political else combined_province
                sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                game_state.needs_map_update = False

        # Vẽ các thành phần giao diện của pygame-gui
        ui_manager.draw_ui(screen)
        
        # Vẽ thêm chỉ số màu lệch giá của thị trường hàng hóa lên trên panel
        if show_market_panel:
            draw_market_indicators(screen, game_state)

        # Tooltip phân tích Thu/Chi & Chỉ số HUD + Thông báo nổi góc phải trên (Toast HOI4!)
        draw_hud_tooltip(screen, fonts)
        draw_toasts(screen, fonts, sw)

        # Peace Conference Modal, Xác nhận Tuyên chiến, Quốc thư AI, Báo cáo Trận & Tìm kiếm Ctrl+F
        if getattr(game_state, "pending_peace_conference", None):
            draw_peace_conference_modal(screen, fonts, game_state)
        elif _pending_war_confirm:
            draw_war_confirm_modal(screen, fonts, game_state)
        elif _active_letter_modal:
            draw_diplomatic_letter_modal(screen, fonts, game_state)
        elif _active_battle_report_modal:
            draw_battle_report_modal(screen, fonts, game_state)

        if _search_open:
            jump_res = draw_search_bar_modal(screen, fonts, game_state)
            if jump_res:
                kind_j, key_j = jump_res
                if kind_j == "country":
                    center_camera_on_country(key_j)
                    _gui_m._profile_tag = key_j
                elif kind_j == "state":
                    pt_s = getattr(game_state, "_state_centers", {}).get(key_j)
                    if pt_s:
                        zoom = max(zoom, 0.75)
                        cam_x, cam_y = clamp(sw / 2 - pt_s[0] * zoom, sh / 2 - pt_s[1] * zoom)
                        sc = pygame.transform.scale(cur_map, (int(map_w * zoom), int(map_h * zoom)))
                    st_obj_j = game_state.states.get(key_j)
                    if st_obj_j:
                        _gui_m._inspected_state = (st_obj_j, st_obj_j.owner)
                _gui_m._search_open = False
                _gui_m._search_query = ""

        # Event Popup (Vẽ đè lên trên cùng)
        if game_state.last_event:
            draw_event_popup(screen, fonts, game_state)
        elif getattr(game_state, 'event_queue', None):
            game_state.last_event = game_state.event_queue.pop(0)

        pygame.display.flip()

def run_main_menu(screen, fonts, game_state):
    global _menu_btn_held_global
    import os
    import pickle
    
    sw, sh = screen.get_size()
    
    # Load Victoria II classic painting as menu background (rotates across 7 paintings)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    import random as _rnd
    _menu_ls_idx = _rnd.randint(0, 6)
    menu_bg = _get_vic2_loading_screen((sw, sh), idx=_menu_ls_idx)
    if menu_bg is None:
        menu_bg_path = os.path.join(base_dir, "data", "menu", "images.png")
        try:
            menu_bg = pygame.image.load(menu_bg_path).convert()
            menu_bg = pygame.transform.scale(menu_bg, (sw, sh))
        except Exception as e:
            print(f"Failed to load menu background: {e}")
            menu_bg = pygame.Surface((sw, sh))
            menu_bg.fill((10, 15, 22))
    
    clock = pygame.time.Clock()
    
    # Check if a save exists for "Continue" button
    saves_dir = os.path.join(base_dir, "data", "saves")
    has_saves = False
    newest_slot = None
    newest_time = 0
    if os.path.exists(saves_dir):
        for i in range(1, 6):
            filepath = os.path.join(saves_dir, f"slot_{i}.sav")
            if os.path.exists(filepath):
                has_saves = True
                mtime = os.path.getmtime(filepath)
                if mtime > newest_time:
                    newest_time = mtime
                    newest_slot = filepath
                    
    # Sub-menu state
    menu_view = "main"  # main, load, new_game_popup
    selected_diff = "normal"  # easy, normal, hard
    selected_cheat = False
    
    # Pre-render logo & subtitle to optimize
    logo_s = fonts["title"].render("VICTORIA", True, C_GOLD)
    sub_s = fonts["sm"].render("GRAND STRATEGY · 1836", True, C_GOLD_DIM)
    sp_s = fonts["sm"].render("CHƠI ĐƠN (Single Player)", True, C_GREY)
    
    while True:
        mx, my = pygame.mouse.get_pos()
        m_clicked = pygame.mouse.get_pressed()[0]
        
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if menu_view != "main":
                        menu_view = "main"
                        pygame.time.wait(200)
                        
        screen.blit(menu_bg, (0, 0))
        
        # 1. Main Menu panel on the left (matching the screenshot style)
        px, py = 80, 80
        pw, ph = 360, 560
        
        panel_surf = pygame.Surface((pw, ph), pygame.SRCALPHA)
        pygame.draw.rect(panel_surf, (*C_PANEL, 230), (0, 0, pw, ph), border_radius=8)
        screen.blit(panel_surf, (px, py))
        
        screen.blit(logo_s, logo_s.get_rect(centerx=px + pw // 2, y=py + 30))
        screen.blit(sub_s, sub_s.get_rect(centerx=px + pw // 2, y=py + 75))
        pygame.draw.line(screen, C_GOLD, (px + 20, py + 95), (px + pw - 20, py + 95), 2)
        screen.blit(sp_s, (px + 30, py + 115))
        
        btn_w, btn_h = 300, 42
        bx = px + 30
        
        # Check hover and click helper
        def draw_menu_btn(rect, label, enabled=True, active=False):
            hov = rect.collidepoint(mx, my) and enabled
            btn_tex = get_button_texture()
            has_tex = False
            if btn_tex is not None and enabled:
                try:
                    scaled_tex = pygame.transform.smoothscale(btn_tex, (rect.width, rect.height))
                    screen.blit(scaled_tex, rect.topleft)
                    has_tex = True
                except Exception:
                    pass
            
            if not has_tex:
                if active:
                    bg = (35, 65, 45)
                    border = C_GOLD
                    text_col = C_WHITE
                elif hov:
                    bg = (30, 45, 60)
                    border = C_GOLD
                    text_col = C_WHITE
                else:
                    bg = (20, 26, 35) if enabled else (15, 17, 20)
                    border = C_GOLD_DIM if enabled else (60, 60, 60)
                    text_col = C_WHITE if enabled else C_GREY
                
                pygame.draw.rect(screen, bg, rect, border_radius=6)
                pygame.draw.rect(screen, border, rect, 1, border_radius=6)
            else:
                text_col = C_WHITE if enabled else C_GREY
                
            if hov or active:
                overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                overlay.fill((255, 255, 255, 30) if hov else (100, 255, 150, 40))
                screen.blit(overlay, rect.topleft)
                pygame.draw.rect(screen, C_GOLD, rect, 1, border_radius=6)
            elif has_tex:
                pygame.draw.rect(screen, (55, 50, 42) if enabled else (40, 40, 40), rect, 1, border_radius=6)
                if not enabled:
                    overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                    overlay.fill((0, 0, 0, 100)) # Darken disabled buttons
                    screen.blit(overlay, rect.topleft)
                
            lbl = fonts["med"].render(label, True, text_col)
            screen.blit(lbl, lbl.get_rect(center=rect.center))
            return hov
            
        if menu_view == "main":
            # Continue Button
            by = py + 140
            continue_rect = pygame.Rect(bx, by, btn_w, btn_h)
            continue_hov = draw_menu_btn(continue_rect, "TIẾP TỤC", enabled=has_saves)
            if continue_hov and m_clicked:
                pygame.time.wait(200)
                return "continue"
                
            # New Game Button
            by += 55
            new_game_rect = pygame.Rect(bx, by, btn_w, btn_h)
            new_game_hov = draw_menu_btn(new_game_rect, "TRÒ CHƠI MỚI")
            if new_game_hov and m_clicked:
                pygame.time.wait(200)
                return "new_game"
                
            # Load Game Button
            by += 55
            load_rect = pygame.Rect(bx, by, btn_w, btn_h)
            load_hov = draw_menu_btn(load_rect, "TẢI TIẾN TRÌNH")
            if load_hov and m_clicked:
                menu_view = "load"
                pygame.time.wait(200)
                
            # Exit Button
            by += 110
            exit_rect = pygame.Rect(bx, by, btn_w, btn_h)
            exit_hov = draw_menu_btn(exit_rect, "THOÁT RA DESKTOP")
            if exit_hov and m_clicked:
                pygame.time.wait(200)
                return "exit"
                
        elif menu_view == "load":
            by = py + 132
            for i in range(1, 7):
                sy_m = by + (i - 1) * 52
                filepath = os.path.join(saves_dir, f"slot_{i}.sav")
                meta = _get_save_meta(filepath)
                exists = meta is not None
                slot_label = f"#{i}: {str(meta.get('name', ''))[:22]}" if exists else f"Slot #{i}: Trống"
                slot_w = (btn_w - 58) if exists else btn_w
                slot_rect = pygame.Rect(bx, sy_m, slot_w, 40)
                slot_hov = draw_menu_btn(slot_rect, slot_label, enabled=exists)
                if exists:
                    del_m = pygame.Rect(slot_rect.right + 6, sy_m + 2, 52, 36)
                    dhv_m = del_m.collidepoint(mx, my)
                    pygame.draw.rect(screen, (158, 45, 45) if dhv_m else (102, 32, 32), del_m, border_radius=4)
                    pygame.draw.rect(screen, C_GOLD if dhv_m else (140, 62, 62), del_m, 1, border_radius=4)
                    ds_m = fonts["sm"].render("Xóa", True, C_WHITE)
                    screen.blit(ds_m, ds_m.get_rect(center=del_m.center))
                    if dhv_m and m_clicked:
                        delete_save_slot(filepath)
                        pygame.time.wait(200)
                        continue
                if slot_hov and m_clicked and exists:
                    try:
                        with open(filepath, 'rb') as f:
                            loaded_state = pickle.load(f)
                        if hasattr(loaded_state, "ensure_compat_attrs"):
                            loaded_state.ensure_compat_attrs()
                        game_state.__dict__.update(loaded_state.__dict__)
                        invalidate_flag_caches()
                        print(f"Loaded game from slot {i}")
                        pygame.time.wait(200)
                        return "load"
                    except Exception as err:
                        print(f"Failed to load: {err}")
            
            # Back Button
            back_rect = pygame.Rect(bx, py + ph - 60, btn_w, btn_h)
            back_hov = draw_menu_btn(back_rect, "QUAY LẠI")
            if back_hov and m_clicked:
                menu_view = "main"
                pygame.time.wait(200)
                

                
        pygame.display.flip()
        clock.tick(FPS)

def reset_to_pristine_state(game_state, original_map, pol_map, color_to_province, combined_political):
    global country_name_surface, pristine_pol_map, pristine_country_name_surface, pristine_combined_political, initial_game_state_backup_bytes
    print("Resetting game state and maps to pristine 1836 layout...")

    # Reset sạch tên & cờ Formable / Puppet về trạng thái gốc trước khi bắt đầu ván mới!
    import engine.country_names as _cn_rst
    if hasattr(_cn_rst, "_CUSTOM_NAMES"):
        _cn_rst._CUSTOM_NAMES.clear()
    _state_outline_cache.clear()
    if "_pristine_flags_snapshot" in globals() and _pristine_flags_snapshot:
        _flags.clear()
        for k_f, v_f in _pristine_flags_snapshot.items():
            _flags[k_f] = dict(v_f)
    invalidate_flag_caches()
    
    # 1. Restore game_state dict from pristine backup
    if 'initial_game_state_backup_bytes' in globals() and initial_game_state_backup_bytes is not None:
        import pickle
        game_state.__dict__.update(pickle.loads(initial_game_state_backup_bytes).__dict__)
    
    # 2. Rebuild indices
    build_province_state_lookup(game_state)
    color_to_province.clear()
    for p in game_state.provinces.values():
        color_to_province[p.color] = p
        
    # 3. Restore maps by copying/blitting from pristine surfaces
    if pristine_pol_map is not None:
        pol_map.blit(pristine_pol_map, (0, 0))
    if pristine_country_name_surface is not None:
        if country_name_surface is None:
            country_name_surface = pristine_country_name_surface.copy()
        else:
            country_name_surface.blit(pristine_country_name_surface, (0, 0))
    if pristine_combined_political is not None:
        combined_political.blit(pristine_combined_political, (0, 0))
    
    game_state.needs_map_update = False

# ── ENTRY ────────────────────────────────────────────
def start_engine(game_state):
    global game_state_ref, country_name_surface, province_name_surface, current_map_mode, countries_full
    game_state_ref = game_state

    from engine.country_names import init_country_names
    init_country_names()

    print("Initializing Pygame...")
    pygame.init()
    pygame.font.init()

    from engine.fonts import load_vic3_fonts
    vic3_fonts = load_vic3_fonts()

    from engine.state_resource_loader import load_state_resources, build_color_cache
    global _state_resources
    _state_resources = load_state_resources()
    build_color_cache(_state_resources)
    
    print(f"Creating screen {SCREEN_W}x{SCREEN_H}...")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption(TITLE)
    
    print("Loading fonts...")
    fonts = load_fonts()

    _load_bg_idx = 0
    _draw_vic2_loading_progress(screen, fonts, "Đang nạp cờ quốc gia và bảng xếp hạng...", 0.15, _load_bg_idx)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Loading flags and ranks from {base_dir}...")
    load_flags(base_dir)
    global _pristine_flags_snapshot
    _pristine_flags_snapshot = {k: dict(v) for k, v in _flags.items()}
    load_ranks(base_dir)

    _draw_vic2_loading_progress(screen, fonts, "Đang nạp bản đồ tỉnh...", 0.30, _load_bg_idx)
    map_path = os.path.join(base_dir,"data","map_data","provinces.png")
    print(f"Loading map from {map_path}...")
    original_map = pygame.image.load(map_path).convert()
    
    print("Building color map...")
    color_to_province = {p.color:p for p in game_state.provinces.values()}

    full_path = os.path.join(base_dir,"data","countries_full.json")
    try: 
        with open(full_path, "r", encoding="utf-8") as f:
            countries_full = json.load(f)
        if game_state:
            countries_full = {tag: info for tag, info in countries_full.items() if tag in game_state.countries}
        print(f"Loaded countries_full.json with {len(countries_full)} entries")
    except: 
        countries_full = {}
        print("No countries_full.json found")

    print("Generating maps... (may take ~30s first time)")

    # 1. Generate base pixel array once (shared across all generation calls)
    import time
    t0 = time.time()

    # 2. Political map (Victoria II parchment style)
    _draw_vic2_loading_progress(screen, fonts, "[1/4] Đang dựng bản đồ giấy cổ & đại dương Victoria II...", 0.50, 1)
    print("  [1/5] Political map...")
    pol_map = generate_political_map(original_map, color_to_province,
                                     game_state.countries_data, countries_full)
    print(f"        done in {time.time()-t0:.1f}s")

    # 3. Country name overlay (generated ONCE, reused everywhere)
    _draw_vic2_loading_progress(screen, fonts, "[2/4] Đang vẽ tên các quốc gia trên bản đồ...", 0.72, 2)
    t1 = time.time()
    print("  [2/5] Country name overlay...")
    country_name_surface = generate_country_name_map(original_map, color_to_province,
                                                      game_state.countries_data, fonts)
    print(f"        done in {time.time()-t1:.1f}s")

    # 4. Combined political map = pol_map + name overlay
    combined_political = pol_map.copy()
    combined_political.blit(country_name_surface, (0, 0))

    # Backup the original pristine maps for resetting
    global pristine_pol_map, pristine_country_name_surface, pristine_combined_political
    pristine_pol_map = pol_map.copy()
    pristine_country_name_surface = country_name_surface.copy() if country_name_surface is not None else None
    pristine_combined_political = combined_political.copy()

    # 5. Province name map (generated ONCE)
    _draw_vic2_loading_progress(screen, fonts, "[3/4] Đang hoàn thiện dữ liệu bản đồ & giao diện...", 0.90, 3)
    t2 = time.time()
    print("  [3/5] Province name map...")
    province_name_surface = generate_province_name_map(original_map, color_to_province, fonts)
    print(f"        done in {time.time()-t2:.1f}s")

    # 6. State-level map (Victoria 3 style) - deactivated to save loading time
    state_level_map = combined_political

    # 7. Build province-state fast lookup index
    t4 = time.time()
    print("  [5/5] Province-State index...")
    build_province_state_lookup(game_state)
    print(f"        done in {time.time()-t4:.1f}s")

    print(f"  Total map generation: {time.time()-t0:.1f}s")

    map_w, map_h = original_map.get_size()
    init_zoom = max(SCREEN_W / map_w, SCREEN_H / map_h)
    print(f"Map size: {map_w}x{map_h}, initial zoom: {init_zoom:.2f}")

    # Back up the initial pristine game state for "New Game" resets
    import pickle
    global initial_game_state_backup_bytes
    initial_game_state_backup_bytes = pickle.dumps(game_state)

    print("Entering main menu loop...")
    while True:
        action = run_main_menu(screen, fonts, game_state)
        if action == "exit":
            pygame.quit()
            sys.exit()
        elif action == "continue":
            # Load the most recent save slot
            saves_dir = os.path.join(base_dir, "data", "saves")
            newest_slot = None
            newest_time = 0
            for i in range(1, 6):
                filepath = os.path.join(saves_dir, f"slot_{i}.sav")
                if os.path.exists(filepath):
                    mtime = os.path.getmtime(filepath)
                    if mtime > newest_time:
                        newest_time = mtime
                        newest_slot = filepath
            if newest_slot:
                try:
                    with open(newest_slot, 'rb') as f:
                        loaded_state = pickle.load(f)
                    game_state.__dict__.update(loaded_state.__dict__)
                    game_state.needs_map_update = True
                    build_province_state_lookup(game_state)
                    
                    # Sync color_to_province
                    color_to_province.clear()
                    for p in game_state.provinces.values():
                        color_to_province[p.color] = p
                    
                    # Set up relations if missing
                    tag = game_state.player_tag
                    for t in game_state.countries:
                        if t != tag and t not in game_state.countries[tag].relations:
                            game_state.countries[tag].relations[t] = 0
                            
                    run_game(screen, fonts, game_state, original_map, pol_map,
                             color_to_province, init_zoom, combined_political, state_level_map)
                except Exception as ex_err:
                    print(f"Failed to continue game: {ex_err}")
                finally:
                    reset_to_pristine_state(game_state, original_map, pol_map, color_to_province, combined_political)
            continue
        elif action == "load":
            build_province_state_lookup(game_state)
            color_to_province.clear()
            for p in game_state.provinces.values():
                color_to_province[p.color] = p
            tag = game_state.player_tag
            for t in game_state.countries:
                if t != tag and t not in game_state.countries[tag].relations:
                    game_state.countries[tag].relations[t] = 0
            game_state.needs_map_update = True
            try:
                run_game(screen, fonts, game_state, original_map, pol_map,
                         color_to_province, init_zoom, combined_political, state_level_map)
            finally:
                reset_to_pristine_state(game_state, original_map, pol_map, color_to_province, combined_political)
            continue
        elif action == "new_game":
            lobby_res = run_lobby(screen, fonts, original_map, pol_map,
                                  color_to_province, init_zoom)
            if lobby_res[0] is None:
                continue
            tag, mode, difficulty, cheat_mode = lobby_res
            print(f"Selected: {tag} / {mode} (Diff: {difficulty}, Cheat: {cheat_mode})")
            
            import pickle
            game_state.__dict__.update(pickle.loads(initial_game_state_backup_bytes).__dict__)
            build_province_state_lookup(game_state)
            game_state.player_tag = tag
            game_state.player_mode = mode
            game_state.difficulty = difficulty
            game_state.cheat_mode = cheat_mode

            # Sync color_to_province
            color_to_province.clear()
            for p in game_state.provinces.values():
                color_to_province[p.color] = p
            
            # Grant starting funds
            player_country = game_state.countries.get(tag)
            if player_country:
                player_country.treasury += 1000
                print(f"Granted +1000 starting gold to player country {tag}")
            
            if tag in game_state.countries:
                for t in game_state.countries:
                    if t != tag and t not in game_state.countries[tag].relations:
                        game_state.countries[tag].relations[t] = 0
            
            game_state.needs_map_update = True
            try:
                run_game(screen, fonts, game_state, original_map, pol_map,
                         color_to_province, init_zoom, combined_political, state_level_map)
            finally:
                reset_to_pristine_state(game_state, original_map, pol_map, color_to_province, combined_political)
