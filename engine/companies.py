"""
engine/companies.py
He thong Cong ty Tu nhan / Tu dong Xay dung (Private Construction & Companies) kieu Victoria 3.
Giup nguoi choi co nhieu tinh/bang de dang phat trien cong trinh con thieu dua tren ngan sach du tru.
"""
from engine.law_effects import AOH3_BUILDINGS

COMPANY_DEFS = [
    {
        "id": "agro_mining",
        "name": "Tổng công ty Nông lâm & Khai khoáng",
        "desc": "Tự xây trang trại, đồn điền, trại gỗ và mỏ than/sắt ở các bang còn thiếu.",
        "color": (105, 195, 115),
        "btypes": ["rye_farm", "livestock_ranches", "cotton_plantation", "logging_camp", "coal_mine", "iron_mine"],
    },
    {
        "id": "heavy_industry",
        "name": "Tập đoàn Công nghiệp & Hạ tầng",
        "desc": "Tự xây nhà máy dệt, thực phẩm, luyện thép, hóa chất, nhà máy điện & đường sắt.",
        "color": (215, 145, 75),
        "btypes": ["food_industry", "textile_mill", "steel_mill", "chemical_plant", "power_plant", "railway"],
    },
    {
        "id": "commerce_finance",
        "name": "Liên hiệp Thương mại & Tài chính",
        "desc": "Tự xây chợ thương mại, ngân hàng, cảng biển và cơ quan hành chính tăng thuế & GDP.",
        "color": (225, 195, 80),
        "btypes": ["local_market", "bank", "port", "admin_office"],
    },
    {
        "id": "defense_civic",
        "name": "Tổ hợp Quốc phòng & Tri thức",
        "desc": "Tự xây trường học, bệnh viện, đại học, doanh trại và pháo đài phòng thủ.",
        "color": (110, 175, 225),
        "btypes": ["school", "hospital", "university", "barracks", "fort"],
    },
]

_BUILDING_BY_TYPE = {b["btype"]: b for b in AOH3_BUILDINGS}


def ensure_company_config(country):
    """Khởi tạo cấu hình Tự xây dựng / Công ty tư nhân cho Country."""
    if not hasattr(country, "auto_build_enabled"):
        country.auto_build_enabled = False
    if not hasattr(country, "auto_build_reserve"):
        country.auto_build_reserve = 300   # Luôn giữ tối thiểu £300 trong ngân khố
    if not hasattr(country, "auto_build_max_per_turn"):
        country.auto_build_max_per_turn = 2
    if not hasattr(country, "auto_build_companies") or not isinstance(country.auto_build_companies, dict):
        country.auto_build_companies = {c["id"]: True for c in COMPANY_DEFS}
    if not hasattr(country, "auto_build_log") or not isinstance(country.auto_build_log, list):
        country.auto_build_log = []


def apply_building_instant_effects(country, btype):
    """Áp dụng hiệu ứng tức thì khi hoàn thành xây 1 công trình (dùng chung cho thủ công & công ty tự xây)."""
    if btype == "barracks":
        country.army_size += 3000
    elif btype == "military_academy":
        country.army_size += 4000
        country.prestige += 5
    elif btype == "supply_depot":
        country.army_size += 1500
    elif btype == "arms_industry":
        country.army_size += 2000
    elif btype == "school":
        country.literacy = min(1.0, country.literacy + 0.008)
    elif btype == "university":
        country.literacy = min(1.0, country.literacy + 0.015)
    elif btype in ("bank", "railway"):
        country.prestige += 10
    elif btype in ("power_plant", "shipyard"):
        country.prestige += 12
    elif btype == "skyscraper":
        country.prestige += 25


def run_company_auto_build(country, game_state):
    """Mỗi lượt, các Công ty được bật sẽ tự tìm công trình còn thiếu trên toàn bộ bang của người chơi để xây."""
    ensure_company_config(country)
    if not country.auto_build_enabled:
        return []

    owned_states = [s for s in game_state.states.values() if s.owner == country.tag]
    if not owned_states:
        return []

    reserve = int(getattr(country, "auto_build_reserve", 300))
    max_builds = int(getattr(country, "auto_build_max_per_turn", 2))

    # Luật Tự do Thị trường (Laissez-Faire) giảm 15% chi phí xây dựng cho công ty tư nhân!
    econ_law = getattr(country, "active_laws", {}).get("Economic System", "")
    cost_mult = 0.85 if econ_law == "Laissez-Faire" else (0.92 if econ_law == "Interventionism" else 1.0)
    if econ_law == "Laissez-Faire":
        max_builds += 1

    active_btypes = []
    for cdef in COMPANY_DEFS:
        if country.auto_build_companies.get(cdef["id"], False):
            for bt in cdef["btypes"]:
                if bt in _BUILDING_BY_TYPE:
                    active_btypes.append((cdef["name"], _BUILDING_BY_TYPE[bt]))

    if not active_btypes:
        return []

    built_records = []
    date_lbl = game_state.current_date.short if hasattr(game_state, "current_date") else ""

    for _ in range(max_builds):
        budget = country.treasury - reserve
        if budget < 50:
            break

        # Ưu tiên bang có ít công trình nhất & công trình chưa xây (cấp 0) trước!
        candidates = []
        for st in owned_states:
            st_total = sum(b.level for b in getattr(st, "buildings", []))
            for cname, binfo in active_btypes:
                btype = binfo["btype"]
                cost = int(round(binfo["cost"] * cost_mult))
                if cost > budget:
                    continue
                cur_lvl = sum(b.level for b in st.get_buildings_by_type(btype))
                if cur_lvl >= binfo["max_lvl"]:
                    continue
                # Điểm ưu tiên: chưa có công trình này (cur_lvl == 0) + bang còn ít công trình
                priority = (0 if cur_lvl == 0 else 20 + cur_lvl * 10) + st_total * 2
                candidates.append((priority, cost, st, binfo, cname))

        if not candidates:
            break

        candidates.sort(key=lambda x: (x[0], x[1]))
        # Chọn trong top 3 ứng viên tốt nhất để phân bổ đa dạng
        pick_pool = candidates[:min(3, len(candidates))]
        _, cost, st, binfo, cname = pick_pool[len(built_records) % len(pick_pool)]

        country.treasury -= cost
        st.add_building(binfo["btype"])
        apply_building_instant_effects(country, binfo["btype"])

        st_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
        entry = f"[{date_lbl}] {binfo['name']} tại {st_disp} (-£{cost})"
        country.auto_build_log.append(entry)
        if len(country.auto_build_log) > 25:
            country.auto_build_log = country.auto_build_log[-25:]
        built_records.append(entry)

    return built_records
