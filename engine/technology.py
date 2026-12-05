"""
engine/technology.py
Hệ thống Nghiên cứu Công nghệ 3 nhánh chuẩn Victoria 3 (30 công nghệ · 5 Thời kỳ):
- Công nghiệp & Kinh tế (production)
- Quân sự: Lục quân, Hải quân & Không quân (military)
- Xã hội & Chính trị (society)

Tương thích ngược hoàn toàn với các mã công nghệ cũ:
  steam_engine, railway, medicine, education, bureaucracy, nationalism
"""

TECH_BRANCHES = [
    ("production", "Công nghiệp & Kinh tế", (230, 175, 78)),
    ("military",   "Quân sự (Lục·Hải·Không)", (235, 110, 100)),
    ("society",    "Xã hội & Chính trị",    (115, 195, 240)),
]

# 30 Công nghệ (10 công nghệ / nhánh, 5 Thời kỳ Era 1..5)
TECH_TREE = [
    # ══════════════════ 1. CÔNG NGHIỆP & KINH TẾ (PRODUCTION) ══════════════════
    {
        "id": "steam_engine", "branch": "production", "era": 1, "cost": 100,
        "prereq": [],
        "name": "Động cơ Hơi nước",
        "desc": "Cơ giới hóa nhà máy và tàu hơi nước đầu thời kỳ công nghiệp.",
        "effect_short": "+6% GDP · Mở khóa Đường sắt & Thiết giáp hạm",
        "effects": {"gdp_mult": 1.06},
    },
    {
        "id": "shaft_mining", "branch": "production", "era": 1, "cost": 110,
        "prereq": [],
        "name": "Khai khoáng Hầm lò Sâu",
        "desc": "Tăng mạnh sản lượng than đá, quặng sắt và năng lực công nghiệp nặng.",
        "effect_short": "+5% GDP · +5% Thuế công nghiệp",
        "effects": {"gdp_mult": 1.05, "tax_bonus": 0.05},
    },
    {
        "id": "railway", "branch": "production", "era": 2, "cost": 150,
        "prereq": ["steam_engine"],
        "name": "Mạng lưới Đường sắt",
        "desc": "Kết nối vận tải hàng hóa và điều động quân đội thần tốc trên toàn quốc.",
        "effect_short": "+8% GDP · +8 Uy tín · Mở Pháo Đạn mảnh",
        "effects": {"gdp_mult": 1.08, "prestige": 8},
    },
    {
        "id": "bessemer_steel", "branch": "production", "era": 2, "cost": 175,
        "prereq": ["shaft_mining"],
        "name": "Luyện thép Bessemer",
        "desc": "Sản xuất thép chất lượng cao hàng loạt với chi phí thấp.",
        "effect_short": "+8% GDP · -10% Chi phí xây công trình",
        "effects": {"gdp_mult": 1.08, "build_cost_mult": -0.10},
    },
    {
        "id": "chemical_fertilizer", "branch": "production", "era": 3, "cost": 210,
        "prereq": ["steam_engine"],
        "name": "Phân bón Hóa học",
        "desc": "Đột phá năng suất nông nghiệp, thúc đẩy bùng nổ dân số bền vững.",
        "effect_short": "+20% Tăng trưởng dân số · +5% GDP",
        "effects": {"gdp_mult": 1.05, "pop_growth_bonus": 0.20},
    },
    {
        "id": "electricity", "branch": "production", "era": 3, "cost": 250,
        "prereq": ["bessemer_steel", "railway"],
        "name": "Điện khí hóa Đô thị",
        "desc": "Cung cấp lưới điện cho nhà máy, viện nghiên cứu và hạ tầng hiện đại.",
        "effect_short": "+10% GDP · +15% Tốc độ Nghiên cứu",
        "effects": {"gdp_mult": 1.10, "research_mult": 0.15},
    },
    {
        "id": "combustion_engine", "branch": "production", "era": 4, "cost": 300,
        "prereq": ["electricity"],
        "name": "Động cơ Đốt trong",
        "desc": "Nền tảng của xe cơ giới, xe tăng và động cơ máy bay chiến đấu.",
        "effect_short": "+10% GDP · Mở khóa Không quân & Cơ giới",
        "effects": {"gdp_mult": 1.10, "prestige": 12},
    },
    {
        "id": "assembly_line", "branch": "production", "era": 4, "cost": 340,
        "prereq": ["combustion_engine"],
        "name": "Dây chuyền Lắp ráp",
        "desc": "Sản xuất công nghiệp quy mô lớn với năng suất vượt trội.",
        "effect_short": "+12% GDP · -12% Chi phí xây dựng",
        "effects": {"gdp_mult": 1.12, "build_cost_mult": -0.12},
    },
    {
        "id": "commercial_aviation", "branch": "production", "era": 5, "cost": 400,
        "prereq": ["combustion_engine"],
        "name": "Hàng không Dân dụng",
        "desc": "Mở rộng giao thương liên lục địa tốc độ cao bằng đường hàng không.",
        "effect_short": "+10% GDP · +18 Uy tín · +10% Thương mại",
        "effects": {"gdp_mult": 1.10, "prestige": 18, "tax_bonus": 0.06},
    },
    {
        "id": "industrial_automation", "branch": "production", "era": 5, "cost": 460,
        "prereq": ["assembly_line"],
        "name": "Tự động hóa Công nghiệp",
        "desc": "Đỉnh cao hiện đại hóa sản xuất và tối ưu hóa nền kinh tế toàn quốc.",
        "effect_short": "+16% GDP · +25 Uy tín · +15% Nghiên cứu",
        "effects": {"gdp_mult": 1.16, "prestige": 25, "research_mult": 0.15},
    },

    # ══════════════════ 2. QUÂN SỰ — LỤC · HẢI · KHÔNG (MILITARY) ══════════════════
    {
        "id": "rifling", "branch": "military", "era": 1, "cost": 100,
        "prereq": [],
        "name": "Súng trường Khương tuyến",
        "desc": "Tăng tầm bắn và độ chính xác cho bộ binh chính quy.",
        "effect_short": "+10% Hỏa lực Lục quân · Mở Bộ binh Tản khai",
        "effects": {"army_off_bonus": 0.10},
    },
    {
        "id": "ironclads", "branch": "military", "era": 1, "cost": 130,
        "prereq": ["steam_engine"],
        "name": "Thiết giáp hạm Bọc sắt",
        "desc": "Chuyển đổi hải quân từ tàu gỗ cánh buồm sang chiến hạm bọc thép chạy hơi nước.",
        "effect_short": "Mở Thiết giáp hạm (Ironclad) & Khu trục hạm",
        "effects": {"navy_bonus": 0.18, "prestige": 10},
    },
    {
        "id": "breech_artillery", "branch": "military", "era": 2, "cost": 160,
        "prereq": ["rifling"],
        "name": "Pháo Nạp đạn Sau",
        "desc": "Tăng gấp đôi tốc độ bắn pháo binh và mở khóa hỏa lực cơ động.",
        "effect_short": "+12% Tấn công · Mở Pháo Cơ động & Đạn mảnh",
        "effects": {"army_off_bonus": 0.12},
    },
    {
        "id": "observation_balloons", "branch": "military", "era": 2, "cost": 175,
        "prereq": ["rifling"],
        "name": "Khinh khí cầu Trinh sát",
        "desc": "Bước chân đầu tiên lên bầu trời: trinh sát chiến trường và chỉ điểm pháo kích.",
        "effect_short": "Mở KHÔNG QUÂN Cấp 1 (Khinh khí cầu & Zeppelin)",
        "effects": {"air_bonus": 0.15, "prestige": 8},
    },
    {
        "id": "machine_guns", "branch": "military", "era": 3, "cost": 220,
        "prereq": ["breech_artillery"],
        "name": "Súng máy & Chiến hào",
        "desc": "Cách mạng phòng thủ chiến tuyến với hỏa lực súng máy liên thanh.",
        "effect_short": "+18% Phòng thủ · Mở Bộ binh Chiến hào & Súng máy",
        "effects": {"army_def_bonus": 0.18},
    },
    {
        "id": "dreadnoughts", "branch": "military", "era": 3, "cost": 260,
        "prereq": ["ironclads"],
        "name": "Chiến hạm Dreadnought",
        "desc": "Siêu chiến hạm pháo hạng nặng thống trị các đại dương thế giới.",
        "effect_short": "Mở Chiến hạm Dreadnought · +25% Hải quân · +20 UT",
        "effects": {"navy_bonus": 0.25, "prestige": 20},
    },
    {
        "id": "submarines", "branch": "military", "era": 4, "cost": 280,
        "prereq": ["ironclads"],
        "name": "Tàu ngầm Chiến lược",
        "desc": "Cắt đứt tuyến vận tải biển và phong tỏa kinh tế đối phương từ dưới lòng đại dương.",
        "effect_short": "Mở Tàu ngầm · +30% Hiệu quả Phong tỏa biển",
        "effects": {"navy_bonus": 0.20, "blockade_bonus": 0.30},
    },
    {
        "id": "military_aviation", "branch": "military", "era": 4, "cost": 320,
        "prereq": ["observation_balloons", "combustion_engine"],
        "name": "Không quân Chiến đấu",
        "desc": "Triển khai tiêm kích hai tầng cánh và máy bay ném bom chiến thuật trên mặt trận.",
        "effect_short": "Mở Tiêm kích Biplane & Ném bom Chiến thuật",
        "effects": {"air_bonus": 0.25, "prestige": 15},
    },
    {
        "id": "armored_warfare", "branch": "military", "era": 5, "cost": 380,
        "prereq": ["machine_guns", "combustion_engine"],
        "name": "Xe tăng & Tác chiến Cơ giới",
        "desc": "Phá vỡ bế tắc chiến hào bằng lực lượng thiết giáp cơ động tinh nhuệ.",
        "effect_short": "+22% Công/Thủ Lục quân · Mở Bộ binh Tiểu đội",
        "effects": {"army_off_bonus": 0.22, "army_def_bonus": 0.15},
    },
    {
        "id": "strategic_air_carriers", "branch": "military", "era": 5, "cost": 450,
        "prereq": ["dreadnoughts", "military_aviation"],
        "name": "Tàu Sân bay & Phản lực",
        "desc": "Làm chủ tuyệt đối cả đại dương lẫn bầu trời bằng hạm đội tàu sân bay hiện đại.",
        "effect_short": "Mở Tàu Sân bay & Không quân Hiện đại · +30 UT",
        "effects": {"navy_bonus": 0.30, "air_bonus": 0.35, "prestige": 30},
    },

    # ══════════════════ 3. XÃ HỘI & CHÍNH TRỊ (SOCIETY) ══════════════════
    {
        "id": "bureaucracy", "branch": "society", "era": 1, "cost": 100,
        "prereq": [],
        "name": "Hành chính Trung ương",
        "desc": "Chuẩn hóa bộ máy công quyền, tối ưu thu thuế và năng lực ngoại giao.",
        "effect_short": "+8% Thuế · +80 Điểm Ngoại giao",
        "effects": {"tax_bonus": 0.08, "influence_bonus": 80},
    },
    {
        "id": "medicine", "branch": "society", "era": 1, "cost": 110,
        "prereq": [],
        "name": "Y học Hiện đại",
        "desc": "Phòng chống dịch bệnh và giảm mạnh thương vong chiến trường.",
        "effect_short": "+15% Tăng dân · Kháng dịch · Mở Bệnh viện Dã chiến",
        "effects": {"pop_growth_bonus": 0.15},
    },
    {
        "id": "education", "branch": "society", "era": 2, "cost": 130,
        "prereq": [],
        "name": "Giáo dục Quốc dân",
        "desc": "Phổ cập tri thức đại chúng, tăng tốc độ xóa mù chữ và nghiên cứu.",
        "effect_short": "+20% Tốc độ Nghiên cứu · +3% Học thức ngay",
        "effects": {"research_mult": 0.20, "literacy_instant": 0.03},
    },
    {
        "id": "nationalism", "branch": "society", "era": 2, "cost": 160,
        "prereq": ["bureaucracy"],
        "name": "Chủ nghĩa Dân tộc",
        "desc": "Khơi dậy tinh thần thống nhất dân tộc, mở khóa thành lập các Quốc gia Hợp nhất.",
        "effect_short": "Mở khóa Formable Nations · +15 Uy tín",
        "effects": {"prestige": 15},
    },
    {
        "id": "central_banking", "branch": "society", "era": 3, "cost": 190,
        "prereq": ["bureaucracy"],
        "name": "Ngân hàng Trung ương",
        "desc": "Ổn định tiền tệ, mở rộng tín dụng và tăng hiệu quả thu ngân sách quốc gia.",
        "effect_short": "+10% Thuế · Giảm 40% lãi suất nợ công",
        "effects": {"tax_bonus": 0.10, "debt_interest_mult": -0.40},
    },
    {
        "id": "pan_nationalism", "branch": "society", "era": 3, "cost": 240,
        "prereq": ["nationalism"],
        "name": "Liên Chủ nghĩa Dân tộc",
        "desc": "Tầm nhìn thống nhất các siêu liên bang khu vực và lục địa.",
        "effect_short": "Mở Siêu liên bang Formables · +25 Uy tín",
        "effects": {"prestige": 25},
    },
    {
        "id": "antibiotics", "branch": "society", "era": 4, "cost": 270,
        "prereq": ["medicine"],
        "name": "Kháng sinh & Y tế Công",
        "desc": "Đẩy lùi đại dịch lịch sử và nâng cao tuổi thọ dân cư toàn quốc.",
        "effect_short": "+25% Tăng dân số · -3% Bất ổn",
        "effects": {"pop_growth_bonus": 0.25, "unrest_instant": -3.0},
    },
    {
        "id": "mass_media", "branch": "society", "era": 4, "cost": 310,
        "prereq": ["education"],
        "name": "Truyền thông Đại chúng",
        "desc": "Báo chí và vô tuyến lan truyền tri thức nhanh chóng khắp lãnh thổ.",
        "effect_short": "+20% Nghiên cứu · +100 Điểm Ngoại giao",
        "effects": {"research_mult": 0.20, "influence_bonus": 100},
    },
    {
        "id": "multilateralism", "branch": "society", "era": 5, "cost": 360,
        "prereq": ["pan_nationalism"],
        "name": "Ngoại giao Đa phương",
        "desc": "Thiết lập hệ thống liên minh quốc tế và giảm nhanh tai tiếng chiến tranh.",
        "effect_short": "+220 Điểm Ngoại giao · +20 Uy tín",
        "effects": {"influence_bonus": 220, "prestige": 20},
    },
    {
        "id": "modern_welfare", "branch": "society", "era": 5, "cost": 420,
        "prereq": ["central_banking", "antibiotics"],
        "name": "Nhà nước Phúc lợi Hiện đại",
        "desc": "Hệ thống an sinh toàn diện bảo đảm ổn định xã hội và vị thế cường quốc.",
        "effect_short": "+30 Uy tín · +8% Thuế · -10% Bất ổn",
        "effects": {"prestige": 30, "tax_bonus": 0.08, "unrest_instant": -10.0},
    },
]

TECH_BY_ID = {t["id"]: t for t in TECH_TREE}
TOTAL_TECH_COUNT = len(TECH_TREE)


def ensure_tech_attrs(country):
    """Đảm bảo thuộc tính công nghệ đầy đủ (tương thích hoàn toàn với file save cũ)."""
    if not hasattr(country, "technologies") or not isinstance(country.technologies, list):
        country.technologies = list(getattr(country, "technologies", []) or [])
    if not hasattr(country, "research_points") or country.research_points is None:
        country.research_points = 0.0
    if not hasattr(country, "active_research"):
        country.active_research = None
    # Nếu active_research đã hoàn thành hoặc không tồn tại -> xóa để tự chọn tiếp
    if country.active_research and (country.active_research in country.technologies or country.active_research not in TECH_BY_ID):
        country.active_research = None


def is_tech_available(country, tech_id):
    """Trả về (available: bool, missing_prereq_names: list[str])."""
    ensure_tech_attrs(country)
    tdef = TECH_BY_ID.get(tech_id)
    if not tdef:
        return False, ["Không tồn tại"]
    if tech_id in country.technologies:
        return False, []
    done = set(country.technologies)
    missing = [TECH_BY_ID[p]["name"] for p in tdef.get("prereq", []) if p not in done and p in TECH_BY_ID]
    return (len(missing) == 0), missing


def get_available_techs(country, branch=None):
    """Trả về danh sách công nghệ có thể bắt đầu nghiên cứu ngay."""
    ensure_tech_attrs(country)
    done = set(country.technologies)
    out = []
    for t in TECH_TREE:
        if branch and t["branch"] != branch:
            continue
        if t["id"] in done:
            continue
        if all(p in done for p in t.get("prereq", [])):
            out.append(t)
    return out


def get_tech_modifiers(country):
    """Tổng hợp toàn bộ thưởng thụ động từ các công nghệ đã nghiên cứu của quốc gia."""
    ensure_tech_attrs(country)
    mods = {
        "tax_bonus": 0.0,
        "build_cost_mult": 0.0,
        "pop_growth_bonus": 0.0,
        "research_mult": 0.0,
        "army_off_bonus": 0.0,
        "army_def_bonus": 0.0,
        "navy_bonus": 0.0,
        "air_bonus": 0.0,
        "blockade_bonus": 0.0,
        "influence_bonus": 0,
        "debt_interest_mult": 0.0,
    }
    for tid in country.technologies:
        tdef = TECH_BY_ID.get(tid)
        if not tdef:
            continue
        for k, v in tdef.get("effects", {}).items():
            if k in mods:
                mods[k] += v
    return mods


def calculate_monthly_research_rate(country, game_state=None):
    """Tính tốc độ điểm nghiên cứu mỗi tháng + phân tích nguồn."""
    ensure_tech_attrs(country)
    uni_lvl = 0
    school_lvl = 0
    if hasattr(country, "states"):
        for st in country.states.values():
            if st.owner == country.tag:
                for b in getattr(st, "buildings", []):
                    if b.type == "university":
                        uni_lvl += b.level
                    elif b.type == "school":
                        school_lvl += b.level

    from_lit = max(1.5, getattr(country, "literacy", 0.15) * 8.0)
    from_uni = min(12.0, uni_lvl * 1.1 + school_lvl * 0.25)
    base_pts = from_lit + from_uni

    # Thưởng từ Luật Giáo dục & Tự do Ngôn luận
    laws = getattr(country, "active_laws", {}) or {}
    law_mult = 1.0
    if laws.get("Education System") == "Public Schools":
        law_mult += 0.25
    elif laws.get("Education System") in ("Private Schools", "Religious Schools"):
        law_mult += 0.12
    if laws.get("Free Speech") == "Protected Speech":
        law_mult += 0.15
    elif laws.get("Free Speech") == "No Freedom of Speech":
        law_mult -= 0.10

    # Thưởng từ Công nghệ & Dự án Quốc gia
    tmods = get_tech_modifiers(country)
    tech_mult = 1.0 + tmods["research_mult"]
    proj_mult = 1.15 if ("education_reform" in getattr(country, "completed_projects", set())) else 1.0

    total_pts = max(2.5, round(base_pts * max(0.65, law_mult) * tech_mult * proj_mult, 1))
    return {
        "total": total_pts,
        "from_lit": round(from_lit, 1),
        "from_uni": round(from_uni, 1),
        "uni_lvl": uni_lvl,
        "school_lvl": school_lvl,
        "mult": round(max(0.65, law_mult) * tech_mult * proj_mult, 2),
    }


def select_research(country, tech_id):
    """Người chơi chọn công nghệ để nghiên cứu."""
    ensure_tech_attrs(country)
    ok, missing = is_tech_available(country, tech_id)
    if not ok:
        if tech_id in country.technologies:
            return False, "Công nghệ này đã được nghiên cứu!"
        return False, f"Cần nghiên cứu trước: {', '.join(missing)}"
    country.active_research = tech_id
    return True, f"Đang nghiên cứu: {TECH_BY_ID[tech_id]['name']}"


def get_effective_tech_cost(tech_def, game_state=None):
    base = float(tech_def.get("cost", 120))
    age = getattr(game_state, "current_age", "Age of Industrialisation") if game_state else "Age of Industrialisation"
    mult = 0.9 if age == "Age of Revolution" else (1.05 if age == "Age of Imperialism" else 1.0)
    return max(60.0, round(base * mult, 0))


def _apply_tech_completion_effects(country, tdef):
    eff = tdef.get("effects", {})
    if "gdp_mult" in eff:
        country.gdp = round(country.gdp * eff["gdp_mult"], 1)
    if "prestige" in eff:
        country.prestige += eff["prestige"]
    if "literacy_instant" in eff:
        country.literacy = min(0.99, country.literacy + eff["literacy_instant"])
    if "unrest_instant" in eff:
        country.unrest = max(0.0, min(100.0, getattr(country, "unrest", 5.0) + eff["unrest_instant"]))


def tick_research_monthly(game_state):
    """Cập nhật tiến độ nghiên cứu mỗi tháng cho toàn bộ quốc gia (tôn trọng lựa chọn của người chơi!)."""
    import random
    for tag, country in game_state.countries.items():
        if getattr(country, "is_colonizable", False):
            continue
        ensure_tech_attrs(country)

        avail = get_available_techs(country)
        if not avail:
            country.research_points = 0.0
            country.active_research = None
            continue

        # Nếu chưa chọn công nghệ (hoặc AI) -> tự chọn 1 công nghệ thời kỳ thấp nhất khả dụng
        if not country.active_research or country.active_research not in TECH_BY_ID or country.active_research in country.technologies:
            min_era = min(t["era"] for t in avail)
            era_cands = [t for t in avail if t["era"] == min_era]
            country.active_research = random.choice(era_cands)["id"]

        cur_t = TECH_BY_ID.get(country.active_research)
        if not cur_t:
            continue

        rate = calculate_monthly_research_rate(country, game_state)["total"]
        country.research_points += rate
        cost = get_effective_tech_cost(cur_t, game_state)

        if country.research_points >= cost:
            country.research_points = max(0.0, country.research_points - cost)
            country.technologies.append(cur_t["id"])
            _apply_tech_completion_effects(country, cur_t)
            country.active_research = None

            # Tự chọn công nghệ kế tiếp cho AI (hoặc giữ chờ / tự chuyển mượt cho người chơi)
            nxt_avail = get_available_techs(country)
            if nxt_avail:
                # Ưu tiên cùng nhánh nếu có, ngược lại chọn thời kỳ thấp nhất
                same_br = [t for t in nxt_avail if t["branch"] == cur_t["branch"]]
                pool = same_br if same_br else nxt_avail
                pool.sort(key=lambda x: (x["era"], x["cost"]))
                country.active_research = pool[0]["id"]

            if tag == game_state.player_tag:
                import sys
                ui_m = sys.modules.get("game_ui")
                if ui_m and hasattr(ui_m, "push_toast"):
                    ui_m.push_toast(
                        f"Hoàn thành: {cur_t['name']}",
                        cur_t["effect_short"],
                        color=(115, 215, 250),
                        action="show_research_panel",
                    )
                else:
                    br_nm = dict((b[0], b[1]) for b in TECH_BRANCHES).get(cur_t["branch"], "")
                    game_state.event_queue.append({
                        "title": f"HOÀN THÀNH NGHIÊN CỨU: {cur_t['name'].upper()}!",
                        "desc": (
                            f"Nhánh {br_nm} (Thời kỳ {cur_t['era']}) vừa đạt bước tiến đột phá!\n\n"
                            f"{cur_t['desc']}\n\n"
                            f"Hiệu ứng mở khóa: {cur_t['effect_short']}\n"
                            f"(Nhấn phím [T] hoặc click chỉ số Công nghệ trên HUD để chọn mục tiêu nghiên cứu tiếp theo!)"
                        ),
                        "type": "simple",
                        "effect_text": "Tuyệt vời!",
                    })
