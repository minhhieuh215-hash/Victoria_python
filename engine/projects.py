# ── DỰ ÁN QUỐC GIA (20 DỰ ÁN: 12 ĐẶC THÙ QUỐC GIA / KHU VỰC + 8 DỰ ÁN CHUNG!) ──

PROJECTS = {
    # ════════════════════════════════════════════════════════════════════
    # NHÓM A: DỰ ÁN ĐẶC THÙ THEO QUỐC GIA / KHU VỰC (CHỈ HIỆN VỚI QUỐC GIA PHÙ HỢP!)
    # ════════════════════════════════════════════════════════════════════
    "suez_canal": {
        "name": "Kênh đào Suez",
        "scope": "Đặc thù (Ai Cập / Địa Trung Hải)",
        "eligible_tags": {"EGY", "TUR", "GBR", "FRA", "ITA", "AUS", "ARA"},
        "required_states_any": {"STATE_LOWER_EGYPT", "STATE_SINAI"},
        "cost": 18000, "time": 36,
        "desc": "Đào tuyến hàng hải nối Địa Trung Hải với Biển Đỏ, thu phí thương mại toàn cầu.",
        "requirements": {"tech": "steam_engine", "gdp": 150},
        "effects_desc": "+35 Uy tín, +£240/tháng",
        "effects": {"prestige": 35, "monthly_income": 240},
    },
    "panama_canal": {
        "name": "Kênh đào Panama",
        "scope": "Đặc thù (Châu Mỹ)",
        "eligible_tags": {"USA", "CLM", "GCO", "MEX", "BRZ", "FRA", "GBR", "SPA"},
        "required_states_any": {"STATE_PANAMA"},
        "cost": 22000, "time": 40,
        "desc": "Xẻ eo đất Panama nối liền Đại Tây Dương và Thái Bình Dương.",
        "requirements": {"tech": "steam_engine", "gdp": 200},
        "effects_desc": "+40 Uy tín, +£240/tháng",
        "effects": {"prestige": 40, "monthly_income": 240},
    },
    "transcontinental_railway": {
        "name": "Đường sắt Xuyên Lục địa Bắc Mỹ",
        "scope": "Đặc thù (Mỹ / Canada / Mexico)",
        "eligible_tags": {"USA", "CAN", "HBC", "MEX", "QUE", "ONT", "TEX", "CAL"},
        "cost": 12000, "time": 24,
        "desc": "Nối liền bờ Đông tới bờ Tây Bắc Mỹ, bùng nổ công nghiệp & di cư.",
        "requirements": {"tech": "steam_engine", "gdp": 100},
        "effects_desc": "+15% GDP, +18 Uy tín, +0.2 CSHT",
        "effects": {"gdp_growth_bonus": 0.15, "prestige": 18, "infrastructure": 0.2},
    },
    "trans_siberian_railway": {
        "name": "Đường sắt Xuyên Siberia",
        "scope": "Đặc thù (Nga / Xô Viết)",
        "eligible_tags": {"RUS", "SOV_EMP"},
        "cost": 15000, "time": 30,
        "desc": "Tuyến đường sắt dài nhất hành tinh nối Moscow tới Vladivostok vùng Viễn Đông.",
        "requirements": {"tech": "steam_engine", "gdp": 120},
        "effects_desc": "+16% GDP, +22 Uy tín, +12k Quân",
        "effects": {"gdp_growth_bonus": 0.16, "prestige": 22, "manpower": 12000},
    },
    "kiel_canal": {
        "name": "Kênh đào Kiel & Công nghiệp Ruhr",
        "scope": "Đặc thù (Đức / Phổ / Bắc Âu)",
        "eligible_tags": {"PRU", "GER", "AUS", "DEN", "SCA", "BAV", "SAX", "HAN", "HRE"},
        "cost": 12000, "time": 24,
        "desc": "Kết nối Biển Bắc với Biển Baltic và hiện đại hóa lò luyện thép vùng Ruhr.",
        "requirements": {"tech": "steam_engine", "gdp": 100},
        "effects_desc": "+25 Uy tín, +£160/tháng, +12% GDP",
        "effects": {"prestige": 25, "monthly_income": 160, "gdp_growth_bonus": 0.12},
    },
    "eiffel_world_fair": {
        "name": "Tháp Eiffel & Triển lãm Thế giới",
        "scope": "Đặc thù (Pháp / Tây Âu)",
        "eligible_tags": {"FRA", "BEL", "NET", "UNL", "SWI", "EUR"},
        "cost": 9500, "time": 18,
        "desc": "Xây dựng kiệt tác kiến trúc thép & tổ chức Triển lãm Thế giới khẳng định vị thế văn minh.",
        "requirements": {"gdp": 120},
        "effects_desc": "+45 Uy tín, +10% GDP, +2% Học thức",
        "effects": {"prestige": 45, "gdp_growth_bonus": 0.10, "literacy_gain": 0.02},
    },
    "royal_dreadnought": {
        "name": "Chương trình Hạm đội Dreadnought",
        "scope": "Đặc thù (Anh / Đế quốc Biển)",
        "eligible_tags": {"GBR", "AST", "NSW", "CAN", "BIC", "NET", "SPA", "POR"},
        "cost": 14000, "time": 24,
        "desc": "Chế tạo thế hệ thiết giáp hạm bọc thép tối tân thống trị mọi tuyến đường biển.",
        "requirements": {"gdp": 150},
        "effects_desc": "+35 Uy tín, +15k Quân, +20% Sức mạnh",
        "effects": {"prestige": 35, "manpower": 15000, "army_combat_modifier": 0.2},
    },
    "meiji_modernization": {
        "name": "Minh Trị Duy Tân (Phú Quốc Cường Binh)",
        "scope": "Đặc thù (Nhật Bản / Triều Tiên)",
        "eligible_tags": {"JAP", "KOR", "EAF_EMP"},
        "cost": 6500, "time": 20,
        "desc": "Hiện đại hóa toàn diện công nghiệp, quân đội và giáo dục theo chuẩn phương Tây.",
        "requirements": {},
        "effects_desc": "+18% GDP, +25 Uy tín, +5% Học thức",
        "effects": {"gdp_growth_bonus": 0.18, "prestige": 25, "literacy_gain": 0.05},
    },
    "red_river_dykes": {
        "name": "Đại Công trình Đê điều & Kinh thành Huế",
        "scope": "Đặc thù (Đại Nam / Đông Nam Á)",
        "eligible_tags": {"DAI", "INC", "SIA", "BUR", "CAM", "LUA", "JOH", "ACE", "DEI", "PHI", "SEA_FED", "IDN"},
        "cost": 4200, "time": 16,
        "desc": "Kiên cố hóa đê điều châu thổ, mở rộng hải cảng và củng cố pháo đài phòng thủ.",
        "requirements": {},
        "effects_desc": "+12% GDP, +20 Uy tín, +8k Quân",
        "effects": {"gdp_growth_bonus": 0.12, "prestige": 20, "manpower": 8000},
    },
    "self_strengthening": {
        "name": "Tự Cường Vận Động (Dương Vụ)",
        "scope": "Đặc thù (Đại Thanh / Trung Hoa)",
        "eligible_tags": {"CHI", "TIB", "EAF_EMP"},
        "cost": 11000, "time": 24,
        "desc": "Lập xưởng đóng tàu, công binh xưởng hiện đại và canh tân triều đình.",
        "requirements": {},
        "effects_desc": "+14% GDP, +20k Quân, +4% Học thức",
        "effects": {"gdp_growth_bonus": 0.14, "manpower": 20000, "literacy_gain": 0.04},
    },
    "tanzimat_reforms": {
        "name": "Cải cách Tanzimat & Đường sắt Baghdad",
        "scope": "Đặc thù (Ottoman / Trung Đông)",
        "eligible_tags": {"TUR", "EGY", "PER", "AFG", "ARA", "TUR_EMP", "PER_EMP"},
        "cost": 8000, "time": 20,
        "desc": "Cải tổ hành chính đế quốc và xây tuyến đường sắt chiến lược nối Anatolia tới Vịnh Ba Tư.",
        "requirements": {},
        "effects_desc": "+14% GDP, +22 Uy tín, +10k Quân",
        "effects": {"gdp_growth_bonus": 0.14, "prestige": 22, "manpower": 10000},
    },
    "amazon_rubber_boom": {
        "name": "Khai phá Lưu vực Amazon & Đường sắt Andes",
        "scope": "Đặc thù (Nam Mỹ)",
        "eligible_tags": {"BRZ", "ARG", "CHL", "PEU", "CLM", "VNZ", "BOL", "ECU", "GCO", "SAM"},
        "cost": 7500, "time": 20,
        "desc": "Mở mang đồn điền cao su, cà phê và tuyến vận tải vượt dãy Andes.",
        "requirements": {},
        "effects_desc": "+16% GDP, +20 Uy tín, +0.2 CSHT",
        "effects": {"gdp_growth_bonus": 0.16, "prestige": 20, "infrastructure": 0.2},
    },

    # ════════════════════════════════════════════════════════════════════
    # NHÓM B: 8 DỰ ÁN QUỐC GIA CHUNG (MỌI QUỐC GIA ĐỀU CÓ THỂ TRIỂN KHAI)
    # ════════════════════════════════════════════════════════════════════
    "education_reform": {
        "name": "Cải cách Giáo dục Toàn diện",
        "scope": "Dự án Chung",
        "cost": 3500, "time": 14,
        "desc": "Đầu tư trường công lập, viện hàn lâm và chương trình xóa mù chữ quốc gia.",
        "requirements": {},
        "effects_desc": "+3% Học thức tức thì, +10% Nghiên cứu",
        "effects": {"literacy_gain": 0.03, "research_speed": 0.1},
    },
    "agricultural_mechanization": {
        "name": "Cơ giới hóa Nông nghiệp",
        "scope": "Dự án Chung",
        "cost": 6000, "time": 18,
        "desc": "Ứng dụng máy cày hơi nước và phân bón hiện đại giúp tăng mạnh sản lượng lương thực.",
        "requirements": {"tech": "steam_engine"},
        "effects_desc": "+Tăng dân số nhanh, +5% Thuế GDP",
        "effects": {"pop_growth_bonus": 0.0005, "tax_efficiency": 0.05},
    },
    "military_mobilization": {
        "name": "Tổng động viên & Bộ Tổng Tham mưu",
        "scope": "Dự án Chung",
        "cost": 7500, "time": 14,
        "desc": "Chuẩn hóa sĩ quan tham mưu, kho vũ khí dự trữ và lực lượng động viên nhanh.",
        "requirements": {},
        "effects_desc": "+10k Quân tức thì, +20% Sức chiến đấu",
        "effects": {"manpower": 10000, "army_combat_modifier": 0.2},
    },
    "industrial_subsidies": {
        "name": "Trợ cấp Phát triển Công nghiệp Nặng",
        "scope": "Dự án Chung",
        "cost": 9000, "time": 18,
        "desc": "Cấp vốn ưu đãi mở rộng các nhà máy dệt, luyện thép và cơ khí chế tạo.",
        "requirements": {"gdp": 40},
        "effects_desc": "+10% Sản lượng nhà máy, +8% GDP",
        "effects": {"factory_efficiency": 0.1, "gdp_growth_bonus": 0.08},
    },
    "central_bank": {
        "name": "Thành lập Ngân hàng Trung ương",
        "scope": "Dự án Chung",
        "cost": 8500, "time": 18,
        "desc": "Chuẩn hóa bản vị vàng, ổn định tín dụng và gia tăng nguồn thu tài chính.",
        "requirements": {"gdp": 60},
        "effects_desc": "+£140/tháng, +15 Uy tín",
        "effects": {"monthly_income": 140, "prestige": 15},
    },
    "national_telegraph": {
        "name": "Mạng lưới Điện báo Quốc gia",
        "scope": "Dự án Chung",
        "cost": 5500, "time": 15,
        "desc": "Phủ sóng đường dây điện báo nối thủ đô tới mọi tỉnh biên giới, giảm chi phí quản trị.",
        "requirements": {},
        "effects_desc": "+15 Uy tín, +2% Học thức, +6% GDP",
        "effects": {"prestige": 15, "literacy_gain": 0.02, "gdp_growth_bonus": 0.06},
    },
    "public_sanitation": {
        "name": "Hệ thống Cấp thoát nước & Y tế Đô thị",
        "scope": "Dự án Chung",
        "cost": 6500, "time": 16,
        "desc": "Xây bệnh viện trung ương và hệ thống vệ sinh đô thị chống dịch bệnh.",
        "requirements": {},
        "effects_desc": "+3% Dân số tức thì, +12 Uy tín",
        "effects": {"pop_boost_pct": 0.03, "prestige": 12},
    },
    "national_electrification": {
        "name": "Kế hoạch Điện khí hóa Toàn quốc",
        "scope": "Dự án Chung",
        "cost": 14000, "time": 24,
        "desc": "Xây dựng lưới điện quốc gia chiếu sáng đô thị và vận hành dây chuyền nhà máy hiện đại.",
        "requirements": {"gdp": 120},
        "effects_desc": "+16% GDP, +25 Uy tín",
        "effects": {"gdp_growth_bonus": 0.16, "prestige": 25},
    },
}


def is_project_available_for_country(country, project_key, game_state=None):
    """Kiểm tra dự án có phù hợp với quốc gia / khu vực hiện tại hay không."""
    proj = PROJECTS.get(project_key)
    if not proj or not country:
        return False
    elig_tags = proj.get("eligible_tags")
    req_states = proj.get("required_states_any")
    if not elig_tags and not req_states:
        return True
    if elig_tags and country.tag in elig_tags:
        return True
    if req_states and game_state is not None:
        my_st = set(getattr(country, "states", {}).keys())
        if my_st & req_states:
            return True
    return False


def get_available_projects(country, game_state=None):
    """Trả về danh sách (project_key, project_dict) dành riêng cho quốc gia hiện tại (Đặc thù lên đầu, Chung phía sau)."""
    res = []
    for pk, pdata in PROJECTS.items():
        if is_project_available_for_country(country, pk, game_state):
            res.append((pk, pdata))
    return res


def ensure_project_attrs(country):
    """Đảm bảo quốc gia có đầy đủ thuộc tính dự án để tránh lỗi lưu/tải."""
    if not hasattr(country, "active_project"):
        country.active_project = None
    if not hasattr(country, "project_progress"):
        country.project_progress = 0
    if not hasattr(country, "project_time_needed"):
        country.project_time_needed = 0
    if not hasattr(country, "completed_projects"):
        country.completed_projects = []


def start_project(country, project_key, game_state=None):
    """Bắt đầu thực hiện một dự án quốc gia."""
    ensure_project_attrs(country)
    if country.active_project:
        return False
    if not is_project_available_for_country(country, project_key, game_state):
        return False

    proj = PROJECTS.get(project_key)
    if not proj or country.treasury < proj["cost"]:
        return False

    req = proj.get("requirements", {})
    req_tech = req.get("tech")
    if req_tech and req_tech not in getattr(country, "technologies", []):
        return False

    req_gdp = req.get("gdp")
    if req_gdp and country.gdp < req_gdp:
        return False

    country.treasury -= proj["cost"]
    country.active_project = project_key
    country.project_progress = 0
    country.project_time_needed = proj["time"]
    return True


def cancel_project(country):
    """Hủy dự án đang thực hiện, hoàn trả 50% chi phí."""
    ensure_project_attrs(country)
    if not country.active_project:
        return False

    proj = PROJECTS.get(country.active_project)
    if proj:
        country.treasury += int(proj["cost"] * 0.5)

    country.active_project = None
    country.project_progress = 0
    country.project_time_needed = 0
    return True
