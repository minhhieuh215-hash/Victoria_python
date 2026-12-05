"""
engine/focus_tree.py
Hệ thống Cây Trọng tâm Quốc gia (National Focus Tree kiểu HOI4) — Bước 2!
Mỗi quốc gia lớn & khu vực có chuỗi 9 Trọng tâm riêng chia làm 3 nhánh:
- econ (Kinh tế & Hạ tầng)
- pol  (Chính trị & Cải cách)
- mil  (Quân sự & Tham vọng Lịch sử)

Các quốc gia khác dùng Cây Trọng tâm Khu vực / Tiêu chuẩn (GENERIC) với đầy đủ thưởng thiết thực.
"""

FOCUS_BRANCH_META = [
    ("econ", "Kinh tế & Hạ tầng",    (230, 180, 75)),
    ("pol",  "Chính trị & Cải cách", (115, 195, 240)),
    ("mil",  "Quân sự & Mục tiêu",   (235, 110, 100)),
]

USA_FOCUS_ERAS = [
    {"id": 1,  "short": "1836–60", "title": "1836–1860 · Bành trướng Lục địa",        "min_year": 1836},
    {"id": 2,  "short": "1861–77", "title": "1861–1877 · Nội chiến & Tái thiết",      "min_year": 1861},
    {"id": 3,  "short": "1877–00", "title": "1877–1900 · Thời đại Mạ vàng",           "min_year": 1877},
    {"id": 4,  "short": "1900–29", "title": "1900–1929 · Tiến bộ & Thế chiến I",      "min_year": 1900},
    {"id": 5,  "short": "1929–45", "title": "1929–1945 · Khủng hoảng & Thế chiến II", "min_year": 1929},
    {"id": 6,  "short": "1945–60", "title": "1945–1960 · Đầu Chiến tranh Lạnh",       "min_year": 1945},
    {"id": 7,  "short": "1957–75", "title": "1957–1975 · Cạnh tranh Siêu cường",      "min_year": 1957},
    {"id": 8,  "short": "1971–91", "title": "1971–1991 · Khủng hoảng & Chuyển mình",  "min_year": 1971},
    {"id": 9,  "short": "1991–07", "title": "1991–2007 · Toàn cầu hóa",               "min_year": 1991},
    {"id": 10, "short": "2008+",   "title": "2008+ · Thời đại Hiện nay",              "min_year": 2008},
]

# ── CÂY TRỌNG TÂM ĐẶC THÙ THEO QUỐC GIA (MỖI NƯỚC 9 TRỌNG TÂM · 3 NHÁNH) ──
COUNTRY_FOCUS_TREES = {
    "PRU": [
        {"id": "pru_zollverein", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Liên minh Thuế quan Zollverein", "desc": "Xóa rào cản thuế quan nội địa Đức, thu hút vốn công nghiệp.",
         "effect_short": "+£350 · +12% GDP · +15 Uy tín",
         "effects": {"treasury": 350, "gdp_mult": 1.12, "prestige": 15}},
        {"id": "pru_ruhr_industry", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["pru_zollverein"],
         "name": "Công nghiệp hóa Vùng Ruhr", "desc": "Mở rộng mỏ than, luyện thép & công xưởng nặng ở Rhineland.",
         "effect_short": "+1 Nhà máy Thép · +1 Mỏ Than · +15% GDP",
         "effects": {"gdp_mult": 1.15, "prestige": 15, "grant_buildings": ["steel_mill", "coal_mine"]}},
        {"id": "pru_krupp_railway", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["pru_ruhr_industry"],
         "name": "Đường sắt & Công nghiệp Krupp", "desc": "Xây dựng mạng lưới đường sắt huyết mạch và đại bác thép Krupp.",
         "effect_short": "+£500 · +1 Đường sắt · +40đ Nghiên cứu",
         "effects": {"treasury": 500, "research": 40, "prestige": 20, "grant_buildings": ["railway"]}},

        {"id": "pru_humboldt_acad", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Cải cách Giáo dục Humboldt", "desc": "Đầu tư hệ thống đại học và phổ cập khoa học kỹ thuật Phổ.",
         "effect_short": "+4% Học thức · +60đ Nghiên cứu · +1 Đại học",
         "effects": {"literacy": 0.04, "research": 60, "grant_buildings": ["university"]}},
        {"id": "pru_bismarck_state", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["pru_humboldt_acad"],
         "name": "Hiến pháp & Bộ máy Sắt", "desc": "Hiện đại hóa bộ máy hành chính nhà nước và giảm bất ổn nội bộ.",
         "effect_short": "Luật Bổ nhiệm · +25 Uy tín · -5% Bất ổn",
         "effects": {"prestige": 25, "unrest": -5.0, "set_law": ("Bureaucracy", "Appointed Bureaucrats")}},
        {"id": "pru_german_nationalism", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["pru_bismarck_state"],
         "name": "Ngọn cờ Thống nhất Đức", "desc": "Thúc đẩy tinh thần dân tộc Bắc Đức để sẵn sàng thành lập German Empire.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín · +20 QH chư hầu Đức",
         "effects": {"prestige": 35, "unlock_tech": "nationalism", "boost_region_rel": (["HAN", "BAV", "SAX", "WUR", "BAD", "HES"], 20)}},

        {"id": "pru_general_staff", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Bộ Tổng Tham mưu Moltke", "desc": "Chuẩn hóa tác chiến cơ động & huấn luyện sĩ quan tinh nhuệ Phổ.",
         "effect_short": "Học thuyết Tinh nhuệ · +15 Uy tín · +35đ Nghiên cứu",
         "effects": {"prestige": 15, "research": 35, "doctrine": "elite"}},
        {"id": "pru_schleswig", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["pru_general_staff"],
         "name": "Vấn đề Schleswig-Holstein", "desc": "Tập trung hỏa lực chuẩn bị thu hồi các bang Bắc Đức chiến lược.",
         "effect_short": "+12k Quân tinh nhuệ · Cấp Core Schleswig · +20 Uy tín",
         "effects": {"army": 12000, "prestige": 20, "claim_states": ["STATE_SCHLESWIG_HOLSTEIN", "STATE_POMERANIA"]}},
        {"id": "pru_blood_and_iron", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["pru_schleswig"],
         "name": "Chính sách Sắt và Máu", "desc": "Hoàn tất chuẩn bị quân sự tối đa để thống nhất Đức và đối đầu đại cường.",
         "effect_short": "+1 Học viện Quân sự · +25 Uy tín · +£400",
         "effects": {"treasury": 400, "prestige": 25, "grant_buildings": ["military_academy"], "claim_states": ["STATE_BAVARIA", "STATE_WURTTEMBERG", "STATE_BADEN", "STATE_ALSACE_LORRAINE"]}},
    ],

    "DAI": [
        # ── THỜI KỲ 1 (1836–1860) ──
        {"id": "dai_minh_mang_econ", "era": 1, "min_year": 1836, "branch": "econ", "tier": 1, "turns": 8, "prereq": [],
         "name": "Khẩn hoang & Thủy lợi", "desc": "Mở rộng đê điều Bắc Bộ và khai khẩn đất mới đồng bằng sông Cửu Long.",
         "effect_short": "+£300 · +12% GDP · +1 Trang trại Lúa mì",
         "effects": {"treasury": 300, "gdp_mult": 1.12, "grant_buildings": ["rye_farm"]}},
        {"id": "dai_da_nang_port", "era": 1, "min_year": 1842, "branch": "econ", "tier": 2, "turns": 10, "prereq": ["dai_minh_mang_econ"],
         "name": "Thương cảng Đà Nẵng - Gia Định", "desc": "Phát triển đóng tàu, thương mại biển và khai thác than Hòn Gai.",
         "effect_short": "+1 Cảng biển · +1 Mỏ Than · +20 Uy tín",
         "effects": {"prestige": 20, "gdp_mult": 1.10, "grant_buildings": ["port", "coal_mine"]}},
        {"id": "dai_quoc_tu_giam", "era": 1, "min_year": 1836, "branch": "pol", "tier": 1, "turns": 8, "prereq": [],
         "name": "Canh tân Quốc Tử Giám", "desc": "Kết hợp Nho học truyền thống với khoa học kỹ thuật phương Tây.",
         "effect_short": "+5% Học thức · +65đ Nghiên cứu · +1 Trường Phổ thông",
         "effects": {"literacy": 0.05, "research": 65, "grant_buildings": ["school"]}},
        {"id": "dai_centralize_court", "era": 1, "min_year": 1842, "branch": "pol", "tier": 2, "turns": 10, "prereq": ["dai_quoc_tu_giam"],
         "name": "Cải cách Hành chính Triều đình", "desc": "Thống nhất luật lệ hành chính toàn quốc, tăng thu thuế công minh.",
         "effect_short": "+£350 · +20 Uy tín · -6% Bất ổn",
         "effects": {"treasury": 350, "prestige": 20, "unrest": -6.0, "set_law": ("Bureaucracy", "Appointed Bureaucrats")}},
        {"id": "dai_navy_reform", "era": 1, "min_year": 1836, "branch": "mil", "tier": 1, "turns": 8, "prereq": [],
         "name": "Thủy quân Tự cường", "desc": "Đóng chiến thuyền tuần dương bảo vệ bờ biển và đường hàng hải Biển Đông.",
         "effect_short": "+4 Tàu Frigate · +15 Uy tín",
         "effects": {"prestige": 15, "grant_ships": ("cap", 4)}},
        {"id": "dai_indochina_claims", "era": 1, "min_year": 1845, "branch": "mil", "tier": 2, "turns": 12, "prereq": ["dai_navy_reform"],
         "name": "Mở rộng Ảnh hưởng Đông Dương", "desc": "Củng cố ảnh hưởng tại Chân Lạp & Vạn Tượng, mở rộng phòng tuyến Tây.",
         "effect_short": "+10k Quân tinh nhuệ · Cấp Core Cambodia & Laos",
         "effects": {"army": 10000, "prestige": 20, "claim_states": ["STATE_CAMBODIA", "STATE_LAOS"]}},

        # ── THỜI KỲ 2 (1861–1890) ──
        {"id": "dai_industrial_indochina", "era": 2, "min_year": 1861, "branch": "econ", "tier": 1, "turns": 16, "prereq": [],
         "cost": {"treasury": 250},
         "name": "Công nghiệp hóa Đại Nam", "desc": "Xây dựng nhà máy dệt, luyện thép và hiện đại hóa hạ tầng.",
         "effect_short": "+£500 · +15% GDP · +65đ Nghiên cứu",
         "effects": {"treasury": 500, "gdp_mult": 1.15, "research": 65, "grant_buildings": ["steel_mill"]}},
        {"id": "dai_viet_awakening", "era": 2, "min_year": 1865, "branch": "pol", "tier": 1, "turns": 16, "prereq": [],
         "name": "Canh tân Nguyễn Trường Tộ", "desc": "Mở cửa giao thương, cải cách giáo dục và thúc đẩy tự cường dân tộc.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín · +4% Học thức",
         "effects": {"prestige": 35, "literacy": 0.04, "unlock_tech": "nationalism"}},
        {"id": "dai_resist_colonial", "era": 2, "min_year": 1862, "branch": "mil", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 200},
         "name": "Thành đồng Tổ quốc", "desc": "Hiện đại hóa pháo đài phòng thủ & quân đội chính quy đối trọng thực dân.",
         "effect_short": "+1 Pháo đài · +1 Học viện · +30 Uy tín",
         "effects": {"prestige": 30, "grant_buildings": ["fort", "military_academy"], "doctrine": "elite"}},

        # ── THỜI KỲ 3 (1891–1918) ──
        {"id": "dai_trans_viet_rail", "era": 3, "min_year": 1895, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 350},
         "name": "Đường sắt Xuyên Việt", "desc": "Kết nối Hà Nội – Huế – Sài Gòn bằng tuyến hỏa xa huyết mạch.",
         "effect_short": "Mở CN Đường sắt · +18% GDP · +1 Đường sắt",
         "effects": {"unlock_tech": "railway", "gdp_mult": 1.18, "grant_buildings": ["railway"]}},
        {"id": "dai_dong_du", "era": 3, "min_year": 1905, "branch": "pol", "tier": 1, "turns": 16, "prereq": [],
         "name": "Phong trào Đông Du & Duy Tân", "desc": "Cử nhân tài du học kỹ thuật mới và chấn hưng dân trí.",
         "effect_short": "+6% Học thức · +120đ Nghiên cứu · +25 Uy tín",
         "effects": {"literacy": 0.06, "research": 120, "prestige": 25}},
        {"id": "dai_modern_corps", "era": 3, "min_year": 1900, "branch": "mil", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Chính quy hóa Lục quân", "desc": "Trang bị súng trường hiện đại và pháo binh cơ động.",
         "effect_short": "+20k Quân · +25 Uy tín · +1 NM Vũ khí",
         "effects": {"army": 20000, "prestige": 25, "grant_buildings": ["arms_industry"]}},

        # ── THỜI KỲ 4 (1919–1945) ──
        {"id": "dai_hydro_power", "era": 4, "min_year": 1925, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 450},
         "name": "Điện khí hóa Đô thị", "desc": "Xây dựng các nhà máy điện và công nghiệp nhẹ trên cả nước.",
         "effect_short": "+20% GDP · +1 Nhà máy Điện · +80đ NC",
         "effects": {"gdp_mult": 1.20, "research": 80, "grant_buildings": ["power_plant"]}},
        {"id": "dai_constitution_1945", "era": 4, "min_year": 1936, "branch": "pol", "tier": 1, "turns": 18, "prereq": [],
         "name": "Khẳng định Chủ quyền Độc lập", "desc": "Củng cố thể chế tự chủ, đoàn kết toàn dân vượt qua Thế chiến II.",
         "effect_short": "+45 Uy tín · -8% Bất ổn · +4% Dân số",
         "effects": {"prestige": 45, "unrest": -8.0, "pop_mult": 1.04}},
        {"id": "dai_air_defense", "era": 4, "min_year": 1938, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 400},
         "name": "Phòng không & Chiến tranh Nhân dân", "desc": "Xây dựng lực lượng phòng không và quân đội cơ động.",
         "effect_short": "+25k Quân · +8 Tiêm kích · +25 Uy tín",
         "effects": {"army": 25000, "grant_air": ("fighter", 8), "prestige": 25}},

        # ── THỜI KỲ 5 (1945–1991) ──
        {"id": "dai_doi_moi_1986", "era": 5, "min_year": 1986, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 500},
         "name": "Công cuộc Đổi Mới (1986)", "desc": "Mở cửa kinh tế thị trường định hướng, thu hút đầu tư nước ngoài.",
         "effect_short": "+35% GDP · +1 Ngân hàng · +35 Uy tín",
         "effects": {"gdp_mult": 1.35, "prestige": 35, "grant_buildings": ["bank"]}},
        {"id": "dai_postwar_reconstruction", "era": 5, "min_year": 1954, "branch": "pol", "tier": 1, "turns": 24, "prereq": [],
         "name": "Tái thiết & Phổ cập Đại học", "desc": "Phát triển y tế, giáo dục đại học và ổn định xã hội hậu chiến.",
         "effect_short": "+6% Học thức · -10% Bất ổn · +1 Bệnh viện",
         "effects": {"literacy": 0.06, "unrest": -10.0, "grant_buildings": ["hospital", "university"]}},
        {"id": "dai_regional_security", "era": 5, "min_year": 1965, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 450},
         "name": "Hiện đại hóa Ba Quân chủng", "desc": "Trang bị hải quân hộ tống và không quân phản lực bảo vệ Biển Đông.",
         "effect_short": "+4 Tàu Chiến · +10 Tiêm kích · +30 UT",
         "effects": {"grant_ships": ("cap", 4), "grant_air": ("fighter", 10), "prestige": 30}},

        # ── THỜI KỲ 6 (1991–2026+) ──
        {"id": "dai_wto_integration", "era": 6, "min_year": 1995, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 600},
         "name": "Hội nhập ASEAN & WTO", "desc": "Trở thành mắt xích sản xuất và xuất khẩu quan trọng của thế giới.",
         "effect_short": "+30% GDP · +40 Uy tín · +1 Cảng biển",
         "effects": {"gdp_mult": 1.30, "prestige": 40, "grant_buildings": ["port"]}},
        {"id": "dai_digital_vietnam_2026", "era": 6, "min_year": 2015, "branch": "pol", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 700, "research": 100},
         "name": "Chuyển đổi Số & Bán dẫn (2026)", "desc": "Phát triển hạ tầng số, bán dẫn và năng lượng sạch hướng tới 2026.",
         "effect_short": "+300đ Nghiên cứu · +24% GDP · +50 Uy tín",
         "effects": {"research": 300, "gdp_mult": 1.24, "prestige": 50}},
        {"id": "dai_modern_defense_2026", "era": 6, "min_year": 2010, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 650},
         "name": "Quốc phòng Công nghệ cao", "desc": "Hiện đại hóa hải – không quân và công nghiệp quốc phòng tự chủ.",
         "effect_short": "+6 Tàu Chiến · +12 Chiến đấu cơ · +40 UT",
         "effects": {"grant_ships": ("cap", 6), "grant_air": ("fighter", 12), "prestige": 40}},
    ],

    "GBR": [
        {"id": "gbr_workshop_world", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Công xưởng của Thế giới", "desc": "Tăng tốc công nghiệp dệt, than và cơ khí tại Anh quốc.",
         "effect_short": "+£500 · +12% GDP · +1 Nhà máy Dệt",
         "effects": {"treasury": 500, "gdp_mult": 1.12, "grant_buildings": ["textile_mill"]}},
        {"id": "gbr_rail_mania", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["gbr_workshop_world"],
         "name": "Cơn sốt Đường sắt Đế quốc", "desc": "Phủ kín đường sắt toàn đảo Anh và mở khóa công nghệ Đường sắt.",
         "effect_short": "Mở CN Đường sắt · +20 Uy tín · +15% GDP",
         "effects": {"gdp_mult": 1.15, "prestige": 20, "unlock_tech": "railway"}},
        {"id": "gbr_city_london", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["gbr_rail_mania"],
         "name": "Trung tâm Tài chính London", "desc": "Biến London thành trung tâm ngân hàng và đầu tư toàn cầu.",
         "effect_short": "+£900 · +1 Ngân hàng · +25 Uy tín",
         "effects": {"treasury": 900, "prestige": 25, "grant_buildings": ["bank"]}},

        {"id": "gbr_reform_act", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Cải cách Nghị viện & Tri thức", "desc": "Mở rộng học vấn và củng cố nền chính trị đại nghị Anh.",
         "effect_short": "+3% Học thức · +60đ Nghiên cứu · +15 Uy tín",
         "effects": {"literacy": 0.03, "research": 60, "prestige": 15}},
        {"id": "gbr_pax_britannica", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["gbr_reform_act"],
         "name": "Hòa bình Anh quốc (Pax Britannica)", "desc": "Tăng quan hệ với các chư hầu thuộc địa & giảm tai tiếng quốc tế.",
         "effect_short": "-15 Tai tiếng · +25 Uy tín · +15 QH chư hầu",
         "effects": {"infamy": -15.0, "prestige": 25, "boost_subjects_rel": 15}},
        {"id": "gbr_imperial_federation", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["gbr_pax_britannica"],
         "name": "Liên hiệp Đế quốc Thịnh vượng", "desc": "Gắn kết kinh tế và khoa học giữa mẫu quốc và các tự trị.",
         "effect_short": "+45 Uy tín · +12% GDP · +50đ Nghiên cứu",
         "effects": {"prestige": 45, "gdp_mult": 1.12, "research": 50}},

        {"id": "gbr_rule_britannia", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Rule, Britannia!", "desc": "Giữ vững hạm đội lớn nhất thế giới làm chủ mọi đại dương.",
         "effect_short": "+6 Tàu Chiến · +1 Xưởng tàu · +20 Uy tín",
         "effects": {"prestige": 20, "grant_ships": ("cap", 6), "grant_buildings": ["shipyard"]}},
        {"id": "gbr_ironclad_fleet", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["gbr_rule_britannia"],
         "name": "Hạm đội Thiết giáp Hoàng gia", "desc": "Hiện đại hóa hải quân sang kỷ nguyên tàu bọc sắt chạy hơi nước.",
         "effect_short": "Mở CN Thiết giáp hạm · +25 Uy tín",
         "effects": {"prestige": 25, "unlock_tech": "ironclads"}},
        {"id": "gbr_global_garrison", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["gbr_ironclad_fleet"],
         "name": "Pháo đài Hải ngoại Đế quốc", "desc": "Tăng cường quân chính quy viễn chinh tinh nhuệ bảo vệ thuộc địa.",
         "effect_short": "+15k Quân tinh nhuệ · Học thuyết Tinh nhuệ · +30 UT",
         "effects": {"army": 15000, "prestige": 30, "doctrine": "elite"}},
    ],

    "FRA": [
        {"id": "fra_paris_banks", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Hiện đại hóa Ngân hàng Pháp", "desc": "Huy động tín dụng phục vụ công nghiệp đường sắt và thương mại.",
         "effect_short": "+£450 · +12% GDP · +1 Ngân hàng",
         "effects": {"treasury": 450, "gdp_mult": 1.12, "grant_buildings": ["bank"]}},
        {"id": "fra_haussmann", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["fra_paris_banks"],
         "name": "Đại công trình Paris Haussmann", "desc": "Xây dựng lại thủ đô Paris rực rỡ, thúc đẩy uy tín văn hóa Pháp.",
         "effect_short": "+35 Uy tín · +15% GDP · +1 Đại học",
         "effects": {"prestige": 35, "gdp_mult": 1.15, "grant_buildings": ["university"]}},
        {"id": "fra_industrial_giant", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["fra_haussmann"],
         "name": "Siêu cường Công nghiệp Lục địa", "desc": "Điện khí hóa và đẩy mạnh chế tạo máy móc hiện đại.",
         "effect_short": "+£600 · +55đ Nghiên cứu · +1 Nhà máy Thép",
         "effects": {"treasury": 600, "research": 55, "grant_buildings": ["steel_mill"]}},

        {"id": "fra_acad_sciences", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Viện Hàn lâm Khoa học Paris", "desc": "Mở rộng giáo dục thế tục và thúc đẩy các phát minh khoa học.",
         "effect_short": "+4% Học thức · +70đ Nghiên cứu",
         "effects": {"literacy": 0.04, "research": 70}},
        {"id": "fra_civil_code", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["fra_acad_sciences"],
         "name": "Kế thừa Bộ luật Dân sự Napoléon", "desc": "Chuẩn hóa hành chính và khơi dậy chủ nghĩa dân tộc Pháp.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +25 Uy tín · -5% Bất ổn",
         "effects": {"unlock_tech": "nationalism", "prestige": 25, "unrest": -5.0}},
        {"id": "fra_concert_europe", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["fra_civil_code"],
         "name": "Ảnh hưởng Toàn cầu La Francophonie", "desc": "Khẳng định vị thế dẫn đầu văn hóa và ngoại giao châu Âu.",
         "effect_short": "+40 Uy tín · -12 Tai tiếng",
         "effects": {"prestige": 40, "infamy": -12.0}},

        {"id": "fra_maghreb", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Chiến dịch Bắc Phi", "desc": "Củng cố quân đồn trú Địa Trung Hải và khẳng định chủ quyền Bắc Phi.",
         "effect_short": "+12k Quân · Cấp Core Algeria & Tunis · +15 UT",
         "effects": {"army": 12000, "prestige": 15, "claim_states": ["STATE_ALGIERS", "STATE_CONSTANTINE", "STATE_TUNIS"]}},
        {"id": "fra_natural_borders", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["fra_maghreb"],
         "name": "Biên giới Tự nhiên Sông Rhine", "desc": "Chuẩn bị binh lực bảo vệ biên giới phía Đông và vùng Alsace.",
         "effect_short": "+1 Pháo đài · +20 Uy tín · Cấp Core Rhineland",
         "effects": {"prestige": 20, "grant_buildings": ["fort"], "claim_states": ["STATE_RHINELAND", "STATE_WALLONIA"]}},
        {"id": "fra_grande_armee", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["fra_natural_borders"],
         "name": "Phục hưng Đại Quân (La Grande Armée)", "desc": "Tái lập sức mạnh lục quân & hải quân tối tân hàng đầu châu Âu.",
         "effect_short": "+4 Tàu Chiến · Học thuyết Tinh nhuệ · +35 UT",
         "effects": {"prestige": 35, "grant_ships": ("cap", 4), "doctrine": "elite"}},
    ],

    "RUS": [
        {"id": "rus_serf_reform", "branch": "pol", "tier": 1, "turns": 4, "prereq": [],
         "name": "Giải phóng Nông nô", "desc": "Xóa bỏ chế độ nông nô lạc hậu, giải phóng lực lượng lao động Nga.",
         "effect_short": "Luật Tá điền · +3% Học thức · +20 Uy tín",
         "effects": {"set_law": ("Land Reform", "Tenant Farmers"), "literacy": 0.03, "prestige": 20}},
        {"id": "rus_orthodox_unity", "branch": "pol", "tier": 2, "turns": 3, "prereq": ["rus_serf_reform"],
         "name": "Bộ máy Hoàng gia Tập quyền", "desc": "Củng cố quyền uy Sa hoàng trên khắp đế chế rộng lớn.",
         "effect_short": "+25 Uy tín · -6% Bất ổn · +50đ Nghiên cứu",
         "effects": {"prestige": 25, "unrest": -6.0, "research": 50}},
        {"id": "rus_pan_slavism", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["rus_orthodox_unity"],
         "name": "Chủ nghĩa Liên Slav", "desc": "Trở thành người bảo trợ tối cao cho các dân tộc Slav Đông Âu.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín",
         "effects": {"unlock_tech": "nationalism", "prestige": 35}},

        {"id": "rus_ural_mines", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Khai khoáng Dãy Ural", "desc": "Khai thác trữ lượng sắt và than đá khổng lồ vùng Ural.",
         "effect_short": "+1 Mỏ Sắt · +1 Mỏ Than · +12% GDP",
         "effects": {"gdp_mult": 1.12, "grant_buildings": ["iron_mine", "coal_mine"]}},
        {"id": "rus_trans_siberian", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["rus_ural_mines"],
         "name": "Đường sắt Xuyên Siberia", "desc": "Kết nối Moscow tới Viễn Đông qua tuyến đường sắt vĩ đại nhất thế giới.",
         "effect_short": "Mở CN Đường sắt · +£500 · +25 Uy tín",
         "effects": {"unlock_tech": "railway", "treasury": 500, "prestige": 25}},
        {"id": "rus_witte_boom", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["rus_trans_siberian"],
         "name": "Công nghiệp hóa Đại Nga", "desc": "Bùng nổ công nghiệp nặng St. Petersburg - Moscow.",
         "effect_short": "+15% GDP · +1 Nhà máy Thép · +£600",
         "effects": {"gdp_mult": 1.15, "treasury": 600, "grant_buildings": ["steel_mill"]}},

        {"id": "rus_central_asia", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Bình định Thảo nguyên Trung Á", "desc": "Mở đường tiến xuống thảo nguyên Kazakh, Khiva và Bukhara.",
         "effect_short": "+12k Quân · Cấp Core vùng Trung Á",
         "effects": {"army": 12000, "prestige": 15, "claim_states": ["STATE_AKMOLINSK", "STATE_KIRGHIZIA", "STATE_UZBEKIA", "STATE_TURKMENIA"]}},
        {"id": "rus_warm_water", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["rus_central_asia"],
         "name": "Giấc mơ Biển Ấm & Eo biển", "desc": "Hiện đại hóa Hạm đội Biển Đen và gây sức ép lên Balkan.",
         "effect_short": "+5 Tàu Chiến · Cấp Core Wallachia & Bulgaria",
         "effects": {"grant_ships": ("cap", 5), "prestige": 20, "claim_states": ["STATE_WALLACHIA", "STATE_BULGARIA", "STATE_EASTERN_THRACE"]}},
        {"id": "rus_imperial_guard", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["rus_warm_water"],
         "name": "Cận vệ Hoàng gia Tinh nhuệ", "desc": "Tinh giản đội quân khổng lồ thành lực lượng cận vệ hiện đại.",
         "effect_short": "Học thuyết Tinh nhuệ · +1 Học viện · +30 UT",
         "effects": {"doctrine": "elite", "grant_buildings": ["military_academy"], "prestige": 30}},
    ],

    "JAP": [
        {"id": "jap_rangaku", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Lan học (Rangaku)", "desc": "Tiếp thu tri thức y học, pháo binh và khoa học từ phương Tây.",
         "effect_short": "+5% Học thức · +70đ Nghiên cứu",
         "effects": {"literacy": 0.05, "research": 70}},
        {"id": "jap_meiji_restoration", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["jap_rangaku"],
         "name": "Minh Trị Duy Tân", "desc": "Tập trung quyền lực hiện đại hóa toàn diện quốc gia.",
         "effect_short": "Luật Quan chức Bổ nhiệm · +35 Uy tín · -5% Bất ổn",
         "effects": {"prestige": 35, "unrest": -5.0, "set_law": ("Bureaucracy", "Appointed Bureaucrats")}},
        {"id": "jap_bunmei_kaika", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["jap_meiji_restoration"],
         "name": "Văn minh Khai hóa", "desc": "Đưa Nhật Bản sánh ngang các cường quốc Tây phương.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín · +4% Học thức",
         "effects": {"unlock_tech": "nationalism", "prestige": 35, "literacy": 0.04}},

        {"id": "jap_zaibatsu", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Hình thành Tài phiệt Zaibatsu", "desc": "Hỗ trợ các tập đoàn công nghiệp đóng tàu và dệt may lớn.",
         "effect_short": "+£400 · +15% GDP · +1 Xưởng tàu",
         "effects": {"treasury": 400, "gdp_mult": 1.15, "grant_buildings": ["shipyard"]}},
        {"id": "jap_yawata_steel", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["jap_zaibatsu"],
         "name": "Thép Yawata & Đường sắt", "desc": "Tự chủ công nghiệp luyện thép và đường sắt cao tốc đảo Honshu.",
         "effect_short": "+1 Nhà máy Thép · +1 Đường sắt · +15% GDP",
         "effects": {"gdp_mult": 1.15, "grant_buildings": ["steel_mill", "railway"]}},
        {"id": "jap_shokusan_kogyo", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["jap_yawata_steel"],
         "name": "Thực sản Hưng nghiệp", "desc": "Hoàn tất công nghiệp hóa thần tốc trong 1 thế hệ.",
         "effect_short": "+£650 · +25 Uy tín · Mở Động cơ Hơi nước",
         "effects": {"treasury": 650, "prestige": 25, "unlock_tech": "steam_engine"}},

        {"id": "jap_fukoku_kyohei", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Phú quốc Cường binh", "desc": "Cải cách quân đội theo mô hình chính quy châu Âu.",
         "effect_short": "Học thuyết Tinh nhuệ · +12k Quân · +15 UT",
         "effects": {"doctrine": "elite", "army": 12000, "prestige": 15}},
        {"id": "jap_combined_fleet", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["jap_fukoku_kyohei"],
         "name": "Hạm đội Liên hợp Thái Bình Dương", "desc": "Đóng tàu chiến bọc sắt làm chủ vùng biển Đông Á.",
         "effect_short": "+5 Tàu Chiến · Mở CN Thiết giáp hạm",
         "effects": {"grant_ships": ("cap", 5), "unlock_tech": "ironclads", "prestige": 20}},
        {"id": "jap_east_asia_ascendancy", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["jap_combined_fleet"],
         "name": "Bá quyền Biển Đông Á", "desc": "Mở rộng ảnh hưởng sang bán đảo Triều Tiên và Đài Loan.",
         "effect_short": "Cấp Core Seoul & Formosa · +30 Uy tín",
         "effects": {"prestige": 30, "claim_states": ["STATE_SEOUL", "STATE_BUSAN", "STATE_FORMOSA"]}},
    ],

    "USA": [
        # ── THỜI KỲ 1: BÀNH TRƯỚNG (1836–1860) ──
        {"id": "usa_common_school", "era": 1, "min_year": 1837, "branch": "pol", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 120},
         "name": "Phong trào Trường công", "desc": "Phổ cập giáo dục tiểu học miễn phí trên toàn liên bang.",
         "effect_short": "+4% Học thức · +65đ Nghiên cứu · +1 Trường",
         "effects": {"literacy": 0.04, "research": 65, "grant_buildings": ["school"]}},
        {"id": "usa_independent_treasury", "era": 1, "min_year": 1840, "branch": "econ", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 150},
         "name": "Ngân khố Độc lập & Ổn định", "desc": "Tách quỹ liên bang khỏi ngân hàng tư nhân, giảm rủi ro khủng hoảng.",
         "effect_short": "+£350 · +8% GDP · -4% Bất ổn",
         "effects": {"treasury": 350, "gdp_mult": 1.08, "unrest": -4.0, "grant_buildings": ["bank"]}},
        {"id": "usa_annex_texas", "era": 1, "min_year": 1845, "branch": "mil", "tier": 1, "turns": 12, "prereq": [],
         "mutually_exclusive": ["usa_texas_independent"],
         "cost": {"treasury": 150, "prestige": 5},
         "name": "Sáp nhập Texas", "desc": "Chính thức kết nạp Cộng hòa Texas làm tiểu bang thứ 28.",
         "effect_short": "Core Texas · +15 Uy tín · +6k Quân",
         "effects": {"prestige": 15, "army": 6000, "claim_states": ["STATE_TEXAS"]}},
        {"id": "usa_texas_independent", "era": 1, "min_year": 1836, "branch": "mil", "tier": 1, "turns": 10, "prereq": [],
         "mutually_exclusive": ["usa_annex_texas"],
         "cost": {"treasury": 80},
         "name": "[Nếu như] Giữ Texas Độc lập", "desc": "Duy trì Cộng hòa Texas làm vùng đệm & đồng minh chiến lược.",
         "effect_short": "+30 QH Texas & Mexico · -3% Bất ổn · +£200",
         "effects": {"treasury": 200, "unrest": -3.0, "boost_region_rel": (["TEX", "MEX"], 30)}},
        {"id": "usa_oregon_treaty", "era": 1, "min_year": 1846, "branch": "pol", "tier": 2, "turns": 10, "prereq": ["usa_common_school"],
         "mutually_exclusive": ["usa_54_40_or_fight"],
         "cost": {"treasury": 120},
         "name": "Hiệp ước Oregon", "desc": "Phân định biên giới vĩ tuyến 49 vùng Tây Bắc với Anh.",
         "effect_short": "Core Oregon & Washington · -15 QH Anh",
         "effects": {"prestige": 15, "claim_states": ["STATE_OREGON", "STATE_WASHINGTON"], "boost_region_rel": (["GBR"], -15)}},
        {"id": "usa_54_40_or_fight", "era": 1, "min_year": 1844, "branch": "pol", "tier": 2, "turns": 16, "prereq": ["usa_common_school"],
         "mutually_exclusive": ["usa_oregon_treaty"],
         "cost": {"treasury": 220},
         "name": "[Nếu như] 54°40' hay Chiến tranh", "desc": "Đòi toàn bộ vùng Oregon và British Columbia bất chấp nguy cơ đánh Anh.",
         "effect_short": "Core Oregon/BC · -45 QH Anh · +6 Tai tiếng",
         "effects": {"prestige": 25, "infamy": 6.0, "claim_states": ["STATE_OREGON", "STATE_WASHINGTON", "STATE_BRITISH_COLUMBIA"], "boost_region_rel": (["GBR"], -45)}},
        {"id": "usa_mexican_war", "era": 1, "min_year": 1846, "branch": "mil", "tier": 2, "turns": 24, "prereq": ["usa_annex_texas"],
         "mutually_exclusive": ["usa_all_mexico"],
         "cost": {"treasury": 280},
         "name": "Chiến tranh Mỹ–Mexico", "desc": "Chiến dịch Tây Nam thu hồi California & New Mexico.",
         "effect_short": "Core California & New Mexico · +12k Quân",
         "effects": {"army": 12000, "prestige": 25, "claim_states": ["STATE_CALIFORNIA", "STATE_NEW_MEXICO"]},
         "mid_event": {
             "title": "CHIẾN DỊCH MEXICO: ĐÀM PHÁN HAY TIẾN SÂU?",
             "desc": "Quân Mỹ đã áp sát miền trung Mexico. Chọn ký hòa ước sớm ở Rio Grande hay tiến đánh thủ đô?",
             "opt_a": ("Ký sớm Guadalupe Hidalgo", "+15 Uy tín · -4% Bất ổn", {"prestige": 15, "unrest": -4.0}),
             "opt_b": ("Tổng lực áp sát Mexico City", "+8k Quân · +£200 chiến phí", {"army": 8000, "treasury": 200}),
         }},
        {"id": "usa_all_mexico", "era": 1, "min_year": 1847, "branch": "mil", "tier": 3, "turns": 30, "prereq": ["usa_annex_texas"],
         "mutually_exclusive": ["usa_mexican_war"],
         "cost": {"treasury": 450},
         "name": "[Nếu như] Phong trào All Mexico", "desc": "Thôn tính toàn bộ Mexico & Yucatán theo chủ trương cực đoan.",
         "effect_short": "Core Mexico/Yucatan/Calif · +14 Tai tiếng · +8% Bất ổn",
         "effects": {"army": 15000, "infamy": 14.0, "unrest": 8.0, "claim_states": ["STATE_MEXICO", "STATE_YUCATAN", "STATE_CALIFORNIA", "STATE_NEW_MEXICO"]}},
        {"id": "usa_gold_rush", "era": 1, "min_year": 1848, "branch": "econ", "tier": 2, "turns": 18, "prereq": ["usa_independent_treasury"],
         "cost": {"treasury": 100},
         "name": "Cơn sốt Vàng California", "desc": "Dòng người đổ xô về bờ Tây tìm vàng, bùng nổ kinh tế.",
         "effect_short": "+£800 · +4% Dân số · +10% GDP",
         "effects": {"treasury": 800, "pop_mult": 1.04, "gdp_mult": 1.10}},
        {"id": "usa_gadsden", "era": 1, "min_year": 1853, "branch": "econ", "tier": 3, "turns": 6, "prereq": ["usa_gold_rush"],
         "mutually_exclusive": ["usa_ostend_manifesto"],
         "cost": {"treasury": 250},
         "name": "Mua đất Gadsden", "desc": "Mua dải đất biên giới phía Nam làm tuyến đường sắt xuyên lục địa.",
         "effect_short": "Core New Mexico · +8% GDP",
         "effects": {"gdp_mult": 1.08, "prestige": 10, "claim_states": ["STATE_NEW_MEXICO"]}},
        {"id": "usa_ostend_manifesto", "era": 1, "min_year": 1854, "branch": "econ", "tier": 3, "turns": 14, "prereq": ["usa_gold_rush"],
         "mutually_exclusive": ["usa_gadsden"],
         "cost": {"treasury": 400},
         "name": "[Nếu như] Tuyên ngôn Ostend (Cuba)", "desc": "Mua hoặc cưỡng chiếm Cuba sớm từ Tây Ban Nha.",
         "effect_short": "Core Cuba · +8 Tai tiếng · +5% Bất ổn",
         "effects": {"claim_states": ["STATE_CUBA"], "infamy": 8.0, "unrest": 5.0, "boost_region_rel": (["SPA"], -35)}},
        {"id": "usa_perry_japan", "era": 1, "min_year": 1853, "branch": "mil", "tier": 3, "turns": 18, "prereq": ["usa_mexican_war"],
         "cost": {"treasury": 200},
         "name": "Mở cửa Nhật Bản (Perry)", "desc": "Hạm đội Đô đốc Perry mở thông thương Thái Bình Dương.",
         "effect_short": "+4 Tàu Chiến · +25 UT · +25 QH Nhật",
         "effects": {"grant_ships": ("cap", 4), "prestige": 25, "boost_region_rel": (["JAP"], 25)}},

        # ── THỜI KỲ 2: NỘI CHIẾN & TÁI THIẾT (1861–1877) ──
        {"id": "usa_homestead", "era": 2, "min_year": 1862, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 180},
         "name": "Đạo luật Homestead", "desc": "Cấp đất miễn phí cho nông dân khai phá miền Tây.",
         "effect_short": "+4% Dân số · +2 Trang trại · +10% GDP",
         "effects": {"pop_mult": 1.04, "gdp_mult": 1.10, "grant_buildings": ["rye_farm", "rye_farm"]}},
        {"id": "usa_morrill_act", "era": 2, "min_year": 1862, "branch": "pol", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 200},
         "name": "Đại học Cấp đất (Morrill)", "desc": "Xây dựng mạng lưới đại học kỹ thuật và nông nghiệp công lập.",
         "effect_short": "+5% Học thức · +90đ Nghiên cứu · +1 ĐH",
         "effects": {"literacy": 0.05, "research": 90, "grant_buildings": ["university"]}},
        {"id": "usa_transcontinental", "era": 2, "min_year": 1862, "branch": "econ", "tier": 2, "turns": 36, "prereq": ["usa_homestead"],
         "cost": {"treasury": 450},
         "name": "Đường sắt Xuyên Lục địa", "desc": "Nối liền bờ Đông và bờ Tây bằng huyết mạch đường sắt.",
         "effect_short": "Mở Đường sắt · +20% GDP · +25 Uy tín",
         "effects": {"unlock_tech": "railway", "gdp_mult": 1.20, "prestige": 25, "grant_buildings": ["railway"]},
         "mid_event": {
             "title": "XÂY DỰNG ĐƯỜNG SẮT XUYÊN LỤC ĐỊA",
             "desc": "Chi phí vượt núi Sierra Nevada tăng vọt và công nhân đòi tăng lương. Bạn xử lý thế nào?",
             "opt_a": ("Tài trợ thêm ngân khố", "-£250 · +10% GDP hoàn công sớm", {"treasury": -250, "gdp_mult": 1.10}),
             "opt_b": ("Giữ nguyên ngân sách", "+4% Bất ổn · +10 Uy tín", {"unrest": 4.0, "prestige": 10}),
         }},
        {"id": "usa_emancipation_13", "era": 2, "min_year": 1863, "branch": "pol", "tier": 2, "turns": 36, "prereq": ["usa_morrill_act"],
         "mutually_exclusive": ["usa_crittenden_compromise"],
         "cost": {"treasury": 250, "prestige": 10},
         "name": "Tuyên ngôn Giải phóng & Tu chính 13", "desc": "Chấm dứt hoàn toàn chế độ nô lệ trên toàn lãnh thổ Hoa Kỳ.",
         "effect_short": "Luật Bãi bỏ Nô lệ · +40 Uy tín · +10% GDP",
         "effects": {"set_law": ("Slavery", "Slavery Banned"), "prestige": 40, "gdp_mult": 1.10},
         "mid_event": {
             "title": "KHỦNG HOẢNG TRENT & TU CHÍNH ÁN 13",
             "desc": "Anh đe dọa can thiệp vụ tàu Trent trong khi Quốc hội tranh luận bãi bỏ nô lệ.",
             "opt_a": ("Nhượng bộ Anh vụ Trent & Thông qua Tu chính 13", "+20 Uy tín · +15 QH Anh", {"prestige": 20, "boost_region_rel": (["GBR"], 15)}),
             "opt_b": ("Cứng rắn với Anh & Bồi thường chủ nô", "-£300 · -25 QH Anh · -3% Bất ổn", {"treasury": -300, "unrest": -3.0, "boost_region_rel": (["GBR"], -25)}),
         }},
        {"id": "usa_crittenden_compromise", "era": 2, "min_year": 1861, "branch": "pol", "tier": 2, "turns": 18, "prereq": ["usa_morrill_act"],
         "mutually_exclusive": ["usa_emancipation_13"],
         "cost": {"prestige": 20},
         "name": "[Nếu như] Thỏa hiệp Crittenden", "desc": "Bảo vệ chế độ nô lệ phía Nam để tránh Nội chiến bùng nổ.",
         "effect_short": "-8% Bất ổn · +£400 · Trì hoãn Bãi nô",
         "effects": {"unrest": -8.0, "treasury": 400, "prestige": -15}},
        {"id": "usa_reconstruction_strict", "era": 2, "min_year": 1865, "branch": "pol", "tier": 3, "turns": 48, "prereq": ["usa_emancipation_13"],
         "mutually_exclusive": ["usa_southern_compromise"],
         "cost": {"treasury": 500},
         "name": "Tái thiết Cứng rắn", "desc": "Quân quản miền Nam, bảo vệ quyền công dân và ổn định lâu dài.",
         "effect_short": "-10% Bất ổn · +4% Học thức · +25 Uy tín",
         "effects": {"unrest": -10.0, "literacy": 0.04, "prestige": 25}},
        {"id": "usa_southern_compromise", "era": 2, "min_year": 1865, "branch": "mil", "tier": 3, "turns": 24, "prereq": ["usa_emancipation_13"],
         "mutually_exclusive": ["usa_reconstruction_strict"],
         "cost": {"prestige": 15},
         "name": "Nhượng bộ Miền Nam (1877)", "desc": "Rút quân sớm để đổi lấy hòa giải nhanh và tiết kiệm ngân khố.",
         "effect_short": "+£600 · +10k Quân · +3% Bất ổn",
         "effects": {"treasury": 600, "army": 10000, "unrest": 3.0}},
        {"id": "usa_buy_alaska", "era": 2, "min_year": 1867, "branch": "mil", "tier": 1, "turns": 8, "prereq": [],
         "mutually_exclusive": ["usa_claim_canada"],
         "cost": {"treasury": 350},
         "name": "Mua Alaska", "desc": "Mua lại vùng Alaska giàu tài nguyên vàng, dầu từ Nga.",
         "effect_short": "Core Alaska · +1 Mỏ Than · +20 QH Nga",
         "effects": {"claim_states": ["STATE_ALASKA"], "grant_buildings": ["coal_mine"], "boost_region_rel": (["RUS"], 20)}},
        {"id": "usa_claim_canada", "era": 2, "min_year": 1869, "branch": "mil", "tier": 1, "turns": 16, "prereq": [],
         "mutually_exclusive": ["usa_buy_alaska"],
         "cost": {"treasury": 300},
         "name": "[Nếu như] Đòi Canada Bù Vụ Alabama", "desc": "Thượng nghị sĩ Sumner đòi Anh nhượng Canada thay bồi thường chiến phí.",
         "effect_short": "Core Ontario/Quebec · -50 QH Anh · +10 Tai tiếng",
         "effects": {"claim_states": ["STATE_ONTARIO", "STATE_QUEBEC", "STATE_BRITISH_COLUMBIA"], "infamy": 10.0, "boost_region_rel": (["GBR"], -50)}},

        # ── THỜI KỲ 3: THỜI ĐẠI MẠ VÀNG (1877–1900) ──
        {"id": "usa_oil_steel_empire", "era": 3, "min_year": 1877, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 350},
         "name": "Đế chế Dầu mỏ & Thép", "desc": "Sự trỗi dậy của Rockefeller và Carnegie đưa Mỹ dẫn đầu công nghiệp.",
         "effect_short": "+22% GDP · +2 Nhà máy Thép · +5% Bất ổn",
         "effects": {"gdp_mult": 1.22, "unrest": 5.0, "grant_buildings": ["steel_mill", "steel_mill"]}},
        {"id": "usa_sherman_antitrust", "era": 3, "min_year": 1890, "branch": "pol", "tier": 2, "turns": 18, "prereq": ["usa_oil_steel_empire"],
         "cost": {"treasury": 200},
         "name": "Luật Sherman Chống Độc quyền", "desc": "Kiềm chế các tập đoàn độc quyền để cân bằng thị trường.",
         "effect_short": "-7% Bất ổn · +8% GDP · +15 Uy tín",
         "effects": {"unrest": -7.0, "gdp_mult": 1.08, "prestige": 15}},
        {"id": "usa_close_frontier", "era": 3, "min_year": 1890, "branch": "pol", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 150},
         "name": "Khép lại Biên giới (1890)", "desc": "Hoàn tất định cư toàn bộ các bang miền Tây Hoa Kỳ.",
         "effect_short": "+3% Dân số · +10% GDP · +20 Uy tín",
         "effects": {"pop_mult": 1.03, "gdp_mult": 1.10, "prestige": 20}},
        {"id": "usa_ellis_island", "era": 3, "min_year": 1892, "branch": "econ", "tier": 2, "turns": 24, "prereq": ["usa_close_frontier"],
         "cost": {"treasury": 250},
         "name": "Làn sóng Nhập cư Ellis Island", "desc": "Đón hàng triệu lao động châu Âu vào các đại đô thị.",
         "effect_short": "+7% Dân số · +12% GDP · +1 Cảng biển",
         "effects": {"pop_mult": 1.07, "gdp_mult": 1.12, "grant_buildings": ["port"]}},
        {"id": "usa_annex_hawaii", "era": 3, "min_year": 1898, "branch": "mil", "tier": 1, "turns": 10, "prereq": [],
         "mutually_exclusive": ["usa_keep_hawaii_free"],
         "cost": {"treasury": 200},
         "name": "Sáp nhập Hawaii", "desc": "Thiết lập căn cứ hải quân chiến lược giữa Thái Bình Dương.",
         "effect_short": "Core Hawaii · +3 Tàu Chiến · +15 Uy tín",
         "effects": {"claim_states": ["STATE_HAWAIIAN_ISLANDS"], "grant_ships": ("cap", 3), "prestige": 15}},
        {"id": "usa_keep_hawaii_free", "era": 3, "min_year": 1893, "branch": "mil", "tier": 1, "turns": 10, "prereq": [],
         "mutually_exclusive": ["usa_annex_hawaii"],
         "cost": {"treasury": 100},
         "name": "[Nếu như] Giữ Hawaii Độc lập", "desc": "Tổng thống Cleveland bác bỏ đảo chính, tôn trọng chủ quyền Hawaii.",
         "effect_short": "+25 Uy tín · -3 Tai tiếng · +25 QH Châu Á",
         "effects": {"prestige": 25, "infamy": -3.0, "boost_region_rel": (["HAW", "JAP"], 25)}},
        {"id": "usa_spanish_american_war", "era": 3, "min_year": 1898, "branch": "mil", "tier": 2, "turns": 24, "prereq": ["usa_annex_hawaii"],
         "mutually_exclusive": ["usa_no_philippines"],
         "cost": {"treasury": 400},
         "name": "Chiến tranh Mỹ–Tây Ban Nha", "desc": "Vươn tầm đế quốc biển sang Caribe và Philippines.",
         "effect_short": "Core Cuba/Puerto Rico/Luzon · +20k Quân",
         "effects": {"army": 20000, "prestige": 35, "claim_states": ["STATE_CUBA", "STATE_PUERTO_RICO", "STATE_LUZON"]},
         "mid_event": {
             "title": "SỰ KIỆN CHIẾN HẠM USS MAINE (1898)",
             "desc": "Chiến hạm Maine nổ tung tại cảng Havana. Dư luận sôi sục đòi tổng tiến công.",
             "opt_a": ("Chiếm toàn bộ thuộc địa Tây Ban Nha", "+30 Uy tín · +6 Tai tiếng", {"prestige": 30, "infamy": 6.0}),
             "opt_b": ("Hạn chế mục tiêu tại Caribe", "-4% Bất ổn · +£250", {"unrest": -4.0, "treasury": 250}),
         }},
        {"id": "usa_no_philippines", "era": 3, "min_year": 1898, "branch": "pol", "tier": 3, "turns": 14, "prereq": ["usa_sherman_antitrust"],
         "mutually_exclusive": ["usa_spanish_american_war"],
         "cost": {"treasury": 150},
         "name": "[Nếu như] Không Sáp nhập Philippines", "desc": "Phong trào Phản Đế quốc thắng thế, trao độc lập sớm cho Philippines.",
         "effect_short": "+£350 · -6% Bất ổn · +25 Uy tín",
         "effects": {"treasury": 350, "unrest": -6.0, "prestige": 25}},

        # ── THỜI KỲ 4: TIẾN BỘ & THẾ CHIẾN I (1900–1929) ──
        {"id": "usa_panama_canal", "era": 4, "min_year": 1904, "branch": "econ", "tier": 2, "turns": 36, "prereq": [],
         "mutually_exclusive": ["usa_nicaragua_canal"],
         "cost": {"treasury": 750},
         "name": "Kênh đào Panama", "desc": "Nối liền Đại Tây Dương và Thái Bình Dương, bá chủ giao thương.",
         "effect_short": "Core Panama · +25% GDP · +45 Uy tín",
         "effects": {"claim_states": ["STATE_PANAMA"], "gdp_mult": 1.25, "prestige": 45, "grant_buildings": ["port"]}},
        {"id": "usa_nicaragua_canal", "era": 4, "min_year": 1902, "branch": "econ", "tier": 2, "turns": 30, "prereq": [],
         "mutually_exclusive": ["usa_panama_canal"],
         "cost": {"treasury": 650},
         "name": "[Nếu như] Kênh đào Nicaragua", "desc": "Chọn tuyến đường thủy qua hồ Nicaragua thay vì eo đất Panama.",
         "effect_short": "+20% GDP · +30 Uy tín · +25 QH Mỹ Latinh",
         "effects": {"gdp_mult": 1.20, "prestige": 30, "boost_region_rel": (["MEX", "CLM", "BRZ"], 25)}},
        {"id": "usa_roosevelt_corollary", "era": 4, "min_year": 1904, "branch": "mil", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 200},
         "name": "Hệ quả Roosevelt (Monroe)", "desc": "Khẳng định vai trò cảnh sát quốc tế tại Tây Bán cầu.",
         "effect_short": "+4 Tàu Chiến · +25 Uy tín · +15 QH Mỹ Latinh",
         "effects": {"grant_ships": ("cap", 4), "prestige": 25, "boost_region_rel": (["MEX", "BRZ", "ARG"], 15)}},
        {"id": "usa_federal_reserve", "era": 4, "min_year": 1913, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Cục Dự trữ Liên bang (Fed)", "desc": "Thành lập ngân hàng trung ương và cải cách thuế thu nhập.",
         "effect_short": "+£1,000 · +12% GDP · -4% Bất ổn",
         "effects": {"treasury": 1000, "gdp_mult": 1.12, "unrest": -4.0, "grant_buildings": ["bank"]}},
        {"id": "usa_assembly_line", "era": 4, "min_year": 1913, "branch": "econ", "tier": 3, "turns": 24, "prereq": ["usa_panama_canal", "usa_federal_reserve"],
         "cost": {"treasury": 500, "research": 60},
         "name": "Dây chuyền Lắp ráp & Điện khí hóa", "desc": "Cách mạng sản xuất hàng loạt kiểu Ford bùng nổ năng suất.",
         "effect_short": "+22% GDP · +1 Nhà máy Điện · +80đ NC",
         "effects": {"gdp_mult": 1.22, "research": 80, "grant_buildings": ["power_plant"]}},
        {"id": "usa_ww1_intervention", "era": 4, "min_year": 1917, "branch": "mil", "tier": 2, "turns": 24, "prereq": ["usa_roosevelt_corollary"],
         "mutually_exclusive": ["usa_ww1_isolation"],
         "cost": {"treasury": 450},
         "name": "Tham chiến Thế chiến I", "desc": "Đưa quân viễn chinh sang châu Âu định đoạt đại chiến.",
         "effect_short": "+35k Quân · Học thuyết Tinh nhuệ · +50 UT",
         "effects": {"army": 35000, "doctrine": "elite", "prestige": 50, "grant_air": ("fighter", 6)}},
        {"id": "usa_ww1_isolation", "era": 4, "min_year": 1917, "branch": "pol", "tier": 2, "turns": 18, "prereq": [],
         "mutually_exclusive": ["usa_ww1_intervention"],
         "cost": {"prestige": 15},
         "name": "Trung lập Cô lập (1917)", "desc": "Tránh xa chiến trường châu Âu, tập trung tích lũy nội lực.",
         "effect_short": "+£1,200 · +10% GDP · -6% Bất ổn",
         "effects": {"treasury": 1200, "gdp_mult": 1.10, "unrest": -6.0}},
        {"id": "usa_womens_suffrage", "era": 4, "min_year": 1920, "branch": "pol", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 150},
         "name": "Quyền Bầu cử Phụ nữ (Tu chính 19)", "desc": "Mở rộng quyền bầu cử phổ thông cho toàn thể nữ công dân.",
         "effect_short": "+3% Học thức · -5% Bất ổn · +25 Uy tín",
         "effects": {"literacy": 0.03, "unrest": -5.0, "prestige": 25}},
        {"id": "usa_league_of_nations", "era": 4, "min_year": 1919, "branch": "pol", "tier": 3, "turns": 16, "prereq": ["usa_womens_suffrage"],
         "cost": {"treasury": 250},
         "name": "[Nếu như] Gia nhập Hội Quốc Liên", "desc": "Thượng viện phê chuẩn Hiệp ước Versailles, dẫn dắt hòa bình thế giới.",
         "effect_short": "+45 Uy tín · -5 Tai tiếng · +25 QH Châu Âu",
         "effects": {"prestige": 45, "infamy": -5.0, "boost_region_rel": (["GBR", "FRA", "ITA"], 25)}},

        # ── THỜI KỲ 5: KHỦNG HOẢNG & THẾ CHIẾN II (1929–1945) ──
        {"id": "usa_new_deal", "era": 5, "min_year": 1933, "branch": "econ", "tier": 1, "turns": 36, "prereq": [],
         "mutually_exclusive": ["usa_huey_long"],
         "cost": {"treasury": 600},
         "name": "Chính sách Kinh tế Mới (New Deal)", "desc": "Đầu tư công quy mô lớn phục hồi việc làm sau Đại Khủng hoảng.",
         "effect_short": "+25% GDP · -10% Bất ổn · +1 Đường sắt",
         "effects": {"gdp_mult": 1.25, "unrest": -10.0, "grant_buildings": ["railway"]}},
        {"id": "usa_huey_long", "era": 5, "min_year": 1935, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "mutually_exclusive": ["usa_new_deal"],
         "cost": {"treasury": 450},
         "name": "[Nếu như] Huey Long: Chia sẻ Của cải", "desc": "Đánh thuế siêu giàu cực mạnh để chia đều thu nhập cho dân nghèo.",
         "effect_short": "-14% Bất ổn · +6% Dân số · +12% GDP",
         "effects": {"unrest": -14.0, "pop_mult": 1.06, "gdp_mult": 1.12}},
        {"id": "usa_war_plan_red", "era": 5, "min_year": 1930, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 500},
         "name": "[Nếu như] Kế hoạch Đỏ (Đánh Anh)", "desc": "Kích hoạt kế hoạch tác chiến xâm lược Canada và đối đầu Đế quốc Anh.",
         "effect_short": "Core Ontario/Quebec · +35k Quân · -60 QH Anh",
         "effects": {"army": 35000, "infamy": 12.0, "claim_states": ["STATE_ONTARIO", "STATE_QUEBEC"], "boost_region_rel": (["GBR"], -60)}},
        {"id": "usa_social_security", "era": 5, "min_year": 1935, "branch": "pol", "tier": 2, "turns": 18, "prereq": [],
         "cost": {"treasury": 400},
         "name": "Đạo luật An sinh Xã hội", "desc": "Xây dựng lưới an sinh hưu trí và bảo hiểm thất nghiệp quốc gia.",
         "effect_short": "-8% Bất ổn · +25 Uy tín · +5% GDP",
         "effects": {"unrest": -8.0, "prestige": 25, "gdp_mult": 1.05}},
        {"id": "usa_lend_lease", "era": 5, "min_year": 1941, "branch": "mil", "tier": 2, "turns": 24, "prereq": [],
         "cost": {"treasury": 700},
         "name": "Kho Vũ khí Dân chủ (Lend-Lease)", "desc": "Chuyển đổi nền kinh tế thành công xưởng quân sự khổng lồ.",
         "effect_short": "+45k Quân · +12 Chiến đấu cơ · +2 NM Vũ khí",
         "effects": {"army": 45000, "grant_air": ("fighter", 12), "grant_buildings": ["arms_industry", "arms_industry"], "prestige": 35}},
        {"id": "usa_manhattan", "era": 5, "min_year": 1942, "branch": "mil", "tier": 3, "turns": 36, "prereq": ["usa_lend_lease"],
         "mutually_exclusive": ["usa_operation_downfall"],
         "cost": {"treasury": 1200, "research": 120},
         "name": "Dự án Manhattan", "desc": "Chế tạo vũ khí hạt nhân chiến lược thay đổi lịch sử nhân loại.",
         "effect_short": "+80 Uy tín · +15 Pháo đài bay · Đỉnh cao CN",
         "effects": {"prestige": 80, "grant_air": ("bomber", 15), "research": 150}},
        {"id": "usa_operation_downfall", "era": 5, "min_year": 1945, "branch": "pol", "tier": 3, "turns": 28, "prereq": ["usa_lend_lease"],
         "mutually_exclusive": ["usa_manhattan"],
         "cost": {"treasury": 950},
         "name": "[Nếu như] Chiến dịch Downfall", "desc": "Đổ bộ trực diện vào chính quốc Nhật thay vì thả bom nguyên tử.",
         "effect_short": "+60k Quân · +45 Uy tín · Không hạt nhân",
         "effects": {"army": 60000, "prestige": 45, "unrest": 4.0}},

        # ── THỜI KỲ 6: ĐẦU CHIẾN TRANH LẠNH (1945–1960) ──
        {"id": "usa_united_nations", "era": 6, "min_year": 1945, "branch": "pol", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Thành lập Liên Hợp Quốc", "desc": "Đặt trụ sở Liên Hợp Quốc tại New York, dẫn dắt trật tự mới.",
         "effect_short": "+45 Uy tín · -4% Tai tiếng · +20 QH Đồng minh",
         "effects": {"prestige": 45, "infamy": -4.0, "boost_region_rel": (["GBR", "FRA", "CHI"], 20)}},
        {"id": "usa_gi_bill", "era": 6, "min_year": 1945, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 350},
         "name": "Đạo luật GI Bill", "desc": "Hỗ trợ cựu chiến binh học đại học và mua nhà, bùng nổ tầng lớp trung lưu.",
         "effect_short": "+5% Học thức · +15% GDP · +120đ Nghiên cứu",
         "effects": {"literacy": 0.05, "gdp_mult": 1.15, "research": 120}},
        {"id": "usa_rebuild_japan_eu", "era": 6, "min_year": 1945, "branch": "pol", "tier": 2, "turns": 24, "prereq": ["usa_united_nations"],
         "cost": {"treasury": 900},
         "name": "Tái thiết Nhật Bản & Tây Âu", "desc": "Đầu tư phục hồi kinh tế cho Nhật Bản, Đức và Tây Âu.",
         "effect_short": "+30 QH Nhật/Đức/Anh/Pháp · +30 Uy tín",
         "effects": {"prestige": 30, "boost_region_rel": (["JAP", "PRU", "GER", "GBR", "FRA"], 30)}},
        {"id": "usa_truman_doctrine", "era": 6, "min_year": 1947, "branch": "mil", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Học thuyết Truman", "desc": "Chính sách ngăn chặn toàn cầu trước khối cộng sản.",
         "effect_short": "+25 Uy tín · +15k Quân · Học thuyết Tinh nhuệ",
         "effects": {"prestige": 25, "army": 15000, "doctrine": "elite"}},
        {"id": "usa_marshall_plan", "era": 6, "min_year": 1947, "branch": "econ", "tier": 2, "turns": 24, "prereq": ["usa_gi_bill"],
         "cost": {"treasury": 1200},
         "name": "Kế hoạch Marshall", "desc": "Bơm 13 tỷ USD tái thiết công nghiệp châu Âu và mở rộng thị trường Mỹ.",
         "effect_short": "+22% GDP · +40 Uy tín · +25 QH Châu Âu",
         "effects": {"gdp_mult": 1.22, "prestige": 40, "boost_region_rel": (["GBR", "FRA", "ITA", "NET"], 25)}},
        {"id": "usa_nsc_cia", "era": 6, "min_year": 1947, "branch": "mil", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 350},
         "name": "Đạo luật An ninh Quốc gia (CIA)", "desc": "Thành lập Lầu Năm Góc, Hội đồng An ninh và Cục Tình báo Trung ương.",
         "effect_short": "+1 Học viện QS · +80đ Nghiên cứu · +15 UT",
         "effects": {"grant_buildings": ["military_academy"], "research": 80, "prestige": 15}},
        {"id": "usa_nato", "era": 6, "min_year": 1949, "branch": "pol", "tier": 3, "turns": 12, "prereq": ["usa_rebuild_japan_eu"],
         "cost": {"treasury": 300},
         "name": "Thành lập Liên minh NATO", "desc": "Khối phòng thủ tập thể Bắc Đại Tây Dương.",
         "effect_short": "+35 Uy tín · +25 QH Khối phương Tây",
         "effects": {"prestige": 35, "boost_region_rel": (["GBR", "FRA", "CAN", "ITA"], 25)}},
        {"id": "usa_korean_war", "era": 6, "min_year": 1950, "branch": "mil", "tier": 2, "turns": 36, "prereq": ["usa_truman_doctrine"],
         "mutually_exclusive": ["usa_macarthur_china"],
         "cost": {"treasury": 750},
         "name": "Chiến tranh Triều Tiên", "desc": "Can thiệp quân sự bảo vệ bán đảo Triều Tiên.",
         "effect_short": "+30k Quân · +25 Uy tín · +10 Máy bay",
         "effects": {"army": 30000, "prestige": 25, "grant_air": ("fighter", 10)}},
        {"id": "usa_macarthur_china", "era": 6, "min_year": 1950, "branch": "mil", "tier": 2, "turns": 36, "prereq": ["usa_truman_doctrine"],
         "mutually_exclusive": ["usa_korean_war"],
         "cost": {"treasury": 1100},
         "name": "[Nếu như] MacArthur Đánh Trung Quốc", "desc": "Mở rộng chiến tranh qua sông Áp Lục theo kế hoạch Tướng MacArthur.",
         "effect_short": "+50k Quân · +15 Tai tiếng · -60 QH Trung/Nga",
         "effects": {"army": 50000, "infamy": 15.0, "boost_region_rel": (["CHI", "RUS"], -60)}},
        {"id": "usa_h_bomb", "era": 6, "min_year": 1952, "branch": "mil", "tier": 3, "turns": 24, "prereq": ["usa_korean_war"],
         "cost": {"treasury": 900, "research": 100},
         "name": "Bom Khinh khí & Răn đe Hạt nhân", "desc": "Nâng cấp kho vũ khí nhiệt hạch răn đe chiến lược.",
         "effect_short": "+60 Uy tín · +12 Pháo đài Bay · +15k Quân",
         "effects": {"prestige": 60, "grant_air": ("bomber", 12), "army": 15000}},
        {"id": "usa_interstate_highway", "era": 6, "min_year": 1956, "branch": "econ", "tier": 3, "turns": 36, "prereq": ["usa_marshall_plan"],
         "cost": {"treasury": 1100},
         "name": "Đạo luật Đường Cao tốc Liên bang", "desc": "Mạng lưới xa lộ hiện đại kết nối toàn nước Mỹ.",
         "effect_short": "+28% GDP · +2 Đường sắt · +25 Uy tín",
         "effects": {"gdp_mult": 1.28, "prestige": 25, "grant_buildings": ["railway", "railway"]}},

        # ── THỜI KỲ 7: CẠNH TRANH SIÊU CƯỜNG (1957–1975) ──
        {"id": "usa_nasa_sputnik", "era": 7, "min_year": 1957, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 500},
         "name": "Cú sốc Sputnik & Thành lập NASA", "desc": "Dồn tổng lực khoa học vũ trụ đáp trả Liên Xô.",
         "effect_short": "+220đ Nghiên cứu · +3% Học thức · +20 UT",
         "effects": {"research": 220, "literacy": 0.03, "prestige": 20}},
        {"id": "usa_apollo_program", "era": 7, "min_year": 1961, "branch": "econ", "tier": 2, "turns": 48, "prereq": ["usa_nasa_sputnik"],
         "mutually_exclusive": ["usa_joint_moon_ussr"],
         "cost": {"treasury": 1600, "research": 120},
         "name": "Chương trình Apollo (Mặt Trăng)", "desc": "Đưa con người đặt chân lên Mặt Trăng năm 1969.",
         "effect_short": "+450đ Nghiên cứu · +100 Uy tín · +15% GDP",
         "effects": {"research": 450, "prestige": 100, "gdp_mult": 1.15},
         "mid_event": {
             "title": "APOLLO 11: GIỜ PHÚT ĐỊNH MỆNH",
             "desc": "Tàu đổ bộ Eagle gặp cảnh báo quá tải máy tính khi hạ cánh xuống Mặt Trăng.",
             "opt_a": ("Tiếp tục hạ cánh thủ công (Neil Armstrong)", "+60 Uy tín · +100đ Nghiên cứu", {"prestige": 60, "research": 100}),
             "opt_b": ("Hủy hạ cánh an toàn (Diễn văn dự phòng)", "-20 Uy tín · -3% Bất ổn", {"prestige": -20, "unrest": -3.0}),
         }},
        {"id": "usa_joint_moon_ussr", "era": 7, "min_year": 1963, "branch": "econ", "tier": 2, "turns": 30, "prereq": ["usa_nasa_sputnik"],
         "mutually_exclusive": ["usa_apollo_program"],
         "cost": {"treasury": 850},
         "name": "[Nếu như] Lên Mặt Trăng cùng Liên Xô", "desc": "Hợp tác không gian Mỹ–Xô theo đề xuất năm 1963 của Kennedy.",
         "effect_short": "+320đ NC · +65 Uy tín · +35 QH Nga",
         "effects": {"research": 320, "prestige": 65, "boost_region_rel": (["RUS"], 35)}},
        {"id": "usa_civil_rights", "era": 7, "min_year": 1958, "branch": "pol", "tier": 1, "turns": 36, "prereq": [],
         "cost": {"treasury": 350},
         "name": "Phong trào Dân quyền (1964–65)", "desc": "Xóa bỏ phân biệt chủng tộc, đảm bảo quyền bình đẳng công dân.",
         "effect_short": "-12% Bất ổn · +40 Uy tín · +3% Học thức",
         "effects": {"unrest": -12.0, "prestige": 40, "literacy": 0.03}},
        {"id": "usa_cuban_missile", "era": 7, "min_year": 1962, "branch": "mil", "tier": 1, "turns": 6, "prereq": [],
         "cost": {"treasury": 250},
         "name": "Khủng hoảng Tên lửa Cuba", "desc": "13 ngày cân não bên bờ vực chiến tranh hạt nhân.",
         "effect_short": "+35 Uy tín · +6 Tàu Chiến",
         "effects": {"prestige": 35, "grant_ships": ("cap", 6)},
         "mid_event": {
             "title": "TÀU NGẦM B-59 & KHỦNG HOẢNG CUBA (1962)",
             "desc": "Tàu ngầm Liên Xô B-59 bị ép nổi và suýt phóng ngư lôi hạt nhân.",
             "opt_a": ("Phong tỏa mềm & Kênh liên lạc Vasili Arkhipov", "+30 Uy tín · +15 QH Nga", {"prestige": 30, "boost_region_rel": (["RUS"], 15)}),
             "opt_b": ("Phương án ExComm: Không kích Cuba", "+20k Quân · +12 Tai tiếng", {"army": 20000, "infamy": 12.0}),
         }},
        {"id": "usa_great_society", "era": 7, "min_year": 1964, "branch": "pol", "tier": 2, "turns": 24, "prereq": ["usa_civil_rights"],
         "cost": {"treasury": 850},
         "name": "Xã hội Vĩ đại (Medicare/Medicaid)", "desc": "Mở rộng y tế công và xóa đói giảm nghèo liên bang.",
         "effect_short": "-8% Bất ổn · +4% Dân số · +1 Bệnh viện",
         "effects": {"unrest": -8.0, "pop_mult": 1.04, "grant_buildings": ["hospital"]}},
        {"id": "usa_vietnam_war", "era": 7, "min_year": 1964, "branch": "mil", "tier": 2, "turns": 48, "prereq": ["usa_cuban_missile"],
         "mutually_exclusive": ["usa_jfk_withdraw_vietnam"],
         "cost": {"treasury": 1400},
         "name": "Can thiệp Chiến tranh Việt Nam", "desc": "Triển khai quân viễn chinh quy mô lớn tại Đông Dương.",
         "effect_short": "+45k Quân · +15 Máy bay · +10% Bất ổn",
         "effects": {"army": 45000, "grant_air": ("bomber", 15), "unrest": 10.0}},
        {"id": "usa_jfk_withdraw_vietnam", "era": 7, "min_year": 1963, "branch": "mil", "tier": 2, "turns": 14, "prereq": ["usa_cuban_missile"],
         "mutually_exclusive": ["usa_vietnam_war"],
         "cost": {"prestige": 15},
         "name": "[Nếu như] JFK Rút sớm khỏi Việt Nam", "desc": "JFK sống sót sau 1963 và quyết định không sa lầy vào Đông Dương.",
         "effect_short": "+£700 · -10% Bất ổn · +30 Uy tín",
         "effects": {"treasury": 700, "unrest": -10.0, "prestige": 30}},

        # ── THỜI KỲ 8: KHỦNG HOẢNG & CHUYỂN MÌNH (1971–1991) ──
        {"id": "usa_nixon_shock", "era": 8, "min_year": 1971, "branch": "econ", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"prestige": 15},
         "name": "Cú sốc Nixon (Bỏ chuẩn Vàng)", "desc": "Thả nổi đồng USD, tái cấu trúc hệ thống tiền tệ toàn cầu.",
         "effect_short": "+£1,500 · +10% GDP",
         "effects": {"treasury": 1500, "gdp_mult": 1.10}},
        {"id": "usa_detente", "era": 8, "min_year": 1972, "branch": "pol", "tier": 1, "turns": 24, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Hòa hoãn với Trung Quốc & Liên Xô", "desc": "Mở đường ngoại giao tam giác và cắt giảm vũ khí chiến lược.",
         "effect_short": "+30 QH Trung/Nga · +25 Uy tín · -5% Bất ổn",
         "effects": {"boost_region_rel": (["CHI", "RUS"], 30), "prestige": 25, "unrest": -5.0}},
        {"id": "usa_oil_crisis", "era": 8, "min_year": 1973, "branch": "econ", "tier": 2, "turns": 18, "prereq": ["usa_nixon_shock"],
         "cost": {"treasury": 400},
         "name": "Ứng phó Khủng hoảng Dầu mỏ 1973", "desc": "Lập quỹ dự trữ dầu chiến lược và tiết kiệm năng lượng.",
         "effect_short": "+1 Nhà máy Điện · +8% GDP",
         "effects": {"grant_buildings": ["power_plant"], "gdp_mult": 1.08},
         "mid_event": {
             "title": "KHỦNG HOẢNG DẦU MỎ 1973",
             "desc": "Giá dầu tăng gấp 4 lần gây lạm phát đình trệ. Chính phủ chọn giải pháp nào?",
             "opt_a": ("Trợ giá & Khai thác nội địa", "-£600 · +12% GDP", {"treasury": -600, "gdp_mult": 1.12}),
             "opt_b": ("Thắt chặt tiền tệ chống lạm phát", "+6% Bất ổn · +£400", {"unrest": 6.0, "treasury": 400}),
         }},
        {"id": "usa_reaganomics", "era": 8, "min_year": 1981, "branch": "econ", "tier": 3, "turns": 36, "prereq": ["usa_oil_crisis"],
         "cost": {"treasury": 500},
         "name": "Kinh tế học Reaganomics", "desc": "Cắt giảm thuế doanh nghiệp, bãi bỏ quy định kích thích tăng trưởng.",
         "effect_short": "+26% GDP · +5% Bất ổn · +1 Ngân hàng",
         "effects": {"gdp_mult": 1.26, "unrest": 5.0, "grant_buildings": ["bank"]}},
        {"id": "usa_sdi_star_wars", "era": 8, "min_year": 1983, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
         "mutually_exclusive": ["usa_reykjavik_disarm"],
         "cost": {"treasury": 1500, "research": 80},
         "name": "Sáng kiến Phòng thủ Chiến lược (SDI)", "desc": "Hệ thống lá chắn tên lửa không gian gây áp lực chạy đua vũ trang.",
         "effect_short": "+45 Uy tín · +15 Tiêm kích · +150đ NC",
         "effects": {"prestige": 45, "grant_air": ("fighter", 15), "research": 150},
         "mid_event": {
             "title": "DIỄN TẬP ABLE ARCHER 83",
             "desc": "Liên Xô hiểu lầm cuộc tập trận NATO năm 1983 là đòn tấn công hạt nhân thật.",
             "opt_a": ("Giảm cấp độ báo động ngay", "+20 Uy tín · +10 QH Nga", {"prestige": 20, "boost_region_rel": (["RUS"], 10)}),
             "opt_b": ("Giữ răn đe tối đa", "+15k Quân · +4 Tai tiếng", {"army": 15000, "infamy": 4.0}),
         }},
        {"id": "usa_reykjavik_disarm", "era": 8, "min_year": 1986, "branch": "mil", "tier": 1, "turns": 18, "prereq": [],
         "mutually_exclusive": ["usa_sdi_star_wars"],
         "cost": {"treasury": 300},
         "name": "[Nếu như] Hội nghị Reykjavik 1986", "desc": "Từ bỏ SDI để ký hiệp ước giải trừ toàn bộ vũ khí hạt nhân với Gorbachev.",
         "effect_short": "+60 Uy tín · -10 Tai tiếng · +40 QH Nga",
         "effects": {"prestige": 60, "infamy": -10.0, "boost_region_rel": (["RUS"], 40)}},
        {"id": "usa_end_cold_war", "era": 8, "min_year": 1989, "branch": "pol", "tier": 2, "turns": 24, "prereq": ["usa_detente"],
         "cost": {"treasury": 400},
         "name": "Chiến tranh Lạnh Kết thúc", "desc": "Hoa Kỳ vươn lên vị thế siêu cường duy nhất định hình thế kỷ 21.",
         "effect_short": "+120 Uy tín · -10% Bất ổn · +15% GDP",
         "effects": {"prestige": 120, "unrest": -10.0, "gdp_mult": 1.15}},

        # ── THỜI KỲ 9: TOÀN CẦU HÓA (1991–2007) ──
        {"id": "usa_gulf_war", "era": 9, "min_year": 1991, "branch": "mil", "tier": 1, "turns": 12, "prereq": [],
         "cost": {"treasury": 500},
         "name": "Chiến tranh Vùng Vịnh", "desc": "Chiến dịch Bão táp Sa mạc phô diễn vũ khí chính xác cao.",
         "effect_short": "+45 Uy tín · +15k Quân · +10 Máy bay",
         "effects": {"prestige": 45, "army": 15000, "grant_air": ("fighter", 10)}},
        {"id": "usa_internet_revolution", "era": 9, "min_year": 1992, "branch": "econ", "tier": 1, "turns": 36, "prereq": [],
         "cost": {"treasury": 800},
         "name": "Cách mạng Internet & Dot-com", "desc": "Thung lũng Silicon thương mại hóa mạng Internet toàn cầu.",
         "effect_short": "+30% GDP · +350đ Nghiên cứu · +35 Uy tín",
         "effects": {"gdp_mult": 1.30, "research": 350, "prestige": 35}},
        {"id": "usa_nafta", "era": 9, "min_year": 1994, "branch": "pol", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 300},
         "name": "Hiệp định Thương mại NAFTA", "desc": "Khu vực thương mại tự do Bắc Mỹ cùng Canada và Mexico.",
         "effect_short": "+15% GDP · +30 QH Canada & Mexico",
         "effects": {"gdp_mult": 1.15, "boost_region_rel": (["CAN", "MEX"], 30)}},
        {"id": "usa_kyoto_protocol", "era": 9, "min_year": 1997, "branch": "pol", "tier": 2, "turns": 18, "prereq": ["usa_nafta"],
         "cost": {"treasury": 450},
         "name": "[Nếu như] Phê chuẩn Nghị định thư Kyoto", "desc": "Cam kết cắt giảm khí thải toàn cầu và dẫn dắt công nghệ xanh.",
         "effect_short": "+45 Uy tín · -6% Bất ổn · +150đ NC",
         "effects": {"prestige": 45, "unrest": -6.0, "research": 150}},
        {"id": "usa_war_on_terror", "era": 9, "min_year": 2001, "branch": "mil", "tier": 2, "turns": 36, "prereq": ["usa_gulf_war"],
         "cost": {"treasury": 1100},
         "name": "Sau 11/9 & Chống Khủng bố", "desc": "Đạo luật Ái quốc, thành lập An ninh Nội địa và tăng cường quân sự.",
         "effect_short": "+35k Quân · +6% Bất ổn · +20 Uy tín",
         "effects": {"army": 35000, "unrest": 6.0, "prestige": 20}},
        {"id": "usa_iraq_intervention", "era": 9, "min_year": 2003, "branch": "mil", "tier": 3, "turns": 36, "prereq": ["usa_war_on_terror"],
         "mutually_exclusive": ["usa_no_iraq_war"],
         "cost": {"treasury": 1800},
         "name": "Can thiệp vào Iraq (2003)", "desc": "Chiến dịch quân sự tốn kém kéo dài tại Trung Đông.",
         "effect_short": "-25 Uy tín · +15 Tai tiếng · +10% Bất ổn",
         "effects": {"prestige": -25, "infamy": 15.0, "unrest": 10.0}},
        {"id": "usa_no_iraq_war", "era": 9, "min_year": 2003, "branch": "pol", "tier": 3, "turns": 16, "prereq": ["usa_war_on_terror"],
         "mutually_exclusive": ["usa_iraq_intervention"],
         "cost": {"treasury": 200},
         "name": "[Nếu như] Không Xâm lược Iraq", "desc": "Giữ ngân khố và uy tín quốc tế thay vì sa lầy tại Trung Đông.",
         "effect_short": "+£900 · +35 Uy tín · -5% Bất ổn",
         "effects": {"treasury": 900, "prestige": 35, "unrest": -5.0}},

        # ── THỜI KỲ 10: THỜI ĐẠI HIỆN NAY (2008+) ──
        {"id": "usa_2008_crisis", "era": 10, "min_year": 2008, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
         "mutually_exclusive": ["usa_lehman_free_market"],
         "cost": {"treasury": 1500},
         "name": "Giải cứu Khủng hoảng 2008", "desc": "Gói TARP cứu trợ hệ thống ngân hàng và kích thích kinh tế.",
         "effect_short": "+18% GDP · -6% Bất ổn",
         "effects": {"gdp_mult": 1.18, "unrest": -6.0}},
        {"id": "usa_lehman_free_market", "era": 10, "min_year": 2008, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
         "mutually_exclusive": ["usa_2008_crisis"],
         "cost": {"treasury": 300},
         "name": "[Nếu như] Cứu Lehman / Tự điều chỉnh", "desc": "Tái cấu trúc mạnh tay thị trường tài chính thay vì bơm tiền TARP.",
         "effect_short": "+£1,200 · +14% GDP · +7% Bất ổn",
         "effects": {"treasury": 1200, "gdp_mult": 1.14, "unrest": 7.0}},
        {"id": "usa_obamacare", "era": 10, "min_year": 2010, "branch": "pol", "tier": 1, "turns": 18, "prereq": [],
         "cost": {"treasury": 900},
         "name": "Đạo luật Chăm sóc Sức khỏe (ACA)", "desc": "Mở rộng bảo hiểm y tế toàn dân Obamacare.",
         "effect_short": "-7% Bất ổn · +2% Dân số · +1 Bệnh viện",
         "effects": {"unrest": -7.0, "pop_mult": 1.02, "grant_buildings": ["hospital"]}},
        {"id": "usa_smartphone_era", "era": 10, "min_year": 2008, "branch": "econ", "tier": 2, "turns": 24, "prereq": ["usa_2008_crisis"],
         "cost": {"treasury": 700},
         "name": "Kỷ nguyên Smartphone & Mạng Xã hội", "desc": "Big Tech Mỹ thống lĩnh hệ sinh thái di động toàn cầu.",
         "effect_short": "+25% GDP · +260đ Nghiên cứu · +30 UT",
         "effects": {"gdp_mult": 1.25, "research": 260, "prestige": 30}},
        {"id": "usa_covid19", "era": 10, "min_year": 2020, "branch": "pol", "tier": 2, "turns": 18, "prereq": ["usa_obamacare"],
         "cost": {"treasury": 1200},
         "name": "Ứng phó Đại dịch COVID-19", "desc": "Chiến dịch thần tốc phát triển vaccine mRNA và cứu trợ dân sinh.",
         "effect_short": "+180đ Nghiên cứu · -5% Bất ổn · +25 UT",
         "effects": {"research": 180, "unrest": -5.0, "prestige": 25},
         "mid_event": {
             "title": "ĐẠI DỊCH COVID-19: PHONG TỎA HAY MỞ CỬA?",
             "desc": "Dịch bệnh lan rộng trên toàn quốc, gây áp lực nặng nề lên y tế và kinh tế.",
             "opt_a": ("Ưu tiên Phong tỏa & Tiêm chủng", "-£800 · -8% Bất ổn · +20 Uy tín", {"treasury": -800, "unrest": -8.0, "prestige": 20}),
             "opt_b": ("Giữ mở cửa Kinh tế tối đa", "+10% GDP · +8% Bất ổn", {"gdp_mult": 1.10, "unrest": 8.0}),
         }},
        {"id": "usa_chips_ira", "era": 10, "min_year": 2022, "branch": "econ", "tier": 3, "turns": 24, "prereq": ["usa_smartphone_era"],
         "cost": {"treasury": 1400},
         "name": "Đạo luật CHIPS & Giảm Lạm phát", "desc": "Tái công nghiệp hóa bán dẫn và chuyển đổi năng lượng sạch.",
         "effect_short": "+24% GDP · +2 NM Điện · +200đ NC",
         "effects": {"gdp_mult": 1.24, "research": 200, "grant_buildings": ["power_plant", "power_plant"]}},
        {"id": "usa_ai_race", "era": 10, "min_year": 2023, "branch": "mil", "tier": 1, "turns": 36, "prereq": [],
         "cost": {"treasury": 1800, "research": 180},
         "name": "Cuộc đua Trí tuệ Nhân tạo (AI)", "desc": "Đột phá siêu máy tính AI dẫn dắt kỷ nguyên công nghệ mới.",
         "effect_short": "+500đ Nghiên cứu · +32% GDP · +80 Uy tín",
         "effects": {"research": 500, "gdp_mult": 1.32, "prestige": 80}},
    ],

    "AUS": [
        {"id": "aus_metternich", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Hệ thống Metternich", "desc": "Giữ ổn định đế chế đa sắc tộc và ảnh hưởng ngoại giao châu Âu.",
         "effect_short": "+25 Uy tín · -6% Bất ổn", "effects": {"prestige": 25, "unrest": -6.0}},
        {"id": "aus_compromise", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["aus_metternich"],
         "name": "Thỏa hiệp Áo - Hung", "desc": "Hòa giải quý tộc Hungary để mở đường thành lập Đế chế Áo-Hung.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +30 Uy tín · +20 QH", "effects": {"unlock_tech": "nationalism", "prestige": 30}},
        {"id": "aus_danube_federation", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["aus_compromise"],
         "name": "Liên bang Sông Danube", "desc": "Đoàn kết các dân tộc Trung Âu dưới vương miện Vienna.",
         "effect_short": "+35 Uy tín · +10% GDP · +50đ Nghiên cứu", "effects": {"prestige": 35, "gdp_mult": 1.10, "research": 50}},

        {"id": "aus_bohemia_ind", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Công nghiệp hóa Bohemia", "desc": "Phát triển vùng công nghiệp hàng đầu Trung Âu.",
         "effect_short": "+£400 · +14% GDP · +1 Nhà máy Thép", "effects": {"treasury": 400, "gdp_mult": 1.14, "grant_buildings": ["steel_mill"]}},
        {"id": "aus_vienna_rail", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["aus_bohemia_ind"],
         "name": "Đường sắt Hoàng gia Vienna", "desc": "Kết nối Vienna - Prague - Budapest - Trieste.",
         "effect_short": "+1 Đường sắt · +1 Cảng biển · +12% GDP", "effects": {"gdp_mult": 1.12, "grant_buildings": ["railway", "port"]}},
        {"id": "aus_krupp_east", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["aus_vienna_rail"],
         "name": "Tổ hợp Công nghiệp Skoda", "desc": "Trở thành cường quốc chế tạo cơ khí & đại bác hàng đầu.",
         "effect_short": "+£550 · +55đ Nghiên cứu · +20 Uy tín", "effects": {"treasury": 550, "research": 55, "prestige": 20}},

        {"id": "aus_balkan_push", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Phòng tuyến Balkan", "desc": "Củng cố quân đội phía Nam và chuẩn bị mở rộng sang Bosnia/Serbia.",
         "effect_short": "+12k Quân · Cấp Core Bosnia & Croatia", "effects": {"army": 12000, "prestige": 15, "claim_states": ["STATE_BOSNIA", "STATE_CROATIA"]}},
        {"id": "aus_counter_prussia", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["aus_balkan_push"],
         "name": "Giành Bá quyền Đức", "desc": "Tăng cường pháo binh và học viện chuẩn bị đối trọng Phổ.",
         "effect_short": "+1 Học viện · +25 Uy tín · Cấp Core Silesia", "effects": {"grant_buildings": ["military_academy"], "prestige": 25, "claim_states": ["STATE_SILESIA", "STATE_BAVARIA"]}},
        {"id": "aus_imperial_army", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["aus_counter_prussia"],
         "name": "Quân đội Đế chế K.u.K", "desc": "Hiện đại hóa lục quân tinh nhuệ bảo vệ Trung Âu.",
         "effect_short": "Học thuyết Tinh nhuệ · +30 Uy tín", "effects": {"doctrine": "elite", "prestige": 30}},
    ],

    "CHI": [
        {"id": "chi_self_strengthen", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Vận động Dương Vụ", "desc": "Học hỏi kỹ thuật phương Tây để giữ vững nền tảng Đại Thanh.",
         "effect_short": "+4% Học thức · +65đ Nghiên cứu", "effects": {"literacy": 0.04, "research": 65}},
        {"id": "chi_zongli_yamen", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["chi_self_strengthen"],
         "name": "Cải cách Tổng lý Nha môn", "desc": "Hiện đại hóa ngoại giao và hành chính trung ương.",
         "effect_short": "+25 Uy tín · Luật Quan chức Bổ nhiệm", "effects": {"prestige": 25, "set_law": ("Bureaucracy", "Appointed Bureaucrats")}},
        {"id": "chi_dragon_awakes", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["chi_zongli_yamen"],
         "name": "Thức tỉnh Thiên triều", "desc": "Chấm dứt thế kỷ suy yếu, khôi phục vị thế Đại cường.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +45 Uy tín · -8% Bất ổn", "effects": {"unlock_tech": "nationalism", "prestige": 45, "unrest": -8.0}},

        {"id": "chi_grand_canal", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Đại Vận Hà & Nông nghiệp", "desc": "Khôi phục thủy lợi Hoa Bắc và nguồn thu thuế.",
         "effect_short": "+£500 · +12% GDP · +1 Trang trại", "effects": {"treasury": 500, "gdp_mult": 1.12, "grant_buildings": ["rye_farm"]}},
        {"id": "chi_jiangnan_arsenal", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["chi_grand_canal"],
         "name": "Công xưởng Giang Nam", "desc": "Thành lập cơ sở luyện thép, đóng tàu và chế tạo súng hiện đại.",
         "effect_short": "+1 Nhà máy Thép · +1 Vũ khí · +15% GDP", "effects": {"gdp_mult": 1.15, "grant_buildings": ["steel_mill", "arms_industry"]}},
        {"id": "chi_beijing_rail", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["chi_jiangnan_arsenal"],
         "name": "Đường sắt Kinh-Hán", "desc": "Kết nối Bắc Kinh - Vũ Hán - Quảng Châu.",
         "effect_short": "Mở CN Đường sắt · +£700 · +25 Uy tín", "effects": {"unlock_tech": "railway", "treasury": 700, "prestige": 25}},

        {"id": "chi_new_army", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Tân Quân Tinh nhuệ", "desc": "Cải tổ Bát Kỳ thành quân đội chính quy hiện đại.",
         "effect_short": "Học thuyết Tinh nhuệ · +20 Uy tín", "effects": {"doctrine": "elite", "prestige": 20}},
        {"id": "chi_beiyang_fleet", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["chi_new_army"],
         "name": "Hạm đội Bắc Dương", "desc": "Xây dựng hạm đội thiết giáp hạm bảo vệ Hoàng Hải.",
         "effect_short": "+5 Tàu Chiến · +1 Xưởng tàu · +25 UT", "effects": {"grant_ships": ("cap", 5), "grant_buildings": ["shipyard"], "prestige": 25}},
        {"id": "chi_recover_treaty_ports", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["chi_beiyang_fleet"],
         "name": "Thu hồi Chủ quyền Biên cương", "desc": "Tăng cường phòng tuyến Đông Á và bảo vệ các nước phiên thuộc.",
         "effect_short": "+1 Pháo đài · +35 Uy tín · +10k Quân", "effects": {"grant_buildings": ["fort"], "prestige": 35, "army": 10000}},
    ],

    "TUR": [
        {"id": "tur_tanzimat", "branch": "pol", "tier": 1, "turns": 3, "prereq": [],
         "name": "Cải cách Tanzimat", "desc": "Hiện đại hóa luật pháp, thuế khóa và quân đội Đế chế Ottoman.",
         "effect_short": "+4% Học thức · +60đ Nghiên cứu · +20 UT", "effects": {"literacy": 0.04, "research": 60, "prestige": 20}},
        {"id": "tur_ottomanism", "branch": "pol", "tier": 2, "turns": 4, "prereq": ["tur_tanzimat"],
         "name": "Chủ nghĩa Ottoman Thống nhất", "desc": "Giảm bất mãn các dân tộc trong đế chế và chuẩn hóa hành chính.",
         "effect_short": "-8% Bất ổn · +25 Uy tín · Luật Bổ nhiệm", "effects": {"unrest": -8.0, "prestige": 25, "set_law": ("Bureaucracy", "Appointed Bureaucrats")}},
        {"id": "tur_modern_caliphate", "branch": "pol", "tier": 3, "turns": 4, "prereq": ["tur_ottomanism"],
         "name": "Phục hưng Cổng Cao (Sublime Porte)", "desc": "Giành lại tiếng nói cường quốc trong nền chính trị châu Âu.",
         "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín", "effects": {"unlock_tech": "nationalism", "prestige": 35}},

        {"id": "tur_anatolia_rail", "branch": "econ", "tier": 1, "turns": 3, "prereq": [],
         "name": "Khai thác Tiểu Á", "desc": "Phát triển nông nghiệp, chợ thương mại và mỏ than Anatolia.",
         "effect_short": "+£350 · +12% GDP · +1 Mỏ Than", "effects": {"treasury": 350, "gdp_mult": 1.12, "grant_buildings": ["coal_mine"]}},
        {"id": "tur_bosphorus_trade", "branch": "econ", "tier": 2, "turns": 4, "prereq": ["tur_anatolia_rail"],
         "name": "Thương cảng Eo biển Bosphorus", "desc": "Thu phí hàng hải Biển Đen và mở rộng đóng tàu Istanbul.",
         "effect_short": "+1 Cảng biển · +1 Ngân hàng · +14% GDP", "effects": {"gdp_mult": 1.14, "grant_buildings": ["port", "bank"]}},
        {"id": "tur_orient_express", "branch": "econ", "tier": 3, "turns": 4, "prereq": ["tur_bosphorus_trade"],
         "name": "Tuyến Đường sắt Tốc hành Phương Đông", "desc": "Kết nối Istanbul tới Trung Đông và châu Âu.",
         "effect_short": "Mở CN Đường sắt · +£550 · +25 Uy tín", "effects": {"unlock_tech": "railway", "treasury": 550, "prestige": 25}},

        {"id": "tur_nizam_i_cedid", "branch": "mil", "tier": 1, "turns": 3, "prereq": [],
         "name": "Quân đội Mới Nizam-i Cedid", "desc": "Hiện đại hóa lục quân Ottoman theo chuẩn châu Âu.",
         "effect_short": "Học thuyết Tinh nhuệ · +12k Quân · +15 UT", "effects": {"doctrine": "elite", "army": 12000, "prestige": 15}},
        {"id": "tur_levant_control", "branch": "mil", "tier": 2, "turns": 4, "prereq": ["tur_nizam_i_cedid"],
         "name": "Thu hồi Syria & Ai Cập", "desc": "Củng cố yêu sách lịch sử tại vùng Cận Đông.",
         "effect_short": "+20 UT · Cấp Core Syria & Lower Egypt", "effects": {"prestige": 20, "claim_states": ["STATE_SYRIA", "STATE_PALESTINE", "STATE_LOWER_EGYPT"]}},
        {"id": "tur_golden_horn_fleet", "branch": "mil", "tier": 3, "turns": 4, "prereq": ["tur_levant_control"],
         "name": "Hạm đội Sừng Vàng", "desc": "Xây dựng hạm đội kiểm soát Đông Địa Trung Hải.",
         "effect_short": "+5 Tàu Chiến · +1 Pháo đài · +30 UT", "effects": {"grant_ships": ("cap", 5), "grant_buildings": ["fort"], "prestige": 30}},
    ],
}

# Cây Trọng tâm 6 Thời kỳ (1836 -> 2026+) cho TẤT CẢ các quốc gia còn lại nếu tồn tại đến hiện đại!
GENERIC_FOCUS_TREE = [
    # ── THỜI KỲ 1 (1836–1860) ──
    {"id": "gen_econ_1", "era": 1, "min_year": 1836, "branch": "econ", "tier": 1, "turns": 8, "prereq": [],
     "name": "Quy hoạch Kinh tế Quốc gia", "desc": "Tăng cường khai thác nông lâm, thương mại nội địa và ổn định kho bạc.",
     "effect_short": "+£300 · +12% GDP · +1 Chợ Thương mại",
     "effects": {"treasury": 300, "gdp_mult": 1.12, "grant_buildings": ["local_market"]}},
    {"id": "gen_pol_1", "era": 1, "min_year": 1836, "branch": "pol", "tier": 1, "turns": 8, "prereq": [],
     "name": "Học viện Khoa học Quốc gia", "desc": "Đầu tư trường học và khuyến khích nghiên cứu kỹ thuật hiện đại.",
     "effect_short": "+4% Học thức · +65đ Nghiên cứu · +1 Trường",
     "effects": {"literacy": 0.04, "research": 65, "grant_buildings": ["school"]}},
    {"id": "gen_mil_1", "era": 1, "min_year": 1836, "branch": "mil", "tier": 1, "turns": 8, "prereq": [],
     "name": "Chỉnh đốn Quân đội Chính quy", "desc": "Chuyển đổi sang lực lượng tinh nhuệ ít tốn kém nhưng tác chiến sắc bén.",
     "effect_short": "Học thuyết Tinh nhuệ · +8k Quân · +15 UT",
     "effects": {"doctrine": "elite", "army": 8000, "prestige": 15}},

    # ── THỜI KỲ 2 (1861–1890) ──
    {"id": "gen_econ_2", "era": 2, "min_year": 1861, "branch": "econ", "tier": 1, "turns": 14, "prereq": [],
     "cost": {"treasury": 200},
     "name": "Công nghiệp hóa Trọng điểm", "desc": "Xây dựng các cơ sở khai khoáng và luyện thép nền tảng.",
     "effect_short": "+1 Nhà máy Thép · +15% GDP · +15 Uy tín",
     "effects": {"gdp_mult": 1.15, "prestige": 15, "grant_buildings": ["steel_mill"]}},
    {"id": "gen_pol_2", "era": 2, "min_year": 1861, "branch": "pol", "tier": 1, "turns": 14, "prereq": [],
     "name": "Cải cách Hành chính & Pháp trị", "desc": "Ổn định chính quyền trung ương và giảm bất mãn dân chúng.",
     "effect_short": "+25 Uy tín · -6% Bất ổn · +45đ Nghiên cứu",
     "effects": {"prestige": 25, "unrest": -6.0, "research": 45}},
    {"id": "gen_mil_2", "era": 2, "min_year": 1861, "branch": "mil", "tier": 1, "turns": 14, "prereq": [],
     "cost": {"treasury": 180},
     "name": "Phòng thủ Biên cương & Hải quân", "desc": "Xây dựng pháo đài biên giới và đóng tàu chiến bảo vệ bờ biển.",
     "effect_short": "+1 Pháo đài · +3 Tàu Chiến · +20 Uy tín",
     "effects": {"grant_buildings": ["fort"], "grant_ships": ("cap", 3), "prestige": 20}},

    # ── THỜI KỲ 3 (1891–1918) ──
    {"id": "gen_econ_3", "era": 3, "min_year": 1891, "branch": "econ", "tier": 1, "turns": 18, "prereq": [],
     "cost": {"treasury": 300},
     "name": "Huyết mạch Đường sắt & Ngân hàng", "desc": "Hoàn thiện hạ tầng tài chính và giao thông kết nối toàn quốc.",
     "effect_short": "+£550 · +15% GDP · +25 Uy tín",
     "effects": {"treasury": 550, "gdp_mult": 1.15, "prestige": 25, "grant_buildings": ["railway"]}},
    {"id": "gen_pol_3", "era": 3, "min_year": 1891, "branch": "pol", "tier": 1, "turns": 16, "prereq": [],
     "name": "Khát vọng Quốc gia Thống nhất", "desc": "Khơi dậy tinh thần tự cường dân tộc, mở khóa Formables & Ngoại giao.",
     "effect_short": "Mở Chủ nghĩa Dân tộc · +35 Uy tín",
     "effects": {"unlock_tech": "nationalism", "prestige": 35}},
    {"id": "gen_mil_3", "era": 3, "min_year": 1891, "branch": "mil", "tier": 1, "turns": 18, "prereq": [],
     "cost": {"treasury": 250},
     "name": "Vươn tầm Cường quốc Khu vực", "desc": "Hoàn thiện học viện sĩ quan, mở rộng tầm ảnh hưởng khu vực.",
     "effect_short": "+1 Học viện Quân sự · +30 Uy tín · +£350",
     "effects": {"grant_buildings": ["military_academy"], "prestige": 30, "treasury": 350}},

    # ── THỜI KỲ 4 (1919–1945) ──
    {"id": "gen_econ_4", "era": 4, "min_year": 1919, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 400},
     "name": "Điện khí hóa & Công nghiệp Nặng", "desc": "Phát triển lưới điện quốc gia và công xưởng cơ khí hiện đại.",
     "effect_short": "+20% GDP · +1 Nhà máy Điện · +80đ NC",
     "effects": {"gdp_mult": 1.20, "research": 80, "grant_buildings": ["power_plant"]}},
    {"id": "gen_pol_4", "era": 4, "min_year": 1919, "branch": "pol", "tier": 1, "turns": 18, "prereq": [],
     "name": "An sinh & Hiến pháp Hiện đại", "desc": "Cải thiện phúc lợi xã hội, bảo vệ ổn định trong giai đoạn biến động.",
     "effect_short": "-8% Bất ổn · +30 Uy tín · +3% Học thức",
     "effects": {"unrest": -8.0, "prestige": 30, "literacy": 0.03}},
    {"id": "gen_mil_4", "era": 4, "min_year": 1919, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 450},
     "name": "Thành lập Không quân Quốc gia", "desc": "Trang bị phi đội tiêm kích và tăng cường lực lượng cơ giới.",
     "effect_short": "+20k Quân · +8 Tiêm kích · +25 Uy tín",
     "effects": {"army": 20000, "grant_air": ("fighter", 8), "prestige": 25}},

    # ── THỜI KỲ 5 (1945–1991) ──
    {"id": "gen_econ_5", "era": 5, "min_year": 1945, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 550},
     "name": "Thương mại Quốc tế & Đô thị hóa", "desc": "Mở rộng cảng biển, ngân hàng và xuất khẩu hàng hóa toàn cầu.",
     "effect_short": "+25% GDP · +1 Ngân hàng · +1 Cảng biển",
     "effects": {"gdp_mult": 1.25, "grant_buildings": ["bank", "port"]}},
    {"id": "gen_pol_5", "era": 5, "min_year": 1945, "branch": "pol", "tier": 1, "turns": 24, "prereq": [],
     "name": "Đại học & Y tế Toàn dân", "desc": "Đầu tư nghiên cứu khoa học và chăm sóc sức khỏe phổ thông.",
     "effect_short": "+5% Học thức · +150đ NC · +1 Bệnh viện",
     "effects": {"literacy": 0.05, "research": 150, "grant_buildings": ["hospital", "university"]}},
    {"id": "gen_mil_5", "era": 5, "min_year": 1945, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 500},
     "name": "Răn đe Chiến lược & Tên lửa", "desc": "Hiện đại hóa hải – không quân bảo vệ chủ quyền trong Chiến tranh Lạnh.",
     "effect_short": "+5 Tàu Chiến · +10 Máy bay · +35 UT",
     "effects": {"grant_ships": ("cap", 5), "grant_air": ("fighter", 10), "prestige": 35}},

    # ── THỜI KỲ 6 (1991–2026+) ──
    {"id": "gen_econ_6", "era": 6, "min_year": 1991, "branch": "econ", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 750},
     "name": "Kinh tế Số & Toàn cầu hóa", "desc": "Chuyển đổi sang dịch vụ công nghệ cao và thương mại điện tử.",
     "effect_short": "+28% GDP · +220đ Nghiên cứu · +40 UT",
     "effects": {"gdp_mult": 1.28, "research": 220, "prestige": 40}},
    {"id": "gen_pol_6", "era": 6, "min_year": 2005, "branch": "pol", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 650},
     "name": "Năng lượng Xanh & Tương lai 2026", "desc": "Phát triển năng lượng tái tạo, AI và chính phủ điện tử bền vững.",
     "effect_short": "+300đ NC · -8% Bất ổn · +50 Uy tín",
     "effects": {"research": 300, "unrest": -8.0, "prestige": 50}},
    {"id": "gen_mil_6", "era": 6, "min_year": 2000, "branch": "mil", "tier": 1, "turns": 24, "prereq": [],
     "cost": {"treasury": 700},
     "name": "Quân đội Thông minh Thế kỷ 21", "desc": "Tích hợp trinh sát vệ tinh, không quân phản lực và phòng thủ mạng.",
     "effect_short": "+25k Quân · +12 Chiến đấu cơ · +45 UT",
     "effects": {"army": 25000, "grant_air": ("fighter", 12), "prestige": 45}},
]


GP_FOCUS_ERAS = [
    {"id": 1, "short": "1836–60", "title": "1836–1860 · Kỷ nguyên Cách mạng",   "min_year": 1836},
    {"id": 2, "short": "1861–90", "title": "1861–1890 · Công nghiệp & Đế quốc",  "min_year": 1861},
    {"id": 3, "short": "1891–18", "title": "1891–1918 · Chạy đua & Thế chiến I", "min_year": 1891},
    {"id": 4, "short": "1919–45", "title": "1919–1945 · Giữa hai Cuộc chiến",   "min_year": 1919},
    {"id": 5, "short": "1945–91", "title": "1945–1991 · Chiến tranh Lạnh",       "min_year": 1945},
    {"id": 6, "short": "1991–26", "title": "1991–2026+ · Toàn cầu hóa & AI",     "min_year": 1991},
]


def _gp_year_to_era(yr):
    if yr <= 1860:
        return 1
    if yr <= 1890:
        return 2
    if yr <= 1918:
        return 3
    if yr <= 1945:
        return 4
    if yr <= 1991:
        return 5
    return 6


def _merge_legacy_gp_trees():
    """Chuẩn hóa & gộp cây trọng tâm 1836->hiện đại của 8 cường quốc (army*1000, tách cost/effects, chia 5 thời kỳ)."""
    def _n(fid, name, yr, turns, req=(), excl=(), alt=False, note="", **fx):
        era = _gp_year_to_era(yr)
        if fx.get("army", 0) != 0:
            branch = "mil"
        elif fx.get("gdp", 0) != 0 or fx.get("treasury", 0) != 0:
            branch = "econ"
        else:
            branch = "pol"

        cost = {}
        eff = {}
        short_parts = []
        if "treasury" in fx:
            tv = int(fx["treasury"] * 3)
            if tv < 0:
                cost["treasury"] = abs(tv)
            else:
                eff["treasury"] = tv
                short_parts.append(f"+£{tv}")
        if "gdp" in fx:
            eff["gdp_mult"] = round(1.0 + fx["gdp"], 3)
            short_parts.append(f"{fx['gdp']*100:+.0f}% GDP")
        if "pop" in fx:
            eff["pop_mult"] = round(1.0 + fx["pop"], 3)
            short_parts.append(f"{fx['pop']*100:+.0f}% Dân số")
        if "prestige" in fx:
            eff["prestige"] = fx["prestige"]
            short_parts.append(f"{fx['prestige']:+d} UT")
        if "army" in fx:
            av = int(fx["army"] * 1000)
            eff["army"] = av
            short_parts.append(f"{fx['army']:+d}k Quân")
        if "research" in fx:
            eff["research"] = fx["research"]
            short_parts.append(f"+{fx['research']}đ NC")

        disp_name = f"[Nếu như] {name}" if alt else name
        desc_txt = note or ("Nhánh rẽ lịch sử thay thế." if alt else "Sự kiện trọng tâm lịch sử.")
        return {
            "id": fid, "era": era, "min_year": yr, "branch": branch, "tier": 1,
            "turns": turns, "prereq": list(req), "mutually_exclusive": list(excl),
            "cost": cost, "name": disp_name, "desc": desc_txt,
            "effect_short": " · ".join(short_parts) or desc_txt[:36], "effects": eff,
        }

    raw_gp = {
        "GBR": [
            _n("gbr_opium","Chiến tranh Nha phiến",1839,24,prestige=15,treasury=-40,note="Mở Hồng Kông và các cảng hiệp ước"),
            _n("gbr_railway","Cơn sốt đường sắt",1840,24,gdp=0.05,treasury=-60),
            _n("gbr_corn","Bãi bỏ Luật Ngũ cốc",1845,18,gdp=0.04,prestige=10,note="Thương mại tự do"),
            _n("gbr_crimea","Chiến tranh Crimea",1853,30,excl=("gbr_crimea_stay",),army=15,prestige=15,treasury=-120),
            _n("gbr_crimea_stay","Đứng ngoài Crimea",1853,6,excl=("gbr_crimea",),alt=True,treasury=40,prestige=-10,note="Nga mạnh hơn ở Balkan"),
            _n("gbr_india","Đàn áp binh biến Ấn Độ",1857,18,excl=("gbr_india_reform",),army=10,prestige=10,note="Chuyển quyền cai trị về Vương quốc"),
            _n("gbr_india_reform","Cải cách Ấn Độ sớm",1857,24,excl=("gbr_india",),alt=True,prestige=15,note="Giảm bất ổn lâu dài tại Ấn Độ"),
            _n("gbr_suez","Mua cổ phần kênh Suez",1875,6,treasury=-60,prestige=20,note="Ảnh hưởng tại Ai Cập"),
            _n("gbr_africa","Tranh giành châu Phi",1880,36,gdp=0.05,prestige=30,note="Mở thuộc địa từ Cape đến Cairo"),
            _n("gbr_union","Giữ Liên hiệp với Ireland",1886,12,excl=("gbr_homerule",),army=5,note="Bất ổn Ireland kéo dài"),
            _n("gbr_homerule","Ireland tự trị",1886,18,excl=("gbr_union",),alt=True,prestige=-5,note="Giảm bất ổn Ireland"),
            _n("gbr_german_pact","Liên minh Anh–Đức",1898,18,excl=("gbr_entente",),alt=True,prestige=10,note="Quan hệ Đức +50, Pháp và Nga -30"),
            _n("gbr_entente","Hiệp ước thân thiện Anh–Pháp",1904,12,excl=("gbr_german_pact",),prestige=15,note="Quan hệ Pháp +50"),
            _n("gbr_ww1","Tham chiến năm 1914",1914,48,excl=("gbr_neutral14",),army=80,treasury=-240,prestige=30),
            _n("gbr_neutral14","Đứng ngoài chiến tranh lục địa",1914,12,excl=("gbr_ww1",),alt=True,treasury=50,prestige=-30,note="Mất tiếng nói tại hòa ước"),
            _n("gbr_appease","Nhân nhượng Đức",1936,24,excl=("gbr_munich_stand",),treasury=40,prestige=-10,note="Có thêm thời gian tái vũ trang"),
            _n("gbr_munich_stand","Cứng rắn tại Munich",1938,12,excl=("gbr_appease",),alt=True,army=30,treasury=-60,note="Tái vũ trang sớm"),
            _n("gbr_ww2","Chiến đấu một mình 1940",1939,60,excl=("gbr_peace40",),army=110,prestige=40,treasury=-320),
            _n("gbr_peace40","Hòa đàm với Đức 1940",1940,6,excl=("gbr_ww2",),alt=True,prestige=-60,note="Giữ đế quốc nhưng mất vị thế"),
            _n("gbr_nhs","Nhà nước phúc lợi và NHS",1945,36,pop=0.01,treasury=-80,note="Giảm bất ổn xã hội"),
            _n("gbr_india_indep","Trao độc lập cho Ấn Độ",1947,12,excl=("gbr_hold_india",),prestige=-20,army=-20,note="Giảm chi quân sự"),
            _n("gbr_hold_india","Giữ Ấn Độ bằng vũ lực",1946,24,excl=("gbr_india_indep",),alt=True,army=40,treasury=-100,note="Bất ổn nặng tại thuộc địa"),
            _n("gbr_eec63","Gia nhập EEC sớm",1963,18,excl=("gbr_eec",),alt=True,gdp=0.04,prestige=10),
            _n("gbr_eec","Gia nhập EEC",1973,18,excl=("gbr_eec63",),gdp=0.03,prestige=10),
        ],
        "FRA": [
            _n("fra_algeria","Chinh phục Algérie",1836,36,army=10,prestige=10,note="Mở thuộc địa Bắc Phi"),
            _n("fra_reform47","Cải cách bầu cử 1847",1847,12,excl=("fra_1848",),alt=True,prestige=5,note="Tránh cách mạng 1848"),
            _n("fra_1848","Cách mạng 1848 & Cộng hòa II",1848,12,excl=("fra_reform47",),prestige=-5,note="Bất ổn tạm thời"),
            _n("fra_republic2","Giữ Cộng hòa thứ Hai",1851,12,req=("fra_1848",),excl=("fra_empire2",),alt=True,prestige=-5,note="Chống đảo chính Louis-Napoléon"),
            _n("fra_empire2","Đế chế thứ Hai",1852,18,req=("fra_1848",),excl=("fra_republic2",),gdp=0.04,prestige=10),
            _n("fra_paris","Cải tạo Paris (Haussmann)",1853,24,req=("fra_empire2",),gdp=0.03,treasury=-50),
            _n("fra_ems_back","Rút lui sau điện Ems",1870,6,excl=("fra_1870",),alt=True,prestige=-15,note="Tránh chiến tranh 1870"),
            _n("fra_1870","Chiến tranh Pháp–Phổ",1870,12,excl=("fra_ems_back",),army=-20,prestige=-30,treasury=-100,note="Mất Alsace-Lorraine"),
            _n("fra_colonial","Đế quốc thuộc địa",1880,36,gdp=0.04,prestige=25,note="Đông Dương, Madagascar, Tây Phi"),
            _n("fra_ww1","Chiến tranh thế giới I",1914,48,army=80,treasury=-250,prestige=20),
            _n("fra_maginot","Phòng tuyến Maginot",1930,24,excl=("fra_mobile",),army=10,treasury=-80,note="Phòng thủ tĩnh"),
            _n("fra_mobile","Quân cơ động kiểu de Gaulle",1934,24,excl=("fra_maginot",),alt=True,army=20,treasury=-60),
            _n("fra_armistice","Đình chiến 1940 (Vichy)",1940,6,excl=("fra_northafrica",),prestige=-40,army=-40),
            _n("fra_northafrica","Chính phủ sang Bắc Phi",1940,6,excl=("fra_armistice",),alt=True,prestige=10),
            _n("fra_indochina","Chiến tranh Đông Dương",1946,60,excl=("fra_negotiate",),army=20,treasury=-150,prestige=-10),
            _n("fra_negotiate","Thương lượng với Việt Nam",1946,12,excl=("fra_indochina",),alt=True,prestige=5,note="Hội nghị Fontainebleau 1946"),
            _n("fra_oas","Giữ Algérie thuộc Pháp",1958,36,excl=("fra_evian",),alt=True,army=30,prestige=-20),
            _n("fra_evian","Độc lập Algérie (Evian)",1962,24,excl=("fra_oas",),pop=-0.01,prestige=-10),
            _n("fra_nuclear","Force de frappe",1960,48,army=10,prestige=30,treasury=-120,note="Vũ khí hạt nhân độc lập"),
        ],
        "RUS": [
            _n("rus_uvarov","Chính thống – Chuyên chế",1836,12,army=5,prestige=5),
            _n("rus_vienna_note","Chấp nhận Ghi chú Vienna",1853,6,excl=("rus_crimea",),alt=True,prestige=-10,note="Tránh chiến tranh Crimea"),
            _n("rus_crimea","Chiến tranh Crimea",1853,30,excl=("rus_vienna_note",),army=10,treasury=-120,prestige=-20),
            _n("rus_emancip","Giải phóng nông nô",1861,36,excl=("rus_land_reform",),pop=0.02,gdp=0.03),
            _n("rus_land_reform","Cải cách ruộng đất triệt để",1861,48,excl=("rus_emancip",),alt=True,gdp=0.04,prestige=-5),
            _n("rus_alaska","Bán Alaska",1867,6,excl=("rus_keep_alaska",),treasury=80),
            _n("rus_keep_alaska","Giữ Alaska",1867,12,excl=("rus_alaska",),alt=True,treasury=-20,prestige=5),
            _n("rus_transsib","Đường sắt xuyên Siberia",1891,60,gdp=0.05,treasury=-100),
            _n("rus_manchu_deal","Thỏa thuận Mãn Châu–Triều Tiên",1903,12,excl=("rus_japan",),alt=True,prestige=5),
            _n("rus_japan","Chiến tranh Nga–Nhật",1904,18,excl=("rus_manchu_deal",),army=-20,prestige=-25),
            _n("rus_nomob","Trì hoãn tổng động viên",1914,6,excl=("rus_ww1",),alt=True,prestige=-10),
            _n("rus_ww1","Chiến tranh thế giới I",1914,36,excl=("rus_nomob",),army=100,treasury=-200),
            _n("rus_provisional","Chính phủ lâm thời trụ vững",1917,18,excl=("rus_october",),alt=True,prestige=5),
            _n("rus_october","Cách mạng tháng Mười",1917,18,excl=("rus_provisional",),prestige=-10),
            _n("rus_nep_keep","Giữ chính sách NEP",1928,36,excl=("rus_collect",),alt=True,gdp=0.03),
            _n("rus_collect","Tập thể hóa & Kế hoạch 5 năm",1929,60,excl=("rus_nep_keep",),gdp=0.08,pop=-0.03),
            _n("rus_west_alliance","Liên minh Anh–Pháp–Xô",1939,12,excl=("rus_pact",),alt=True,prestige=10),
            _n("rus_pact","Hiệp ước Molotov–Ribbentrop",1939,12,excl=("rus_west_alliance",),army=20),
            _n("rus_space","Chương trình không gian",1957,36,research=80,prestige=30,note="Sputnik, Gagarin"),
            _n("rus_coup","Đảo chính 1991 thành công",1991,12,excl=("rus_dissolve",),alt=True,prestige=-10),
            _n("rus_dissolve","Liên Xô tan rã",1991,12,excl=("rus_coup",),prestige=-40),
        ],
        "PRU": [
            _n("pru_zoll","Mở rộng Zollverein",1836,24,gdp=0.04,note="Liên minh thuế quan Đức"),
            _n("pru_rail","Đường sắt Phổ",1840,24,gdp=0.04,treasury=-40),
            _n("pru_frankfurt","Nhận vương miện Frankfurt",1849,6,excl=("pru_refuse",),alt=True,prestige=10),
            _n("pru_refuse","Từ chối vương miện Frankfurt",1849,6,excl=("pru_frankfurt",),prestige=-5),
            _n("pru_erfurt","Liên minh Erfurt",1850,12,excl=("pru_olmutz",),alt=True,army=10,prestige=5),
            _n("pru_olmutz","Nhượng bộ Olmütz",1850,6,excl=("pru_erfurt",),prestige=-15),
            _n("pru_roon","Cải cách quân đội Roon–Moltke",1860,24,army=40,treasury=-60),
            _n("pru_denmark","Chiến tranh Schleswig",1864,12,req=("pru_roon",),army=5,prestige=15),
            _n("pru_gastein","Liên minh Phổ–Áo kéo dài",1865,12,excl=("pru_austria",),alt=True,prestige=5),
            _n("pru_austria","Chiến tranh Áo–Phổ",1866,12,req=("pru_roon",),excl=("pru_gastein",),army=10,prestige=25),
            _n("pru_france","Chiến tranh Pháp–Phổ",1870,12,req=("pru_roon",),army=10,prestige=30,note="Thống nhất Đế quốc Đức 1871"),
            _n("pru_reinsure","Gia hạn Tái bảo hiểm với Nga",1890,12,excl=("pru_weltpolitik",),alt=True,prestige=5),
            _n("pru_weltpolitik","Chính sách thế giới & Hải quân",1897,36,excl=("pru_reinsure",),army=20,treasury=-100,prestige=15),
            _n("pru_halt","Dừng ở Belgrade 1914",1914,6,excl=("pru_ww1",),alt=True,prestige=5),
            _n("pru_ww1","Kế hoạch Schlieffen 1914",1914,48,excl=("pru_halt",),army=100,treasury=-250,prestige=10),
            _n("pru_weimar_hold","Cứu Weimar khỏi khủng hoảng",1932,24,excl=("pru_dictatorship",),alt=True,gdp=0.02,prestige=5),
            _n("pru_dictatorship","Chế độ độc tài 1933",1933,24,excl=("pru_weimar_hold",),gdp=0.04,prestige=-30),
            _n("pru_valkyrie","Âm mưu 20/7/1944 thành công",1944,6,req=("pru_dictatorship",),alt=True,prestige=10),
            _n("pru_stalin_note","Chấp nhận Ghi chú Stalin 1952",1952,24,excl=("pru_reunify",),alt=True,prestige=5),
            _n("pru_reunify","Thống nhất nước Đức",1990,24,excl=("pru_stalin_note",),pop=0.02,gdp=0.02),
        ],
        "AUS": [
            _n("aus_metternich","Hệ thống Metternich",1836,12,army=5,prestige=5),
            _n("aus_kremsier","Hiến pháp Kremsier",1849,18,excl=("aus_1848",),alt=True,prestige=-5),
            _n("aus_1848","Dập tắt cách mạng 1848",1848,18,excl=("aus_kremsier",),army=20,prestige=5),
            _n("aus_italy","Chiến tranh Ý 1859",1859,12,army=-10,prestige=-20),
            _n("aus_fursten","Cải cách Liên bang Đức 1863",1863,12,excl=("aus_prussia",),alt=True,prestige=15),
            _n("aus_prussia","Chiến tranh Áo–Phổ",1866,12,excl=("aus_fursten",),army=-20,prestige=-30),
            _n("aus_ausgleich","Thỏa hiệp Áo–Hung",1867,12,gdp=0.03),
            _n("aus_bosnia","Sáp nhập Bosnia",1908,6,prestige=10),
            _n("aus_trialism","Chế độ ba vương quốc",1908,24,req=("aus_ausgleich",),alt=True,prestige=5),
            _n("aus_mild_ultimatum","Tối hậu thư nhẹ với Serbia",1914,6,excl=("aus_ww1",),alt=True,prestige=-5),
            _n("aus_ww1","Tối hậu thư Serbia 1914",1914,48,excl=("aus_mild_ultimatum",),army=60,treasury=-200),
            _n("aus_independent","Giữ độc lập 1938",1938,6,alt=True,prestige=5),
            _n("aus_state_treaty","Hiệp ước Quốc gia, trung lập",1955,12,prestige=10),
            _n("aus_eu","Gia nhập EU",1995,12,gdp=0.03),
        ],
        "TUR": [
            _n("tur_egypt","Giải quyết xung đột Muhammad Ali",1839,18,army=-10,prestige=5),
            _n("tur_absolute","Duy trì chế độ truyền thống",1839,12,excl=("tur_tanzimat",),alt=True,prestige=-5),
            _n("tur_tanzimat","Cải cách Tanzimat",1839,36,excl=("tur_absolute",),gdp=0.03,prestige=5),
            _n("tur_crimea","Chiến tranh Crimea",1853,30,army=10,prestige=10,treasury=-80),
            _n("tur_constitution","Hiến pháp 1876",1876,12,gdp=0.01,prestige=5),
            _n("tur_keep_const","Giữ nghị viện sau 1878",1878,24,req=("tur_constitution",),alt=True,prestige=10),
            _n("tur_avoid77","Tránh chiến tranh 1877",1876,6,excl=("tur_1877",),alt=True,prestige=-10),
            _n("tur_1877","Chiến tranh Nga–Thổ 1877",1877,18,excl=("tur_avoid77",),army=-20,prestige=-20),
            _n("tur_debt","Quản lý nợ công Ottoman",1881,12,treasury=40,prestige=-10),
            _n("tur_baghdad","Đường sắt Baghdad",1903,36,gdp=0.03,treasury=-60),
            _n("tur_libunion","Liên minh Tự do cầm quyền",1908,12,excl=("tur_youngturk",),alt=True),
            _n("tur_youngturk","Cách mạng Thanh niên Thổ",1908,12,excl=("tur_libunion",),prestige=5),
            _n("tur_neutral14","Giữ trung lập 1914",1914,6,excl=("tur_ww1",),alt=True),
            _n("tur_ww1","Gia nhập Liên minh Trung tâm",1914,48,excl=("tur_neutral14",),army=60,treasury=-150,prestige=-20),
            _n("tur_sevres","Chấp nhận Hiệp ước Sèvres",1920,6,excl=("tur_republic",),alt=True,prestige=-40),
            _n("tur_republic","Cộng hòa Thổ Nhĩ Kỳ",1923,24,excl=("tur_sevres",),gdp=0.03,prestige=20),
            _n("tur_reforms","Cải cách Atatürk",1924,60,req=("tur_republic",),pop=0.01,gdp=0.04,research=60),
            _n("tur_allies43","Gia nhập Đồng minh sớm",1943,24,excl=("tur_ww2",),alt=True,army=20,prestige=10),
            _n("tur_ww2","Trung lập trong WWII",1939,72,excl=("tur_allies43",),treasury=40),
            _n("tur_nato","Gia nhập NATO",1952,12,prestige=15,army=10),
        ],
        "CHI": [
            _n("chi_legalize","Hợp pháp hóa & đánh thuế nha phiến",1836,12,excl=("chi_opium",),alt=True,treasury=40,pop=-0.01),
            _n("chi_opium","Chiến tranh Nha phiến lần 1",1839,24,excl=("chi_legalize",),army=-10,prestige=-25,treasury=-80),
            _n("chi_taiping_win","Thái Bình thắng thế",1853,60,excl=("chi_taiping",),alt=True,prestige=-20),
            _n("chi_taiping","Dẹp Thái Bình Thiên Quốc",1850,120,excl=("chi_taiping_win",),army=30,pop=-0.04),
            _n("chi_selfstrength","Phong trào Tự cường",1861,72,gdp=0.04,research=60),
            _n("chi_navy","Giữ vững Hạm đội Bắc Dương",1890,24,excl=("chi_japan",),alt=True,army=15,treasury=-60),
            _n("chi_japan","Chiến tranh Giáp Ngọ",1894,12,excl=("chi_navy",),army=-30,prestige=-30),
            _n("chi_hundred_win","Cải cách Trăm ngày thành công",1898,24,excl=("chi_hundred_fail",),alt=True,gdp=0.04,prestige=10),
            _n("chi_hundred_fail","Cuộc đảo chính 1898",1898,3,excl=("chi_hundred_win",),prestige=-10),
            _n("chi_boxer_stop","Dẹp Nghĩa Hòa Đoàn",1900,6,excl=("chi_boxer",),alt=True,prestige=5),
            _n("chi_boxer","Nghĩa Hòa Đoàn",1900,12,excl=("chi_boxer_stop",),army=-10,prestige=-30,treasury=-100),
            _n("chi_monarchy","Quân chủ lập hiến",1911,24,excl=("chi_xinhai",),alt=True,gdp=0.02,prestige=5),
            _n("chi_xinhai","Cách mạng Tân Hợi",1911,12,excl=("chi_monarchy",),prestige=-10),
            _n("chi_north","Bắc phạt thống nhất",1926,24,req=("chi_xinhai",),army=30),
            _n("chi_resist","Kháng chiến chống Nhật",1937,96,army=80,treasury=-200,prestige=15),
            _n("chi_coalition","Chính phủ liên hiệp 1946",1946,24,excl=("chi_civil",),alt=True,prestige=10),
            _n("chi_civil","Nội chiến Quốc–Cộng",1946,36,excl=("chi_coalition",),army=40,pop=-0.02),
            _n("chi_reform","Cải cách mở cửa",1978,60,gdp=0.12),
        ],
        "JAP": [
            _n("jap_sakoku","Chính sách đóng cửa",1836,12),
            _n("jap_resist","Cự tuyệt Perry",1853,12,excl=("jap_perry",),alt=True,army=20,prestige=5),
            _n("jap_perry","Mở cửa sau tàu đen",1853,12,excl=("jap_resist",),gdp=0.02,prestige=-5),
            _n("jap_bakufu_reform","Cải cách do Mạc phủ",1867,36,excl=("jap_meiji",),alt=True,gdp=0.04),
            _n("jap_meiji","Duy tân Minh Trị",1868,36,excl=("jap_bakufu_reform",),gdp=0.06,research=80),
            _n("jap_satsuma","Dẹp loạn Satsuma",1877,12,req=("jap_meiji",),army=10,prestige=5),
            _n("jap_constitution","Hiến pháp Minh Trị",1889,12,prestige=10),
            _n("jap_china","Chiến tranh Thanh–Nhật",1894,12,army=20,prestige=20,treasury=100),
            _n("jap_manchu_deal","Thỏa thuận Mãn–Hàn",1903,12,excl=("jap_russo",),alt=True,prestige=5),
            _n("jap_russo","Chiến tranh Nga–Nhật",1904,18,excl=("jap_manchu_deal",),army=30,prestige=30,treasury=-100),
            _n("jap_shidehara","Ngoại giao hòa hoãn Shidehara",1930,24,excl=("jap_manchuria",),alt=True,gdp=0.03,prestige=5),
            _n("jap_manchuria","Sự biến Mãn Châu",1931,24,excl=("jap_shidehara",),army=40,prestige=-20),
            _n("jap_north","Chiến lược Bắc tiến",1939,36,excl=("jap_ww2",),alt=True,army=40),
            _n("jap_ww2","Chiến tranh Thái Bình Dương",1941,48,excl=("jap_north",),army=100,prestige=-40,treasury=-300),
            _n("jap_postwar","Hiến pháp hòa bình 1947",1947,24,army=-60,prestige=5),
            _n("jap_miracle","Kỳ tích kinh tế",1955,120,gdp=0.25,research=100),
        ],
    }

    # Bổ sung Thời kỳ 6 (1991–2026+) cho các cường quốc chưa có đủ nhánh hiện đại
    for t_tag, nodes in raw_gp.items():
        era6_cnt = sum(1 for nd in nodes if nd["era"] == 6)
        if era6_cnt == 0:
            nodes.append(_n(f"{t_tag.lower()}_global_2000", "Hội nhập Toàn cầu & Kinh tế Số", 1995, 24, gdp=0.14, research=180, prestige=30, note="Phát triển công nghệ thông tin và thương mại toàn cầu"))
        if era6_cnt < 3:
            nodes.extend([
                _n(f"{t_tag.lower()}_green_ai_2026", "Năng lượng Xanh & Cuộc đua AI (2026)", 2016, 24, gdp=0.18, research=280, prestige=45, note="Hiện đại hóa công nghiệp bán dẫn, AI và chuyển đổi xanh đến 2026"),
                _n(f"{t_tag.lower()}_modern_sec_2026", "Quốc phòng Thế kỷ 21", 2005, 24, army=25, prestige=30, treasury=-200, note="Hiện đại hóa hải – không quân và tác chiến công nghệ cao"),
            ])
        slot_cnt = {}
        for nd in nodes:
            k = (nd["era"], nd["branch"])
            slot_cnt[k] = slot_cnt.get(k, 0) + 1
            nd["tier"] = slot_cnt[k]
        COUNTRY_FOCUS_TREES[t_tag] = nodes


_merge_legacy_gp_trees()


def get_country_focus_tree(country):
    """Trả về danh sách Focus của quốc gia (dùng cây đặc thù nếu có, ngược lại dùng GENERIC)."""
    if not country:
        return GENERIC_FOCUS_TREE
    tag = getattr(country, "tag", "")
    # Hỗ trợ các nước đã hợp nhất giữ hoặc kế thừa cây gốc (vd GER <- PRU)
    if tag in COUNTRY_FOCUS_TREES:
        return COUNTRY_FOCUS_TREES[tag]
    return GENERIC_FOCUS_TREE


def get_country_focus_eras(country):
    """Trả về danh sách Thời kỳ của cây Trọng tâm (USA 10 thời kỳ, mọi quốc gia khác 6 thời kỳ đến 2026+)."""
    if country is None:
        return None
    if getattr(country, "tag", "") == "USA":
        return USA_FOCUS_ERAS
    return GP_FOCUS_ERAS


def ensure_focus_attrs(country):
    """Đảm bảo thuộc tính Cây Trọng tâm tương thích với file save cũ."""
    if not hasattr(country, "completed_focuses") or not isinstance(country.completed_focuses, set):
        country.completed_focuses = set(getattr(country, "completed_focuses", set()) or set())
    if not hasattr(country, "active_focus") or not isinstance(country.active_focus, dict):
        country.active_focus = None


def format_focus_cost(cost_dict):
    if not cost_dict:
        return ""
    parts = []
    if cost_dict.get("treasury"):
        parts.append(f"£{int(cost_dict['treasury'])}")
    if cost_dict.get("prestige"):
        parts.append(f"{int(cost_dict['prestige'])} UT")
    if cost_dict.get("research"):
        parts.append(f"{int(cost_dict['research'])} NC")
    return " · ".join(parts)


def is_focus_available(country, focus_def, game_state=None):
    """Kiểm tra mở khóa Trọng tâm: đã xong chưa, tiền đề, năm tối thiểu, loại trừ nhau & chi phí."""
    ensure_focus_attrs(country)
    fid = focus_def["id"]
    if fid in country.completed_focuses:
        return False, []
    tree_map = {f["id"]: f for f in get_country_focus_tree(country)}
    reasons = []

    # 1. Loại trừ lẫn nhau (Mutually Exclusive)
    act_id = (country.active_focus or {}).get("id")
    for ex_id in focus_def.get("mutually_exclusive", []):
        if ex_id in country.completed_focuses or ex_id == act_id:
            ex_nm = tree_map.get(ex_id, {}).get("name", ex_id)
            reasons.append(f"Loại trừ bởi: {ex_nm}")

    # 2. Khóa theo năm lịch sử
    min_yr = int(focus_def.get("min_year", 1836))
    cur_yr = getattr(getattr(game_state, "current_date", None), "year", 1836) if game_state else 1836
    if game_state is not None and cur_yr < min_yr:
        reasons.append(f"Mở từ năm {min_yr}")

    # 3. Trọng tâm tiên quyết
    for p in focus_def.get("prereq", []):
        if p not in country.completed_focuses and p in tree_map:
            reasons.append(tree_map[p]["name"])

    # 4. Chi phí kích hoạt (chỉ báo khi kiểm tra thực tế có game_state)
    cost = focus_def.get("cost") or {}
    if game_state is not None and cost:
        if country.treasury < cost.get("treasury", 0):
            reasons.append(f"Thiếu £{int(cost['treasury'])}")
        if country.prestige < cost.get("prestige", 0):
            reasons.append(f"Thiếu {int(cost['prestige'])} UT")
        if getattr(country, "research_points", 0.0) < cost.get("research", 0):
            reasons.append(f"Thiếu {int(cost['research'])} NC")

    return (len(reasons) == 0), reasons


def start_focus(country, focus_id, game_state=None):
    """Kích hoạt 1 Trọng tâm Quốc gia đang mở khóa & trừ chi phí khởi tạo (nếu có)."""
    ensure_focus_attrs(country)
    tree = {f["id"]: f for f in get_country_focus_tree(country)}
    fdef = tree.get(focus_id)
    if not fdef:
        return False, "Không tìm thấy Trọng tâm này!"
    ok, reasons = is_focus_available(country, fdef, game_state=game_state)
    if not ok:
        if focus_id in country.completed_focuses:
            return False, "Trọng tâm này đã hoàn thành!"
        return False, f"Chưa đủ ĐK: {', '.join(reasons)}"

    cost = fdef.get("cost") or {}
    if cost:
        country.treasury -= float(cost.get("treasury", 0))
        country.prestige = max(0.0, country.prestige - float(cost.get("prestige", 0)))
        country.research_points = max(0.0, getattr(country, "research_points", 0.0) - float(cost.get("research", 0)))

    country.active_focus = {
        "id": focus_id,
        "turns_done": 0,
        "turns_needed": int(fdef.get("turns", 4)),
        "mid_fired": False,
    }
    return True, f"Đang thực hiện Trọng tâm: {fdef['name']}"


def _apply_focus_rewards(country, fdef, game_state):
    eff = fdef.get("effects", {}) if isinstance(fdef, dict) else {}
    if "treasury" in eff:
        country.treasury += eff["treasury"]
    if "gdp_mult" in eff:
        country.gdp = round(country.gdp * eff["gdp_mult"], 1)
    if "prestige" in eff:
        country.prestige += eff["prestige"]
    if "literacy" in eff:
        country.literacy = min(0.99, country.literacy + eff["literacy"])
    if "research" in eff:
        country.research_points = getattr(country, "research_points", 0.0) + eff["research"]
    if "unrest" in eff:
        country.unrest = max(0.0, min(100.0, getattr(country, "unrest", 5.0) + eff["unrest"]))
    if "infamy" in eff:
        from engine.infamy import ensure_infamy_attr
        cur_inf = ensure_infamy_attr(country)
        country.infamy = max(0.0, cur_inf + eff["infamy"])
    if "pop_mult" in eff:
        country.population = round(country.population * eff["pop_mult"], 3)
    if "army" in eff:
        from engine.army_system import get_army_force_limit
        fl = get_army_force_limit(country)
        if eff["army"] >= 0:
            country.army_size = min(int(fl["target_cap"] * 1.15), country.army_size + eff["army"])
        else:
            country.army_size = max(1000, country.army_size + eff["army"])
    if "doctrine" in eff:
        country.army_doctrine = eff["doctrine"]
    if "unlock_tech" in eff:
        tid = eff["unlock_tech"]
        if tid not in getattr(country, "technologies", []):
            country.technologies.append(tid)
    if "set_law" in eff:
        cat, lnm = eff["set_law"]
        if hasattr(country, "active_laws") and isinstance(country.active_laws, dict):
            country.active_laws[cat] = lnm
    if "grant_buildings" in eff and getattr(country, "states", None):
        st_pick = next(iter(country.states.values()), None)
        if st_pick:
            for bt in eff["grant_buildings"]:
                st_pick.add_building(bt)
    if "grant_ships" in eff:
        from engine.army_system import ensure_navy_and_air
        nc, _ = ensure_navy_and_air(country)
        b_k, cnt_s = eff["grant_ships"]
        c_key = "cap_count" if b_k == "cap" else "esc_count"
        nc[c_key] = int(nc.get(c_key, 0)) + cnt_s
    if "grant_air" in eff:
        from engine.army_system import ensure_navy_and_air
        _, ac = ensure_navy_and_air(country)
        a_k, cnt_a = eff["grant_air"]
        a_key = "fighter_count" if a_k == "fighter" else "bomber_count"
        ac[a_key] = int(ac.get(a_key, 0)) + cnt_a
    if "claim_states" in eff and game_state is not None:
        for sn in eff["claim_states"]:
            st = game_state.states.get(sn)
            if st is not None:
                if not hasattr(st, "core_owners") or not isinstance(st.core_owners, set):
                    st.core_owners = set()
                st.core_owners.add(country.tag)
    if "boost_subjects_rel" in eff:
        dlt = eff["boost_subjects_rel"]
        for s_t in getattr(country, "subjects", set()):
            country.relations[s_t] = min(100, country.relations.get(s_t, 0) + dlt)
    if "boost_region_rel" in eff and game_state is not None:
        tags_list, dlt = eff["boost_region_rel"]
        for rt in tags_list:
            if rt in game_state.countries:
                country.relations[rt] = min(100, country.relations.get(rt, 0) + dlt)


def tick_focus_monthly(game_state):
    """Tiến hành Trọng tâm Quốc gia mỗi tháng cho Người chơi & AI (hỗ trợ khóa năm & sự kiện giữa chừng A/B)."""
    for tag, country in game_state.countries.items():
        if getattr(country, "is_colonizable", False):
            continue
        ensure_focus_attrs(country)
        tree = get_country_focus_tree(country)
        tree_map = {f["id"]: f for f in tree}

        # AI tự chọn Trọng tâm khả dụng đầu tiên (ưu tiên Era/Tier thấp -> cao)
        if tag != game_state.player_tag and not country.active_focus:
            cands = [f for f in tree if is_focus_available(country, f, game_state=game_state)[0]]
            if cands:
                cands.sort(key=lambda x: (x.get("era", 1), x["tier"]))
                start_focus(country, cands[0]["id"], game_state=game_state)

        act = country.active_focus
        if not act:
            continue
        fid = act.get("id")
        fdef = tree_map.get(fid)
        if not fdef or fid in country.completed_focuses:
            country.active_focus = None
            continue

        act["turns_done"] = act.get("turns_done", 0) + 1
        needed = act.get("turns_needed", fdef.get("turns", 4))

        # Sự kiện tương tác giữa chừng (A/B) cho Trọng tâm lớn của người chơi!
        mid_ev = fdef.get("mid_event")
        if (
            tag == game_state.player_tag
            and mid_ev
            and not act.get("mid_fired", False)
            and act["turns_done"] >= max(1, needed // 2)
        ):
            act["mid_fired"] = True
            oa_lbl, oa_desc, oa_eff = mid_ev["opt_a"]
            ob_lbl, ob_desc, ob_eff = mid_ev["opt_b"]
            game_state.event_queue.append({
                "title": mid_ev["title"],
                "desc": mid_ev["desc"],
                "options": [
                    {
                        "name": oa_lbl,
                        "effect_desc": oa_desc,
                        "effect": (lambda _eff: lambda c, gs: _apply_focus_rewards(c, {"effects": _eff}, gs))(oa_eff),
                    },
                    {
                        "name": ob_lbl,
                        "effect_desc": ob_desc,
                        "effect": (lambda _eff: lambda c, gs: _apply_focus_rewards(c, {"effects": _eff}, gs))(ob_eff),
                    },
                ],
            })

        if act["turns_done"] >= needed:
            country.completed_focuses.add(fid)
            _apply_focus_rewards(country, fdef, game_state)
            country.active_focus = None

            if tag == game_state.player_tag:
                import sys
                ui_m = sys.modules.get("game_ui")
                if ui_m and hasattr(ui_m, "push_toast"):
                    ui_m.push_toast(
                        f"Trọng tâm hoàn tất: {fdef['name']}",
                        fdef["effect_short"],
                        color=(235, 195, 78),
                        action="show_focus_panel",
                    )
                else:
                    game_state.event_queue.append({
                        "title": f"TRỌNG TÂM QUỐC GIA: {fdef['name'].upper()}!",
                        "desc": f"{fdef['desc']}\n\nPhần thưởng: {fdef['effect_short']}",
                        "type": "simple",
                        "effect_text": "Tiếp tục",
                    })
