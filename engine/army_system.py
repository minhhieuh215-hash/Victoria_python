"""
engine/army_system.py
Hệ thống 3 Quân chủng hoàn chỉnh chuẩn Victoria 3:
1. Lục quân (Land Warfare): Bộ binh / Pháo binh / Kỵ binh + Học thuyết Quân đội (Chính quy Tinh nhuệ / Cân bằng / Đại chúng)
   + Giới hạn Quân Thường trực hợp lý (Force Limit) & Giải ngũ / Tối ưu quân số chống phình to!
2. Hải quân (Naval Warfare): Tàu Chiến Chủ lực (Frigate -> Ironclad -> Dreadnought -> Tàu Sân bay)
   & Hạm đội Hộ tống / Tàu ngầm (Corvette -> Khu trục hạm -> Tàu ngầm) -> Phong tỏa biển & Yểm trợ đổ bộ!
3. Không quân (Air Warfare): Trinh sát/Tiêm kích & Ném bom (Khinh khí cầu -> Biplane -> Phản lực)
   -> Ưu thế trên không (+Đột phá, +Hỏa lực, -Thương vong Lục quân)!
"""

# ══════════════════ 1. HỌC THUYẾT LỤC QUÂN (TỐI ƯU QUÂN SỐ) ══════════════════
ARMY_DOCTRINES = {
    "elite": {
        "id": "elite",
        "name": "Chính quy Tinh nhuệ",
        "short": "Tinh nhuệ",
        "cap_mult": 0.48,       # Chỉ tuyển ~48% trần -> quân ít, gọn, tinh!
        "power_mult": 1.45,     # +45% Hỏa lực Công/Thủ mỗi tiểu đoàn!
        "upkeep_mult": 0.68,    # -32% Chi phí nuôi quân tổng thể!
        "cas_mult": 0.76,       # -24% Thương vong chiến đấu!
        "desc": "Quân số gọn tinh nhuệ (trần 48%), +45% Công/Thủ, -32% Phí nuôi quân, -24% Thương vong.",
    },
    "balanced": {
        "id": "balanced",
        "name": "Cân bằng Tiêu chuẩn",
        "short": "Cân bằng",
        "cap_mult": 1.00,
        "power_mult": 1.00,
        "upkeep_mult": 1.00,
        "cas_mult": 1.00,
        "desc": "Quy mô và chi phí tiêu chuẩn (trần 100%), cân bằng giữa số lượng và chất lượng.",
    },
    "mass": {
        "id": "mass",
        "name": "Động viên Đại chúng",
        "short": "Đại chúng",
        "cap_mult": 1.50,
        "power_mult": 0.90,
        "upkeep_mult": 1.18,
        "cas_mult": 1.15,
        "desc": "Trần quân rộng (150%) cho tổng lực, nhưng hỏa lực mỗi tiểu đoàn -10% & tốn phí +18%.",
    },
}

# ══════════════════ 2. LỤC QUÂN (LAND UNITS) ══════════════════
INFANTRY_TYPES = [
    {"id": "irregular_infantry", "name": "Bộ binh Dân quân",   "off": 10, "def": 10, "kill": 1.00, "cap": 1.00, "cost": 120, "upkeep": 2.5, "req_tech": None,             "req_year": 1836},
    {"id": "line_infantry",      "name": "Bộ binh Hàng ngang", "off": 20, "def": 25, "kill": 1.10, "cap": 1.00, "cost": 150, "upkeep": 3.5, "req_tech": None,             "req_year": 1836},
    {"id": "skirmish_infantry",  "name": "Bộ binh Tản khai",   "off": 28, "def": 36, "kill": 1.20, "cap": 1.05, "cost": 190, "upkeep": 4.5, "req_tech": "rifling",        "req_year": 1848},
    {"id": "trench_infantry",    "name": "Bộ binh Chiến hào",  "off": 36, "def": 50, "kill": 1.32, "cap": 1.05, "cost": 240, "upkeep": 5.5, "req_tech": "machine_guns",   "req_year": 1865},
    {"id": "squad_infantry",     "name": "Bộ binh Cơ giới",    "off": 52, "def": 62, "kill": 1.48, "cap": 1.18, "cost": 300, "upkeep": 7.0, "req_tech": "armored_warfare","req_year": 1885},
]

ARTILLERY_TYPES = [
    {"id": "cannon_artillery",   "name": "Pháo Đại bác",       "off": 25, "def": 15, "kill": 1.20, "cap": 1.00, "cost": 180, "upkeep": 4.5, "req_tech": None,              "req_year": 1836},
    {"id": "mobile_artillery",   "name": "Pháo Cơ động",       "off": 36, "def": 18, "kill": 1.32, "cap": 1.10, "cost": 230, "upkeep": 5.5, "req_tech": "breech_artillery","req_year": 1848},
    {"id": "shrapnel_artillery", "name": "Pháo Đạn mảnh",      "off": 48, "def": 26, "kill": 1.48, "cap": 1.10, "cost": 290, "upkeep": 6.8, "req_tech": "railway",         "req_year": 1865},
    {"id": "siege_artillery",    "name": "Pháo Công thành",    "off": 65, "def": 34, "kill": 1.65, "cap": 1.22, "cost": 360, "upkeep": 8.5, "req_tech": "armored_warfare", "req_year": 1885},
]

CAVALRY_TYPES = [
    {"id": "hussars",            "name": "Khinh kỵ (Hussars)", "off": 15, "def": 10, "kill": 1.05, "cap": 1.25, "cost": 160, "upkeep": 4.0, "req_tech": None,              "req_year": 1836},
    {"id": "dragoons",           "name": "Long kỵ (Dragoons)", "off": 22, "def": 25, "kill": 1.12, "cap": 1.30, "cost": 210, "upkeep": 5.0, "req_tech": "rifling",         "req_year": 1846},
    {"id": "cuirassiers",        "name": "Trọng kỵ Thiết giáp","off": 30, "def": 24, "kill": 1.25, "cap": 1.35, "cost": 250, "upkeep": 6.0, "req_tech": "breech_artillery","req_year": 1855},
    {"id": "lancers",            "name": "Xe tăng Trinh sát",  "off": 46, "def": 34, "kill": 1.42, "cap": 1.50, "cost": 320, "upkeep": 7.5, "req_tech": "armored_warfare", "req_year": 1875},
]

MOBILIZATION_OPTIONS = [
    {"id": "extra_supplies",  "name": "Khẩu phần Đặc biệt",  "desc": "+12% Công/Thủ, +15% Hồi Sĩ khí", "off_mult": 0.12, "def_mult": 0.12, "cap_mult": 0.0,  "cas_mult": 0.0,   "morale_rec": 15, "cost": 25, "req_tech": None},
    {"id": "forced_march",    "name": "Hành quân Cấp tốc",   "desc": "+28% Tốc độ Đột phá / Chiếm bang", "off_mult": 0.05, "def_mult": -0.05,"cap_mult": 0.28, "cas_mult": 0.05,  "morale_rec": -5, "cost": 15, "req_tech": None},
    {"id": "field_hospitals", "name": "Bệnh viện Dã chiến",  "desc": "-28% Thương vong, +20% Hồi Sĩ khí", "off_mult": 0.0,  "def_mult": 0.05, "cap_mult": 0.0,  "cas_mult": -0.28, "morale_rec": 20, "cost": 30, "req_tech": "medicine"},
    {"id": "reconnaissance",  "name": "Trinh sát Tiền phương","desc": "+15% Tấn công, +20% Chiếm đất",   "off_mult": 0.15, "def_mult": 0.05, "cap_mult": 0.20, "cas_mult": -0.05, "morale_rec": 5,  "cost": 20, "req_tech": None},
    {"id": "liquor_rations",  "name": "Quân nhu & Nhu yếu",  "desc": "+15% Kháng tụt Sĩ khí chiến đấu", "off_mult": 0.05, "def_mult": 0.08, "cap_mult": 0.0,  "cas_mult": 0.0,   "morale_rec": 12, "cost": 15, "req_tech": None},
    {"id": "machine_gunners", "name": "Đội Súng máy Yểm trợ","desc": "+28% Phòng thủ, +22% Sát thương", "off_mult": 0.10, "def_mult": 0.28, "cap_mult": 0.0,  "cas_mult": -0.10, "morale_rec": 0,  "cost": 45, "req_tech": "machine_guns"},
]

ARMY_ORDERS = {
    "advance":         {"name": "Tấn công Mặt trận",  "off_mult": 1.05, "def_mult": 0.95, "cap_mult": 1.00, "cas_mult": 1.00, "desc": "Tiến công cân bằng theo tuyến mặt trận"},
    "rapid_advance":   {"name": "Tổng tiến công",     "off_mult": 1.25, "def_mult": 0.80, "cap_mult": 1.38, "cas_mult": 1.25, "desc": "+25% Công, +38% Đột phá, +25% Thương vong"},
    "defend":          {"name": "Phòng ngự Tuyến",    "off_mult": 0.85, "def_mult": 1.25, "cap_mult": 0.40, "cas_mult": 0.68, "desc": "+25% Thủ, -32% Thương vong"},
    "adamant_defense": {"name": "Tử thủ Chiến hào",   "off_mult": 0.70, "def_mult": 1.48, "cap_mult": 0.10, "cas_mult": 0.55, "desc": "+48% Thủ, -45% Thương vong, giữ đất tuyệt đối"},
    "blockade":        {"name": "Bao vây Kinh tế",    "off_mult": 0.95, "def_mult": 1.05, "cap_mult": 0.65, "cas_mult": 0.82, "desc": "Rút nhanh Kho bạc (-£75) & War Support địch"},
}

# ══════════════════ 3. HẢI QUÂN (NAVAL WARFARE) ══════════════════
NAVY_CAPITAL_TYPES = [
    {"id": "frigate",     "name": "Tàu Buồm Frigate",       "power": 18, "blockade": 1.0, "cost": 160, "upkeep": 4.0,  "req_tech": None,                    "req_year": 1836},
    {"id": "ironclad",    "name": "Thiết giáp hạm Ironclad","power": 34, "blockade": 1.3, "cost": 240, "upkeep": 6.5,  "req_tech": "ironclads",             "req_year": 1855},
    {"id": "dreadnought", "name": "Chiến hạm Dreadnought",  "power": 58, "blockade": 1.7, "cost": 340, "upkeep": 9.5,  "req_tech": "dreadnoughts",          "req_year": 1885},
    {"id": "carrier",     "name": "Tàu Sân bay Chủ lực",    "power": 88, "blockade": 2.2, "cost": 460, "upkeep": 13.0, "req_tech": "strategic_air_carriers","req_year": 1915},
]

NAVY_ESCORT_TYPES = [
    {"id": "corvette",    "name": "Tàu Tuần dương Corvette","power": 12, "blockade": 1.2, "cost": 110, "upkeep": 2.8,  "req_tech": None,        "req_year": 1836},
    {"id": "destroyer",   "name": "Tàu Khu trục Destroyer", "power": 26, "blockade": 1.6, "cost": 180, "upkeep": 4.5,  "req_tech": "ironclads", "req_year": 1860},
    {"id": "submarine",   "name": "Tàu ngầm Chiến lược",    "power": 42, "blockade": 2.6, "cost": 250, "upkeep": 6.0,  "req_tech": "submarines","req_year": 1890},
]

# ══════════════════ 4. KHÔNG QUÂN (AIR WARFARE) ══════════════════
AIR_FIGHTER_TYPES = [
    {"id": "recon_balloon",   "name": "Khinh khí cầu Trinh sát", "power": 14, "recon": 0.12, "cost": 140, "upkeep": 3.5, "req_tech": "observation_balloons",   "req_year": 1850},
    {"id": "biplane_fighter", "name": "Tiêm kích Hai tầng cánh", "power": 36, "recon": 0.24, "cost": 240, "upkeep": 6.0, "req_tech": "military_aviation",      "req_year": 1895},
    {"id": "jet_fighter",     "name": "Tiêm kích Phản lực",      "power": 68, "recon": 0.36, "cost": 380, "upkeep": 9.5, "req_tech": "strategic_air_carriers", "req_year": 1925},
]

AIR_BOMBER_TYPES = [
    {"id": "zeppelin",         "name": "Khí cầu Ném bom Zeppelin","power": 18, "strike": 0.14, "cost": 170, "upkeep": 4.2, "req_tech": "observation_balloons",   "req_year": 1855},
    {"id": "tactical_bomber",  "name": "Ném bom Chiến thuật",     "power": 44, "strike": 0.28, "cost": 290, "upkeep": 7.5, "req_tech": "military_aviation",      "req_year": 1900},
    {"id": "strategic_bomber", "name": "Pháo đài Bay Chiến lược", "power": 82, "strike": 0.42, "cost": 430, "upkeep": 11.5,"req_tech": "strategic_air_carriers", "req_year": 1925},
]

_UNIT_LOOKUP = {u["id"]: u for u in INFANTRY_TYPES + ARTILLERY_TYPES + CAVALRY_TYPES}
_NAVY_LOOKUP = {u["id"]: u for u in NAVY_CAPITAL_TYPES + NAVY_ESCORT_TYPES}
_AIR_LOOKUP  = {u["id"]: u for u in AIR_FIGHTER_TYPES + AIR_BOMBER_TYPES}
_MOB_LOOKUP  = {m["id"]: m for m in MOBILIZATION_OPTIONS}


def get_army_force_limit(country):
    """Tính Giới hạn Quân Thường trực hợp lý (tránh quân số tăng phi mã 800k+):
    - Cơ sở theo dân số (~1.2%..2.6% dân số) + sức chứa Doanh trại (barracks).
    - Nhân theo Học thuyết Quân đội (Tinh nhuệ: 48% trần -> gọn, ít tốn kém nhưng cực mạnh!).
    Returns dict: {base_cap, target_cap, doctrine_id, doctrine, barracks_lvl, over_cap}
    """
    doc_id = getattr(country, "army_doctrine", "elite")
    if doc_id not in ARMY_DOCTRINES:
        doc_id = "elite"
    doc = ARMY_DOCTRINES[doc_id]

    pop_m = max(0.5, float(getattr(country, "population", 1.0)))
    laws = getattr(country, "active_laws", {}) or {}
    army_law = laws.get("Army Model", "Professional Army")
    pop_ratio = 0.012 if army_law == "Peasant Levies" else (0.025 if army_law == "Mass Conscription" else 0.017)

    barracks_lvl = 0
    if hasattr(country, "states"):
        for st in country.states.values():
            for b in getattr(st, "buildings", []):
                if b.type == "barracks":
                    barracks_lvl += b.level

    # Trần cơ sở: từ dân số + doanh trại (khống chế trần hợp lý theo quy mô thực tế)
    pop_cap = int(pop_m * 1_000_000 * pop_ratio)
    barracks_cap = barracks_lvl * 3000
    base_cap = max(12_000, min(650_000, int((pop_cap * 0.65) + min(pop_cap * 0.65, barracks_cap) + 10_000)))
    # Làm tròn về bội số 1,000 (tiểu đoàn)
    base_cap = max(12_000, (base_cap // 1000) * 1000)
    target_cap = max(8_000, (int(base_cap * doc["cap_mult"]) // 1000) * 1000)

    cur_army = int(getattr(country, "army_size", 0))
    return {
        "base_cap": base_cap,
        "target_cap": target_cap,
        "doctrine_id": doc_id,
        "doctrine": doc,
        "barracks_lvl": barracks_lvl,
        "over_cap": cur_army > target_cap,
        "excess": max(0, cur_army - target_cap),
    }


def add_army_respecting_cap(country, amount, is_auto=True, allow_mobilize_overflow=False):
    """Tăng quân số NHƯNG TỰ ĐỘNG DỪNG khi đã chạm Trần quân cần thiết (target_cap) hoặc khi người chơi tắt Tự tuyển quân!"""
    if amount <= 0:
        return 0
    if is_auto and not getattr(country, "auto_recruit_enabled", True):
        return 0
    fl = get_army_force_limit(country)
    cap = int(fl["target_cap"] * 1.12) if allow_mobilize_overflow else fl["target_cap"]
    cur = int(getattr(country, "army_size", 0))
    if cur >= cap:
        return 0
    added = min(int(amount), cap - cur)
    country.army_size = cur + added
    return added


def set_army_doctrine(country, doctrine_id):
    if doctrine_id not in ARMY_DOCTRINES:
        return False, "Học thuyết không hợp lệ!"
    country.army_doctrine = doctrine_id
    return True, f"Đã chuyển Học thuyết: {ARMY_DOCTRINES[doctrine_id]['name']}"


def demobilize_army(country, amount=20000):
    """Giải ngũ một phần quân số dư thừa để giảm gánh nặng chi phí nuôi quân."""
    cur = int(getattr(country, "army_size", 5000))
    new_sz = max(5000, cur - int(amount))
    cut = cur - new_sz
    if cut <= 0:
        return False, "Quân đội đã ở mức tối thiểu (5k)!"
    country.army_size = new_sz
    ensure_army_composition(country)
    return True, f"Đã giải ngũ {cut // 1000}k quân (còn {new_sz // 1000}k)"


def optimize_army_to_doctrine(country):
    """Chuyển sang học thuyết Chính quy Tinh nhuệ & tinh giản quân số dư thừa về đúng mức tối ưu!"""
    country.army_doctrine = "elite"
    fl = get_army_force_limit(country)
    target = fl["target_cap"]
    cur = int(getattr(country, "army_size", 5000))
    if cur > target:
        cut = cur - target
        country.army_size = target
        ensure_army_composition(country)
        return True, f"Đã tinh giản -{cut // 1000}k quân dư về {target // 1000}k Chính quy Tinh nhuệ!"
    return True, f"Quân số ({cur // 1000}k / {target // 1000}k) đã gọn chuẩn Tinh nhuệ!"


def ensure_army_composition(country):
    """Khởi tạo hoặc đồng bộ biên chế Lục quân khớp với country.army_size + Học thuyết."""
    if not hasattr(country, "army_doctrine") or country.army_doctrine not in ARMY_DOCTRINES:
        country.army_doctrine = "elite"

    total_bats = max(1, int(round(max(1000, getattr(country, "army_size", 5000)) / 1000.0)))
    if not hasattr(country, "army_comp") or not isinstance(country.army_comp, dict):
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
            "morale": 100.0,
            "organization": 100.0,
            "mob_options": set(),
        }
    comp = country.army_comp
    comp.setdefault("inf_type", "line_infantry")
    comp.setdefault("art_type", "cannon_artillery")
    comp.setdefault("cav_type", "hussars")
    comp.setdefault("morale", 100.0)
    comp.setdefault("organization", 100.0)
    if not isinstance(comp.get("mob_options"), set):
        comp["mob_options"] = set(comp.get("mob_options") or [])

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


def ensure_navy_and_air(country):
    """Khởi tạo biên chế Hải quân & Không quân cho quốc gia (tương thích save cũ!)."""
    if not hasattr(country, "navy_comp") or not isinstance(country.navy_comp, dict):
        # Quốc gia có cảng / cường quốc có sẵn hạm đội ban đầu hợp lý
        has_port = any(getattr(st, "has_port", False) for st in getattr(country, "states", {}).values())
        prestige = float(getattr(country, "prestige", 10.0))
        init_cap = 6 if (has_port and prestige >= 45) else (2 if has_port else 0)
        init_esc = 8 if (has_port and prestige >= 45) else (3 if has_port else 0)
        country.navy_comp = {
            "cap_type": "frigate",
            "esc_type": "corvette",
            "cap_count": init_cap,
            "esc_count": init_esc,
        }
    if not hasattr(country, "air_comp") or not isinstance(country.air_comp, dict):
        country.air_comp = {
            "ftr_type": "recon_balloon",
            "bmb_type": "zeppelin",
            "ftr_count": 0,
            "bmb_count": 0,
        }
    country.navy_comp.setdefault("cap_type", "frigate")
    country.navy_comp.setdefault("esc_type", "corvette")
    country.navy_comp.setdefault("cap_count", 0)
    country.navy_comp.setdefault("esc_count", 0)
    country.air_comp.setdefault("ftr_type", "recon_balloon")
    country.air_comp.setdefault("bmb_type", "zeppelin")
    country.air_comp.setdefault("ftr_count", 0)
    country.air_comp.setdefault("bmb_count", 0)
    return country.navy_comp, country.air_comp


def is_unit_unlocked(country, unit_def, game_state=None):
    """Kiểm tra đơn vị Lục/Hải/Không quân đã mở khóa theo Công nghệ (hoặc mốc năm muộn) chưa."""
    req_t = unit_def.get("req_tech")
    req_y = unit_def.get("req_year", 1836)
    cur_y = game_state.current_date.year if (game_state and hasattr(game_state, "current_date")) else 1836
    techs = set(getattr(country, "technologies", []) or [])
    if not req_t:
        return True, ""
    if req_t in techs:
        return True, ""
    # Không quân và tàu chiến hiện đại bắt buộc nghiên cứu công nghệ tương ứng!
    from engine.technology import TECH_BY_ID
    t_nm = TECH_BY_ID[req_t]["name"] if req_t in TECH_BY_ID else req_t
    if unit_def["id"] in _AIR_LOOKUP or unit_def["id"] in _NAVY_LOOKUP:
        return False, f"Cần nghiên cứu: {t_nm}"
    if cur_y >= req_y + 18:
        return True, ""
    return False, f"Cần nghiên cứu: {t_nm}"


def is_mob_option_unlocked(country, mob_def):
    req_t = mob_def.get("req_tech")
    if not req_t:
        return True, ""
    techs = set(getattr(country, "technologies", []) or [])
    if req_t in techs:
        return True, ""
    if req_t == "medicine" and getattr(country, "active_laws", {}).get("Health System", "No Health System") != "No Health System":
        return True, ""
    from engine.technology import TECH_BY_ID
    t_nm = TECH_BY_ID[req_t]["name"] if req_t in TECH_BY_ID else req_t
    return False, f"Cần CN: {t_nm}"


def calculate_navy_stats(country):
    """Tính tổng sức mạnh Hải quân, khả năng Phong tỏa biển, Uy tín & Chi phí bảo trì."""
    nc, _ = ensure_navy_and_air(country)
    u_cap = _NAVY_LOOKUP.get(nc["cap_type"], NAVY_CAPITAL_TYPES[0])
    u_esc = _NAVY_LOOKUP.get(nc["esc_type"], NAVY_ESCORT_TYPES[0])
    n_cap = max(0, int(nc.get("cap_count", 0)))
    n_esc = max(0, int(nc.get("esc_count", 0)))
    tot_ships = n_cap + n_esc

    from engine.technology import get_tech_modifiers
    tmods = get_tech_modifiers(country)
    shipyard_lvl = sum(
        b.level for st in getattr(country, "states", {}).values()
        for b in getattr(st, "buildings", []) if b.type in ("shipyard", "port")
    )
    navy_law = (getattr(country, "active_laws", {}) or {}).get("Navy Model", "Merchant Navy")
    law_mult = 1.25 if navy_law in ("Capital Fleet", "Professional Navy") else (1.12 if navy_law == "Diplomatic Fleet" else 0.85)
    tech_mult = 1.0 + tmods.get("navy_bonus", 0.0) + min(0.30, shipyard_lvl * 0.03)

    raw_pwr = (n_cap * u_cap["power"] + n_esc * u_esc["power"]) * law_mult * tech_mult
    blockade_pwr = (n_cap * u_cap["blockade"] + n_esc * u_esc["blockade"]) * (1.0 + tmods.get("blockade_bonus", 0.0))
    upkeep = round((n_cap * u_cap["upkeep"] + n_esc * u_esc["upkeep"]) * (1.20 if navy_law == "Capital Fleet" else 1.0), 1)
    max_ships = max(12, 10 + shipyard_lvl * 6)

    return {
        "total_ships": tot_ships,
        "cap_count": n_cap, "esc_count": n_esc,
        "cap_name": u_cap["name"], "esc_name": u_esc["name"],
        "naval_power": round(raw_pwr, 1),
        "blockade_power": round(blockade_pwr, 1),
        "upkeep": upkeep,
        "max_ships": max_ships,
    }


def calculate_air_stats(country):
    """Tính tổng sức mạnh Không quân, Thưởng Trinh sát / Không kích & Chi phí bảo trì."""
    _, ac = ensure_navy_and_air(country)
    u_ftr = _AIR_LOOKUP.get(ac["ftr_type"], AIR_FIGHTER_TYPES[0])
    u_bmb = _AIR_LOOKUP.get(ac["bmb_type"], AIR_BOMBER_TYPES[0])
    n_ftr = max(0, int(ac.get("ftr_count", 0)))
    n_bmb = max(0, int(ac.get("bmb_count", 0)))
    tot_wings = n_ftr + n_bmb

    from engine.technology import get_tech_modifiers
    tmods = get_tech_modifiers(country)
    tech_mult = 1.0 + tmods.get("air_bonus", 0.0)
    raw_pwr = (n_ftr * u_ftr["power"] + n_bmb * u_bmb["power"]) * tech_mult

    # Thưởng chiến trường trực tiếp khi có Không quân
    recon_bonus = min(0.30, n_ftr * u_ftr["recon"] * 0.14) if n_ftr > 0 else 0.0
    strike_bonus = min(0.35, n_bmb * u_bmb["strike"] * 0.14) if n_bmb > 0 else 0.0
    upkeep = round(n_ftr * u_ftr["upkeep"] + n_bmb * u_bmb["upkeep"], 1)
    ind_lvl = sum(
        b.level for st in getattr(country, "states", {}).values()
        for b in getattr(st, "buildings", []) if b.type in ("steel_mill", "power_plant", "arms_industry", "military_academy")
    )
    max_wings = max(8, 6 + ind_lvl * 3)

    return {
        "total_wings": tot_wings,
        "ftr_count": n_ftr, "bmb_count": n_bmb,
        "ftr_name": u_ftr["name"], "bmb_name": u_bmb["name"],
        "air_power": round(raw_pwr, 1),
        "recon_bonus": round(recon_bonus, 2),
        "strike_bonus": round(strike_bonus, 2),
        "upkeep": upkeep,
        "max_wings": max_wings,
    }


def calculate_formation_stats(country, stance="advance", mobilized=False):
    """Tính tổng chỉ số Lục quân kết hợp Học thuyết Chính quy Tinh nhuệ + Công nghệ + Yểm trợ Hải/Không quân."""
    comp = ensure_army_composition(country)
    fl = get_army_force_limit(country)
    doc = fl["doctrine"]
    from engine.technology import get_tech_modifiers
    tmods = get_tech_modifiers(country)

    u_inf = _UNIT_LOOKUP.get(comp["inf_type"], INFANTRY_TYPES[1])
    u_art = _UNIT_LOOKUP.get(comp["art_type"], ARTILLERY_TYPES[0])
    u_cav = _UNIT_LOOKUP.get(comp["cav_type"], CAVALRY_TYPES[0])

    n_inf = max(0, int(comp["inf_count"]))
    n_art = max(0, int(comp["art_count"]))
    n_cav = max(0, int(comp["cav_count"]))
    tot = max(1, n_inf + n_art + n_cav)

    inf_ratio = n_inf / float(tot)
    org_penalty = 1.0 if inf_ratio >= 0.45 else max(0.65, 0.65 + (inf_ratio / 0.45) * 0.35)

    avg_off = (n_inf * u_inf["off"] + n_art * u_art["off"] + n_cav * u_cav["off"]) / float(tot)
    avg_def = (n_inf * u_inf["def"] + n_art * u_art["def"] + n_cav * u_cav["def"]) / float(tot)
    avg_cap = (n_inf * u_inf["cap"] + n_art * u_art["cap"] + n_cav * u_cav["cap"]) / float(tot)
    avg_kill = (n_inf * u_inf["kill"] + n_art * u_art["kill"] + n_cav * u_cav["kill"]) / float(tot)

    off_m = 1.0 + tmods.get("army_off_bonus", 0.0)
    def_m = 1.0 + tmods.get("army_def_bonus", 0.0)
    cap_m = 1.0
    cas_m = doc["cas_mult"]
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

    # Yểm trợ Không quân (Trinh sát + Không kích)
    astats = calculate_air_stats(country)
    air_off_boost = 1.0 + astats["strike_bonus"]
    air_cap_boost = 1.0 + astats["recon_bonus"]
    air_cas_red = max(0.75, 1.0 - astats["recon_bonus"] * 0.65)

    fort_lvl = 0
    acad_lvl = 0
    if hasattr(country, "states"):
        for st in country.states.values():
            for b in getattr(st, "buildings", []):
                if b.type == "fort":
                    fort_lvl += b.level
                elif b.type == "military_academy":
                    acad_lvl += b.level

    doc_pwr = doc["power_mult"]
    eff_off = avg_off * off_m * doc_pwr * air_off_boost * order["off_mult"] * (1.0 + min(0.30, acad_lvl * 0.06)) * morale_factor * org_factor * mob_boost
    eff_def = avg_def * def_m * doc_pwr * order["def_mult"] * (1.0 + min(0.40, fort_lvl * 0.06)) * morale_factor * org_factor * mob_boost
    eff_cap = avg_cap * cap_m * air_cap_boost * order["cap_mult"]
    eff_cas = max(0.32, cas_m * air_cas_red * order["cas_mult"])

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
        "doctrine_id": fl["doctrine_id"],
        "doctrine_name": doc["name"],
        "target_cap": fl["target_cap"],
        "base_cap": fl["base_cap"],
        "over_cap": fl["over_cap"],
    }


def recruit_battalion(country, branch, count=2):
    """Tuyển thêm tiểu đoàn Bộ binh / Pháo binh / Kỵ binh (kiểm tra trần học thuyết tránh tuyển quá lố!)."""
    comp = ensure_army_composition(country)
    fl = get_army_force_limit(country)
    if country.army_size + count * 1000 > int(fl["target_cap"] * 1.25):
        return False, f"Đã vượt trần Học thuyết ({fl['target_cap']//1000}k)! Hãy đổi Học thuyết hoặc nâng cấp chất lượng."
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
    comp["organization"] = max(55.0, comp["organization"] - 12.0)
    return True, f"Đã nâng cấp lên {u['name']} (-£{cost})"


# ── HẢI QUÂN ACTIONS ──
def recruit_ships(country, branch, count=2, game_state=None):
    nc, _ = ensure_navy_and_air(country)
    nstats = calculate_navy_stats(country)
    if nstats["total_ships"] + count > nstats["max_ships"]:
        return False, f"Đạt trần Hạm đội ({nstats['max_ships']} tàu) — hãy xây thêm Cảng / Xưởng đóng tàu!"
    t_key, c_key = ("cap_type", "cap_count") if branch == "cap" else ("esc_type", "esc_count")
    u = _NAVY_LOOKUP.get(nc[t_key], NAVY_CAPITAL_TYPES[0])
    ok, reason = is_unit_unlocked(country, u, game_state)
    if not ok:
        return False, reason
    cost = int(u["cost"] * (count / 2.0))
    if country.treasury < cost:
        return False, f"Cần £{cost} để đóng {count} tàu {u['name']}!"
    country.treasury -= cost
    nc[c_key] = int(nc.get(c_key, 0)) + count
    country.prestige += 2
    return True, f"+{count} {u['name']} (-£{cost})"


def disband_ships(country, branch, count=2):
    nc, _ = ensure_navy_and_air(country)
    c_key = "cap_count" if branch == "cap" else "esc_count"
    cur = int(nc.get(c_key, 0))
    if cur <= 0:
        return False, "Không có tàu để giải biên!"
    nc[c_key] = max(0, cur - count)
    return True, f"Đã giải biên {min(cur, count)} tàu"


def upgrade_navy_type(country, branch, new_id, game_state=None):
    nc, _ = ensure_navy_and_air(country)
    u = _NAVY_LOOKUP.get(new_id)
    if not u:
        return False, "Loại tàu không hợp lệ!"
    ok, reason = is_unit_unlocked(country, u, game_state)
    if not ok:
        return False, reason
    t_key = "cap_type" if branch == "cap" else "esc_type"
    cost = int(u["cost"] * 0.8)
    if country.treasury < cost:
        return False, f"Cần £{cost} để hiện đại hóa hạm đội!"
    country.treasury -= cost
    nc[t_key] = new_id
    country.prestige += 5
    return True, f"Hải quân đã nâng cấp lên {u['name']}!"


# ── KHÔNG QUÂN ACTIONS ──
def recruit_aircraft(country, branch, count=2, game_state=None):
    _, ac = ensure_navy_and_air(country)
    astats = calculate_air_stats(country)
    if astats["total_wings"] + count > astats["max_wings"]:
        return False, f"Đạt trần Không quân ({astats['max_wings']} phi đội) — hãy xây thêm Nhà máy Thép / Điện / Vũ khí!"
    t_key, c_key = ("ftr_type", "ftr_count") if branch == "ftr" else ("bmb_type", "bmb_count")
    u = _AIR_LOOKUP.get(ac[t_key], AIR_FIGHTER_TYPES[0])
    ok, reason = is_unit_unlocked(country, u, game_state)
    if not ok:
        return False, reason
    cost = int(u["cost"] * (count / 2.0))
    if country.treasury < cost:
        return False, f"Cần £{cost} để biên chế {count} phi đội {u['name']}!"
    country.treasury -= cost
    ac[c_key] = int(ac.get(c_key, 0)) + count
    country.prestige += 3
    return True, f"+{count} phi đội {u['name']} (-£{cost})"


def disband_aircraft(country, branch, count=2):
    _, ac = ensure_navy_and_air(country)
    c_key = "ftr_count" if branch == "ftr" else "bmb_count"
    cur = int(ac.get(c_key, 0))
    if cur <= 0:
        return False, "Không có phi đội để giải biên!"
    ac[c_key] = max(0, cur - count)
    return True, f"Đã giải biên {min(cur, count)} phi đội"


def upgrade_air_type(country, branch, new_id, game_state=None):
    _, ac = ensure_navy_and_air(country)
    u = _AIR_LOOKUP.get(new_id)
    if not u:
        return False, "Loại máy bay không hợp lệ!"
    ok, reason = is_unit_unlocked(country, u, game_state)
    if not ok:
        return False, reason
    t_key = "ftr_type" if branch == "ftr" else "bmb_type"
    cost = int(u["cost"] * 0.8)
    if country.treasury < cost:
        return False, f"Cần £{cost} để nâng cấp phi đội!"
    country.treasury -= cost
    ac[t_key] = new_id
    country.prestige += 6
    return True, f"Không quân đã nâng cấp lên {u['name']}!"
