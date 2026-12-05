"""
engine/colonization.py
He thong Khai pha Dat hoang / Thuoc dia hoa (Colonization) HO TRO BANG BI CHIA (SPLIT STATES) nhu Wyoming / Absaroka!
"""

COLONIAL_LAWS_ALLOWED = {
    "Frontier Colonization": {
        "vi": "Khai phá Biên cương",
        "overseas": False,      # Chỉ khai phá đất liền kề biên giới
        "turns": 4,
        "max_slots": 3,
        "init_cost": 160,
        "turn_cost": 30,
    },
    "Colonial Exploitation": {
        "vi": "Khai thác Thuộc địa",
        "overseas": True,       # Khai phá được cả vượt biển (cần có Cảng / Hải quân)
        "turns": 5,
        "max_slots": 4,
        "init_cost": 200,
        "turn_cost": 40,
    },
    "Colonial Resettlement": {
        "vi": "Định cư Thuộc địa",
        "overseas": True,
        "turns": 6,
        "max_slots": 4,
        "init_cost": 220,
        "turn_cost": 35,
    },
}


def is_colonizable_owner(owner, game_state):
    """Trả về True nếu chủ sở hữu là vô chủ hoặc bộ lạc phi tập trung (decentralized)."""
    if not owner or owner in ("SEA", "LAKE", "NONE", "Không có / Đất trống"):
        return True
    c_obj = game_state.countries.get(owner)
    if c_obj is None:
        return True
    return getattr(c_obj, "country_type", "") == "decentralized"


def is_colonizable_province(prov, game_state):
    """Kiểm tra CHÍNH XÁC theo từng TỈNH (hỗ trợ trường hợp Wyoming vừa có đất Mỹ vừa có đất Absaroka chưa khai phá!)."""
    if prov is None or getattr(prov, "is_sea", False) or getattr(prov, "is_lake", False):
        return False
    return is_colonizable_owner(getattr(prov, "owner", None), game_state)


def get_colonizable_provinces_in_state(state, game_state, specific_owner=None):
    """Trả về danh sách toàn bộ các tỉnh đất hoang / decentralized nằm trong bang `state`."""
    if state is None:
        return []
    res = []
    for p in getattr(state, "provinces", []):
        if getattr(p, "is_sea", False) or getattr(p, "is_lake", False):
            continue
        p_own = getattr(p, "owner", None)
        if is_colonizable_owner(p_own, game_state):
            if specific_owner is None or p_own == specific_owner:
                res.append(p)
    return res


def is_colonizable_state(state, game_state, clicked_prov=None):
    """Trả về True nếu:
    - Tỉnh vừa click là đất hoang / decentralized (dù state.owner đang là nước khác như Mỹ ở Wyoming!), HOẶC
    - Toàn bộ state.owner là đất hoang / decentralized.
    """
    if clicked_prov is not None:
        return is_colonizable_province(clicked_prov, game_state)
    if state is None:
        return False
    if is_colonizable_owner(getattr(state, "owner", None), game_state):
        return True
    return len(get_colonizable_provinces_in_state(state, game_state)) > 0


def _is_colonizable_part_bordering(state, country_tag, game_state):
    """Kiểm tra phần đất hoang trong bang có tiếp giáp với đất của country_tag không (bao gồm chính bang đó nếu nước ta đã sở hữu 1 phần!)."""
    col_provs = get_colonizable_provinces_in_state(state, game_state)
    if not col_provs:
        return False
    # Nếu nước ta đã sở hữu sẵn một phần tỉnh trong chính bang này (vd Mỹ ở Wyoming) -> chắc chắn tiếp giáp!
    if any(getattr(p, "owner", None) == country_tag for p in getattr(state, "provinces", [])):
        return True
    for prov in col_provs:
        for nb_id in getattr(prov, "neighbors", []):
            nb_p = game_state.provinces.get(nb_id)
            if nb_p and getattr(nb_p, "owner", None) == country_tag:
                return True
    return False


def _country_has_naval_reach(country, game_state):
    """Kiểm tra quốc gia có cảng biển/xưởng đóng tàu hoặc hạm đội để đi khai phá vượt biển."""
    navy_law = getattr(country, "active_laws", {}).get("Navy Model", "Merchant Navy")
    if navy_law in ("Capital Fleet", "Diplomatic Fleet"):
        return True
    for st in game_state.states.values():
        if st.owner == country.tag:
            for b in getattr(st, "buildings", []):
                if b.type in ("port", "shipyard"):
                    return True
    return False


def check_colonization_requirements(player, state, game_state):
    """Kiểm tra điều kiện khai phá phần đất hoang còn lại trong `state`."""
    if not hasattr(player, "active_colonies") or not isinstance(player.active_colonies, dict):
        player.active_colonies = {}

    col_provs = get_colonizable_provinces_in_state(state, game_state)
    has_uncol = len(col_provs) > 0
    col_law = getattr(player, "active_laws", {}).get("Colonization", "No Colonial Affairs")
    law_cfg = COLONIAL_LAWS_ALLOWED.get(col_law)
    law_ok = law_cfg is not None

    init_cost = law_cfg["init_cost"] if law_cfg else 180
    turn_cost = law_cfg["turn_cost"] if law_cfg else 35
    turns = law_cfg["turns"] if law_cfg else 5
    max_slots = law_cfg["max_slots"] if law_cfg else 0

    already_active = state.name in player.active_colonies
    bordering = _is_colonizable_part_bordering(state, player.tag, game_state)
    has_port = _country_has_naval_reach(player, game_state)

    if bordering:
        reach_ok = True
        reach_note = "Tiếp giáp trực tiếp đất liền (Đạt)"
    elif law_cfg and law_cfg["overseas"]:
        reach_ok = has_port
        reach_note = "Đủ tầm hải quân / Cảng biển (Đạt)" if has_port else "Cần xây Cảng biển / Xưởng tàu hoặc Luật Hạm đội!"
    else:
        reach_ok = False
        reach_note = "Không giáp biên giới! (Đổi sang Khai thác/Định cư Thuộc địa để vượt biển)"

    money_ok = player.treasury >= init_cost
    slot_ok = (len(player.active_colonies) < max_slots) if law_ok else False

    checks = [
        (law_ok, f"Luật Khai phá: {law_cfg['vi'] if law_ok else 'Chưa mở (Đang là Không Thuộc địa)'}"),
        (reach_ok, f"Tiếp cận: {reach_note}"),
        (money_ok, f"Ngân khố khởi động: £{init_cost} (Hiện có £{int(player.treasury):,})"),
        (slot_ok, f"Suất khai phá: {len(player.active_colonies)}/{max_slots} đang chạy ({len(col_provs)} tỉnh hoang)"),
    ]

    can_start = has_uncol and law_ok and reach_ok and money_ok and slot_ok and (not already_active)
    return {
        "can_start": can_start,
        "law_name": col_law,
        "law_ok": law_ok,
        "reach_ok": reach_ok,
        "money_ok": money_ok,
        "slot_ok": slot_ok,
        "already_active": already_active,
        "uncol_count": len(col_provs),
        "init_cost": init_cost,
        "turn_cost": turn_cost,
        "turns": turns,
        "checks": checks,
    }


def start_colonization(player, state, game_state):
    """Khởi động chiến dịch khai phá toàn bộ các tỉnh đất hoang / decentralized trong `state`."""
    req = check_colonization_requirements(player, state, game_state)
    if not req["can_start"]:
        return False, "Chưa đủ điều kiện khai phá vùng đất này!"

    player.treasury -= req["init_cost"]
    st_disp = state.display_name if not callable(getattr(state, "display_name", None)) else state.display_name()
    player.active_colonies[state.name] = {
        "state_name": state.name,
        "display_name": st_disp,
        "progress": 0,
        "needed": req["turns"],
        "turn_cost": req["turn_cost"],
        "law": req["law_name"],
    }
    return True, f"Bắt đầu khai phá {req['uncol_count']} tỉnh đất hoang tại {st_disp} ({req['turns']} lượt)!"


def tick_colonization(game_state):
    """Cập nhật tiến độ khai phá hàng tháng — CHỈ chuyển giao đúng các tỉnh đất hoang/decentralized, không đụng đất nước khác!"""
    for tag, country in list(game_state.countries.items()):
        colonies = getattr(country, "active_colonies", None)
        if not colonies:
            continue
        col_law = getattr(country, "active_laws", {}).get("Colonization", "No Colonial Affairs")
        if col_law not in COLONIAL_LAWS_ALLOWED:
            colonies.clear()
            continue

        completed = []
        for st_name, cinfo in list(colonies.items()):
            st = game_state.states.get(st_name)
            col_provs = get_colonizable_provinces_in_state(st, game_state) if st else []
            if not st or not col_provs:
                completed.append(st_name)
                continue
            cost = cinfo.get("turn_cost", 35)
            if country.treasury >= cost:
                country.treasury -= cost
                cinfo["progress"] = cinfo.get("progress", 0) + 1
            if cinfo["progress"] >= cinfo.get("needed", 5):
                affected_old_owners = set()
                dirty_provs = getattr(game_state, "dirty_provinces", None)
                if not isinstance(dirty_provs, set):
                    dirty_provs = set()
                    game_state.dirty_provinces = dirty_provs
                dirty_tags = getattr(game_state, "dirty_tags", None)
                if not isinstance(dirty_tags, set):
                    dirty_tags = set()
                    game_state.dirty_tags = dirty_tags
                dirty_tags.add(tag)
                for p in col_provs:
                    if p.owner and p.owner != tag:
                        affected_old_owners.add(p.owner)
                        dirty_tags.add(p.owner)
                    p.owner = tag
                    if getattr(p, "color", None):
                        dirty_provs.add(p.color)

                # Cập nhật lại st.owner theo quốc gia giữ nhiều tỉnh nhất trong bang
                counts = {}
                for p in st.provinces:
                    o = getattr(p, "owner", None)
                    if o and o not in ("SEA", "LAKE", "Không có / Đất trống"):
                        counts[o] = counts.get(o, 0) + 1
                if counts:
                    best_own = max(counts.items(), key=lambda x: x[1])[0]
                    st.owner = best_own
                else:
                    st.owner = tag

                country.states[st.name] = st
                if col_law == "Colonial Resettlement":
                    st.population = max(0.25, getattr(st, "population", 0.2) * 1.20)
                elif col_law == "Colonial Exploitation":
                    country.treasury += 120

                # Xóa các bộ lạc decentralized không còn tỉnh nào trên toàn bản đồ
                for old_own in affected_old_owners:
                    still_has = any(
                        getattr(p, "owner", None) == old_own
                        for p in game_state.provinces.values()
                    )
                    if not still_has and old_own in game_state.countries:
                        game_state.countries.pop(old_own, None)
                        game_state.countries_data.pop(old_own, None)

                country.population = sum(s.population for s in country.states.values() if s.owner == tag)
                country.prestige += 8
                game_state.needs_map_update = True
                completed.append(st_name)

                if tag == game_state.player_tag:
                    st_disp = cinfo.get("display_name", st_name)
                    game_state.event_queue.append({
                        "title": f"KHAI PHÁ HOÀN TẤT: {st_disp.upper()}!",
                        "desc": (
                            f"Đã khai phá xong toàn bộ {len(col_provs)} tỉnh đất hoang tại vùng {st_disp}!\n\n"
                            f"Lãnh thổ đã được mở rộng liền mạch trên bản đồ (+8 Uy tín)."
                        ),
                        "type": "simple",
                        "effect_text": f"Hoàn tất khai phá {st_disp}",
                    })

        for st_name in completed:
            colonies.pop(st_name, None)
