"""
engine/infamy.py
Hệ thống Điểm Danh tiếng Xấu (Infamy) phong cách Victoria 3:
- 0.0  .. 24.9 : Đáng kính (Reputable)      — Không bị phạt
- 25.0 .. 49.9 : Tai tiếng (Infamous)       — -0.5 QH thế giới/tháng, AI dè chừng
- 50.0 .. 99.9 : Khét tiếng (Notorious)     — -1.5 QH thế giới/tháng, khó liên minh
- 100.0+       : Kẻ bị ruồng bỏ (Pariah)    — -3.0 QH/tháng, Cường quốc lập Liên minh Trừng phạt (Cut Down to Size)!
"""
import random


def ensure_infamy_attr(country):
    if not hasattr(country, "infamy") or country.infamy is None:
        country.infamy = 0.0
    if not hasattr(country, "infamy_log") or not isinstance(country.infamy_log, list):
        country.infamy_log = []
    return float(country.infamy)


def get_infamy_tier(val):
    """Trả về (tier_id, ten_vi, color_rgb, desc_vi, rel_penalty_trade)."""
    v = float(val or 0.0)
    if v < 25.0:
        return ("reputable", "Đáng kính", (110, 225, 145), "Uy tín tốt, không bị phạt ngoại giao", 0)
    if v < 50.0:
        return ("infamous", "Tai tiếng", (235, 200, 75), "Quan hệ thế giới giảm nhẹ, AI dè chừng (-10 điểm đàm phán)", -10)
    if v < 100.0:
        return ("notorious", "Khét tiếng", (245, 138, 65), "Quan hệ giảm mạnh (-2/th), các nước từ chối liên minh (-25 đàm phán)", -25)
    return ("pariah", "Kẻ bị ruồng bỏ", (240, 82, 82), "CẢNH BÁO! Cường quốc sẽ phát động Chiến tranh Trừng phạt!", -50)


def get_monthly_infamy_decay(country):
    """Tốc độ giảm Tai tiếng hàng tháng (nhanh hơn khi hòa bình & học thức/ngoại giao cao)."""
    base = 0.55 if not getattr(country, "at_war_with", None) else 0.25
    lit_bonus = getattr(country, "literacy", 0.2) * 0.20
    return round(base + lit_bonus, 2)


def add_infamy(country, amount, reason="", game_state=None):
    """Cộng/trừ điểm Danh tiếng Xấu và ghi nhật ký để hiển thị trên Tooltip HUD."""
    if country is None:
        return 0.0
    cur = ensure_infamy_attr(country)
    new_val = max(0.0, min(150.0, round(cur + float(amount), 1)))
    country.infamy = new_val
    if reason and abs(amount) >= 0.5:
        d_str = game_state.current_date.short if (game_state and hasattr(game_state, "current_date")) else ""
        prefix = f"[{d_str}] " if d_str else ""
        country.infamy_log.insert(0, f"{prefix}{reason} ({amount:+.1f})")
        country.infamy_log = country.infamy_log[:8]
    return new_val


def handle_post_war_infamy_reset(game_state, victor_tag=None, loser_tag=None, is_white_peace=False, war_info=None, involved_tags=None):
    """Sau khi kết thúc chiến tranh (đặc biệt là Chiến tranh Trừng phạt khi Tai tiếng >= 100),
    giảm mạnh (-100) hoặc reset về 0 điểm Tai tiếng + cấp thời gian ân hạn để tránh bị Liên minh Trừng phạt đánh liên hoàn!
    """
    if game_state is None:
        return
    is_containment = False
    if isinstance(war_info, dict):
        if war_info.get("war_goal_a") == "cut_down_to_size" or war_info.get("war_goal_b") == "cut_down_to_size":
            is_containment = True

    tags_to_check = set()
    if victor_tag:
        tags_to_check.add(victor_tag)
    if loser_tag:
        tags_to_check.add(loser_tag)
    if involved_tags:
        tags_to_check.update(involved_tags)

    for tag in tags_to_check:
        c = game_state.countries.get(tag)
        if not c:
            continue
        cur_inf = ensure_infamy_attr(c)
        if cur_inf < 95.0 and not is_containment:
            continue

        if is_containment:
            if tag == loser_tag or is_white_peace:
                # Chấp nhận hòa bình / thua chiến tranh Trừng phạt -> Xóa sạch Tai tiếng về 0!
                drop = cur_inf
                c.infamy = 0.0
                reason = "Kết thúc Chiến tranh Trừng phạt (Reset về 0)"
            else:
                # Đánh bại Liên minh Trừng phạt -> Giảm ngay 100 điểm Tai tiếng (tối đa còn 35) để không bị đánh liên tiếp!
                new_inf = min(35.0, max(0.0, round(cur_inf - 100.0, 1)))
                drop = round(cur_inf - new_inf, 1)
                c.infamy = new_inf
                reason = "Đẩy lùi Chiến tranh Trừng phạt (-100)"
        else:
            # Chiến tranh lớn kết thúc khi đang ở ngưỡng Pariah (>=100) -> Xả bớt 100 điểm (giữ lại tối đa 40)
            new_inf = min(40.0, max(0.0, round(cur_inf - 100.0, 1)))
            drop = round(cur_inf - new_inf, 1)
            c.infamy = new_inf
            reason = "Xả Tai tiếng sau đại chiến"

        if drop > 0.5:
            d_str = game_state.current_date.short if hasattr(game_state, "current_date") else ""
            prefix = f"[{d_str}] " if d_str else ""
            c.infamy_log.insert(0, f"{prefix}{reason} (-{drop:.1f})")
            c.infamy_log = c.infamy_log[:8]

        if tag == getattr(game_state, "player_tag", None):
            # Thời gian ân hạn 28 tháng (~2.3 năm) sau khi xử lý xong Pariah
            game_state._pariah_war_cooldown = max(getattr(game_state, "_pariah_war_cooldown", 0), 28)


def monthly_infamy_tick(game_state):
    """Cập nhật giảm Tai tiếng hàng tháng, phạt quan hệ ngoại giao & Chiến tranh Trừng phạt khi >= 100."""
    from engine.country_names import get_country_display_name

    for tag, c in list(game_state.countries.items()):
        if getattr(c, "is_colonizable", False):
            continue
        inf = ensure_infamy_attr(c)
        if inf <= 0.0:
            continue

        # 1. Tự động giảm Tai tiếng theo thời gian
        decay = get_monthly_infamy_decay(c)
        c.infamy = max(0.0, round(inf - decay, 2))
        inf = c.infamy

        # 2. Phạt quan hệ quốc tế nếu >= 25 (chỉ áp dụng mạnh cho người chơi & cường quốc)
        if tag == game_state.player_tag and inf >= 25.0:
            rel_drop = 3 if inf >= 100.0 else (2 if inf >= 50.0 else 1)
            subjs = getattr(c, "subjects", set())
            if rel_drop > 0 and (inf >= 50.0 or random.random() < 0.45):
                for other_t in list(c.relations.keys()):
                    if other_t in subjs or other_t == tag:
                        continue
                    c.relations[other_t] = max(-100, c.relations[other_t] - rel_drop)
                    oc = game_state.countries.get(other_t)
                    if oc:
                        oc.relations[tag] = c.relations[other_t]

    # 3. Nếu người chơi là Kẻ bị ruồng bỏ (Pariah >= 100): Cường quốc có thể phát động "Cut Down to Size"!
    p = game_state.player_country
    if not p:
        return
    p_inf = ensure_infamy_attr(p)
    cd = getattr(game_state, "_pariah_war_cooldown", 0)
    if cd > 0:
        game_state._pariah_war_cooldown = cd - 1
        return

    if p_inf >= 100.0 and random.random() < 0.14:
        # Tìm 1 Cường quốc mạnh nhất chưa chiến tranh và không phải chư hầu / đồng minh của người chơi
        candidates = []
        for ot, oc in game_state.countries.items():
            if ot == p.tag or getattr(oc, "is_colonizable", False):
                continue
            if ot in getattr(p, "subjects", set()) or ot in getattr(p, "at_war_with", set()):
                continue
            if oc.prestige >= 45 or oc.army_size >= 25000:
                candidates.append((oc.prestige + oc.gdp * 0.1, ot, oc))
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            _, gp_tag, gp_c = random.choice(candidates[:min(4, len(candidates))])
            # Tuyên chiến Trừng phạt (Cut Down to Size)!
            p.allies.discard(gp_tag)
            gp_c.allies.discard(p.tag)
            p.at_war_with.add(gp_tag)
            gp_c.at_war_with.add(p.tag)
            p.relations[gp_tag] = -100
            gp_c.relations[p.tag] = -100
            pair = tuple(sorted((p.tag, gp_tag)))
            if pair not in game_state.active_wars:
                al_gp = {t for t in (getattr(gp_c, "allies", set()) | getattr(gp_c, "subjects", set())) if t in game_state.countries and t not in pair}
                al_p = {t for t in getattr(p, "subjects", set()) if t in game_state.countries and t not in pair and t not in al_gp}
                game_state.active_wars[pair] = {
                    "score": 0.0, "battles_count": 0,
                    "allies_a": al_p if pair[0] == p.tag else al_gp,
                    "allies_b": al_gp if pair[0] == p.tag else al_p,
                    "dead_a": 0, "dead_b": 0, "battles": [],
                    "war_support_a": 100.0, "war_support_b": 100.0, "front_progress": 0.0,
                    "stance_a": "advance", "stance_b": "advance",
                    "mobilized_a": False, "mobilized_b": False,
                    "war_goal_a": "cut_down_to_size", "war_goal_b": "cut_down_to_size",
                    "occupied_by_a": [], "occupied_by_b": [],
                }
            game_state._pariah_war_cooldown = 18
            game_state.needs_map_update = True
            gp_name = get_country_display_name(gp_tag, gp_tag)
            game_state.event_queue.append({
                "title": f"LIÊN MINH TRỪNG PHẠT TỪ {gp_name.upper()}!",
                "desc": (
                    f"Điểm Danh tiếng Xấu (Infamy) của bạn đã vượt ngưỡng 100 ({p_inf:.1f} - Kẻ bị ruồng bỏ)!\n\n"
                    f"Cường quốc {gp_name} coi sự bành trướng của bạn là mối đe dọa cho trật tự thế giới và vừa phát động "
                    f"Chiến tranh Trừng phạt (Cut Down to Size) chống lại bạn!"
                ),
                "type": "simple",
                "effect_text": "Chiến tranh Trừng phạt bùng nổ!",
            })
