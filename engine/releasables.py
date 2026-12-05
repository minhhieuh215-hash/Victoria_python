"""
engine/releasables.py
Kho lưu trữ TOÀN BỘ các Quốc gia không xuất hiện trên bản đồ (tính từ bản đồ gốc 1836 `compiled_states.json.bak`
+ toàn bộ định nghĩa `data/common/country_definitions/*.txt` + các quốc gia bị sáp nhập trong quá trình chơi).

Giúp người chơi dễ dàng Tạo Chư hầu (Release Vassal) khôi phục ĐÚNG TAG, ĐÚNG MÀU, ĐÚNG CỜ THẬT và
ĐÚNG LÃNH THỔ LỊCH SỬ của bất kỳ quốc gia nào (Circassia, United Baltic, Poland, Scotland, Canada, Jabal Shammar, Kabul...).
"""
import json
import os
import re

_CATALOG_CACHE = None


def _parse_country_capitals(base_dir):
    """Đọc capital state của mọi TAG trong data/common/country_definitions/*.txt."""
    folder = os.path.join(base_dir, "data", "common", "country_definitions")
    caps = {}
    if not os.path.isdir(folder):
        return caps
    tag_re = re.compile(r"^([A-Z0-9]{2,4})\s*=\s*\{")
    cap_re = re.compile(r"capital\s*=\s*(STATE_[A-Z0-9_]+)")
    for fn in os.listdir(folder):
        if not fn.endswith(".txt"):
            continue
        p = os.path.join(folder, fn)
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                cur, depth = None, 0
                for raw in f:
                    line = raw.split("#")[0].strip()
                    if not line:
                        continue
                    m = tag_re.match(line)
                    if m and depth == 0:
                        cur = m.group(1)
                    if cur:
                        cm = cap_re.search(line)
                        if cm and cur not in caps:
                            caps[cur] = cm.group(1)
                        depth += line.count("{") - line.count("}")
                        if depth <= 0:
                            cur, depth = None, 0
        except OSError:
            continue
    return caps


def load_global_country_catalog(base_dir=None):
    """Nạp danh mục TẤT CẢ các quốc gia từ bản đồ gốc (`compiled_states.json.bak`) & `country_definitions`.
    Trả về dict:
    {
        TAG: {
            "tag": TAG,
            "name": "English Name",
            "color": (R, G, B),
            "capital_state": "STATE_...",
            "homeland_states": set(["STATE_...", ...]),
            "homeland_hexes": set(["AABBCC", ...]),   # tỉnh gốc trên bản đồ 1836 gốc!
            "country_type": "recognized" | "unrecognized" | "colonial" | "decentralized",
        }
    }
    """
    global _CATALOG_CACHE
    if _CATALOG_CACHE is not None:
        return _CATALOG_CACHE

    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    from engine.country_loader import load_countries, load_countries_full
    from engine.country_names import load_country_display_names

    all_colors = load_countries()
    all_types = load_countries_full(base_dir, save=False)
    all_names = load_country_display_names(base_dir)
    all_caps = _parse_country_capitals(base_dir)

    catalog = {}
    all_tags = set(all_colors.keys()) | set(all_types.keys()) | set(all_caps.keys())
    for t in all_tags:
        if not t or t in ("SEA", "LAKE", "NONE", "SUB"):
            continue
        col = all_colors.get(t, (128, 128, 128))
        ctype = all_types.get(t, {}).get("type", "recognized")
        cap_st = all_caps.get(t)
        hl_states = {cap_st} if cap_st else set()
        catalog[t] = {
            "tag": t,
            "name": all_names.get(t, t),
            "color": tuple(int(v) for v in col[:3]),
            "capital_state": cap_st,
            "homeland_states": hl_states,
            "homeland_hexes": set(),
            "country_type": ctype,
        }

    # Quét bản đồ gốc `compiled_states.json.bak` (trước mọi đợt gộp bản đồ!) để lưu lại 100% đất gốc của mọi quốc gia!
    bak_path = os.path.join(base_dir, "data", "compiled_states.json.bak")
    if not os.path.exists(bak_path):
        bak_path = os.path.join(base_dir, "data", "compiled_states.json")
    if os.path.exists(bak_path):
        try:
            with open(bak_path, "r", encoding="utf-8") as f:
                raw_states = json.load(f)
            for st_name, st_info in raw_states.items():
                po = st_info.get("province_owners", {})
                for hx, ow in po.items():
                    if not ow or ow in ("SEA", "LAKE", "NONE"):
                        continue
                    if ow not in catalog:
                        catalog[ow] = {
                            "tag": ow,
                            "name": all_names.get(ow, ow),
                            "color": tuple(int(v) for v in all_colors.get(ow, (130, 130, 130))[:3]),
                            "capital_state": st_name,
                            "homeland_states": {st_name},
                            "homeland_hexes": set(),
                            "country_type": all_types.get(ow, {}).get("type", "recognized"),
                        }
                    catalog[ow]["homeland_states"].add(st_name)
                    catalog[ow]["homeland_hexes"].add(str(hx).upper())
                    if not catalog[ow]["capital_state"]:
                        catalog[ow]["capital_state"] = st_name
        except Exception as ex:
            print(f"[Releasables] Warning reading baseline states: {ex}")

    # Bổ sung ánh xạ bang -> quốc gia lịch sử nổi tiếng từ STATE_TO_HISTORICAL_FLAG
    from engine.formables import STATE_TO_HISTORICAL_FLAG
    for st_n, (ftag, fname) in STATE_TO_HISTORICAL_FLAG.items():
        if ftag in catalog:
            catalog[ftag]["homeland_states"].add(st_n)
            if not catalog[ftag]["capital_state"]:
                catalog[ftag]["capital_state"] = st_n

    _CATALOG_CACHE = catalog
    return catalog


def archive_annexed_country(game_state, country_obj, state_names=None):
    """Lưu lại thông tin quốc gia bị sáp nhập vào `game_state.dormant_countries` để luôn có thể giải phóng lại làm Chư hầu!"""
    if game_state is None or country_obj is None:
        return
    if not hasattr(game_state, "dormant_countries") or not isinstance(game_state.dormant_countries, dict):
        game_state.dormant_countries = {}
    tag = country_obj.tag
    from engine.country_names import get_country_display_name
    existing = game_state.dormant_countries.get(tag, {})
    hl = set(existing.get("homeland_states", set()))
    if state_names:
        hl.update(state_names)
    for sn in getattr(country_obj, "states", {}).keys():
        hl.add(sn)
    game_state.dormant_countries[tag] = {
        "tag": tag,
        "name": getattr(country_obj, "custom_display_name", None) or get_country_display_name(tag, tag),
        "color": tuple(int(v) for v in getattr(country_obj, "color", (128, 128, 128))[:3]),
        "flag_tag": getattr(country_obj, "formed_flag_tag", None) or getattr(country_obj, "flag_source_tag", None) or tag,
        "homeland_states": hl,
        "country_type": getattr(country_obj, "country_type", "recognized"),
    }


def get_dormant_country_info(tag, game_state=None):
    """Lấy thông tin của một quốc gia không còn trên bản đồ (ưu tiên dữ liệu lưu trong ván chơi, fallback về danh mục gốc)."""
    t = str(tag or "").strip().upper()
    if not t:
        return None
    cat = load_global_country_catalog()
    base_info = dict(cat[t]) if t in cat else None
    dyn = getattr(game_state, "dormant_countries", {}).get(t) if game_state else None
    if dyn:
        merged = dict(base_info) if base_info else dict(dyn)
        merged["name"] = dyn.get("name") or merged.get("name", t)
        merged["color"] = dyn.get("color") or merged.get("color", (128, 128, 128))
        merged["flag_tag"] = dyn.get("flag_tag") or t
        hl = set(merged.get("homeland_states", set())) | set(dyn.get("homeland_states", set()))
        merged["homeland_states"] = hl
        return merged
    if base_info:
        base_info = dict(base_info)
        base_info["flag_tag"] = t
        return base_info
    return None


def get_releasable_candidates(game_state, overlord_tag, clicked_state=None, search_query=""):
    """Trả về danh sách các quốc gia KHÔNG xuất hiện trên bản đồ (có thể khôi phục làm Chư hầu):
    Ưu tiên:
      Tier 0: Có lãnh thổ gốc nằm NGAY TRONG `clicked_state` (tính từ bản đồ gốc 1836 & capital & core!)
      Tier 1: Có lãnh thổ gốc nằm trong các bang khác mà `overlord_tag` đang sở hữu
      Tier 2: Các quốc gia ẩn khác trên toàn cầu (lọc nhanh theo `search_query`!)
    Mỗi phần tử: dict {tag, name, color, flag_tag, tier, owned_homeland_states, in_clicked_state, has_real_flag}
    """
    from engine.game_state import get_country_owned_states
    from engine.formables import find_flag_png_path

    cat = load_global_country_catalog()
    alive_tags = set(getattr(game_state, "countries", {}).keys()) if game_state else set()
    dormant_dyn = getattr(game_state, "dormant_countries", {}) or {}

    all_tags = (set(cat.keys()) | set(dormant_dyn.keys())) - alive_tags
    owned_states = get_country_owned_states(game_state, overlord_tag) if game_state else []
    owned_state_names = {s.name for s in owned_states}
    clicked_name = getattr(clicked_state, "name", None) if clicked_state else None
    clicked_cores = set(getattr(clicked_state, "core_owners", set())) if clicked_state else set()

    q = str(search_query or "").strip().lower()
    results = []

    for tag in all_tags:
        info = get_dormant_country_info(tag, game_state)
        if not info:
            continue
        name = str(info.get("name") or tag)
        if q and (q not in name.lower()) and (q not in tag.lower()):
            continue

        hl = set(info.get("homeland_states", set()))
        in_clicked = bool(clicked_name and (clicked_name in hl or tag in clicked_cores))
        owned_hl = sorted(hl & owned_state_names)

        if in_clicked:
            tier = 0
        elif owned_hl:
            tier = 1
        else:
            tier = 2

        # Nếu không gõ tìm kiếm, chỉ ưu tiên hiện các nước có liên quan (Tier 0 & 1) + top quốc gia có cờ thật (tránh list quá dài)
        has_flag = bool(find_flag_png_path(info.get("flag_tag") or tag))
        if not q and tier == 2 and not has_flag:
            continue

        results.append({
            "tag": tag,
            "name": name,
            "color": info.get("color", (128, 128, 128)),
            "flag_tag": info.get("flag_tag") or tag,
            "tier": tier,
            "in_clicked_state": in_clicked,
            "owned_homeland_states": owned_hl,
            "has_real_flag": has_flag,
        })

    results.sort(key=lambda r: (r["tier"], 0 if r["has_real_flag"] else 1, -len(r["owned_homeland_states"]), r["name"].lower()))
    return results
