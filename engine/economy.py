"""
engine/economy.py
Hệ thống kinh tế, phân tích Thu/Chi chi tiết & Bảng xếp hạng Hàng hóa toàn cầu cho VICTORIA.
"""
from config import BASE_TAX_RATE, BASE_GDP_GROWTH, BASE_POP_GROWTH

# ── THƯỞNG HẠNG #1 SẢN XUẤT THẾ GIỚI CHO TỪNG MẶT HÀNG ─────────────────────
# good_key: (ten_vi, prestige_bonus, stat_label, effect_dict)
COMMODITY_LEADER_BONUSES = {
    "grain":       ("Lúa mì",       4.0, "+15% Tăng dân số",       {"pop_growth": 0.0005}),
    "fish":        ("Cá tươi",      3.0, "+8% Tăng dân số",        {"pop_growth": 0.0003}),
    "meat":        ("Thịt gia súc", 4.0, "+£35 Thu nhập nông sản", {"treasury": 35}),
    "fruit":       ("Trái cây",     3.0, "+£30 Xuất khẩu",         {"treasury": 30}),
    "sugar":       ("Đường mía",    4.0, "+£45 Thương mại",        {"treasury": 45}),
    "tea":         ("Chè xanh",     5.0, "+£55 Độc quyền Trà",     {"treasury": 55}),
    "coffee":      ("Cà phê",       5.0, "+£55 Xuất khẩu Cà phê",  {"treasury": 55}),
    "wood":        ("Gỗ lâm sản",   4.0, "+£40 Công nghiệp gỗ",    {"treasury": 40}),
    "coal":        ("Than đá",      6.0, "+6% Tăng trưởng GDP",    {"gdp_mult": 1.006}),
    "iron":        ("Quặng sắt",    6.0, "+5% Công nghiệp nặng",   {"gdp_mult": 1.005}),
    "fabric":      ("Vải sợi",      4.0, "+£45 Dệt may",           {"treasury": 45}),
    "oil":         ("Dầu mỏ",      10.0, "+10% GDP & Hậu cần",     {"gdp_mult": 1.01, "treasury": 75}),
    "rubber":      ("Cao su",       8.0, "+£65 Xuất khẩu Cao su",  {"treasury": 65}),
    "electricity": ("Điện năng",   10.0, "+15% Tốc độ Nghiên cứu", {"research": 3.0}),
    "steel":       ("Thép tấm",     8.0, "+10% Quân lực (+500 quân)", {"army": 500}),
    "clothes":     ("Quần áo",      5.0, "+£55 Thương mại dệt",    {"treasury": 55}),
    "glass":       ("Thủy tinh",    4.0, "+0.2% Học thức/tháng",   {"literacy": 0.002}),
    "tools":       ("Công cụ",      6.0, "+5% Hiệu suất GDP",      {"gdp_mult": 1.005}),
    "paper":       ("Giấy viết",    5.0, "+12% Tốc độ Nghiên cứu", {"research": 2.5}),
    "furniture":   ("Nội thất",     4.0, "+£45 Thủ công mỹ nghệ",  {"treasury": 45}),
    "opium":       ("Thuốc phiện",  5.0, "+£80 Lợi nhuận độc quyền", {"treasury": 80}),
}


def compute_bloc_bonuses(country, game_state=None):
    """Tính thưởng khi quốc gia làm chủ Khối Liên minh (Power Bloc Leader) hoặc thành viên."""
    leads = getattr(country, "leads_bloc", False)
    members = set(getattr(country, "power_bloc", set())) | set(getattr(country, "subjects", set()))
    member_cnt = len(members)
    if leads and member_cnt >= 0:
        return {
            "is_leader": True,
            "member_count": member_cnt,
            "treasury_bonus": 25.0 * max(1, member_cnt),
            "prestige_bonus": 0.4 + 0.25 * member_cnt,
            "gdp_mult": 1.0 + min(0.15, 0.03 + 0.015 * member_cnt),
            "army_mult": 1.0 + min(0.20, 0.05 + 0.02 * member_cnt),
        }
    return {
        "is_leader": False,
        "member_count": member_cnt,
        "treasury_bonus": 0.0,
        "prestige_bonus": 0.0,
        "gdp_mult": 1.0,
        "army_mult": 1.0,
    }


def _populate_country_production(country):
    """Tính sản lượng 21 loại hàng hóa của quốc gia từ công trình & nền kinh tế cơ bản."""
    prod = {}
    pop = max(0.1, getattr(country, "population", 1.0))
    gdp = max(1.0, getattr(country, "gdp", 10.0))

    # Sản lượng nền tự nhiên theo dân số & GDP (để BXH 21 hàng hóa luôn sống động từ Turn 1)
    prod["grain"] = round(pop * 3.5, 1)
    prod["fish"] = round(pop * 1.0, 1)
    prod["meat"] = round(pop * 1.2, 1)
    prod["wood"] = round(pop * 1.5, 1)
    prod["fabric"] = round(pop * 1.1, 1)
    prod["clothes"] = round(gdp * 0.08, 1)
    prod["tools"] = round(gdp * 0.06, 1)
    prod["furniture"] = round(gdp * 0.05, 1)
    prod["paper"] = round(gdp * 0.04 + getattr(country, "literacy", 0.2) * 15.0, 1)
    prod["glass"] = round(gdp * 0.03, 1)
    prod["coal"] = round(gdp * 0.09, 1)
    prod["iron"] = round(gdp * 0.07, 1)
    prod["steel"] = round(gdp * 0.05, 1)

    # Đặc sản khu vực theo quốc gia để tạo sự đa dạng địa lý chân thực
    tag = getattr(country, "tag", "")
    if tag in ("BRZ", "COL", "VNZ", "MEX", "CUB", "DAI", "SIA", "IDN", "NET", "POR"):
        prod["coffee"] = prod.get("coffee", 0) + round(pop * 2.2 + 8, 1)
        prod["sugar"] = prod.get("sugar", 0) + round(pop * 2.0 + 6, 1)
        prod["fruit"] = prod.get("fruit", 0) + round(pop * 1.8 + 5, 1)
    if tag in ("CHI", "GBR", "EIC", "JAP", "DAI", "CEY"):
        prod["tea"] = prod.get("tea", 0) + round(pop * 1.5 + 12, 1)
        prod["opium"] = prod.get("opium", 0) + round(pop * 0.8 + 6, 1)
    if tag in ("USA", "RUS", "GBR", "PRU", "FRA", "AUS"):
        prod["steel"] = prod.get("steel", 0) + round(gdp * 0.12, 1)
        prod["coal"] = prod.get("coal", 0) + round(gdp * 0.14, 1)

    # Cộng sản lượng trực tiếp từ các Công trình đã xây trong các bang (xây công trình giúp đua Top 1 thực tế!)
    if hasattr(country, "states"):
        for state in country.states.values():
            for building in getattr(state, "buildings", []):
                bp = building.production * 1.6
                bt = building.type
                if bt in ("farm", "rye_farm"):
                    prod["grain"] = prod.get("grain", 0) + bp
                    prod["fruit"] = prod.get("fruit", 0) + bp * 0.25
                elif bt == "livestock_ranches":
                    prod["meat"] = prod.get("meat", 0) + bp * 0.9
                    prod["grain"] = prod.get("grain", 0) + bp * 0.3
                elif bt == "cotton_plantation":
                    prod["fabric"] = prod.get("fabric", 0) + bp
                elif bt == "vineyard":
                    prod["fruit"] = prod.get("fruit", 0) + bp * 1.4
                    prod["sugar"] = prod.get("sugar", 0) + bp * 0.5
                elif bt == "tea_plantation":
                    prod["tea"] = prod.get("tea", 0) + bp * 1.5
                elif bt == "coffee_plantation":
                    prod["coffee"] = prod.get("coffee", 0) + bp * 1.5
                elif bt == "opium_plantation":
                    prod["opium"] = prod.get("opium", 0) + bp * 1.5
                elif bt == "rubber_plantation":
                    prod["rubber"] = prod.get("rubber", 0) + bp * 1.5
                elif bt in ("mine", "coal_mine"):
                    prod["coal"] = prod.get("coal", 0) + bp
                elif bt == "iron_mine":
                    prod["iron"] = prod.get("iron", 0) + bp
                elif bt == "logging_camp":
                    prod["wood"] = prod.get("wood", 0) + bp * 1.2
                    prod["furniture"] = prod.get("furniture", 0) + bp * 0.4
                elif bt == "oil_extraction":
                    prod["oil"] = prod.get("oil", 0) + bp * 1.5
                elif bt == "power_plant":
                    prod["electricity"] = prod.get("electricity", 0) + bp * 1.4
                elif bt == "chemical_plant":
                    prod["glass"] = prod.get("glass", 0) + bp * 0.7
                    prod["paper"] = prod.get("paper", 0) + bp * 0.6
                elif bt in ("factory", "food_industry"):
                    prod["grain"] = prod.get("grain", 0) + bp * 0.5
                    prod["sugar"] = prod.get("sugar", 0) + bp * 0.5
                elif bt == "textile_mill":
                    prod["clothes"] = prod.get("clothes", 0) + bp * 1.0
                    prod["fabric"] = prod.get("fabric", 0) + bp * 0.3
                elif bt == "steel_mill":
                    prod["steel"] = prod.get("steel", 0) + bp * 1.1
                    prod["tools"] = prod.get("tools", 0) + bp * 0.5
                elif bt == "arms_industry":
                    prod["steel"] = prod.get("steel", 0) + bp * 0.6
                    prod["tools"] = prod.get("tools", 0) + bp * 0.5
                elif bt == "port":
                    prod["fish"] = prod.get("fish", 0) + bp * 0.9
                elif bt in ("school", "university", "admin_office"):
                    prod["paper"] = prod.get("paper", 0) + 6.0 * building.level

    country.production = prod
    return prod


def compute_commodity_rankings(countries):
    """Tính Bảng xếp hạng Sản xuất toàn cầu cho 21 loại hàng hóa.
    Returns: {good_key: [(tag, amount), ...]} (top 10 mỗi mặt hàng).
    """
    rankings = {}
    for g in COMMODITY_LEADER_BONUSES.keys():
        rows = []
        for tag, c in countries.items():
            if getattr(c, "is_colonizable", False):
                continue
            if not getattr(c, "production", None):
                _populate_country_production(c)
            amt = float(c.production.get(g, 0.0))
            if amt > 0.05:
                rows.append((tag, round(amt, 1)))
        rows.sort(key=lambda x: x[1], reverse=True)
        rankings[g] = rows[:10]
    return rankings


def get_country_top1_goods(tag, game_state):
    """Trả về danh sách các mặt hàng mà quốc gia `tag` đang đứng Hạng #1 Thế giới."""
    rankings = getattr(game_state, "commodity_rankings", None)
    if not rankings:
        rankings = compute_commodity_rankings(game_state.countries)
        game_state.commodity_rankings = rankings
    top1 = []
    for g, rows in rankings.items():
        if rows and rows[0][0] == tag:
            top1.append((g, rows[0][1]))
    return top1


def calculate_country_gdp(country):
    """Tính GDP của một quốc gia dựa trên dân số, công nghiệp, học thức, công nghệ & khối liên minh."""
    base_gdp = country.population * 0.5
    industrial_gdp = 0.0
    if hasattr(country, 'production') and country.production:
        industrial_gdp = sum(country.production.values()) * 0.45
    if hasattr(country, 'completed_projects') and "industrial_subsidies" in country.completed_projects:
        industrial_gdp *= 1.10

    literacy_bonus = 1.0 + (country.literacy * 0.5)
    tech_bonus = 1.0 + (len(getattr(country, "technologies", [])) * 0.05)

    project_mult = 1.0
    if hasattr(country, 'completed_projects'):
        if "transcontinental_railway" in country.completed_projects:
            project_mult += 0.15
        if "industrial_subsidies" in country.completed_projects:
            project_mult += 0.08

    bloc_mult = compute_bloc_bonuses(country)["gdp_mult"]
    computed = (base_gdp + industrial_gdp) * literacy_bonus * tech_bonus * project_mult * bloc_mult
    # Giữ tăng trưởng mượt so với GDP lịch sử ban đầu (không tụt đột ngột về 0)
    if country.gdp > 0:
        return round(country.gdp * 0.92 + computed * 0.08 + country.gdp * BASE_GDP_GROWTH, 1)
    return round(computed, 1)


def calculate_budget_breakdown(country, game_state=None, player_tag=None):
    """Tính bảng Thu / Chi chi tiết từng khoản để vừa cập nhật Kho bạc vừa hiển thị Tooltip!"""
    # ── THU NHẬP (INCOME) — CÂN BẰNG KINH TẾ DỄ THỞ, CHỐNG LẠM PHÁT KHI SPAM QUÁ NHIỀU ──
    # Đường cong thuế lũy thoái nhẹ khi GDP > 350M để cuối game không vỡ chỉ số, đầu & giữa game vẫn dư dả
    eff_gdp = country.gdp if country.gdp <= 350.0 else (350.0 + ((country.gdp - 350.0) ** 0.86) * 1.55)
    total_bld_lvl = sum(
        b.level for st in getattr(country, "states", {}).values() for b in getattr(st, "buildings", [])
    )
    tax_from_gdp = eff_gdp * country.tax_rate * 1.22

    # Thuế tầng lớp giàu (chuẩn hóa theo đơn vị 100k dân)
    rich_pops = 0
    if hasattr(country, 'pops'):
        for pop in country.pops:
            if pop.type in ('aristocrats', 'capitalists'):
                rich_pops += pop.size
    pop_tax = (rich_pops / 100000.0) * country.tax_rate * 30.0

    # Thuế thương mại & công trình kinh tế (lợi suất biên giảm dần nhẹ khi xây quy mô rất lớn)
    bld_scale_eff = 1.0 / (1.0 + total_bld_lvl * 0.008)
    trade_inc = len(getattr(country, "trade_agreements", set())) * 20.0
    bld_trade_raw = 0.0
    if hasattr(country, "states"):
        for st in country.states.values():
            for b in getattr(st, "buildings", []):
                if b.type in ("local_market", "bank", "port", "admin_office"):
                    bld_trade_raw += b.production * 0.36
                elif b.type in (
                    "steel_mill", "textile_mill", "food_industry", "arms_industry",
                    "railway", "power_plant", "skyscraper", "chemical_plant",
                    "gold_mine", "oil_extraction", "coal_mine", "iron_mine",
                    "coffee_plantation", "tea_plantation", "opium_plantation", "rubber_plantation"
                ):
                    bld_trade_raw += b.production * 0.22
                elif b.production > 0:
                    bld_trade_raw += b.production * 0.14
    trade_inc += bld_trade_raw * bld_scale_eff

    # Cống phẩm Chư hầu & Thưởng Chủ Khối Liên minh
    vassal_inc = len(getattr(country, "subjects", set())) * 28.0
    bloc_info = compute_bloc_bonuses(country, game_state)
    bloc_inc = bloc_info["treasury_bonus"]

    # Thưởng dự án & Hạng #1 Hàng hóa
    proj_inc = 0.0
    if hasattr(country, 'completed_projects'):
        if "agricultural_mechanization" in country.completed_projects:
            tax_from_gdp *= 1.05
        if "suez_canal" in country.completed_projects:
            proj_inc += 240.0
        if "panama_canal" in country.completed_projects:
            proj_inc += 240.0
        if "kiel_canal" in country.completed_projects:
            proj_inc += 160.0
        if "central_bank" in country.completed_projects:
            proj_inc += 140.0

    top1_inc = 0.0
    if game_state is not None:
        for g_key, _ in get_country_top1_goods(country.tag, game_state):
            eff = COMMODITY_LEADER_BONUSES.get(g_key, (None, 0, "", {}))[3]
            top1_inc += eff.get("treasury", 0.0)

    total_income = tax_from_gdp + pop_tax + trade_inc + vassal_inc + bloc_inc + proj_inc + top1_inc

    # Thưởng thuế & nợ từ Cây Công nghệ
    from engine.technology import get_tech_modifiers
    from engine.army_system import get_army_force_limit, calculate_navy_stats, calculate_air_stats
    tmods = get_tech_modifiers(country)
    total_income *= (1.0 + tmods.get("tax_bonus", 0.0))

    # Áp dụng độ khó (Mức Dễ công bằng kinh tế 1.0x — độ dễ nằm ở tính cách AI dễ đàm phán hơn, không buff ảo cho người chơi!)
    difficulty = getattr(game_state, 'difficulty', 'normal') if game_state else 'normal'
    diff_mult = 1.0
    if player_tag and country.tag == player_tag:
        diff_mult = 0.88 if difficulty == 'hard' else 1.0
    else:
        diff_mult = 1.12 if difficulty == 'hard' else 1.0
    total_income *= diff_mult

    # ── CHI TIÊU (EXPENSES) ──
    # SỬA BUG CHÍNH: army_size tính bằng quân số thật (vd 54,000), chia 1000 để ra nghìn quân!
    fl_info = get_army_force_limit(country)
    doc_upkeep = fl_info["doctrine"]["upkeep_mult"]
    army_k = country.army_size / 1000.0
    army_law = getattr(country, "active_laws", {}).get("Army Model", "Professional Army")
    army_law_mult = 0.70 if army_law == "Peasant Levies" else (1.28 if army_law == "Mass Conscription" else 1.0)
    war_mult = 1.40 if getattr(country, "at_war_with", None) else 1.0
    army_cost = army_k * 3.2 * army_law_mult * doc_upkeep * war_mult

    # Chi phí Hải quân & Không quân
    n_st = calculate_navy_stats(country)
    a_st = calculate_air_stats(country)
    navy_cost = n_st["upkeep"] * (1.25 if war_mult > 1.0 else 1.0)
    air_cost = a_st["upkeep"] * (1.25 if war_mult > 1.0 else 1.0)

    admin_cost = max(3.0, len(getattr(country, "states", {})) * 1.8 + total_bld_lvl * 0.55)

    building_cost = 0.0
    if hasattr(country, 'states'):
        for state in country.states.values():
            for b in getattr(state, "buildings", []):
                # Bảo trì hợp lý theo cấp công trình (đầu/giữa game có lãi tốt, spam cực lớn mới chạm trần)
                base_up = max(float(getattr(b, "upkeep", 0.0)), 1.4 * b.level)
                building_cost += base_up
    # Phụ phí vận động Phe phái trong Quốc hội (£15/tháng mỗi phe đang vận động)
    bolster_cnt = sum(1 for f in getattr(country, "factions", {}).values() if f.get("bolstering"))
    bolster_cost = bolster_cnt * 15.0

    edu_law = getattr(country, "active_laws", {}).get("Education System", "No Schools")
    edu_mult = 0.0 if edu_law == "No Schools" else (1.35 if edu_law == "Public Schools" else 0.75)
    education_cost = country.literacy * 35.0 * edu_mult

    # Chi phí duy trì khai phá thuộc địa (hiển thị để người chơi biết tiền đi đâu)
    colonies = getattr(country, "active_colonies", None) or {}
    colony_cost_est = sum(ci.get("turn_cost", 40) for ci in colonies.values())

    # Lãi suất nợ nếu Kho bạc đang âm (giảm nhờ Ngân hàng Trung ương!)
    debt_rate = 0.015 * max(0.35, 1.0 + tmods.get("debt_interest_mult", 0.0))
    debt_interest = abs(country.treasury) * debt_rate if country.treasury < 0 else 0.0

    total_expense = army_cost + navy_cost + air_cost + admin_cost + building_cost + bolster_cost + education_cost + debt_interest
    net_change = total_income - total_expense

    return {
        "income": round(total_income, 1),
        "expense": round(total_expense, 1),
        "delta": round(net_change, 1),
        "income_items": [
            ("Thuế GDP nội địa", round(tax_from_gdp * diff_mult, 1)),
            ("Thuế Quý tộc & Tư sản", round(pop_tax * diff_mult, 1)),
            ("Thương mại & Công trình", round(trade_inc * diff_mult, 1)),
            ("Cống phẩm Chư hầu", round(vassal_inc * diff_mult, 1)),
            ("Thưởng Chủ Khối Liên minh", round(bloc_inc * diff_mult, 1)),
            ("Thưởng Hạng #1 Hàng hóa", round(top1_inc * diff_mult, 1)),
            ("Dự án Quốc gia", round(proj_inc * diff_mult, 1)),
        ],
        "expense_items": [
            (f"Lục quân ({army_k:.0f}k · {fl_info['doctrine']['short']})", round(army_cost, 1)),
            (f"Hải quân ({n_st['total_ships']} tàu)", round(navy_cost, 1)),
            (f"Không quân ({a_st['total_wings']} phi đội)", round(air_cost, 1)),
            (f"Bảo trì Công trình ({total_bld_lvl} cấp)", round(building_cost, 1)),
            ("Bộ máy Hành chính", round(admin_cost, 1)),
            ("Vận động Phe phái", round(bolster_cost, 1)),
            ("Giáo dục & Trường học", round(education_cost, 1)),
            ("Lãi suất Nợ công (Kho bạc âm)", round(debt_interest, 1)),
            ("Duy trì Khai phá (trừ riêng)", round(colony_cost_est, 1)),
        ],
    }


def calculate_tax_income(country):
    return calculate_budget_breakdown(country)["income"]


def calculate_expenses(country, game_state=None):
    return calculate_budget_breakdown(country, game_state)["expense"]


def update_population_growth(country, game_state=None):
    """Cập nhật tăng trưởng dân số"""
    growth_rate = BASE_POP_GROWTH
    if game_state:
        age = getattr(game_state, "current_age", "Age of Industrialisation")
        if age == "Age of Revolution":
            growth_rate = 0.001
        elif age == "Age of Industrialisation":
            growth_rate = 0.0015
        elif age == "Age of Imperialism":
            growth_rate = 0.002

    if hasattr(country, 'production') and country.production.get('grain', 0) > 0:
        growth_rate += 0.0005
    if 'medicine' in country.technologies:
        growth_rate += 0.0005
    if hasattr(country, 'completed_projects') and "agricultural_mechanization" in country.completed_projects:
        growth_rate += 0.0005
    if country.at_war_with:
        growth_rate -= 0.0002

    # Thưởng hạng #1 Lúa mì / Cá tươi
    if game_state is not None:
        for g_key, _ in get_country_top1_goods(country.tag, game_state):
            eff = COMMODITY_LEADER_BONUSES.get(g_key, (None, 0, "", {}))[3]
            growth_rate += eff.get("pop_growth", 0.0)

    country.population *= (1 + growth_rate)
    country.population = max(0.1, country.population)


def update_market_prices(market, countries):
    """Cập nhật giá thị trường dựa trên cung cầu"""
    if not market:
        return
    for good in market.prices:
        market.supply[good] = max(100, market.supply[good] * 0.8)
        market.demand[good] = max(100, market.demand[good] * 0.8)

    for country in countries.values():
        if hasattr(country, 'production'):
            for good, amount in country.production.items():
                market.supply[good] = market.supply.get(good, 0) + amount
        if hasattr(country, 'consumption'):
            for good, amount in country.consumption.items():
                market.demand[good] = market.demand.get(good, 0) + amount

    for good in market.prices:
        supply = max(market.supply.get(good, 100), 1)
        demand = max(market.demand.get(good, 100), 1)
        ratio = demand / supply
        base = market.BASE_PRICES.get(good, 10)
        target_price = base * (0.5 + ratio * 0.5)
        target_price = max(base * 0.3, min(base * 3, target_price))
        market.prices[good] = market.prices[good] * 0.7 + target_price * 0.3


def monthly_economy_tick(countries, market, player_tag=None, game_state=None):
    """Xử lý kinh tế hàng tháng + Bảng xếp hạng Hàng hóa + Thưởng Hạng #1 + Phân tích Thu/Chi."""
    # 0. Cập nhật sản lượng 21 mặt hàng & BXH sản xuất thế giới
    for country in countries.values():
        _populate_country_production(country)
    rankings = compute_commodity_rankings(countries)
    if game_state is not None:
        game_state.commodity_rankings = rankings

    reports = {}
    for tag, country in countries.items():
        from engine.projects import ensure_project_attrs
        ensure_project_attrs(country)

        if hasattr(country, 'completed_projects') and "education_reform" in country.completed_projects:
            country.literacy = min(0.95, country.literacy + 0.0005)

        # 1. Cập nhật GDP
        old_gdp = country.gdp
        country.gdp = calculate_country_gdp(country)

        # 2. Tính bảng Thu/Chi chi tiết & cập nhật Kho bạc
        bd = calculate_budget_breakdown(country, game_state=game_state, player_tag=player_tag)
        country.treasury += bd["delta"]

        # 3. Áp dụng thưởng Chủ Khối Liên minh & Hạng #1 Hàng hóa (Uy tín, Quân, Nghiên cứu, Học thức)
        bloc_b = compute_bloc_bonuses(country, game_state)
        if bloc_b["is_leader"]:
            country.prestige += bloc_b["prestige_bonus"]

        from engine.army_system import add_army_respecting_cap as _add_army_ec

        if game_state is not None:
            for g_key, _ in get_country_top1_goods(tag, game_state):
                g_meta = COMMODITY_LEADER_BONUSES.get(g_key)
                if g_meta:
                    country.prestige += g_meta[1] * 0.15  # Uy tín tăng mỗi tháng
                    eff = g_meta[3]
                    if "gdp_mult" in eff:
                        country.gdp = round(country.gdp * eff["gdp_mult"], 1)
                    if "research" in eff:
                        country.research_points = getattr(country, "research_points", 0.0) + eff["research"]
                    if "army" in eff:
                        _add_army_ec(country, int(eff["army"] * 0.25), is_auto=True)
                    if "literacy" in eff:
                        country.literacy = min(0.99, country.literacy + eff["literacy"])

        # 4. Tăng trưởng dân số & hiệu ứng công trình hàng tháng (Doanh trại TỰ DỪNG khi chạm Trần hoặc khi tắt Tự tuyển!)
        update_population_growth(country, game_state)
        if hasattr(country, 'states'):
            for state in country.states.values():
                for building in getattr(state, "buildings", []):
                    if building.type == "university":
                        country.literacy = min(0.95, country.literacy + 0.001 * building.level)
                    elif building.type == "school":
                        country.literacy = min(0.95, country.literacy + 0.0005 * building.level)
                    elif building.type == "barracks":
                        _add_army_ec(country, 120 * building.level, is_auto=True)
                    elif building.type == "port":
                        country.prestige += 0.05 * building.level
                    elif building.type == "railway":
                        country.prestige += 0.1 * building.level
                    elif building.type == "skyscraper":
                        country.prestige += 0.2 * building.level

        # 5. AI điều chỉnh thuế
        if tag != player_tag and country.treasury < 50 and country.tax_rate < 0.25:
            country.tax_rate = min(0.3, country.tax_rate + 0.01)
        elif tag != player_tag and country.treasury > 500 and country.tax_rate > 0.1:
            country.tax_rate = max(0.05, country.tax_rate - 0.005)

        reports[tag] = {
            "income": bd["income"],
            "expense": bd["expense"],
            "delta": bd["delta"],
            "old_gdp": old_gdp,
            "new_gdp": country.gdp,
            "income_items": bd["income_items"],
            "expense_items": bd["expense_items"],
        }

    update_market_prices(market, countries)
    return reports


def init_countries(countries_data, countries_full):
    """
    Khởi tạo các đối tượng Country từ dữ liệu màu sắc và loại quốc gia
    
    Args:
        countries_data: dict {TAG: (R,G,B)}
        countries_full: dict {TAG: {"type": "recognized"}}
    
    Returns:
        dict: {TAG: Country}
    """
    from models.country import Country
    import json, os, random
    
    # Tải dữ liệu lịch sử 1836
    hist_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "historical_gdp.json")
    historical = {}
    try:
        with open(hist_path, "r", encoding="utf-8") as f:
            historical = json.load(f)
    except:
        pass
    
    countries = {}
    
    for tag, color in countries_data.items():
        # Lấy thông tin loại quốc gia
        info = countries_full.get(tag, {})
        country_type = info.get("type", "recognized")
        
        # Tạo country object
        country = Country(tag, color, country_type)
        
        if tag in historical:
            h = historical[tag]
            country.gdp        = h.get("gdp", 50.0)
            country.population = h.get("population", 2.0)
            country.army_size  = h.get("army_size", 20)
            country.treasury   = h.get("treasury", 100.0)
            country.prestige   = h.get("prestige", 20.0)
            country.literacy   = h.get("literacy", 0.25)
            
            # Wiki details
            country.wiki_name = h.get("wiki_name", country.tag)
            country.country_tier = h.get("country_tier", "City-State")
            country.capital = h.get("capital", "Không rõ")
            country.cultures = h.get("cultures", "Không rõ")
            country.state_religion = h.get("state_religion", "Không rõ")
            country.exists_1836 = h.get("exists_1836", True)
        else:
            # Defaults
            country.wiki_name = country.tag
            country.country_tier = "City-State"
            country.capital = "Không rõ"
            country.cultures = "Không rõ"
            country.state_religion = "Không rõ"
            country.exists_1836 = True
            
            # Giá trị mặc định ngẫu nhiên theo loại quốc gia
            rng = random.Random(hash(tag) % (2**31))
            if country_type in ("decentralized", "unrecognized"):
                country.gdp        = rng.uniform(1, 15)
                country.population = rng.uniform(0.2, 5.0)
                country.army_size  = rng.randint(2, 20)
                country.treasury   = rng.uniform(5, 50)
                country.prestige   = rng.uniform(0, 10)
                country.literacy   = rng.uniform(0.03, 0.12)
            elif country_type == "colonial":
                country.gdp        = rng.uniform(5, 40)
                country.population = rng.uniform(0.5, 8.0)
                country.army_size  = rng.randint(5, 35)
                country.treasury   = rng.uniform(30, 120)
                country.prestige   = rng.uniform(5, 20)
                country.literacy   = rng.uniform(0.08, 0.25)
            else:  # recognized
                country.gdp        = rng.uniform(10, 80)
                country.population = rng.uniform(0.5, 15.0)
                country.army_size  = rng.randint(5, 60)
                country.treasury   = rng.uniform(50, 250)
                country.prestige   = rng.uniform(10, 40)
                country.literacy   = rng.uniform(0.15, 0.50)
        # Generate starting Pops based on total population size (in millions)
        from models.pop import Pop
        total_pop_count = int(country.population * 1000000)
        if country_type == "decentralized":
            ratios = {
                "farmers": 0.85, "laborers": 0.08, "clergymen": 0.05,
                "aristocrats": 0.02, "officers": 0.0, "bureaucrats": 0.0,
                "machinists": 0.0, "clerks": 0.0, "slaves": 0.0
            }
        elif country_type == "unrecognized":
            ratios = {
                "farmers": 0.80, "laborers": 0.10, "clergymen": 0.06,
                "aristocrats": 0.03, "officers": 0.01, "bureaucrats": 0.0,
                "machinists": 0.0, "clerks": 0.0, "slaves": 0.0
            }
        else: # recognized/colonial
            ratios = {
                "farmers": 0.65, "laborers": 0.18, "clergymen": 0.05,
                "aristocrats": 0.03, "officers": 0.02, "bureaucrats": 0.03,
                "machinists": 0.02, "clerks": 0.02, "slaves": 0.0
            }
        
        country.pops = []
        for ptype, ratio in ratios.items():
            size = int(total_pop_count * ratio)
            if size > 0:
                p = Pop(ptype, size, culture="Local", religion="Local", province_id=0)
                country.pops.append(p)
                
        countries[tag] = country
        
    starting_subjects = {
        "GBR": ["AST", "NSW", "WAS", "SAS", "TAS", "CEY", "BCE", "CAN", "HBC", "QUE", "ONT", "NBS", "NVS", "ORG", "MKT", "BIC", "SIL"],
        "BIC": [
            "AWA", "HYD", "MYS", "NAG", "TRA", "COC", "BAS", "GWA", "IND", "BHO",
            "BUN", "BAG", "JHN", "SUR", "JAS", "JAI", "BIK", "ALW", "MEW", "JOD",
            "KOT", "BER", "JUN", "NAW", "IDA", "DHA", "KUT", "BHV", "PLP", "MYB",
            "PTN", "NAR", "JEY", "KNO", "KHP", "SAT", "PUD", "PTA", "GAR", "BHW", "MUG",
        ],
        "CHI": ["TIB", "KOR"],
        "TUR": ["TUN", "TRI", "WAL", "MOL"],
        "RUS": ["FIN"],
        "SIA": ["CMI", "CHP"],
        "SPA": ["CUB", "PHI"],
        "NET": ["DEI"],
        "USA": ["ITR", "LIB"],
    }
    for overlord, subjs in starting_subjects.items():
        if overlord in countries:
            for s in subjs:
                if s in countries:
                    countries[overlord].subjects.add(s)
    
    return countries