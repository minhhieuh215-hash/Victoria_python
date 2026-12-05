"""
engine/armies_map.py
Hệ thống Quân đoàn trên Bản đồ & Chiến đấu Chiến thuật kiểu HOI4 / AoH3 (Bước 3):
- Mỗi quốc gia có các Quân đoàn (Field Armies) đóng trực tiếp tại các Bang trên bản đồ.
- Hỗ trợ điều quân bằng chuột (Click chọn quân đoàn -> Click phải vào Bang đích để di chuyển theo đường ngắn nhất).
- Hỗ trợ Vẽ Mũi tên Hành quân, Bong bóng Giao tranh (Battle Bubble), Chiếm đóng Bang thực địa,
  Thưởng Địa hình / Pháo đài / Bao vây đa hướng (Flank), và AI tự động điều quân tấn công / phòng thủ!
"""
from collections import deque
import math


def ensure_state_graph_and_centers(game_state, original_map=None, u32_map=None, color_to_province=None):
    """Tính & cache tọa độ tâm từng Bang (state_centers) + đồ thị Bang liền kề (state_adj) 1 lần duy nhất."""
    if getattr(game_state, "_state_centers", None) and getattr(game_state, "_state_adj", None):
        return game_state._state_centers, game_state._state_adj

    centers = {}
    adj = {sn: set() for sn in game_state.states}

    # 1. Map province_id -> state_name & color -> state_name
    prov_to_state = {}
    color_to_state = {}
    for sn, st in game_state.states.items():
        for p in getattr(st, "provinces", []):
            prov_to_state[p.id] = sn
            if getattr(p, "color", None) is not None:
                color_to_state[p.color] = sn

    # 2. Xây đồ thị liền kề giữa các Bang từ neighbors của từng tỉnh
    for sn, st in game_state.states.items():
        for p in getattr(st, "provinces", []):
            if getattr(p, "is_sea", False) or getattr(p, "is_lake", False):
                continue
            for nb_id in getattr(p, "neighbors", []):
                nb_sn = prov_to_state.get(nb_id)
                if nb_sn and nb_sn != sn:
                    adj[sn].add(nb_sn)

    # 3. Tính tâm từng Bang từ u32_map hoặc original_map (lấy mẫu step=6 cho cực nhanh <80ms)
    if u32_map is None and original_map is not None:
        import pygame
        import numpy as np
        arr = pygame.surfarray.array3d(original_map).transpose(1, 0, 2)
        u32_map = (
            (arr[:, :, 0].astype(np.uint32) << np.uint32(16))
            | (arr[:, :, 1].astype(np.uint32) << np.uint32(8))
            | arr[:, :, 2].astype(np.uint32)
        )

    if u32_map is not None:
        import numpy as np
        step = 6
        sub = u32_map[::step, ::step]
        h_s, w_s = sub.shape
        col_key_to_idx = {}
        state_names = list(game_state.states.keys())
        sn_to_idx = {sn: i + 1 for i, sn in enumerate(state_names)}
        lut = np.zeros(16777216, dtype=np.int32)
        for rgb, sn in color_to_state.items():
            k = rgb[0] * 65536 + rgb[1] * 256 + rgb[2]
            lut[k] = sn_to_idx[sn]

        idx_grid = lut[sub]
        ys, xs = np.nonzero(idx_grid > 0)
        vals = idx_grid[ys, xs]
        if len(vals) > 0:
            max_i = len(state_names) + 1
            counts = np.bincount(vals, minlength=max_i)
            sum_x = np.bincount(vals, weights=xs * step, minlength=max_i)
            sum_y = np.bincount(vals, weights=ys * step, minlength=max_i)
            for i, sn in enumerate(state_names, start=1):
                if counts[i] > 0:
                    centers[sn] = (int(sum_x[i] / counts[i]), int(sum_y[i] / counts[i]))

    # Fallback nếu bang nào quá nhỏ không trúng mẫu step=6
    for sn, st in game_state.states.items():
        if sn not in centers:
            # Dùng trung bình các bang lân cận nếu có
            nb_pts = [centers[nb] for nb in adj.get(sn, ()) if nb in centers]
            if nb_pts:
                centers[sn] = (
                    int(sum(p[0] for p in nb_pts) / len(nb_pts)),
                    int(sum(p[1] for p in nb_pts) / len(nb_pts)),
                )

    game_state._state_centers = centers
    game_state._state_adj = adj
    return centers, adj


def ensure_armies_attrs(game_state):
    """Đảm bảo game_state có cấu trúc quân đoàn trên bản đồ (tương thích file save cũ)."""
    if not hasattr(game_state, "field_armies") or not isinstance(game_state.field_armies, dict):
        game_state.field_armies = {}  # { tag: [army_dict, ...] }
    if not hasattr(game_state, "active_map_battles") or not isinstance(game_state.active_map_battles, list):
        game_state.active_map_battles = []
    if not hasattr(game_state, "last_battle_reports") or not isinstance(game_state.last_battle_reports, list):
        game_state.last_battle_reports = []


def _desired_corps_count(country):
    total_men = max(0, int(getattr(country, "army_size", 0)))
    if total_men <= 0:
        return 0
    n_st = len(getattr(country, "states", {}) or {})
    by_states = 1 if n_st <= 3 else (2 if n_st <= 11 else (3 if n_st <= 26 else 4))
    # Không bao giờ tách < 4,000 quân thành 4 quân đoàn nhỏ gây hiển thị sai 4x1k!
    by_men = max(1, total_men // 1000)
    return min(by_states, by_men)


def _pick_strategic_home_states(country, game_state, count):
    """Chọn vị trí đóng quân ban đầu: ưu tiên bang biên giới / bang đông dân nhất."""
    owned = [s for s in getattr(country, "states", {}).values() if s.owner == country.tag]
    if not owned:
        return []
    adj = getattr(game_state, "_state_adj", {}) or {}
    # Ưu tiên bang giáp nước khác (biên giới) + dân số cao
    def _score_st(st):
        nbs = adj.get(st.name, ())
        is_border = any(
            game_state.states[nb].owner not in (None, country.tag)
            for nb in nbs if nb in game_state.states
        )
        return (1 if is_border else 0, float(getattr(st, "population", 0.1)))

    owned.sort(key=_score_st, reverse=True)
    picks = [s.name for s in owned[:count]]
    while len(picks) < count:
        picks.append(owned[0].name)
    return picks


def sync_country_armies(country, game_state):
    """Đồng bộ danh sách Quân đoàn trên bản đồ của `country` khớp đúng với `country.army_size`."""
    ensure_armies_attrs(game_state)
    tag = country.tag
    if getattr(country, "is_colonizable", False) or not getattr(country, "states", None):
        game_state.field_armies.pop(tag, None)
        return []

    corps = game_state.field_armies.get(tag, [])
    owned_names = [s.name for s in country.states.values() if s.owner == tag]
    if not owned_names:
        game_state.field_armies.pop(tag, None)
        return []

    want_n = _desired_corps_count(country)
    total_men = max(0, int(getattr(country, "army_size", 0)))

    if total_men <= 0 or want_n <= 0:
        game_state.field_armies[tag] = []
        return []

    # Khởi tạo lần đầu hoặc điều chỉnh lại số quân đoàn khi quân số thay đổi mạnh
    if not corps or len(corps) != want_n:
        home_picks = _pick_strategic_home_states(country, game_state, want_n)
        base_m = total_men // max(1, len(home_picks))
        rem_m = total_men - base_m * len(home_picks)
        corps = []
        for idx, st_n in enumerate(home_picks):
            corps.append({
                "id": f"{tag}_C{idx + 1}",
                "owner": tag,
                "name": f"Quân đoàn {idx + 1}",
                "state": st_n,
                "path": [],
                "men": base_m + (rem_m if idx == 0 else 0),
                "org": 100.0,
                "morale": 100.0,
                "in_battle": False,
            })
        game_state.field_armies[tag] = corps
        return corps

    # Đảm bảo vị trí đóng quân hợp lệ (nếu bang bị mất thì dời về bang nhà còn lại)
    allowed_states = set(owned_names)
    for w_tag in getattr(country, "at_war_with", set()):
        w_c = game_state.countries.get(w_tag)
        if w_c:
            allowed_states |= set(getattr(w_c, "states", {}).keys())
    for a in corps:
        if a["state"] not in allowed_states:
            a["state"] = owned_names[0]
            a["path"] = []

    # Cân bằng lại quân số theo country.army_size hiện tại
    cur_sum = sum(max(0, int(a["men"])) for a in corps)
    if cur_sum <= 0:
        per = total_men // len(corps)
        for i, a in enumerate(corps):
            a["men"] = per + (total_men - per * len(corps) if i == 0 else 0)
    elif cur_sum != total_men:
        ratio = total_men / float(cur_sum)
        acc = 0
        for i, a in enumerate(corps):
            if i == len(corps) - 1:
                a["men"] = max(0, total_men - acc)
            else:
                nm = max(0, int(round(a["men"] * ratio)))
                a["men"] = nm
                acc += nm

    return corps


def can_army_enter_state(country, state_name, game_state):
    """Kiểm tra quân đoàn của `country` có được phép tiến vào `state_name` không."""
    st = game_state.states.get(state_name)
    if not st:
        return False
    own = st.owner
    if own == country.tag:
        return True
    if own in getattr(country, "allies", set()) or own in getattr(country, "subjects", set()):
        return True
    if own in getattr(country, "at_war_with", set()):
        return True
    # Nếu mình là chư hầu, cho phép đi qua đất Mẫu quốc
    if own and country.tag in getattr(game_state.countries.get(own), "subjects", set()):
        return True
    return False


def find_army_path(country, start_state, dest_state, game_state):
    """Tìm đường đi ngắn nhất từ `start_state` tới `dest_state` (hỗ trợ cả đổ bộ biển giữa các cảng khi đánh hải đảo)."""
    if start_state == dest_state:
        return []
    if not can_army_enter_state(country, dest_state, game_state):
        return []

    adj = getattr(game_state, "_state_adj", {}) or {}
    q = deque([(start_state, [start_state])])
    visited = {start_state}
    while q:
        cur, path = q.popleft()
        for nb in adj.get(cur, ()):
            if nb in visited:
                continue
            if not can_army_enter_state(country, nb, game_state):
                continue
            new_path = path + [nb]
            if nb == dest_state:
                return new_path[1:]
            visited.add(nb)
            q.append((nb, new_path))

    # Fallback Đổ bộ Hải quân (nếu 2 bang cách biển, vd Anh/Nhật/Hà Lan/Mỹ)
    st_start = game_state.states.get(start_state)
    st_dest = game_state.states.get(dest_state)
    if st_start and st_dest:
        return [dest_state]
    return []


def order_army_move(country, army_id, dest_state, game_state):
    """Ra lệnh cho quân đoàn di chuyển tới `dest_state` (Click chọn quân đoàn -> Click phải lên bang đích)."""
    ensure_armies_attrs(game_state)
    corps = game_state.field_armies.get(country.tag, [])
    army = next((a for a in corps if a["id"] == army_id), None)
    if not army:
        return False, "Không tìm thấy quân đoàn."
    path = find_army_path(country, army["state"], dest_state, game_state)
    if not path:
        return False, "Không có đường hành quân hợp lệ tới bang này (cần biên giới thông hoặc đang chiến tranh)!"
    army["path"] = path
    return True, f"{army['name']} đang hành quân tới {dest_state} ({len(path)} chặng)"


def _get_occupied_set_for_war(war_info, tag, pair):
    return war_info["occupied_by_a"] if pair[0] == tag else war_info["occupied_by_b"]


def _is_state_occupied_by_enemy(st_name, owner_tag, war_info, pair):
    if pair[0] == owner_tag:
        return st_name in war_info.get("occupied_by_b", [])
    if pair[1] == owner_tag:
        return st_name in war_info.get("occupied_by_a", [])
    return False


def _ai_command_armies_for_war(country, game_state):
    """AI tự động điều quân đoàn trên bản đồ tiến công bang địch hoặc bảo vệ biên giới."""
    corps = sync_country_armies(country, game_state)
    if not corps:
        return
    enemies = list(getattr(country, "at_war_with", set()) or set())
    if not enemies:
        # Thời bình: thu hồi quân đoàn đang nằm ở đất nước ngoài về đất nhà
        owned = [s.name for s in country.states.values() if s.owner == country.tag]
        for a in corps:
            if owned and a["state"] not in country.states and not a.get("path"):
                a["path"] = find_army_path(country, a["state"], owned[0], game_state)
        return

    # Tìm danh sách bang mục tiêu của kẻ địch (ưu tiên bang giáp biên giới trước)
    adj = getattr(game_state, "_state_adj", {}) or {}
    enemy_states = []
    for e_tag in enemies:
        e_c = game_state.countries.get(e_tag)
        if not e_c:
            continue
        for sn in getattr(e_c, "states", {}):
            is_front = any(
                nb in country.states for nb in adj.get(sn, ())
            )
            enemy_states.append((0 if is_front else 1, sn))
    if not enemy_states:
        return
    enemy_states.sort(key=lambda x: x[0])

    # Phân công 2/3 quân đoàn đi tiến công, giữ lại quân đoàn cuối bảo vệ hậu phương nếu có >=3 quân đoàn
    for idx, a in enumerate(corps):
        if a.get("in_battle") or a.get("path"):
            continue
        if len(corps) >= 3 and idx == len(corps) - 1:
            continue
        target_sn = enemy_states[idx % len(enemy_states)][1]
        if a["state"] != target_sn:
            a["path"] = find_army_path(country, a["state"], target_sn, game_state)


def resolve_map_battles_and_movement_tick(game_state):
    """Cập nhật di chuyển quân đoàn & giao tranh chiến thuật trên bản đồ mỗi tháng (thay thế trừ điểm mù cũ)."""
    from engine.army_system import calculate_formation_stats, ensure_army_composition
    from engine.country_names import get_country_display_name

    ensure_armies_attrs(game_state)
    game_state.active_map_battles = []

    # 1. Đồng bộ quân đoàn toàn thế giới & AI ra lệnh hành quân
    for tag, country in list(game_state.countries.items()):
        if getattr(country, "is_colonizable", False):
            continue
        corps = sync_country_armies(country, game_state)
        # Hồi tổ chức & sĩ khí khi không giao tranh
        for a in corps:
            a["in_battle"] = False
            if not a.get("in_battle"):
                a["org"] = min(100.0, a.get("org", 100.0) + 14.0)
                a["morale"] = min(100.0, a.get("morale", 100.0) + 12.0)
        if tag != game_state.player_tag or getattr(country, "auto_deploy_armies", False):
            _ai_command_armies_for_war(country, game_state)

    # 2. Di chuyển quân đoàn dọc theo đường dẫn (`path`)
    for tag, corps in list(game_state.field_armies.items()):
        country = game_state.countries.get(tag)
        if not country:
            continue
        comp = ensure_army_composition(country)
        has_rail = any(
            b.type == "railway"
            for st in getattr(country, "states", {}).values()
            for b in getattr(st, "buildings", [])
        )
        steps_per_turn = 2 if ("forced_march" in comp.get("mobilization", []) or has_rail) else 1

        for a in corps:
            if not a.get("path") or a["men"] <= 0:
                continue
            for _ in range(steps_per_turn):
                if not a["path"]:
                    break
                nxt = a["path"][0]
                if can_army_enter_state(country, nxt, game_state):
                    a["state"] = nxt
                    a["path"].pop(0)
                    # Nếu đụng quân địch tại bang vừa bước vào -> dừng lại để giao tranh!
                    st_obj = game_state.states.get(nxt)
                    if st_obj and st_obj.owner in getattr(country, "at_war_with", set()):
                        break
                else:
                    a["path"] = []
                    break

    # 3. Nhóm các quân đoàn theo từng Bang để phát hiện Giao tranh & Chiếm đóng
    state_garrisons = {}  # { state_name: [army_dict, ...] }
    for tag, corps in game_state.field_armies.items():
        for a in corps:
            if a["men"] > 0:
                state_garrisons.setdefault(a["state"], []).append(a)

    adj = getattr(game_state, "_state_adj", {}) or {}

    for pair, war_info in list(getattr(game_state, "active_wars", {}).items()):
        tag_a, tag_b = pair
        c_a = game_state.countries.get(tag_a)
        c_b = game_state.countries.get(tag_b)
        if not c_a or not c_b:
            continue

        fstats_a = calculate_formation_stats(c_a, stance=war_info.get("stance_a", "advance"), mobilized=war_info.get("mobilized_a", False))
        fstats_b = calculate_formation_stats(c_b, stance=war_info.get("stance_b", "advance"), mobilized=war_info.get("mobilized_b", False))
        side_a_tags = {tag_a} | set(war_info.get("allies_a", set()))
        side_b_tags = {tag_b} | set(war_info.get("allies_b", set()))

        # Quét mọi bang có quân của phe A hoặc phe B đang đứng trên đất đối phương hoặc giao tranh
        relevant_states = set()
        for sn, armies_here in state_garrisons.items():
            owners_here = {a["owner"] for a in armies_here}
            if (owners_here & side_a_tags) and (owners_here & side_b_tags):
                relevant_states.add(sn)
            elif sn in getattr(c_b, "states", {}) and (owners_here & side_a_tags):
                relevant_states.add(sn)
            elif sn in getattr(c_a, "states", {}) and (owners_here & side_b_tags):
                relevant_states.add(sn)

        for sn in list(relevant_states):
            st_obj = game_state.states.get(sn)
            if not st_obj:
                continue
            armies_here = state_garrisons.get(sn, [])
            a_armies = [x for x in armies_here if x["owner"] in side_a_tags and x["men"] > 0]
            b_armies = [x for x in armies_here if x["owner"] in side_b_tags and x["men"] > 0]

            # Trường hợp 1: Quân ta bước vào bang không có quân địch phòng thủ -> Chiếm đóng tức thì!
            if a_armies and not b_armies and st_obj.owner in side_b_tags:
                if sn not in war_info["occupied_by_a"]:
                    war_info["occupied_by_a"].append(sn)
                    war_info["score"] = min(100.0, war_info["score"] + 12.0)
                    war_info["war_support_b"] = max(-100.0, war_info["war_support_b"] - 14.0)
                    if sn in war_info["occupied_by_b"]:
                        war_info["occupied_by_b"].remove(sn)
                continue
            if b_armies and not a_armies and st_obj.owner in side_a_tags:
                if sn not in war_info["occupied_by_b"]:
                    war_info["occupied_by_b"].append(sn)
                    war_info["score"] = max(-100.0, war_info["score"] - 12.0)
                    war_info["war_support_a"] = max(-100.0, war_info["war_support_a"] - 14.0)
                    if sn in war_info["occupied_by_a"]:
                        war_info["occupied_by_a"].remove(sn)
                continue

            # Trường hợp 2: Có cả 2 phe cùng trong 1 bang -> GIAO TRANH CHIẾN THUẬT HOI4/AoH3!
            if not (a_armies and b_armies):
                continue

            for x in a_armies + b_armies:
                x["in_battle"] = True

            men_a = sum(x["men"] for x in a_armies)
            men_b = sum(x["men"] for x in b_armies)
            avg_org_a = sum(x.get("org", 100.0) for x in a_armies) / len(a_armies)
            avg_org_b = sum(x.get("org", 100.0) for x in b_armies) / len(b_armies)

            # Thưởng phòng ngự từ Pháo đài (Fort) & Chủ quyền bang
            fort_lvl = sum(b.level for b in getattr(st_obj, "buildings", []) if b.type == "fort")
            def_mult_a = (1.15 + 0.16 * fort_lvl) if st_obj.owner in side_a_tags else 1.0
            def_mult_b = (1.15 + 0.16 * fort_lvl) if st_obj.owner in side_b_tags else 1.0

            # Thưởng Bao vây / Đánh tạt sườn nếu phe tấn công kiểm soát >=2 bang liền kề
            flank_a = 1.22 if sum(1 for nb in adj.get(sn, ()) if nb in game_state.states and game_state.states[nb].owner in side_a_tags) >= 2 else 1.0
            flank_b = 1.22 if sum(1 for nb in adj.get(sn, ()) if nb in game_state.states and game_state.states[nb].owner in side_b_tags) >= 2 else 1.0

            pwr_a = (men_a / 1000.0) * max(1.0, fstats_a["offense"] if st_obj.owner in side_b_tags else fstats_a["defense"]) * (0.45 + 0.55 * (avg_org_a / 100.0)) * def_mult_a * flank_a
            pwr_b = (men_b / 1000.0) * max(1.0, fstats_b["offense"] if st_obj.owner in side_a_tags else fstats_b["defense"]) * (0.45 + 0.55 * (avg_org_b / 100.0)) * def_mult_b * flank_b

            a_wins_tick = (pwr_a >= pwr_b)
            win_p = max(pwr_a, pwr_b, 1.0)
            lose_p = max(1.0, min(pwr_a, pwr_b))
            ratio = min(3.5, win_p / lose_p)

            # Thương vong tỷ lệ thực tế & tụt Tổ chức (Organization)
            loss_a = int(min(men_a, men_a * (0.04 if a_wins_tick else 0.12 * min(2.0, ratio))))
            loss_b = int(min(men_b, men_b * (0.12 * min(2.0, ratio) if a_wins_tick else 0.04)))

            def _apply_casualties(armies_list, total_loss, org_drop):
                tot = max(1, sum(x["men"] for x in armies_list))
                for x in armies_list:
                    share_l = int(round(total_loss * (x["men"] / float(tot))))
                    x["men"] = max(0, x["men"] - share_l)
                    x["org"] = max(5.0, x.get("org", 100.0) - org_drop)

            _apply_casualties(a_armies, loss_a, 8.0 if a_wins_tick else 26.0 * min(1.8, ratio))
            _apply_casualties(b_armies, loss_b, 26.0 * min(1.8, ratio) if a_wins_tick else 8.0)

            # Cập nhật quân số tổng của quốc gia từ tổn thất mặt trận
            c_a.army_size = max(0, sum(x["men"] for x in game_state.field_armies.get(tag_a, [])))
            c_b.army_size = max(0, sum(x["men"] for x in game_state.field_armies.get(tag_b, [])))

            war_info["dead_a"] += loss_a
            war_info["dead_b"] += loss_b
            war_info["battles_count"] += 1

            st_disp = st_obj.display_name if not callable(getattr(st_obj, "display_name", None)) else st_obj.display_name()
            win_tag = tag_a if a_wins_tick else tag_b
            lose_tag = tag_b if a_wins_tick else tag_a
            win_pct = int(round(100.0 * pwr_a / max(1.0, pwr_a + pwr_b)))

            game_state.active_map_battles.append({
                "state": sn,
                "state_name": st_disp,
                "tag_a": tag_a,
                "tag_b": tag_b,
                "men_a": men_a,
                "men_b": men_b,
                "win_pct_a": win_pct,
                "winner": win_tag,
            })

            # Lưu Báo cáo sau trận (Battle Report) cho Người chơi để giải thích rõ lý do thắng/thua
            p_tag_br = getattr(game_state, "player_tag", None)
            if p_tag_br and (p_tag_br in side_a_tags or p_tag_br in side_b_tags):
                p_is_a = (p_tag_br in side_a_tags)
                my_won = (p_is_a and a_wins_tick) or ((not p_is_a) and (not a_wins_tick))
                reasons = []
                if fort_lvl > 0:
                    side_f = "Phe ta" if ((st_obj.owner in side_a_tags) == p_is_a) else "Phe địch"
                    reasons.append(f"{side_f} có Pháo đài cấp {fort_lvl} (+{int(16 * fort_lvl)}% Thủ)")
                if (flank_a > 1.0 and p_is_a) or (flank_b > 1.0 and not p_is_a):
                    reasons.append("Ta bao vây đa hướng (+22% Lực chiến)")
                elif (flank_b > 1.0 and p_is_a) or (flank_a > 1.0 and not p_is_a):
                    reasons.append("Địch đánh tạt sườn đa hướng (+22% Lực chiến)")
                my_org_v = avg_org_a if p_is_a else avg_org_b
                en_org_v = avg_org_b if p_is_a else avg_org_a
                reasons.append(f"Tổ chức: Ta {int(my_org_v)}% vs Địch {int(en_org_v)}%")
                my_men_v = men_a if p_is_a else men_b
                en_men_v = men_b if p_is_a else men_a
                my_loss_v = loss_a if p_is_a else loss_b
                en_loss_v = loss_b if p_is_a else loss_a
                en_tag_v = tag_b if p_is_a else tag_a

                rep_entry = {
                    "state_name": st_disp,
                    "enemy_tag": en_tag_v,
                    "enemy_name": get_country_display_name(en_tag_v, en_tag_v),
                    "won": my_won,
                    "my_men": my_men_v,
                    "en_men": en_men_v,
                    "my_loss": my_loss_v,
                    "en_loss": en_loss_v,
                    "win_pct": win_pct if p_is_a else (100 - win_pct),
                    "reasons": reasons,
                }
                game_state.last_battle_reports.insert(0, rep_entry)
                game_state.last_battle_reports = game_state.last_battle_reports[:10]
                import sys
                _ui_b = sys.modules.get("game_ui")
                if _ui_b and hasattr(_ui_b, "push_toast"):
                    _ui_b.push_toast(
                        f"{'Thắng' if my_won else 'Thua'} Trận {st_disp}",
                        f"Tổn thất: -{my_loss_v:,} | Địch -{en_loss_v:,} (Click xem chi tiết)",
                        color=(110, 225, 145) if my_won else (240, 110, 100),
                        action="battle_report",
                    )

            # Nếu phe thua cạn Tổ chức (org <= 20) -> Rút lui & phe thắng chiếm bang!
            losers = b_armies if a_wins_tick else a_armies
            loser_org = sum(x["org"] for x in losers) / max(1, len(losers))
            if loser_org <= 22.0:
                for lx in losers:
                    lc = game_state.countries.get(lx["owner"])
                    if lc:
                        retreat_cands = [
                            nb for nb in adj.get(sn, ())
                            if nb in game_state.states and game_state.states[nb].owner == lx["owner"]
                        ]
                        if not retreat_cands:
                            retreat_cands = [s_own.name for s_own in getattr(lc, "states", {}).values() if s_own.name != sn]
                        if retreat_cands:
                            lx["state"] = retreat_cands[0]
                            lx["path"] = []
                            lx["org"] = 35.0
                if a_wins_tick and st_obj.owner in side_b_tags and sn not in war_info["occupied_by_a"]:
                    war_info["occupied_by_a"].append(sn)
                    war_info["score"] = min(100.0, war_info["score"] + 16.0)
                    war_info["war_support_b"] = max(-100.0, war_info["war_support_b"] - 16.0)
                elif not a_wins_tick and st_obj.owner in side_a_tags and sn not in war_info["occupied_by_b"]:
                    war_info["occupied_by_b"].append(sn)
                    war_info["score"] = max(-100.0, war_info["score"] - 16.0)
                    war_info["war_support_a"] = max(-100.0, war_info["war_support_a"] - 16.0)

            war_info["battles"].append({
                "name": f"Trận {st_disp}",
                "winner": win_tag,
                "winner_c": loss_a if a_wins_tick else loss_b,
                "loser": lose_tag,
                "loser_c": loss_b if a_wins_tick else loss_a,
                "score_change": 8 if a_wins_tick else -8,
                "new_score": war_info["score"],
                "occupied": st_disp if loser_org <= 22.0 else None,
            })

        # Kiểm tra đầu hàng từ chiến trường bản đồ
        b_surrenders = (war_info["war_support_b"] <= -100.0 or war_info["score"] >= 100.0 or c_b.army_size <= 0)
        a_surrenders = (war_info["war_support_a"] <= -100.0 or war_info["score"] <= -100.0 or c_a.army_size <= 0)
        if b_surrenders or a_surrenders:
            vic_t = tag_a if b_surrenders else tag_b
            def_t = tag_b if b_surrenders else tag_a
            game_state.resolve_war_peace(vic_t, def_t, pair)
