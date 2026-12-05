"""
engine/ai.py
Hệ thống AI chiến lược (nền tảng mức Dễ -> mở rộng dần cho Trung bình / Khó).

Triết lý mức Dễ (Easy Strategic AI):
- KHÔNG buff ảo chỉ số cho người chơi; kinh tế công bằng.
- Lãnh đạo các quốc gia AI "dễ tính" hơn trong đàm phán ngoại giao (dễ ký thương mại, đồng minh, ít gây chiến bất ngờ với người chơi).
- NHƯNG AI vẫn có chiến lược rõ ràng:
  1. Chủ động phát triển kinh tế & xây công trình phù hợp ngân sách
  2. Hiện đại hóa & duy trì quân đội cân đối
  3. Khai phá đất hoang lân cận nếu luật cho phép
  4. Theo đuổi & thành lập Quốc gia Hợp nhất (Formable Nations) thuộc khu vực của mình
  5. Mở rộng lãnh thổ, xây dựng liên minh và hướng tới bá chủ / thống trị thế giới!
"""
import random
from engine.law_effects import AOH3_BUILDINGS

_BLD_MAP = {b["btype"]: b for b in AOH3_BUILDINGS}

# Ưu tiên xây dựng theo giai đoạn phát triển của AI
_AI_ECON_CORE = [
    "rye_farm", "logging_camp", "coal_mine", "iron_mine", "local_market",
    "textile_mill", "food_industry", "bank", "steel_mill", "railway",
    "school", "university", "barracks", "arms_industry", "port", "power_plant",
]

# Tỷ trọng cấu hình theo độ khó
DIFFICULTY_AI_PROFILES = {
    "easy": {
        "diplo_friendliness": 18,      # Dễ chấp nhận đề nghị ngoại giao / thương mại / liên minh hơn
        "build_chance": 0.35,          # Xác suất đầu tư xây công trình mỗi đợt kiểm tra
        "max_builds_per_tick": 1,
        "war_chance": 0.015,           # Tốc độ gây chiến vừa phải, thế giới sôi động nhưng không hỗn loạn
        "player_war_rel_cap": -45,     # Chỉ đánh người chơi nếu quan hệ rất xấu (<-45) và mạnh vượt trội
        "war_power_ratio": 1.45,       # Cần mạnh hơn địch ít nhất 1.45x mới phát động chiến tranh
        "formable_focus": True,        # Chủ động theo đuổi & lập Formable Nations
        "colonize_chance": 0.14,       # Khai phá vùng hoang lân cận
        "alliance_chance": 0.08,
    },
    "normal": {
        "diplo_friendliness": 0,
        "build_chance": 0.55,
        "max_builds_per_tick": 2,
        "war_chance": 0.03,
        "player_war_rel_cap": -20,
        "war_power_ratio": 1.25,
        "formable_focus": True,
        "colonize_chance": 0.22,
        "alliance_chance": 0.12,
    },
    "hard": {
        "diplo_friendliness": -15,
        "build_chance": 0.75,
        "max_builds_per_tick": 2,
        "war_chance": 0.05,
        "player_war_rel_cap": 0,
        "war_power_ratio": 1.10,
        "formable_focus": True,
        "colonize_chance": 0.30,
        "alliance_chance": 0.16,
    },
}


def get_ai_profile(game_state):
    diff = getattr(game_state, "difficulty", "easy") if game_state else "easy"
    return DIFFICULTY_AI_PROFILES.get(diff, DIFFICULTY_AI_PROFILES["easy"])


def get_ai_diplomacy_bonus(game_state) -> int:
    """Trả về điểm thiện cảm ngoại giao cộng thêm của AI (Easy = +18 dễ đàm phán hơn)."""
    return int(get_ai_profile(game_state)["diplo_friendliness"])


def _get_overlord_map(game_state):
    ov = {}
    for t, c in game_state.countries.items():
        for s in getattr(c, "subjects", set()):
            ov[s] = t
    return ov


def _get_bordering_countries(tag, game_state):
    """Tìm nhanh các quốc gia tiếp giáp lãnh thổ với `tag` (dựa trên neighbors của các tỉnh)."""
    neighbors = set()
    c = game_state.countries.get(tag)
    if not c:
        return neighbors
    for st in getattr(c, "states", {}).values():
        for prov in getattr(st, "provinces", []):
            if getattr(prov, "owner", None) != tag:
                continue
            for nb_id in getattr(prov, "neighbors", []):
                nb_p = game_state.provinces.get(nb_id)
                if not nb_p or getattr(nb_p, "is_sea", False) or getattr(nb_p, "is_lake", False):
                    continue
                nb_own = getattr(nb_p, "owner", None)
                if nb_own and nb_own != tag and nb_own in game_state.countries:
                    neighbors.add(nb_own)
    return neighbors


def _ai_try_build(country, game_state, profile):
    """AI chủ động đầu tư xây công trình để phát triển kinh tế, tài nguyên & quân đội."""
    from engine.companies import apply_building_instant_effects

    owned_states = [s for s in getattr(country, "states", {}).values() if s.owner == country.tag]
    if not owned_states:
        return 0

    # Dự trữ an toàn để không rơi vào vỡ nợ (giữ ít nhất £180 hoặc £320 nếu đang chiến tranh)
    reserve = 320.0 if country.at_war_with else 180.0
    if country.treasury < reserve + 60.0:
        return 0

    # Kiểm tra thặng dư hiện tại để không xây quá đà gây âm ngân sách liên tục
    rep = getattr(game_state, "economy_report", {}).get(country.tag)
    if rep and rep.get("delta", 0) < -15.0:
        # Đang âm ngân sách -> chỉ ưu tiên công trình sinh lời trực tiếp (chợ, ngân hàng, nông trại)
        pool_types = ["local_market", "bank", "rye_farm", "coal_mine", "iron_mine"]
    else:
        pool_types = list(_AI_ECON_CORE)
        # Bổ sung đồn điền đặc sản nếu có bang phù hợp
        if country.tag in ("BRZ", "CLM", "VNZ", "MEX", "CUB", "DAI", "SIA", "DEI"):
            pool_types.extend(["coffee_plantation", "tea_plantation"])
        if country.tag in ("CHI", "GBR", "BIC", "JAP", "DAI"):
            pool_types.append("tea_plantation")

    built = 0
    max_b = profile["max_builds_per_tick"]
    for _ in range(max_b):
        budget = country.treasury - reserve
        if budget < 60.0:
            break
        # Chọn bang ít công trình nhất để phát triển đều
        owned_states.sort(key=lambda s: sum(b.level for b in getattr(s, "buildings", [])))
        target_st = owned_states[0] if len(owned_states) == 1 else random.choice(owned_states[:min(3, len(owned_states))])

        random.shuffle(pool_types)
        chosen = None
        for bt in pool_types:
            binfo = _BLD_MAP.get(bt)
            if not binfo:
                continue
            cost = binfo["cost"]
            if cost > budget:
                continue
            cur_lvl = sum(b.level for b in target_st.get_buildings_by_type(bt))
            # AI không spam quá cấp 3-4 trên cùng 1 bang để giữ cân bằng ngân sách
            cap_lvl = min(binfo["max_lvl"], 4)
            if cur_lvl >= cap_lvl:
                continue
            chosen = binfo
            break

        if not chosen:
            break
        country.treasury -= chosen["cost"]
        target_st.add_building(chosen["btype"])
        apply_building_instant_effects(country, chosen["btype"])
        built += 1
    return built


def _ai_try_recruit_army(country, game_state=None):
    """AI duy trì quy mô quân đội cân xứng, TỰ DỪNG khi đạt Trần Học thuyết & tự nâng cấp binh chủng theo công nghệ!"""
    from engine.army_system import (
        get_army_force_limit, add_army_respecting_cap, ensure_army_composition,
        INFANTRY_TYPES, ARTILLERY_TYPES, CAVALRY_TYPES, is_unit_unlocked, upgrade_branch_type,
    )
    fl = get_army_force_limit(country)
    t_cap = fl["target_cap"]

    # 1. Tự nâng cấp trang bị binh chủng khi có công nghệ mới & đủ tiền (giúp AI ngày càng mạnh lên thực sự!)
    if game_state is not None and country.treasury >= 260.0 and random.random() < 0.25:
        comp = ensure_army_composition(country)
        for b_key, u_list, t_attr in (
            ("inf", INFANTRY_TYPES, "inf_type"),
            ("art", ARTILLERY_TYPES, "art_type"),
            ("cav", CAVALRY_TYPES, "cav_type"),
        ):
            cur_id = comp.get(t_attr)
            cur_idx = next((i for i, u in enumerate(u_list) if u["id"] == cur_id), 0)
            if cur_idx + 1 < len(u_list):
                nxt_u = u_list[cur_idx + 1]
                ok_u, _ = is_unit_unlocked(country, nxt_u, game_state)
                if ok_u and country.treasury >= nxt_u["cost"] + 120:
                    upgrade_branch_type(country, b_key, nxt_u["id"], game_state)
                    break

    # 2. Chỉ tuyển quân khi dưới Trần & đủ ngân khố -> TỰ DỪNG khi đạt trần cần thiết!
    if country.treasury < 140.0 or country.army_size >= t_cap:
        return
    desired = min(t_cap, int(max(12000, country.gdp * 380 + country.population * 2200)))
    if country.at_war_with:
        desired = t_cap
    if country.army_size < desired and country.treasury >= 120.0:
        added = add_army_respecting_cap(country, 3000, is_auto=True)
        if added > 0:
            country.treasury -= 65.0


def _ai_pick_and_pursue_formable(country, game_state, overlord_map=None):
    """AI chỉ theo đuổi & lập Formable Nation thuộc ĐÚNG nhóm lịch sử của mình (KHÔNG bao giờ lập sai như Anh->Ấn Độ hay Ottoman->Byzantine!).
    Trả về: (target_owner_tags, formed_id, missing_state_names) để AI ưu tiên cả chinh phục lẫn KHAI PHÁ ĐẤT HOANG phục vụ Formable!
    """
    from engine.formables import (
        FORMABLE_NATIONS, is_formable_relevant, check_formable_status, form_nation
    )

    # Chư hầu không tự ý lập Đế quốc mới khi chưa độc lập
    if overlord_map and country.tag in overlord_map:
        return set(), None, []

    formed = getattr(country, "formed_nations", set())
    best_goal = None
    best_ratio = -1.0

    for fdef in FORMABLE_NATIONS:
        if fdef["id"] in formed:
            continue
        # Bắt buộc strict_tag_only=True cho AI!
        if not is_formable_relevant(country, fdef, game_state, strict_tag_only=True):
            continue
        st = check_formable_status(country, fdef, game_state, strict_for_ai=True)
        if st["can_form"]:
            ok, _ = form_nation(country, fdef, game_state, silent_for_ai=False)
            if ok:
                return set(), fdef["id"], []
        else:
            ratio = st["owned_count"] / max(1, st["min_states"])
            if ratio > best_ratio:
                best_ratio = ratio
                best_goal = (fdef, st["missing_states"])

    target_tags = set()
    missing_names = []
    if best_goal is not None:
        _, missing_states = best_goal
        missing_names = list(missing_states)
        for sn in missing_states:
            s_obj = game_state.states.get(sn)
            if s_obj and s_obj.owner and s_obj.owner != country.tag:
                if s_obj.owner not in getattr(country, "subjects", set()):
                    target_tags.add(s_obj.owner)
    return target_tags, None, missing_names


def _ai_try_colonize(country, game_state, formable_missing_states=None):
    """AI chủ động khai phá vùng đất hoang — ĐẶC BIỆT ƯU TIÊN các bang cần thiết để thành lập Formable Nation!"""
    from engine.colonization import (
        COLONIAL_LAWS_ALLOWED, check_colonization_requirements, start_colonization,
        is_colonizable_state
    )

    missing_set = set(formable_missing_states or [])
    col_law = getattr(country, "active_laws", {}).get("Colonization", "No Colonial Affairs")
    if col_law not in COLONIAL_LAWS_ALLOWED:
        # Nếu AI cần khai phá đất để lập Formable hoặc đã đủ thực lực -> tự kích hoạt luật Khai phá Biên cương!
        wants_formable_col = any(
            sn in game_state.states and is_colonizable_state(game_state.states[sn], game_state)
            for sn in missing_set
        )
        yr = getattr(game_state.current_date, "year", 1836)
        if wants_formable_col or (yr >= 1839 and country.gdp >= 70 and random.random() < 0.08):
            if not hasattr(country, "active_laws") or not isinstance(country.active_laws, dict):
                country.active_laws = {}
            country.active_laws["Colonization"] = "Frontier Colonization"
        else:
            return False

    if len(getattr(country, "active_colonies", {}) or {}) >= 1:
        return False
    if country.treasury < 240.0:
        return False

    # 1. ƯU TIÊN SỐ 1: Các bang hoang nằm trong danh sách cần thiết để lập Formable Nation!
    priority_states = []
    for sn in missing_set:
        st_f = game_state.states.get(sn)
        if st_f and is_colonizable_state(st_f, game_state):
            priority_states.append(st_f)
    for st_p in priority_states:
        req = check_colonization_requirements(country, st_p, game_state)
        if req["can_start"]:
            ok, _ = start_colonization(country, st_p, game_state)
            if ok:
                return True

    # 2. ƯU TIÊN SỐ 2: Tìm bang đất hoang tiếp giáp biên giới
    cand_states = []
    seen_st = set()
    for st in getattr(country, "states", {}).values():
        if is_colonizable_state(st, game_state) and st.name not in seen_st:
            cand_states.append(st)
            seen_st.add(st.name)
        for prov in getattr(st, "provinces", []):
            if getattr(prov, "owner", None) != country.tag:
                continue
            for nb_id in getattr(prov, "neighbors", []):
                nb_p = game_state.provinces.get(nb_id)
                if nb_p and getattr(nb_p, "owner", None) != country.tag:
                    nb_own = getattr(nb_p, "owner", None)
                    nb_c = game_state.countries.get(nb_own) if nb_own else None
                    if nb_c is None or getattr(nb_c, "country_type", "") == "decentralized":
                        for st2 in game_state.states.values():
                            if st2.name not in seen_st and nb_p in st2.provinces:
                                cand_states.append(st2)
                                seen_st.add(st2.name)
                                break
            if len(cand_states) >= 4:
                break
        if len(cand_states) >= 4:
            break

    for st_c in cand_states[:4]:
        req = check_colonization_requirements(country, st_c, game_state)
        if req["can_start"]:
            ok, _ = start_colonization(country, st_c, game_state)
            if ok:
                return True
    return False


def _detect_world_hegemon(game_state, overlord_map):
    """Phát hiện Siêu cường bá chủ (Hegemon) đang đe dọa cân bằng thế giới (World Protection)."""
    ranked = []
    total_pow = 0.0
    for t, c in game_state.countries.items():
        if getattr(c, "is_colonizable", False) or t in overlord_map:
            continue
        p = float(getattr(c, "army_size", 0)) * 0.01 + float(getattr(c, "gdp", 0.0)) * 0.4 + float(getattr(c, "prestige", 0.0)) * 2.5
        ranked.append((p, t, c))
        total_pow += p
    if len(ranked) < 4 or total_pow <= 0:
        return None, 0.0, []
    ranked.sort(reverse=True)
    top_p, top_t, top_c = ranked[0]
    sec_p = ranked[1][0]
    share = top_p / total_pow
    infamy = float(getattr(top_c, "infamy", 0.0))
    n_states = len(getattr(top_c, "states", {}))
    is_hegemon = (share >= 0.24) or (top_p >= sec_p * 1.65 and n_states >= 25) or (infamy >= 65.0)
    return (top_t if is_hegemon else None), share, [t for _, t, _ in ranked[:6]]


def _ai_world_protection_and_letters(game_state, profile, overlord_map, top_powers):
    """AI tự biết theo phe đối trọng (World Protection Coalition) khi có bá chủ quá mạnh & gửi Thư Ngoại giao cho người chơi."""
    from engine.country_names import get_country_display_name

    hegemon_tag, _share, top6 = _detect_world_hegemon(game_state, overlord_map)
    game_state.world_hegemon_tag = hegemon_tag

    p_tag = getattr(game_state, "player_tag", None)
    pc = getattr(game_state, "player_country", None)
    if not hasattr(game_state, "diplomatic_letters") or not isinstance(game_state.diplomatic_letters, list):
        game_state.diplomatic_letters = []

    # 1. World Protection: Nếu có siêu cường bá chủ -> các nước lân cận & đại cường còn lại tự xích lại gần nhau!
    if hegemon_tag and hegemon_tag in game_state.countries:
        heg_c = game_state.countries[hegemon_tag]
        heg_neighbors = _get_bordering_countries(hegemon_tag, game_state)
        coalition_cands = [
            t for t in set(top6) | heg_neighbors
            if t != hegemon_tag and t != p_tag and t in game_state.countries and t not in overlord_map
            and t not in getattr(heg_c, "subjects", set()) and t not in getattr(heg_c, "allies", set())
        ]
        # Tăng thiện cảm & ký Phòng thủ chung giữa các nước lo ngại bá chủ
        if len(coalition_cands) >= 2 and random.random() < 0.35:
            t1, t2 = random.sample(coalition_cands, 2)
            c1, c2 = game_state.countries[t1], game_state.countries[t2]
            c1.relations[t2] = min(100, c1.relations.get(t2, 0) + 12)
            c2.relations[t1] = c1.relations[t2]
            if c1.relations[t2] >= 20:
                c1.defense_pacts.add(t2)
                c2.defense_pacts.add(t1)
                if len(c1.allies) < 3 and len(c2.allies) < 3 and c1.relations[t2] >= 40:
                    c1.allies.add(t2)
                    c2.allies.add(t1)

    # 2. Gửi Thư Ngoại giao tới Người chơi (tối đa 3 thư chờ, giãn cách >= 3 lượt)
    last_l_turn = getattr(game_state, "_last_letter_turn", -10)
    cur_turn = getattr(game_state, "_ai_tick_counter", 0)
    if not pc or len(game_state.diplomatic_letters) >= 3 or (cur_turn - last_l_turn) < 3:
        return
    if random.random() > 0.42:
        return

    p_neighbors = _get_bordering_countries(p_tag, game_state) if p_tag else set()
    cands = [t for t in (set(top_powers) | p_neighbors) if t != p_tag and t in game_state.countries and t not in overlord_map]
    if not cands:
        return
    random.shuffle(cands)

    for sender_tag in cands[:6]:
        sc = game_state.countries[sender_tag]
        if getattr(sc, "is_colonizable", False) or sender_tag in pc.at_war_with:
            continue
        rel = int(sc.relations.get(p_tag, 0))
        s_name = get_country_display_name(sender_tag, sender_tag)

        # A. Thư kêu gọi Liên minh Bảo vệ Thế giới (World Protection) nếu có AI Hegemon (không phải người chơi)
        if hegemon_tag and hegemon_tag != p_tag and sender_tag != hegemon_tag and sender_tag not in pc.allies and rel >= 0:
            h_name = get_country_display_name(hegemon_tag, hegemon_tag)
            game_state.diplomatic_letters.append({
                "id": f"coalition_{sender_tag}_{cur_turn}",
                "sender_tag": sender_tag,
                "kind": "coalition",
                "title": f"THƯ LIÊN MINH BẢO VỆ THẾ GIỚI — {s_name.upper()}",
                "body": f"Sự bành trướng của {h_name} đang đe dọa trật tự thế giới!\n{s_name} đề nghị ký Hiệp ước Phòng thủ Chung & Liên minh để kiềm chế siêu cường này.",
                "accept_label": "Ký Phòng thủ & Liên minh",
                "decline_label": "Từ chối lịch sự",
                "target_hegemon": hegemon_tag,
            })
            game_state._last_letter_turn = cur_turn
            return

        # B. Thư đề nghị Hiệp ước Thương mại + £80 quà ngoại giao
        if rel >= 5 and sender_tag not in pc.trade_agreements and sc.treasury >= 150:
            game_state.diplomatic_letters.append({
                "id": f"trade_{sender_tag}_{cur_turn}",
                "sender_tag": sender_tag,
                "kind": "trade",
                "title": f"ĐỀ NGHỊ THÔNG THƯƠNG — {s_name.upper()}",
                "body": f"Triều đình {s_name} gửi quốc thư đề xuất mở cửa thương mại song phương (+10 Quan hệ, +£80 thuế quan).",
                "accept_label": "Chấp thuận Thông thương",
                "decline_label": "Khước từ",
            })
            game_state._last_letter_turn = cur_turn
            return

        # C. Thư đề nghị Liên minh (nếu thân thiện >= +35)
        if rel >= 35 and sender_tag not in pc.allies and len(pc.allies) < 4:
            game_state.diplomatic_letters.append({
                "id": f"ally_{sender_tag}_{cur_turn}",
                "sender_tag": sender_tag,
                "kind": "ally",
                "title": f"QUỐC THƯ ĐỀ NGHỊ LIÊN MINH — {s_name.upper()}",
                "body": f"{s_name} đánh giá cao uy tín của quốc gia bạn và muốn nâng tầm quan hệ lên Đồng minh Chiến lược.",
                "accept_label": "Kết nghĩa Đồng minh",
                "decline_label": "Từ chối",
            })
            game_state._last_letter_turn = cur_turn
            return

        # D. Thư cảnh báo World Protection nếu CHÍNH NGƯỜI CHƠI là Hegemon!
        if hegemon_tag == p_tag and sender_tag in top6 and sender_tag not in pc.allies and rel <= 15:
            game_state.diplomatic_letters.append({
                "id": f"warn_{sender_tag}_{cur_turn}",
                "sender_tag": sender_tag,
                "kind": "warning",
                "title": f"TỐI HẬU THƯ CÂN BẰNG QUYỀN LỰC — {s_name.upper()}",
                "body": f"{s_name} và các cường quốc đang lo ngại trước sức mạnh vượt trội của bạn.\nHãy chọn nhượng bộ ngoại giao (-5 Tai tiếng) hoặc giữ lập trường cứng rắn (+10 Uy tín, -15 Quan hệ).",
                "accept_label": "Trấn an (-£120, -5 Tai tiếng)",
                "decline_label": "Cứng rắn (+10 Uy tín, -15 QH)",
            })
            game_state._last_letter_turn = cur_turn
            return


def _ai_try_diplomacy_and_war(country, game_state, profile, overlord_map, formable_targets):
    """AI thiết lập liên minh/thương mại và phát động chiến tranh mở rộng hướng tới Formable & thống trị thế giới."""
    tag = country.tag
    p_tag = getattr(game_state, "player_tag", None)

    # Chư hầu không tự ý gây chiến độc lập
    if tag in overlord_map:
        return

    # Đang có chiến tranh rồi thì tập trung đánh xong đã
    if country.at_war_with:
        return

    # 1. Ngoại giao thân thiện: ký Hiệp ước Thương mại / Liên minh với láng giềng hòa hảo
    if random.random() < profile["alliance_chance"]:
        for other_tag, rel_val in list(getattr(country, "relations", {}).items()):
            if other_tag == p_tag or other_tag not in game_state.countries:
                continue
            other = game_state.countries[other_tag]
            if other.is_colonizable or other_tag in country.at_war_with:
                continue
            if rel_val >= 25 and other_tag not in country.trade_agreements:
                country.trade_agreements.add(other_tag)
                other.trade_agreements.add(tag)
                break
            if rel_val >= 45 and len(country.allies) < 2 and other_tag not in country.allies:
                country.allies.add(other_tag)
                other.allies.add(tag)
                break

    # 2. Mở rộng lãnh thổ & Chiến tranh chiến lược (ưu tiên bang mục tiêu Formable -> mục tiêu bá chủ!)
    # Không gây chiến quá sớm năm 1836-1837 để bản đồ ổn định ban đầu
    if getattr(game_state.current_date, "year", 1836) < 1838:
        return
    if len(getattr(game_state, "active_wars", {})) >= 6:
        return  # Giữ thế giới có tối đa ~6 cuộc chiến đồng thời cho mượt và chân thực
    if country.army_size < 18000 or country.treasury < 150.0:
        return
    if random.random() > profile["war_chance"]:
        return

    neighbors = _get_bordering_countries(tag, game_state)
    if not neighbors:
        return

    # Ưu tiên mục tiêu đang giữ đất Formable của AI trước, sau đó mới tới láng giềng yếu hơn
    ordered_targets = [t for t in neighbors if t in formable_targets] + [t for t in neighbors if t not in formable_targets]

    for t_tag in ordered_targets:
        if t_tag not in game_state.countries:
            continue
        t_c = game_state.countries[t_tag]
        if t_c.is_colonizable:
            continue
        if t_tag in country.allies or t_tag in country.subjects or t_tag in country.non_aggression_pacts:
            continue
        # Tránh tự gây chiến trực tiếp với chư hầu của siêu cường quá mạnh
        t_ov = overlord_map.get(t_tag)
        if t_ov == tag:
            continue
        enemy_power = t_c.army_size
        if t_ov and t_ov in game_state.countries:
            enemy_power += game_state.countries[t_ov].army_size

        # Quy tắc tôn trọng mức Dễ khi mục tiêu là người chơi
        if t_tag == p_tag:
            rel_p = country.relations.get(p_tag, 0)
            if rel_p > profile["player_war_rel_cap"]:
                continue
            if country.army_size < enemy_power * (profile["war_power_ratio"] + 0.35):
                continue
        else:
            if country.army_size < max(8000, enemy_power * profile["war_power_ratio"]):
                continue

        # Phát động chiến tranh chiến lược!
        country.at_war_with.add(t_tag)
        t_c.at_war_with.add(tag)
        country.relations[t_tag] = max(-100, country.relations.get(t_tag, 0) - 45)
        t_c.relations[tag] = country.relations[t_tag]
        game_state.needs_map_update = True
        if t_tag == p_tag:
            game_state.full_map_rebuild = True
        return


def run_ai_monthly_tick(game_state):
    """Vòng lặp AI hàng tháng: phát triển kinh tế, quân sự, khai phá, lập Formable và mở rộng bá quyền!"""
    profile = get_ai_profile(game_state)
    p_tag = getattr(game_state, "player_tag", None)
    overlord_map = _get_overlord_map(game_state)

    # Danh sách các nước AI hoạt động (bỏ nước người chơi và bộ lạc phi tập trung)
    ai_tags = [
        t for t, c in game_state.countries.items()
        if t != p_tag and not getattr(c, "is_colonizable", False) and len(getattr(c, "states", {})) > 0
    ]
    if not ai_tags:
        return

    # 1. Xoay vòng xử lý 1/3 số nước AI mỗi tháng cho kinh tế & khai phá để hiệu năng cực nhẹ (<3ms/turn)
    tick_idx = getattr(game_state, "_ai_tick_counter", 0)
    game_state._ai_tick_counter = tick_idx + 1

    # Các cường quốc hàng đầu (top 12 GDP) luôn được AI chăm sóc đều hơn!
    ai_tags.sort(key=lambda t: getattr(game_state.countries[t], "gdp", 0.0), reverse=True)
    top_powers = set(ai_tags[:12])

    for i, tag in enumerate(ai_tags):
        if tag not in game_state.countries:
            continue
        country = game_state.countries[tag]
        is_major = tag in top_powers

        # Mỗi tháng luôn kiểm tra xây công trình cho top powers hoặc xoay vòng cho các nước khác
        if is_major or (i % 3 == tick_idx % 3):
            if random.random() < profile["build_chance"]:
                _ai_try_build(country, game_state, profile)
            _ai_try_recruit_army(country, game_state)

        # Kiểm tra Formable Nations & mục tiêu lãnh thổ (bao gồm cả bang hoang cần khai phá!)
        formable_targets = set()
        formable_missing = []
        if profile["formable_focus"] and (is_major or (i % 4 == tick_idx % 4)):
            formable_targets, formed_id, formable_missing = _ai_pick_and_pursue_formable(country, game_state, overlord_map)
            if formed_id:
                continue

        # Khai phá thuộc địa (ưu tiên đất hoang phục vụ Formable Nation!)
        if (is_major or (i % 6 == tick_idx % 6)) and (formable_missing or random.random() < profile["colonize_chance"]):
            _ai_try_colonize(country, game_state, formable_missing_states=formable_missing)

        # Ngoại giao & Chiến tranh mở rộng
        if is_major or (i % 5 == tick_idx % 5):
            _ai_try_diplomacy_and_war(country, game_state, profile, overlord_map, formable_targets)

    # Cân bằng quyền lực thế giới (World Protection) & Thư Ngoại giao gửi người chơi
    _ai_world_protection_and_letters(game_state, profile, overlord_map, top_powers)
