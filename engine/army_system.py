"""
engine/army_system.py
He thong Quan doi Luc quan (Land Warfare) chuan Victoria 3:
- 3 Binh chung chinh: Bo binh (Infantry), Phao binh (Artillery), Ky binh (Cavalry) theo cac cap cong nghe
- Chi so tac chien that: Offense (Tan cong), Defense (Phong thu), Morale (Si khi), Capture Speed (Chiem dat), Kill Rate (Sat thuong)
- 6 Tuy chon Dong vien (Mobilization Options) & 4 Menh lenh Tuong linh (Orders)
- Tu dong nap icon tuy chinh tu thu muc data/logo_army/<id>.png neu nguoi choi them vao!
"""

INFANTRY_TYPES = [
    {"id": "irregular_infantry", "name": "Bộ binh Dân quân",   "off": 10, "def": 10, "kill": 1.00, "cap": 1.00, "cost": 120, "upkeep": 2.5, "req_tech": None,           "req_year": 1836},
    {"id": "line_infantry",      "name": "Bộ binh Hàng ngang", "off": 20, "def": 25, "kill": 1.10, "cap": 1.00, "cost": 150, "upkeep": 3.5, "req_tech": None,           "req_year": 1836},
    {"id": "skirmish_infantry",  "name": "Bộ binh Tản khai",   "off": 28, "def": 36, "kill": 1.20, "cap": 1.05, "cost": 190, "upkeep": 4.5, "req_tech": "bureaucracy",  "req_year": 1848},
    {"id": "trench_infantry",    "name": "Bộ binh Chiến hào",  "off": 34, "def": 48, "kill": 1.30, "cap": 1.05, "cost": 240, "upkeep": 5.5, "req_tech": "steam_engine", "req_year": 1865},
    {"id": "squad_infantry",     "name": "Bộ binh Tiểu đội",   "off": 48, "def": 58, "kill": 1.45, "cap": 1.15, "cost": 300, "upkeep": 7.0, "req_tech": "nationalism",  "req_year": 1885},
]

ARTILLERY_TYPES = [
    {"id": "cannon_artillery",   "name": "Pháo Đại bác",       "off": 25, "def": 15, "kill": 1.20, "cap": 1.00, "cost": 180, "upkeep": 4.5, "req_tech": None,           "req_year": 1836},
    {"id": "mobile_artillery",   "name": "Pháo Cơ động",       "off": 36, "def": 18, "kill": 1.32, "cap": 1.10, "cost": 230, "upkeep": 5.5, "req_tech": "steam_engine", "req_year": 1848},
    {"id": "shrapnel_artillery", "name": "Pháo Đạn mảnh",      "off": 48, "def": 26, "kill": 1.48, "cap": 1.10, "cost": 290, "upkeep": 6.8, "req_tech": "railway",      "req_year": 1865},
    {"id": "siege_artillery",    "name": "Pháo Công thành",    "off": 62, "def": 32, "kill": 1.65, "cap": 1.20, "cost": 360, "upkeep": 8.5, "req_tech": "nationalism",  "req_year": 1885},
]

CAVALRY_TYPES = [
    {"id": "hussars",            "name": "Khinh kỵ (Hussars)", "off": 15, "def": 10, "kill": 1.05, "cap": 1.25, "cost": 160, "upkeep": 4.0, "req_tech": None,           "req_year": 1836},
    {"id": "dragoons",           "name": "Long kỵ (Dragoons)", "off": 22, "def": 25, "kill": 1.12, "cap": 1.30, "cost": 210, "upkeep": 5.0, "req_tech": "bureaucracy",  "req_year": 1846},
    {"id": "cuirassiers",        "name": "Trọng kỵ (Cuirassiers)","off": 28, "def": 22, "kill": 1.25, "cap": 1.35, "cost": 250, "upkeep": 6.0, "req_tech": "steam_engine", "req_year": 1855},
    {"id": "lancers",            "name": "Thương kỵ (Lancers)","off": 38, "def": 26, "kill": 1.35, "cap": 1.45, "cost": 300, "upkeep": 7.0, "req_tech": "nationalism",  "req_year": 1875},
]

MOBILIZATION_OPTIONS = [
    {"id": "extra_supplies",  "name": "Khẩu phần Đặc biệt",  "desc": "+12% Công/Thủ, +15% Hồi Sĩ khí", "off_mult": 0.12, "def_mult": 0.12, "cap_mult": 0.0,  "cas_mult": 0.0,   "morale_rec": 15, "cost": 25, "req_tech": None},
    {"id": "forced_march",    "name": "Hành quân Cấp tốc",   "desc": "+28% Tốc độ Đột phá / Chiếm bang", "off_mult": 0.05, "def_mult": -0.05,"cap_mult": 0.28, "cas_mult": 0.05,  "morale_rec": -5, "cost": 15, "req_tech": None},
    {"id": "field_hospitals", "name": "Bệnh viện Dã chiến",  "desc": "-28% Thương vong, +20% Hồi Sĩ khí", "off_mult": 0.0,  "def_mult": 0.05, "cap_mult": 0.0,  "cas_mult": -0.28, "morale_rec": 20, "cost": 30, "req_tech": "medicine"},
    {"id": "reconnaissance",  "name": "Trinh sát Tiền phương","desc": "+15% Tấn công, +20% Chiếm đất",   "off_mult": 0.15, "def_mult": 0.05, "cap_mult": 0.20, "cas_mult": -0.05, "morale_rec": 5,  "cost": 20, "req_tech": None},
    {"id": "liquor_rations",  "name": "Quân nhu & Nhu yếu",  "desc": "+15% Kháng tụt Sĩ khí chiến đấu", "off_mult": 0.05, "def_mult": 0.08, "cap_mult": 0.0,  "cas_mult": 0.0,   "morale_rec": 12, "cost": 15, "req_tech": None},
    {"id": "machine_gunners", "name": "Đội Súng máy Yểm trợ","desc": "+28% Phòng thủ, +22% Sát thương", "off_mult": 0.10, "def_mult": 0.28, "cap_mult": 0.0,  "cas_mult": -0.10, "morale_rec": 0,  "cost": 45, "req_tech": "steam_engine"},
]

ARMY_ORDERS = {
    "advance":         {"name": "Tấn công Mặt trận",  "off_mult": 1.05, "def_mult": 0.95, "cap_mult": 1.00, "cas_mult": 1.00, "desc": "Tiến công cân bằng theo tuyến mặt trận"},
    "rapid_advance":   {"name": "Tổng tiến công",     "off_mult": 1.25, "def_mult": 0.80, "cap_mult": 1.38, "cas_mult": 1.25, "desc": "+25% Công, +38% Đột phá, +25% Thương vong"},
    "defend":          {"name": "Phòng ngự Tuyến",    "off_mult": 0.85, "def_mult": 1.25, "cap_mult": 0.40, "cas_mult": 0.68, "desc": "+25% Thủ, -32% Thương vong"},
    "adamant_defense": {"name": "Tử thủ Chiến hào",   "off_mult": 0.70, "def_mult": 1.48, "cap_mult": 0.10, "cas_mult": 0.55, "desc": "+48% Thủ, -45% Thương vong, giữ đất tuyệt đối"},
    "blockade":        {"name": "Bao vây Kinh tế",    "off_mult": 0.95, "def_mult": 1.05, "cap_mult": 0.65, "cas_mult": 0.82, "desc": "Rút nhanh Kho bạc (-£75) & War Support địch"},
}

_UNIT_LOOKUP = {u["id"]: u for u in INFANTRY_TYPES + ARTILLERY_TYPES + CAVALRY_TYPES}
_MOB_LOOKUP = {m["id"]: m for m in MOBILIZATION_OPTIONS}


def ensure_army_composition(country):
    """Khởi tạo hoặc đồng bộ biên chế Lục quân (Tiểu đoàn Bộ binh / Pháo binh / Kỵ binh) khớp với country.army_size."""
    total_bats = max(1, int(round(max(1000, getattr(country, "army_size", 5000)) / 1000.0)))
    if not hasattr(country, "army_comp") or not isinstance(country.army_comp, dict):
        # Mặc định chuẩn Victoria 3: ~65% Bộ binh, 20% Pháo binh, 15% Kỵ binh
        inf_n = max(1, int(round(total_bats * 0.65)))
        art_n = max(0, int(round(total_bats * 0.20)))
        cav_n = max(0, total_bats - inf_n - art_n)
        is_modern = getattr(country, "country_type", "recognized") == "recognized"
        country.army_comp = {
            "inf_type": "line_infantry" if is_modern else "irregular_infantry",
            "art_type": "cannon_artillery",
            "cav_type": "hussars",
            "inf_count": inf_n,
            "art_count": art_n,
            "cav_count": cav_n,
            "morale": 100.0,         # 0..100%
            "organization": 100.0,   # 0..100%
            "mob_options": set(),    # active mobilization option ids
        }
    comp = country.army_comp
    comp.setdefault("inf_type", "line_infantry")
    comp.setdefault("art_type", "cannon_artillery")
    comp.setdefault("cav_type", "hussars")
    comp.setdefault("morale", 100.0)
    comp.setdefault("organization", 100.0)
    if not isinstance(comp.get("mob_options"), set):
        comp["mob_options"] = set(comp.get("mob_options") or [])

    # Giữ đồng bộ khi army_size thay đổi từ bên ngoài (tuyển quân, thương vong, sự kiện)
    cur_sum = max(0, int(comp.get("inf_count", 0)) + int(comp.get("art_count", 0)) + int(comp.get("cav_count", 0)))
    if abs(cur_sum - total_bats) >= 2 or cur_sum == 0:
        if cur_sum == 0:
            comp["inf_count"] = max(1, int(round(total_bats * 0.65)))
            comp["art_count"] = max(0, int(round(total_bats * 0.20)))
            comp["cav_count"] = max(0, total_bats - comp["inf_count"] - comp["art_count"])
        else:
            ratio = total_bats / float(cur_sum)
            comp["inf_count"] = max(1, int(round(comp["inf_count"] * ratio)))
            comp["art_count"] = max(0, int(round(comp["art_count"] * ratio)))
            comp["cav_count"] = max(0, total_bats - comp["inf_count"] - comp["art_count"])
    return comp


def is_unit_unlocked(country, unit_def, game_state=None):
    """Kiểm tra đơn vị bộ binh/pháo/kỵ đã mở khóa theo Công nghệ hoặc Mốc năm chưa."""
    req_t = unit_def.get("req_tech")
    req_y = unit_def.get("req_year", 1836)
    cur_y = game_state.current_date.year if (game_state and hasattr(game_state, "current_date")) else 1836
    techs = getattr(country, "technologies", [])
    if not req_t:
        return True, ""
    if req_t in techs or cur_y >= req_y + 12:
        return True, ""
    return False, f"Cần CN {req_t} (hoặc năm {req_y + 12})"


def is_mob_option_unlocked(country, mob_def):
    req_t = mob_def.get("req_tech")
    if not req_t:
        return True, ""
    if req_t in getattr(country, "technologies", []):
        return True, ""
    if req_t == "medicine" and getattr(country, "active_laws", {}).get("Health System", "No Health System") != "No Health System":
        return True, ""
    return False, f"Cần CN {req_t}"


def calculate_formation_stats(country, stance="advance", mobilized=False):
    """Tính tổng chỉ số Lục quân chuẩn Victoria 3: Offense, Defense, Capture Speed, Kill Rate, Organization."""
    comp = ensure_army_composition(country)
    u_inf = _UNIT_LOOKUP.get(comp["inf_type"], INFANTRY_TYPES[1])
    u_art = _UNIT_LOOKUP.get(comp["art_type"], ARTILLERY_TYPES[0])
    u_cav = _UNIT_LOOKUP.get(comp["cav_type"], CAVALRY_TYPES[0])

    n_inf = max(0, int(comp["inf_count"]))
    n_art = max(0, int(comp["art_count"]))
    n_cav = max(0, int(comp["cav_count"]))
    tot = max(1, n_inf + n_art + n_cav)

    # Tỷ lệ Pháo + Kỵ > 50% tổng quân số sẽ bị phạt Tổ chức (chuẩn quy tắc Vic3: cần >= 50% Bộ binh làm nòng cốt!)
    inf_ratio = n_inf / float(tot)
    org_penalty = 1.0 if inf_ratio >= 0.45 else max(0.65, 0.65 + (inf_ratio / 0.45) * 0.35)

    avg_off = (n_inf * u_inf["off"] + n_art * u_art["off"] + n_cav * u_cav["off"]) / float(tot)
    avg_def = (n_inf * u_inf["def"] + n_art * u_art["def"] + n_cav * u_cav["def"]) / float(tot)
    avg_cap = (n_inf * u_inf["cap"] + n_art * u_art["cap"] + n_cav * u_cav["cap"]) / float(tot)
    avg_kill = (n_inf * u_inf["kill"] + n_art * u_art["kill"] + n_cav * u_cav["kill"]) / float(tot)

    # Cộng dồn các tùy chọn Động viên (Mobilization Options)
    off_m = 1.0
    def_m = 1.0
    cap_m = 1.0
    cas_m = 1.0
    mob_cost = 0
    for mid in comp["mob_options"]:
        m = _MOB_LOOKUP.get(mid)
        if m:
            off_m += m["off_mult"]
            def_m += m["def_mult"]
            cap_m += m["cap_mult"]
            cas_m += m["cas_mult"]
            mob_cost += m["cost"]

    order = ARMY_ORDERS.get(stance, ARMY_ORDERS["advance"])
    morale_factor = 0.55 + 0.45 * (max(10.0, min(100.0, comp["morale"])) / 100.0)
    org_factor = org_penalty * (0.65 + 0.35 * (max(20.0, min(100.0, comp["organization"])) / 100.0))
    mob_boost = 1.18 if mobilized else 1.0

    # Bonus từ công trình Pháo đài & Học viện quân sự
    fort_lvl = 0
    acad_lvl = 0
    if hasattr(country, "states"):
        for st in country.states.values():
            for b in getattr(st, "buildings", []):
                if b.type == "fort":
                    fort_lvl += b.level
                elif b.type == "military_academy":
                    acad_lvl += b.level

    eff_off = avg_off * off_m * order["off_mult"] * (1.0 + min(0.30, acad_lvl * 0.08)) * morale_factor * org_factor * mob_boost
    eff_def = avg_def * def_m * order["def_mult"] * (1.0 + min(0.40, fort_lvl * 0.08)) * morale_factor * org_factor * mob_boost
    eff_cap = avg_cap * cap_m * order["cap_mult"]
    eff_cas = max(0.35, cas_m * order["cas_mult"])

    # Tổng sức mạnh tác chiến kết hợp quân số (battalions) & chỉ số Công/Thủ theo mệnh lệnh
    is_def_order = stance in ("defend", "adamant_defense")
    primary_stat = eff_def if is_def_order else eff_off
    combat_power = max(1.0, tot * primary_stat * avg_kill)

    return {
        "battalions": tot,
        "inf_count": n_inf, "art_count": n_art, "cav_count": n_cav,
        "inf_ratio": round(inf_ratio * 100.0, 1),
        "offense": round(eff_off, 1),
        "defense": round(eff_def, 1),
        "capture_speed": round(eff_cap, 2),
        "kill_rate": round(avg_kill, 2),
        "casualty_mult": round(eff_cas, 2),
        "morale": round(comp["morale"], 1),
        "organization": round(comp["organization"] * org_penalty, 1),
        "mob_cost": mob_cost,
        "combat_power": combat_power,
        "inf_name": u_inf["name"],
        "art_name": u_art["name"],
        "cav_name": u_cav["name"],
    }


def recruit_battalion(country, branch, count=2):
    """Tuyển thêm tiểu đoàn Bộ binh / Pháo binh / Kỵ binh (mỗi tiểu đoàn = 1,000 quân)."""
    comp = ensure_army_composition(country)
    type_key = {"inf": "inf_type", "art": "art_type", "cav": "cav_type"}[branch]
    cnt_key = {"inf": "inf_count", "art": "art_count", "cav": "cav_count"}[branch]
    u = _UNIT_LOOKUP.get(comp[type_key], INFANTRY_TYPES[1])
    total_cost = int(u["cost"] * (count / 2.0))
    if country.treasury < total_cost:
        return False, f"Cần £{total_cost} để tuyển {count} tiểu đoàn {u['name']}!"
    country.treasury -= total_cost
    comp[cnt_key] = int(comp.get(cnt_key, 0)) + count
    country.army_size = (comp["inf_count"] + comp["art_count"] + comp["cav_count"]) * 1000
    return True, f"+{count} tiểu đoàn {u['name']} (-£{total_cost})"


def upgrade_branch_type(country, branch, new_unit_id, game_state=None):
    """Nâng cấp loại binh chủng (vd Bộ binh Hàng ngang -> Bộ binh Tản khai) — giảm nhẹ Organization tạm thời như Vic3."""
    comp = ensure_army_composition(country)
    u = _UNIT_LOOKUP.get(new_unit_id)
    if not u:
        return False, "Loại đơn vị không hợp lệ!"
    ok, reason = is_unit_unlocked(country, u, game_state)
    if not ok:
        return False, reason
    type_key = {"inf": "inf_type", "art": "art_type", "cav": "cav_type"}[branch]
    if comp[type_key] == new_unit_id:
        return False, "Đang sử dụng đơn vị này!"
    cost = int(u["cost"] * 0.8)
    if country.treasury < cost:
        return False, f"Cần £{cost} để tái trang bị!"
    country.treasury -= cost
    comp[type_key] = new_unit_id
    comp["organization"] = max(55.0, comp["organization"] - 15.0)
    return True, f"Đã nâng cấp lên {u['name']} (-£{cost}, Tổ chức -15% tạm thời)"
