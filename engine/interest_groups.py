"""
engine/interest_groups.py
He thong Phe phai Chinh tri (Interest Groups) & Tien trinh Thong qua Luat co thoi gian + phan doi kieu Victoria 3.
"""
import random

# 6 Phe phai kinh dien kieu Victoria 3
IG_DEFS = [
    {
        "id": "landowners",
        "name": "Địa chủ & Quý tộc",
        "short": "Địa chủ",
        "color": (185, 130, 210),
        "default_gov": True,
        "base_weight": 30.0,
        "supports": {
            "Monarchy", "Autocracy", "Oligarchy", "Hereditary Bureaucrats",
            "Peasant Levies", "Traditionalism", "Agrarianism", "Land-Based Taxation",
            "Serfdom", "Tenant Farmers", "Debt Slavery", "Legacy Slavery", "State Religion",
            "No Schools", "Local Police Force", "Closed Borders", "No Workers' Rights",
        },
        "opposes": {
            "Presidential Republic", "Parliamentary Republic", "Council Republic",
            "Universal Suffrage", "Multiculturalism", "Elected Bureaucrats",
            "Laissez-Faire", "Command Economy", "Graduated Taxation",
            "Homesteading", "Slavery Banned", "Public Schools", "Workers' Protections",
            "Women's Suffrage", "Old Age Pension", "Legalized Unions",
        },
    },
    {
        "id": "industrialists",
        "name": "Tư sản Công nghiệp",
        "short": "Tư sản",
        "color": (225, 185, 75),
        "default_gov": True,
        "base_weight": 18.0,
        "supports": {
            "Oligarchy", "Wealth Voting", "Appointed Bureaucrats", "Laissez-Faire",
            "Interventionism", "Free Trade", "Per-Capita Taxation",
            "Commercialized Agriculture", "Colonial Exploitation", "Colonial Resettlement",
            "Private Schools", "Private Health Insurance", "Women in the Workplace",
            "No Migration Controls", "Slavery Banned",
        },
        "opposes": {
            "Traditionalism", "Serfdom", "Command Economy", "Council Republic",
            "Graduated Taxation", "Workers' Protections", "Old Age Pension",
            "Workplace Councils", "Closed Borders", "Debt Slavery",
        },
    },
    {
        "id": "intelligentsia",
        "name": "Trí thức & Cải cách",
        "short": "Trí thức",
        "color": (105, 185, 235),
        "default_gov": False,
        "base_weight": 14.0,
        "supports": {
            "Presidential Republic", "Parliamentary Republic", "Universal Suffrage",
            "Multiculturalism", "Cultural Exclusion", "Freedom of Conscience",
            "Total Separation", "Appointed Bureaucrats", "Elected Bureaucrats",
            "Public Schools", "Protected Speech", "Right of Assembly",
            "Women's Suffrage", "Compulsory Primary School", "Slavery Banned",
            "Public Health Insurance", "Dedicated Police Force",
        },
        "opposes": {
            "Autocracy", "Theocracy", "State Religion", "Hereditary Bureaucrats",
            "No Freedom of Speech", "Censorship", "Secret Police", "Serfdom",
            "Debt Slavery", "Legacy Slavery", "Child Labor Allowed", "No Schools",
        },
    },
    {
        "id": "armed_forces",
        "name": "Quân đội & Sĩ quan",
        "short": "Quân đội",
        "color": (215, 105, 95),
        "default_gov": True,
        "base_weight": 16.0,
        "supports": {
            "Monarchy", "Presidential Republic", "Single-Party State",
            "National Supremacy", "Professional Army", "Mass Conscription",
            "Capital Fleet", "Diplomatic Fleet", "National Guard", "Secret Police",
            "Colonial Exploitation", "Frontier Colonization", "Dedicated Police Force",
            "Interventionism",
        },
        "opposes": {
            "Peasant Levies", "No Home Affairs", "No Police", "No Colonial Affairs",
            "Protected Speech",
        },
    },
    {
        "id": "devout",
        "name": "Tăng lữ & Tôn giáo",
        "short": "Tăng lữ",
        "color": (235, 215, 145),
        "default_gov": False,
        "base_weight": 12.0,
        "supports": {
            "Monarchy", "Theocracy", "State Religion", "Religious Schools",
            "Charity Hospitals", "Poor Laws", "Legal Guardianship",
            "National Supremacy", "Censorship", "Colonial Resettlement",
        },
        "opposes": {
            "Total Separation", "Council Republic", "Protected Speech",
            "Women's Suffrage", "Multiculturalism",
        },
    },
    {
        "id": "trade_unions",
        "name": "Công nông & Bình dân",
        "short": "Công nông",
        "color": (105, 205, 130),
        "default_gov": False,
        "base_weight": 10.0,
        "supports": {
            "Parliamentary Republic", "Council Republic", "Universal Suffrage",
            "Proportional Taxation", "Graduated Taxation", "Homesteading",
            "Public Schools", "Public Health Insurance", "Protected Speech",
            "Right of Assembly", "Workplace Safety Regulations", "Workers' Protections",
            "Compulsory Primary School", "Restricted Child Labor", "Women's Suffrage",
            "Old Age Pension", "Poor Laws", "Slavery Banned", "Legalized Unions",
            "Workplace Councils", "Frontier Colonization",
        },
        "opposes": {
            "Autocracy", "Oligarchy", "Serfdom", "Debt Slavery", "Legacy Slavery",
            "Child Labor Allowed", "No Workers' Rights", "No Social Security",
            "No Health System", "Labor Movement Banned", "Laissez-Faire",
        },
    },
]

IG_BY_ID = {d["id"]: d for d in IG_DEFS}


def ensure_interest_groups(country):
    """Khởi tạo hoặc đồng bộ dữ liệu 6 phe phái chính trị cho Country."""
    if not hasattr(country, "factions") or not isinstance(country.factions, dict) or len(country.factions) < 6:
        factions = {}
        for d in IG_DEFS:
            factions[d["id"]] = {
                "id": d["id"],
                "name": d["name"],
                "short": d["short"],
                "color": d["color"],
                "clout": d["base_weight"],
                "approval": 4 if d["default_gov"] else -1,   # -20 .. +20
                "in_government": d["default_gov"],
                "suppressed": False,
                "improved_this_turn": False,
            }
        country.factions = factions
    if not hasattr(country, "unrest"):
        country.unrest = 5.0  # 0..100 % bất mãn dân chúng
    recalculate_faction_clout(country)
    return country.factions


def recalculate_faction_clout(country):
    """Cập nhật tỷ trọng Ảnh hưởng (Clout %) dựa trên GDP, học thức, quân đội và luật hiện hành."""
    factions = getattr(country, "factions", None)
    if not factions:
        return
    laws = set(getattr(country, "active_laws", {}).values())
    lit = getattr(country, "literacy", 0.2)
    gdp = getattr(country, "gdp", 20.0)
    army = getattr(country, "army_size", 10000)

    raw = {}
    for d in IG_DEFS:
        fid = d["id"]
        f = factions[fid]
        w = d["base_weight"]
        if fid == "landowners":
            if "Serfdom" in laws or "Autocracy" in laws:
                w += 14
            if "Homesteading" in laws or "Universal Suffrage" in laws:
                w -= 10
        elif fid == "industrialists":
            w += min(28.0, gdp * 0.04)
            if "Laissez-Faire" in laws or "Wealth Voting" in laws:
                w += 10
        elif fid == "intelligentsia":
            w += lit * 28.0
            if "Public Schools" in laws or "Protected Speech" in laws:
                w += 8
        elif fid == "armed_forces":
            w += min(22.0, (army / 1000.0) * 0.22)
            if "Professional Army" in laws or "Mass Conscription" in laws:
                w += 6
        elif fid == "devout":
            if "State Religion" in laws or "Religious Schools" in laws:
                w += 8
            if "Total Separation" in laws:
                w -= 7
        elif fid == "trade_unions":
            w += min(22.0, gdp * 0.025 + lit * 16.0)
            if "Legalized Unions" in laws or "Universal Suffrage" in laws:
                w += 10

        if f.get("in_government"):
            w *= 1.15
        if f.get("suppressed"):
            w *= 0.65
        raw[fid] = max(3.0, w)

    total = sum(raw.values()) or 1.0
    for fid, val in raw.items():
        factions[fid]["clout"] = round((val / total) * 100.0, 1)


def get_faction_stance(ig_id, law_name):
    """Trả về +1 (Ủng hộ), -1 (Phản đối), hoặc 0 (Trung lập)."""
    d = IG_BY_ID.get(ig_id)
    if not d:
        return 0
    if law_name in d["supports"]:
        return 1
    if law_name in d["opposes"]:
        return -1
    return 0


# ── HỆ THỐNG BẬC TIẾN HÓA LUẬT (CHỐNG NHẢY CÓC OP TỪ TURN 1!) ──────────────────
# Mỗi nhóm luật có thang bậc từ thấp (0) đến cao (3..4).
# Người chơi chỉ được nâng/hạ tối đa 1–2 bậc mỗi lần cải cách, và các luật tối tân cần thêm điều kiện Công nghệ / Học thức!
LAW_TIERS = {
    "Education System": {
        "No Schools": 0, "Religious Schools": 1, "Private Schools": 1, "Public Schools": 2,
    },
    "Health System": {
        "No Health System": 0, "Charity Hospitals": 1, "Private Health Insurance": 2, "Public Health Insurance": 3,
    },
    "Taxation": {
        "Land-Based Taxation": 0, "Per-Capita Taxation": 1, "Proportional Taxation": 2, "Graduated Taxation": 3,
    },
    "Economic System": {
        "Traditionalism": 0, "Agrarianism": 1, "Interventionism": 2, "Laissez-Faire": 3, "Command Economy": 3,
    },
    "Land Reform": {
        "Serfdom": 0, "Tenant Farmers": 1, "Commercialized Agriculture": 2, "Homesteading": 2,
    },
    "Distribution of Power": {
        "Autocracy": 0, "Oligarchy": 1, "Landed Voting": 1, "Landowner Voting": 1,
        "Wealth Voting": 2, "Census Suffrage": 2, "Single-Party State": 2, "Technocracy": 2,
        "Universal Suffrage": 3, "Anarchy": 3,
    },
    "Internal Security": {
        "No Home Affairs": 0, "Local Police Force": 1, "National Guard": 1,
        "Secret Police": 2, "Guaranteed Liberties": 2,
    },
    "Navy Model": {
        "Merchant Navy": 0, "Professional Navy": 1, "Capital Fleet": 1, "Diplomatic Fleet": 2,
    },
    "Citizenship": {
        "Ethnostate": 0, "National Supremacy": 0, "Racial Segregation": 1, "Cultural Exclusion": 2, "Multiculturalism": 3,
    },
    "Church and State": {
        "State Religion": 0, "Freedom of Conscience": 1, "Total Separation": 2, "State Atheism": 2,
    },
    "Bureaucracy": {
        "Hereditary Bureaucrats": 0, "Appointed Bureaucrats": 1, "Elected Bureaucrats": 2,
    },
    "Army Model": {
        "Peasant Levies": 0, "National Militia": 1, "Professional Army": 1, "Mass Conscription": 2,
    },
    "Colonization": {
        "No Colonial Affairs": 0, "Frontier Colonization": 1, "Colonial Exploitation": 1, "Colonial Resettlement": 2,
    },
    "Policing": {
        "No Police": 0, "Local Police Force": 1, "Dedicated Police Force": 2,
    },
    "Free Speech": {
        "No Freedom of Speech": 0, "Censorship": 1, "Right of Assembly": 2, "Protected Speech": 3,
    },
    "Labor Rights": {
        "No Workers' Rights": 0, "Regulatory Bodies": 1, "Workplace Safety Regulations": 1, "Workers' Protections": 2,
    },
    "Children's Rights": {
        "Child Labor Allowed": 0, "Restricted Child Labor": 1, "Compulsory Primary School": 2,
    },
    "Rights of Women": {
        "Legal Guardianship": 0, "Propertied Women": 1, "Women in the Workplace": 2, "Women's Suffrage": 3,
    },
    "Welfare": {
        "No Social Security": 0, "Poor Laws": 1, "Old Age Pension": 2,
    },
    "Slavery": {
        "Debt Slavery": 0, "Legacy Slavery": 1, "Slave Trade": 0, "Slavery Banned": 2,
    },
    "Labor Associations": {
        "Guild System": 0, "Labor Movement Banned": 0, "Legalized Unions": 1, "Workplace Councils": 2,
    },
}

# Yêu cầu bổ sung cho các luật bậc cao để không quá OP ngay đầu game
LAW_EXTRA_REQS = {
    "Public Schools":            {"min_lit": 0.22, "tech_or": "education",    "hint": "Cần Học thức >= 22% hoặc CN Giáo dục"},
    "Public Health Insurance":   {"min_lit": 0.25, "tech_or": "medicine",     "hint": "Cần Học thức >= 25% hoặc CN Y học"},
    "Graduated Taxation":        {"min_lit": 0.30, "tech_or": "bureaucracy",  "hint": "Cần Học thức >= 30% hoặc CN Hành chính"},
    "Laissez-Faire":             {"min_gdp": 60.0, "tech_or": "steam_engine", "hint": "Cần GDP >= £60M hoặc CN Động cơ hơi nước"},
    "Command Economy":           {"min_gdp": 80.0, "tech_or": "bureaucracy",  "hint": "Cần GDP >= £80M hoặc CN Hành chính"},
    "Universal Suffrage":        {"min_lit": 0.30, "tech_or": "nationalism",  "hint": "Cần Học thức >= 30% hoặc CN Dân tộc"},
    "Multiculturalism":          {"min_lit": 0.35, "tech_or": "nationalism",  "hint": "Cần Học thức >= 35% hoặc CN Dân tộc"},
    "Mass Conscription":         {"min_gdp": 50.0, "tech_or": "nationalism",  "hint": "Cần GDP >= £50M hoặc CN Dân tộc"},
    "Workers' Protections":      {"min_gdp": 70.0, "tech_or": "steam_engine", "hint": "Cần GDP >= £70M hoặc CN Động cơ hơi nước"},
    "Old Age Pension":           {"min_gdp": 90.0, "tech_or": "bureaucracy",  "hint": "Cần GDP >= £90M hoặc CN Hành chính"},
    "Women's Suffrage":          {"min_lit": 0.35, "tech_or": "education",    "hint": "Cần Học thức >= 35% hoặc CN Giáo dục"},
}


def check_law_progression(country, category, target_law):
    """Kiểm tra luật mục tiêu có được phép nâng bậc từ luật hiện tại hay không (chỉ cho phép bước tối đa 1 bậc tiến lên!).
    Returns: (allowed: bool, reason: str, step_badge: str)
    """
    cur_law = getattr(country, "active_laws", {}).get(category, "")
    if cur_law == target_law:
        return True, "", ""

    tiers = LAW_TIERS.get(category)
    step_badge = ""
    if tiers and cur_law in tiers and target_law in tiers:
        cur_t = tiers[cur_law]
        tgt_t = tiers[target_law]
        diff = tgt_t - cur_t
        if diff > 1:
            # Tìm tên các luật bậc trung gian cần thông qua trước
            mid_laws = [ln for ln, lv in tiers.items() if lv == cur_t + 1]
            mid_str = mid_laws[0] if mid_laws else f"Bậc {cur_t + 1}"
            return False, f"Phải nâng từ từ từng bậc! Cần thông qua '{mid_str}' (Bậc {cur_t+1}) trước", f"Bậc {tgt_t}"
        step_badge = f"Bậc {tgt_t}"

    extra = LAW_EXTRA_REQS.get(target_law)
    if extra:
        techs = getattr(country, "technologies", [])
        tech_ok = bool(extra.get("tech_or") and extra["tech_or"] in techs)
        lit_ok = ("min_lit" not in extra) or (getattr(country, "literacy", 0.0) >= extra["min_lit"])
        gdp_ok = ("min_gdp" not in extra) or (getattr(country, "gdp", 0.0) >= extra["min_gdp"])
        if not (tech_ok or (lit_ok and gdp_ok)):
            return False, extra["hint"], step_badge

    return True, "", step_badge


def calculate_law_enactment(country, category, law_name):
    """Tính toán tỉ lệ thông qua / phản đối / thời gian dự kiến của 1 bộ luật dựa trên các Phe phái."""
    factions = ensure_interest_groups(country)
    current_law = getattr(country, "active_laws", {}).get(category, "")

    supporters = []
    opposers = []
    support_power = 0.0
    oppose_power = 0.0
    approval_mod = 0.0

    for fid, f in factions.items():
        st_new = get_faction_stance(fid, law_name)
        st_old = get_faction_stance(fid, current_law)
        net = st_new - st_old  # >0: thích luật mới hơn; <0: phản đối đổi luật

        clout = f["clout"]
        app = f["approval"]
        gov_mult = 1.25 if f["in_government"] else 0.75

        if net > 0 or st_new > 0:
            supporters.append(f["short"])
            # Quan hệ tốt với phe ủng hộ giúp tăng tỉ lệ thông qua rất mạnh!
            app_factor = max(0.35, 1.0 + app * 0.035)
            support_power += clout * gov_mult * app_factor
            if app >= 5:
                approval_mod += 4.0
        elif net < 0 or st_new < 0:
            opposers.append(f["short"])
            # Nếu quan hệ tốt với phe phản đối, họ sẽ đỡ chống đối gay gắt hơn!
            anger_factor = max(0.35, 1.0 - app * 0.035)
            oppose_power += clout * (1.15 if f["in_government"] else 1.0) * anger_factor
            if app <= -5:
                approval_mod -= 5.0
        else:
            # Phe trung lập nhưng thân thiện trong chính phủ vẫn giúp nhẹ
            if f["in_government"] and app >= 4:
                support_power += clout * 0.25

    # Luật dân túy/tự do khi học thức cao sẽ dễ có thêm ủng hộ
    lit = getattr(country, "literacy", 0.2)
    base_success = 22.0 + support_power * 0.78 + approval_mod + lit * 10.0 - oppose_power * 0.28
    base_stall = 10.0 + oppose_power * 0.72 + max(0.0, getattr(country, "unrest", 0.0) - 20.0) * 0.25 - support_power * 0.15

    success_chance = int(max(10, min(85, round(base_success))))
    stall_chance = int(max(5, min(70, round(base_stall))))
    if success_chance + stall_chance > 95:
        stall_chance = max(5, 95 - success_chance)
    advance_chance = max(5, 100 - success_chance - stall_chance)

    # Thời gian dự kiến thực tế kiểu Victoria 3 (8..16 tháng/lượt tùy mức ủng hộ)
    if success_chance >= 60:
        turns_est = 8
    elif success_chance >= 40:
        turns_est = 11
    elif success_chance >= 25:
        turns_est = 14
    else:
        turns_est = 18

    return {
        "success_chance": success_chance,
        "stall_chance": stall_chance,
        "advance_chance": advance_chance,
        "turns_needed": turns_est,
        "supporters": supporters,
        "opposers": opposers,
    }


def start_law_enactment(country, category, law_name):
    """Bắt đầu tiến trình thông qua 1 bộ luật mới (tốn thời gian, có thể bị phản đối)."""
    odds = calculate_law_enactment(country, category, law_name)
    country.enacting_law = {
        "category": category,
        "law_name": law_name,
        "progress": 0,          # 0..100%
        "stalls": 0,            # tối đa 3 lần bế tắc -> thất bại
        "turns_elapsed": 0,
        "turns_needed": odds["turns_needed"],
        "success_chance": odds["success_chance"],
        "stall_chance": odds["stall_chance"],
        "supporters": odds["supporters"],
        "opposers": odds["opposers"],
        "last_note": "Đang trình dự thảo luật ra nghị viện...",
    }
    return country.enacting_law


def improve_faction_relation(country, ig_id, cost=15):
    """Bật / Tắt vận động Phe phái theo lượt (+1 Quan hệ mỗi lượt, tốn £15/tháng — không cộng dồn tức thì!)."""
    factions = ensure_interest_groups(country)
    f = factions.get(ig_id)
    if not f:
        return False, "Không tìm thấy phe phái!"
    cur = bool(f.get("bolstering", False))
    f["bolstering"] = not cur
    if f["bolstering"]:
        f["suppressed"] = False
        recalculate_faction_clout(country)
        return True, f"Đang vận động {f['name']} (+1 QH/lượt, -£15/tháng)"
    recalculate_faction_clout(country)
    return True, f"Đã ngừng vận động {f['name']}"


def toggle_faction_government(country, ig_id):
    """Mời vào hoặc loại 1 phe phái khỏi Chính phủ."""
    factions = ensure_interest_groups(country)
    f = factions.get(ig_id)
    if not f:
        return False
    in_gov_cnt = sum(1 for x in factions.values() if x["in_government"])
    if f["in_government"]:
        if in_gov_cnt <= 1:
            return False  # Phải giữ ít nhất 1 phe trong chính phủ
        f["in_government"] = False
        f["approval"] = max(-20, f["approval"] - 3)
    else:
        f["in_government"] = True
        f["suppressed"] = False
        f["approval"] = min(20, f["approval"] + 2)
    recalculate_faction_clout(country)
    return True


def toggle_suppress_faction(country, ig_id):
    """Đàn áp hoặc ngừng đàn áp 1 phe phái đối lập."""
    factions = ensure_interest_groups(country)
    f = factions.get(ig_id)
    if not f or f["in_government"]:
        return False
    f["suppressed"] = not f["suppressed"]
    if f["suppressed"]:
        f["bolstering"] = False
        f["approval"] = max(-20, f["approval"] - 4)
        country.unrest = min(100.0, getattr(country, "unrest", 5.0) + 4.0)
    recalculate_faction_clout(country)
    return True


def monthly_factions_and_law_tick(country, game_state, is_player=False):
    """Cập nhật Phe phái (+1 QH/lượt khi vận động) và Tiến trình Thông qua Luật thực tế (8-16 tháng) mỗi tháng."""
    factions = ensure_interest_groups(country)
    for f in factions.values():
        f["improved_this_turn"] = False
        # Vận động phe phái tăng từ từ +1 Quan hệ mỗi lượt (giống Bolster của Victoria 3!)
        if f.get("bolstering"):
            f["approval"] = min(20, f["approval"] + 1)
            country.unrest = max(0.0, getattr(country, "unrest", 5.0) - 0.5)
            if f["approval"] >= 20:
                f["bolstering"] = False
        # Trở về mức cân bằng nhẹ theo thời gian
        if f["suppressed"]:
            country.unrest = min(100.0, getattr(country, "unrest", 5.0) + 0.6)
        elif f["approval"] < -10:
            country.unrest = min(100.0, getattr(country, "unrest", 5.0) + 1.0)
        else:
            country.unrest = max(0.0, getattr(country, "unrest", 5.0) - 0.3)

    enacting = getattr(country, "enacting_law", None)
    if not enacting:
        return

    cat = enacting["category"]
    law = enacting["law_name"]
    # Tính lại tỉ lệ theo quan hệ phe phái hiện tại
    odds = calculate_law_enactment(country, cat, law)
    enacting["success_chance"] = odds["success_chance"]
    enacting["stall_chance"] = odds["stall_chance"]
    enacting["supporters"] = odds["supporters"]
    enacting["opposers"] = odds["opposers"]
    enacting["turns_elapsed"] = enacting.get("turns_elapsed", 0) + 1

    roll = random.randint(1, 100)
    s_ch = odds["success_chance"]
    st_ch = odds["stall_chance"]

    from engine.law_effects import get_law_info, apply_law_change_effects
    vi_law = get_law_info(law)[0]

    if roll <= s_ch:
        # Tiến triển vững chắc (+10..17% -> ~8-12 lượt thực tế!)
        gain = random.randint(10, 17)
        enacting["progress"] = min(100, enacting.get("progress", 0) + gain)
        enacting["last_note"] = f"Nghị viện ủng hộ! Tiến độ +{gain}% (tháng thứ {enacting['turns_elapsed']})."
    elif roll <= s_ch + st_ch:
        # Bị phe phái & dân chúng phản đối -> Bế tắc!
        enacting["stalls"] = enacting.get("stalls", 0) + 1
        country.unrest = min(100.0, getattr(country, "unrest", 5.0) + 5.5)
        opp_str = ", ".join(odds["opposers"][:3]) if odds["opposers"] else "dân chúng bảo thủ"
        enacting["last_note"] = f"Bị {opp_str} phản đối! (Bế tắc {enacting['stalls']}/4, Bất ổn +5.5%)"

        # Nếu bế tắc 4 lần -> Dự luật THẤT BẠI
        if enacting["stalls"] >= 4:
            country.enacting_law = None
            country.prestige = max(0, country.prestige - 5)
            for fid, f in factions.items():
                if get_faction_stance(fid, law) < 0:
                    f["approval"] = max(-20, f["approval"] - 2)
            if is_player:
                game_state.event_queue.append({
                    "title": "DỰ LUẬT BỊ PHẢN ĐỐI & THẤT BẠI!",
                    "desc": (
                        f"Dự luật '{vi_law}' đã vấp phải làn sóng phản đối dữ dội từ {opp_str} "
                        f"và buộc phải hủy bỏ sau 4 lần bế tắc!\n\n"
                        f"Mẹo: Vào Chính trị -> tab Phe phái để bật Vận động (+1 QH/lượt) cho phe ủng hộ hoặc đưa họ vào Chính phủ trước khi trình lại luật."
                    ),
                    "type": "simple",
                    "effect_text": "Bất ổn tăng, Uy tín -5",
                })
            return
    else:
        # Tranh luận hòa hoãn -> tiến triển chậm (+4..8%)
        gain = random.randint(4, 8)
        enacting["progress"] = min(100, enacting.get("progress", 0) + gain)
        enacting["last_note"] = f"Đang tranh luận ôn hòa tại nghị viện (+{gain}%)."

    # Đủ 100% -> Thông qua chính thức!
    if enacting.get("progress", 0) >= 100:
        country.active_laws[cat] = law
        apply_law_change_effects(country, law)
        import sys
        ui = sys.modules.get("game_ui")
        if ui and hasattr(ui, "update_regime_from_laws"):
            ui.update_regime_from_laws(country)

        # Điều chỉnh quan hệ phe phái sau khi thông qua
        for fid, f in factions.items():
            st = get_faction_stance(fid, law)
            if st > 0:
                f["approval"] = min(20, f["approval"] + 4)
            elif st < 0:
                f["approval"] = max(-20, f["approval"] - 5)
                country.unrest = min(100.0, getattr(country, "unrest", 5.0) + 3.0)

        recalculate_faction_clout(country)
        country.enacting_law = None

        if is_player:
            game_state.player_mode = country.government
            from engine.politics import apply_government_bonus
            apply_government_bonus(country, game_state.player_tag, game_state)
            game_state.event_queue.append({
                "title": "LUẬT MỚI ĐƯỢC THÔNG QUA!",
                "desc": (
                    f"Bộ luật '{vi_law}' ({law}) đã chính thức có hiệu lực sau "
                    f"{enacting['turns_elapsed']} lượt tranh luận!\n\n"
                    f"Các phe phái ủng hộ rất hài lòng (+4 QH), các phe đối lập giảm quan hệ (-5 QH)."
                ),
                "type": "simple",
                "effect_text": "Cải cách thành công!",
            })
