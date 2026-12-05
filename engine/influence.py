"""
engine/influence.py
Hệ thống Điểm Ngoại giao / Ảnh hưởng (Influence - biểu tượng Chim Bồ Câu kiểu Victoria 3)
để hạn chế spam cải thiện quan hệ, liên minh, chư hầu và hiệp ước ngoại giao.
"""

# Chi phí duy trì Điểm Ngoại giao (Ảnh hưởng) cho từng hành động / hiệp ước đang duy trì
INFLUENCE_COSTS = {
    "improve": 50,     # Đang cải thiện quan hệ (+2/lượt)
    "damage":  30,     # Đang làm xấu quan hệ (-2/lượt)
    "trade":   60,     # Hiệp ước Thương mại
    "nap":     60,     # Hiệp ước Không Xâm lược
    "defense": 100,    # Phòng thủ Chung
    "ally":    180,    # Liên minh Toàn diện
    "subject": 40,     # Duy trì mỗi Chư hầu
    "bloc":    50,     # Mỗi thành viên Khối Liên minh (không phải chư hầu)
    "vassalize": 40,   # Chi phí ảnh hưởng khi ép làm chư hầu mới
}


def _get_rank_base_influence(country, game_state):
    """Năng lực Ảnh hưởng cơ bản theo Xếp hạng Cường quốc (giống Victoria 3)."""
    if game_state is None or not getattr(game_state, "countries", None):
        return 450, "Cơ bản"
    all_p = [getattr(c, "prestige", 0.0) for c in game_state.countries.values()]
    max_p = max(all_p) if all_p else 1.0
    avg_p = (sum(all_p) / len(all_p)) if all_p else 1.0
    p = getattr(country, "prestige", 0.0)
    if p >= 5.0 * avg_p or p >= 0.75 * max_p:
        return 800, "Cường quốc (Great Power)"
    if p >= 2.5 * avg_p or p >= 0.50 * max_p:
        return 550, "Đại cường (Major Power)"
    if p >= 0.6 * avg_p or p >= 0.15 * max_p:
        return 350, "Hạng trung (Minor Power)"
    return 220, "Nhược tiểu"


def calculate_influence(country, game_state=None):
    """Tính tổng Năng lực Ảnh hưởng (max), Đang sử dụng (used), Còn dư (available) và phân rã chi tiết."""
    if country is None:
        return {"max": 0, "used": 0, "available": 0, "sources": [], "upkeeps": []}

    sources = []
    base_val, rank_lbl = _get_rank_base_influence(country, game_state)
    sources.append((rank_lbl, base_val))
    total_max = base_val

    # Công trình hành chính, đại học, cảng biển tăng năng lực ngoại giao
    admin_lvl = 0
    uni_lvl = 0
    port_lvl = 0
    for st in getattr(country, "states", {}).values():
        for b in getattr(st, "buildings", []):
            if b.type == "admin_office":
                admin_lvl += b.level
            elif b.type == "university":
                uni_lvl += b.level
            elif b.type == "port":
                port_lvl += b.level

    bld_bonus = min(450, admin_lvl * 25 + uni_lvl * 10 + port_lvl * 10)
    if bld_bonus > 0:
        sources.append((f"Hành chính & Cảng ({admin_lvl + uni_lvl + port_lvl} cấp)", bld_bonus))
        total_max += bld_bonus

    from engine.technology import get_tech_modifiers
    tech_inf = int(get_tech_modifiers(country).get("influence_bonus", 0))
    if tech_inf > 0:
        sources.append(("Công nghệ Xã hội & Ngoại giao", tech_inf))
        total_max += tech_inf

    # Luật & Chủ Khối Liên minh
    laws = getattr(country, "active_laws", {}) or {}
    law_bonus = 0
    if laws.get("Navy Model") == "Diplomatic Fleet":
        law_bonus += 120
    if laws.get("Bureaucracy") == "Elected Bureaucrats":
        law_bonus += 60
    elif laws.get("Bureaucracy") == "Appointed Bureaucrats":
        law_bonus += 30
    if law_bonus > 0:
        sources.append(("Luật Ngoại giao & Hành chính", law_bonus))
        total_max += law_bonus

    if getattr(country, "leads_bloc", False):
        sources.append(("Chủ Khối Liên minh", 120))
        total_max += 120

    # Dự án Quốc gia hoàn thành
    proj_bonus = 0
    done_p = set(getattr(country, "completed_projects", []) or [])
    if "eiffel_world_fair" in done_p:
        proj_bonus += 150
    if "national_telegraph" in done_p:
        proj_bonus += 120
    if "suez_canal" in done_p or "panama_canal" in done_p:
        proj_bonus += 100
    if proj_bonus > 0:
        sources.append(("Dự án Quốc gia", proj_bonus))
        total_max += proj_bonus

    # ── TÍNH CHI PHÍ ĐANG DUY TRÌ (UPKEEP) ──
    upkeeps = []
    valid_tags = set(game_state.countries.keys()) if (game_state and hasattr(game_state, "countries")) else None

    def _cnt(s_attr):
        s = getattr(country, s_attr, set()) or set()
        if valid_tags is not None:
            return sum(1 for t in s if t in valid_tags)
        return len(s)

    n_imp = _cnt("improving_relations")
    n_dmg = _cnt("damaging_relations")
    n_trd = _cnt("trade_agreements")
    n_nap = _cnt("non_aggression_pacts")
    n_def = _cnt("defense_pacts")
    # Chư hầu tự động là đồng minh nên không tính trùng phí Liên minh 2 lần!
    subjs = set(getattr(country, "subjects", set()) or set())
    if valid_tags is not None:
        subjs &= valid_tags
    allies_non_subj = {t for t in (getattr(country, "allies", set()) or set()) if t not in subjs and (valid_tags is None or t in valid_tags)}
    bloc_non_subj = {t for t in (getattr(country, "power_bloc", set()) or set()) if t not in subjs and (valid_tags is None or t in valid_tags)}

    items_calc = [
        (f"Cải thiện quan hệ ({n_imp})", n_imp * INFLUENCE_COSTS["improve"]),
        (f"Làm xấu quan hệ ({n_dmg})", n_dmg * INFLUENCE_COSTS["damage"]),
        (f"Hiệp ước Thương mại ({n_trd})", n_trd * INFLUENCE_COSTS["trade"]),
        (f"Không Xâm lược ({n_nap})", n_nap * INFLUENCE_COSTS["nap"]),
        (f"Phòng thủ Chung ({n_def})", n_def * INFLUENCE_COSTS["defense"]),
        (f"Liên minh ({len(allies_non_subj)})", len(allies_non_subj) * INFLUENCE_COSTS["ally"]),
        (f"Duy trì Chư hầu ({len(subjs)})", len(subjs) * INFLUENCE_COSTS["subject"]),
        (f"Thành viên Khối ({len(bloc_non_subj)})", len(bloc_non_subj) * INFLUENCE_COSTS["bloc"]),
    ]
    total_used = 0
    for lbl, val in items_calc:
        if val > 0:
            upkeeps.append((lbl, val))
            total_used += val

    return {
        "max": int(total_max),
        "used": int(total_used),
        "available": int(total_max - total_used),
        "sources": sources,
        "upkeeps": upkeeps,
    }


def can_afford_influence(country, action_key, game_state=None):
    """Kiểm tra quốc gia có đủ Điểm Ngoại giao (Ảnh hưởng) để thực hiện hành động `action_key` không."""
    cost = int(INFLUENCE_COSTS.get(action_key, 50))
    info = calculate_influence(country, game_state)
    return (info["available"] >= cost), cost, info["available"]
