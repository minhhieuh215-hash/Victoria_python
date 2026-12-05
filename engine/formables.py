"""
engine/formables.py
Hệ thống 25 Quốc gia Hợp nhất (Formable Nations) & Bộ giải mã Cờ thông minh theo Tên / Mã cờ / Vùng đất.
Mọi Formable đều tự động ưu tiên nạp ảnh thật từ: data/flags/Flag_<flag_tag>.png!
"""
import os

# ── 25 QUỐC GIA FORMABLE (TẤT CẢ ĐỀU CÓ flag_tag RÕ RÀNG ĐỂ BẠN THAY CỜ PNG TÙY THÍCH!) ──
# Quy ước file cờ: đặt ảnh PNG vào data/flags/Flag_<flag_tag>.png (ví dụ Flag_ROM_EMP.png, Flag_SOV_EMP.png, Flag_INC.png...)
FORMABLE_NATIONS = [
    # Chuẩn điều kiện khắt khe theo Victoria 3 Wiki (https://vic3.paradoxwikis.com/Formable_countries):
    # - Yêu cầu công nghệ (nationalism / pan_nationalism >= 4 CN), tỷ lệ bang cao (~75-100%), phải đang HÒA BÌNH,
    #   yêu cầu Hạng / Uy tín (Minor / Major / Great Power), và không cho AI lập các siêu đế chế giả tưởng (ai_forbid=True)!
    {
        "id": "ROM_EMP", "flag_tag": "ROM_EMP",
        "name": "Roman Empire", "tag_title": "Roman Empire",
        "color": (168, 32, 48),
        "states": ["STATE_LAZIO", "STATE_LOMBARDY", "STATE_PIEDMONT", "STATE_CAMPANIA", "STATE_ILE_DE_FRANCE", "STATE_PROVENCE", "STATE_CASTILE", "STATE_CATALONIA", "STATE_ATTICA", "STATE_EASTERN_THRACE", "STATE_LOWER_EGYPT"],
        "must_own": ["STATE_LAZIO", "STATE_ILE_DE_FRANCE", "STATE_CASTILE", "STATE_ATTICA", "STATE_EASTERN_THRACE"], "min_states": 9,
        "req_tech": "pan_nationalism", "min_prestige": 110, "require_peace": True, "ai_forbid": True,
        "prestige": 250, "gdp_mult": 1.25, "army_bonus": 35000,
        "desc": "Khôi phục vinh quang Đế chế La Mã trải dài khắp Địa Trung Hải.",
    },
    {
        "id": "GER", "flag_tag": "GER",
        "name": "German Empire", "tag_title": "German Empire",
        "color": (72, 78, 86),
        "states": ["STATE_BRANDENBURG", "STATE_BAVARIA", "STATE_RHINELAND", "STATE_SAXONY", "STATE_HANNOVER", "STATE_SILESIA", "STATE_WURTTEMBERG", "STATE_WESTPHALIA"],
        "must_own": ["STATE_BRANDENBURG", "STATE_BAVARIA", "STATE_RHINELAND", "STATE_SAXONY"], "min_states": 7,
        "req_tech": "nationalism", "min_prestige": 65, "require_peace": True, "forbid_subject": True,
        "prestige": 180, "gdp_mult": 1.20, "army_bonus": 25000,
        "desc": "Đại Thống nhất Đức (Major Unification): cần Chủ nghĩa Dân tộc, Đại cường & kiểm soát 7/8 bang Đức.",
    },
    {
        "id": "SOV_EMP", "flag_tag": "SOV_EMP",
        "name": "Soviet Union", "tag_title": "Soviet Union",
        "color": (196, 36, 36),
        "states": ["STATE_MOSCOW", "STATE_INGRIA", "STATE_KIEV", "STATE_MINSK", "STATE_VOLGA", "STATE_URAL", "STATE_CAUCASUS", "STATE_CRIMEA"],
        "must_own": ["STATE_MOSCOW", "STATE_INGRIA", "STATE_KIEV", "STATE_MINSK"], "min_states": 7,
        "req_gov_or_law": ("Council Republic", "communist"), "req_tech": "nationalism", "min_prestige": 75, "require_peace": True,
        "prestige": 220, "gdp_mult": 1.22, "army_bonus": 40000,
        "desc": "Liên bang Xô Viết: yêu cầu luật Cộng hòa Hội đồng (Council Republic) + Chủ nghĩa Dân tộc + 7/8 bang.",
    },
    {
        "id": "ITA", "flag_tag": "ITA",
        "name": "Kingdom of Italy", "tag_title": "Kingdom of Italy",
        "color": (64, 156, 82),
        "states": ["STATE_PIEDMONT", "STATE_LOMBARDY", "STATE_VENETIA", "STATE_TUSCANY", "STATE_LAZIO", "STATE_CAMPANIA", "STATE_SICILY"],
        "must_own": ["STATE_PIEDMONT", "STATE_LAZIO", "STATE_LOMBARDY", "STATE_CAMPANIA"], "min_states": 6,
        "req_tech": "nationalism", "min_prestige": 40, "require_peace": True, "forbid_subject": True,
        "prestige": 140, "gdp_mult": 1.15, "army_bonus": 15000,
        "desc": "Risorgimento (Major Unification): cần Chủ nghĩa Dân tộc & thống nhất 6/7 bang bán đảo Ý.",
    },
    {
        "id": "SCA", "flag_tag": "SCA",
        "name": "Scandinavia", "tag_title": "Scandinavia",
        "color": (212, 168, 48),
        "states": ["STATE_SVEALAND", "STATE_GOTALAND", "STATE_OSTLANDET", "STATE_ZEALAND", "STATE_JUTLAND", "STATE_UUSIMAA"],
        "must_own": ["STATE_SVEALAND", "STATE_GOTALAND", "STATE_ZEALAND", "STATE_OSTLANDET"], "min_states": 5,
        "req_tech": "pan_nationalism", "min_prestige": 45, "require_peace": True, "forbid_subject": True,
        "prestige": 130, "gdp_mult": 1.14, "army_bonus": 14000,
        "desc": "Đại Thống nhất Bắc Âu (Vic3): cần Toàn Dân tộc (Pan-nationalism), Hạng Trung+ & 5/6 bang Bắc Âu.",
    },
    {
        "id": "IBE", "flag_tag": "IBE",
        "name": "Iberia", "tag_title": "Iberia",
        "color": (222, 178, 56),
        "states": ["STATE_CASTILE", "STATE_ANDALUSIA", "STATE_CATALONIA", "STATE_ARAGON", "STATE_ESTREMADURA", "STATE_BEIRA"],
        "must_own": ["STATE_CASTILE", "STATE_ANDALUSIA", "STATE_ESTREMADURA", "STATE_BEIRA"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 45, "require_peace": True, "forbid_subject": True,
        "prestige": 135, "gdp_mult": 1.14, "army_bonus": 15000,
        "desc": "Liên minh Iberia (Vic3): cần Pan-nationalism & sở hữu trọn 6/6 bang Tây Ban Nha + Bồ Đào Nha.",
    },
    {
        "id": "INC", "flag_tag": "INC",
        "name": "Indochina", "tag_title": "Indochina",
        "color": (162, 108, 62),
        "states": ["STATE_TONKIN", "STATE_ANNAM", "STATE_MEKONG", "STATE_CAMBODIA", "STATE_LAOS", "STATE_BANGKOK"],
        "must_own": ["STATE_TONKIN", "STATE_MEKONG", "STATE_CAMBODIA", "STATE_BANGKOK"], "min_states": 5,
        "req_tech": "nationalism", "min_prestige": 35, "require_peace": True, "forbid_subject": True,
        "prestige": 150, "gdp_mult": 1.18, "army_bonus": 18000,
        "desc": "Hợp nhất Việt Nam, Lào, Campuchia và Xiêm (cần Chủ nghĩa Dân tộc & 5/6 bang).",
    },
    {
        "id": "GCO", "flag_tag": "GCO",
        "name": "Gran Colombia", "tag_title": "Gran Colombia",
        "color": (224, 192, 46),
        "states": ["STATE_CUNDINAMARCA", "STATE_ANTIOQUIA", "STATE_MIRANDA", "STATE_ZULIA", "STATE_ECUADOR", "STATE_PANAMA"],
        "must_own": ["STATE_CUNDINAMARCA", "STATE_MIRANDA", "STATE_ECUADOR", "STATE_PANAMA"], "min_states": 5,
        "req_tech": "nationalism", "min_prestige": 30, "require_peace": True, "forbid_subject": True,
        "prestige": 145, "gdp_mult": 1.16, "army_bonus": 16000,
        "desc": "Tái lập Đại Colombia của Simón Bolívar (cần Chủ nghĩa Dân tộc & 5/6 bang).",
    },
    {
        "id": "SAM", "flag_tag": "SAM",
        "name": "South American Union", "tag_title": "South American Union",
        "color": (52, 148, 92),
        "states": ["STATE_RIO_DE_JANEIRO", "STATE_SAO_PAULO", "STATE_BUENOS_AIRES", "STATE_LIMA", "STATE_SANTIAGO", "STATE_CUNDINAMARCA", "STATE_LA_PAZ"],
        "must_own": ["STATE_RIO_DE_JANEIRO", "STATE_BUENOS_AIRES", "STATE_LIMA", "STATE_SANTIAGO"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 80, "require_peace": True, "ai_forbid": True,
        "prestige": 200, "gdp_mult": 1.20, "army_bonus": 28000,
        "desc": "Thống nhất toàn bộ lục địa Nam Mỹ (cần Pan-nationalism & Đại cường).",
    },
    {
        "id": "IND", "flag_tag": "IND",
        "name": "Empire of India", "tag_title": "Empire of India",
        "color": (222, 126, 46),
        "states": ["STATE_DELHI", "STATE_WEST_BENGAL", "STATE_EAST_BENGAL", "STATE_BOMBAY", "STATE_MADRAS", "STATE_PUNJAB", "STATE_HYDERABAD"],
        "must_own": ["STATE_DELHI", "STATE_WEST_BENGAL", "STATE_BOMBAY", "STATE_MADRAS"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 65, "forbid_subject": True, "require_peace": True,
        "prestige": 195, "gdp_mult": 1.22, "army_bonus": 30000,
        "desc": "Thống nhất tiểu lục địa Ấn Độ độc lập (Vic3: cần Pan-nationalism, Độc lập & 6/7 bang lõi).",
    },
    {
        "id": "ARA", "flag_tag": "ARA",
        "name": "Arabia", "tag_title": "Arabia",
        "color": (46, 132, 74),
        "states": ["STATE_LOWER_EGYPT", "STATE_BAGHDAD", "STATE_SYRIA", "STATE_NEJD", "STATE_PALESTINE", "STATE_YEMEN"],
        "must_own": ["STATE_LOWER_EGYPT", "STATE_SYRIA", "STATE_NEJD", "STATE_BAGHDAD"], "min_states": 5,
        "req_tech": "pan_nationalism", "min_prestige": 45, "require_peace": True, "forbid_subject": True,
        "prestige": 135, "gdp_mult": 1.15, "army_bonus": 18000,
        "desc": "Liên bang Ả Rập (Vic3): cần Pan-nationalism & sở hữu >=75% (5/6) bang Ả Rập cốt lõi.",
    },
    {
        "id": "NAM_EMP", "flag_tag": "NAM_EMP",
        "name": "North American Union", "tag_title": "North American Union",
        "color": (48, 92, 168),
        "states": ["STATE_NEW_YORK", "STATE_TEXAS", "STATE_CALIFORNIA", "STATE_ONTARIO", "STATE_QUEBEC", "STATE_MEXICO", "STATE_DISTRICT_OF_COLUMBIA"],
        "must_own": ["STATE_DISTRICT_OF_COLUMBIA", "STATE_ONTARIO", "STATE_QUEBEC", "STATE_MEXICO"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 90, "require_peace": True, "ai_forbid": True,
        "prestige": 210, "gdp_mult": 1.22, "army_bonus": 30000,
        "desc": "Thống nhất Hoa Kỳ, Canada và Mexico thành siêu cường Bắc Mỹ.",
    },
    # 13-26: Các Quốc gia Formable mở rộng
    {
        "id": "BYZ", "flag_tag": "BYZ",
        "name": "Byzantine Empire", "tag_title": "Byzantine Empire",
        "color": (128, 34, 118),
        "states": ["STATE_EASTERN_THRACE", "STATE_ATTICA", "STATE_MACEDONIA", "STATE_THESSALY", "STATE_HUDAVENDIGAR", "STATE_AYDIN", "STATE_ANKARA"],
        "must_own": ["STATE_EASTERN_THRACE", "STATE_ATTICA", "STATE_AYDIN"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 55, "require_peace": True, "forbid_subject": True,
        "prestige": 185, "gdp_mult": 1.18, "army_bonus": 22000,
        "desc": "Phục hưng Đông La Mã (Vic3): cần Pan-nationalism, Hy Lạp tái chiếm Constantinople & Tiểu Á.",
    },
    {
        "id": "PLC", "flag_tag": "PLC",
        "name": "Polish-Lithuanian Commonwealth", "tag_title": "Polish-Lithuanian Commonwealth",
        "color": (196, 78, 102),
        "states": ["STATE_MAZOVIA", "STATE_LESSER_POLAND", "STATE_GREATER_POLAND", "STATE_LITHUANIA", "STATE_MINSK", "STATE_WEST_GALICIA", "STATE_EAST_GALICIA"],
        "must_own": ["STATE_MAZOVIA", "STATE_LESSER_POLAND", "STATE_LITHUANIA"], "min_states": 6,
        "req_tech": "nationalism", "min_prestige": 45, "require_peace": True, "forbid_subject": True,
        "prestige": 155, "gdp_mult": 1.16, "army_bonus": 20000,
        "desc": "Tái lập Thịnh vượng chung Ba Lan - Litva (Vic3): cần Chủ nghĩa Dân tộc & 6/7 bang.",
    },
    {
        "id": "YUG", "flag_tag": "YUG",
        "name": "Yugoslavia", "tag_title": "Yugoslavia",
        "color": (64, 96, 152),
        "states": ["STATE_SOUTHERN_SERBIA", "STATE_NORTHERN_SERBIA", "STATE_CROATIA", "STATE_SLOVENIA", "STATE_BOSNIA", "STATE_MONTENEGRO"],
        "must_own": ["STATE_NORTHERN_SERBIA", "STATE_CROATIA", "STATE_BOSNIA", "STATE_SLOVENIA"], "min_states": 5,
        "req_tech": "pan_nationalism", "min_prestige": 55, "require_peace": True, "forbid_subject": True,
        "prestige": 125, "gdp_mult": 1.14, "army_bonus": 15000,
        "desc": "Nam Tư (Vic3 Major Unification): cần Pan-nationalism, Đại cường & 5/6 bang Nam Slav.",
    },
    {
        "id": "KUK", "flag_tag": "KUK",
        "name": "Austria-Hungary", "tag_title": "Austria-Hungary",
        "color": (218, 198, 118),
        "states": ["STATE_AUSTRIA", "STATE_BOHEMIA", "STATE_CENTRAL_HUNGARY", "STATE_TRANSDANUBIA", "STATE_CROATIA", "STATE_WEST_SLOVAKIA"],
        "must_own": ["STATE_AUSTRIA", "STATE_CENTRAL_HUNGARY", "STATE_BOHEMIA"], "min_states": 5,
        "min_year": 1867, "req_tech": "nationalism", "min_prestige": 55, "require_peace": True, "forbid_subject": True,
        "prestige": 165, "gdp_mult": 1.16, "army_bonus": 22000,
        "desc": "Thỏa hiệp Áo - Hung (từ 1867): cần Chủ nghĩa Dân tộc & kiểm soát 5/6 bang sông Danube.",
    },
    {
        "id": "HRE", "flag_tag": "HRE",
        "name": "Central Europe", "tag_title": "Central Europe",
        "color": (218, 182, 58),
        "states": ["STATE_BRANDENBURG", "STATE_AUSTRIA", "STATE_BOHEMIA", "STATE_BAVARIA", "STATE_RHINELAND", "STATE_LOMBARDY", "STATE_HOLLAND", "STATE_FLANDERS"],
        "must_own": ["STATE_BRANDENBURG", "STATE_AUSTRIA", "STATE_BOHEMIA", "STATE_HOLLAND"], "min_states": 7,
        "req_tech": "pan_nationalism", "min_prestige": 100, "require_peace": True, "ai_forbid": True,
        "prestige": 240, "gdp_mult": 1.24, "army_bonus": 32000,
        "desc": "Central Europe / HRE (Vic3): cần Pan-nationalism, Cường quốc & 7/8 bang Trung Âu (AI không tự lập).",
    },
    {
        "id": "EUR", "flag_tag": "EUR",
        "name": "European Federation", "tag_title": "European Federation",
        "color": (38, 72, 168),
        "states": ["STATE_ILE_DE_FRANCE", "STATE_BRANDENBURG", "STATE_LAZIO", "STATE_CASTILE", "STATE_HOLLAND", "STATE_FLANDERS", "STATE_AUSTRIA", "STATE_HOME_COUNTIES"],
        "must_own": ["STATE_ILE_DE_FRANCE", "STATE_BRANDENBURG", "STATE_LAZIO", "STATE_AUSTRIA"], "min_states": 7,
        "req_tech": "pan_nationalism", "min_prestige": 120, "require_peace": True, "ai_forbid": True,
        "prestige": 280, "gdp_mult": 1.28, "army_bonus": 40000,
        "desc": "Siêu liên bang hợp nhất trái tim văn minh và công nghiệp Châu Âu (7/8 thủ đô).",
    },
    {
        "id": "IDN", "flag_tag": "IDN",
        "name": "Indonesia", "tag_title": "Indonesia",
        "color": (198, 56, 56),
        "states": ["STATE_WEST_JAVA", "STATE_CENTRAL_JAVA", "STATE_EAST_JAVA", "STATE_NORTH_SUMATRA", "STATE_SOUTH_SUMATRA", "STATE_CELEBES", "STATE_EAST_BORNEO", "STATE_MALAYA"],
        "must_own": ["STATE_WEST_JAVA", "STATE_CENTRAL_JAVA", "STATE_NORTH_SUMATRA", "STATE_CELEBES"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 35, "forbid_subject": True, "require_peace": True,
        "prestige": 150, "gdp_mult": 1.18, "army_bonus": 20000,
        "desc": "Thống nhất quần đảo Nusantara độc lập (Vic3: cần Pan-nationalism & 6/8 bang).",
    },
    {
        "id": "SEA_FED", "flag_tag": "SEA_FED",
        "name": "Southeast Asian Union", "tag_title": "Southeast Asian Union",
        "color": (42, 138, 128),
        "states": ["STATE_TONKIN", "STATE_BANGKOK", "STATE_PEGU", "STATE_MALAYA", "STATE_WEST_JAVA", "STATE_LUZON", "STATE_CAMBODIA"],
        "must_own": ["STATE_TONKIN", "STATE_BANGKOK", "STATE_MALAYA", "STATE_WEST_JAVA"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 80, "require_peace": True, "ai_forbid": True,
        "prestige": 195, "gdp_mult": 1.22, "army_bonus": 28000,
        "desc": "Đại liên bang hợp nhất cả Đông Nam Á lục địa và hải đảo (6/7 bang).",
    },
    {
        "id": "UNL", "flag_tag": "UNL",
        "name": "United Netherlands", "tag_title": "United Netherlands",
        "color": (224, 128, 38),
        "states": ["STATE_HOLLAND", "STATE_FRIESLAND", "STATE_GELRE", "STATE_FLANDERS", "STATE_WALLONIA"],
        "must_own": ["STATE_HOLLAND", "STATE_FLANDERS", "STATE_WALLONIA"], "min_states": 5,
        "req_tech": "nationalism", "min_prestige": 35, "require_peace": True, "forbid_subject": True,
        "prestige": 130, "gdp_mult": 1.16, "army_bonus": 14000,
        "desc": "Thống nhất trọn 5/5 bang Hà Lan và Bỉ (Benelux) với Chủ nghĩa Dân tộc.",
    },
    {
        "id": "TUR_EMP", "flag_tag": "TUR_EMP",
        "name": "Turan Empire", "tag_title": "Turan Empire",
        "color": (62, 152, 186),
        "states": ["STATE_EASTERN_THRACE", "STATE_ANKARA", "STATE_AZERBAIJAN", "STATE_TURKMENIA", "STATE_UZBEKIA", "STATE_KIRGHIZIA", "STATE_AKMOLINSK"],
        "must_own": ["STATE_ANKARA", "STATE_AZERBAIJAN", "STATE_TURKMENIA", "STATE_UZBEKIA"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 75, "require_peace": True, "ai_forbid": True,
        "prestige": 175, "gdp_mult": 1.18, "army_bonus": 26000,
        "desc": "Kết nối các dân tộc Đột Quyết từ Tiểu Á tới sâu trong thảo nguyên Trung Á (6/7 bang).",
    },
    {
        "id": "PER_EMP", "flag_tag": "PER_EMP",
        "name": "Greater Persia", "tag_title": "Greater Persia",
        "color": (162, 64, 148),
        "states": ["STATE_IRAKAJEMI", "STATE_FARS", "STATE_KHORASAN", "STATE_BAGHDAD", "STATE_KABUL", "STATE_AZERBAIJAN"],
        "must_own": ["STATE_IRAKAJEMI", "STATE_BAGHDAD", "STATE_KABUL", "STATE_AZERBAIJAN"], "min_states": 5,
        "req_tech": "nationalism", "min_prestige": 45, "require_peace": True, "forbid_subject": True,
        "prestige": 155, "gdp_mult": 1.16, "army_bonus": 20000,
        "desc": "Khôi phục đế quốc Ba Tư cổ đại từ Lưỡng Hà tới Afghanistan (5/6 bang).",
    },
    {
        "id": "EAF_EMP", "flag_tag": "EAF_EMP",
        "name": "East Asian Federation", "tag_title": "East Asian Federation",
        "color": (214, 162, 42),
        "states": ["STATE_BEIJING", "STATE_NANJING", "STATE_GUANGDONG", "STATE_KANTO", "STATE_KANSAI", "STATE_SEOUL", "STATE_FORMOSA"],
        "must_own": ["STATE_BEIJING", "STATE_KANTO", "STATE_SEOUL", "STATE_NANJING"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 100, "require_peace": True, "ai_forbid": True,
        "prestige": 260, "gdp_mult": 1.26, "army_bonus": 45000,
        "desc": "Hợp nhất Trung Hoa, Nhật Bản và Triều Tiên thành siêu cường Đông Á (6/7 bang).",
    },
    {
        "id": "AFR_EMP", "flag_tag": "AFR_EMP",
        "name": "Pan-African Union", "tag_title": "Pan-African Union",
        "color": (56, 146, 72),
        "states": ["STATE_LOWER_EGYPT", "STATE_ALGIERS", "STATE_FEZ", "STATE_AMHARA", "STATE_CAPE_COLONY", "STATE_YORUBA_STATES", "STATE_KENYA"],
        "must_own": ["STATE_LOWER_EGYPT", "STATE_ALGIERS", "STATE_AMHARA", "STATE_CAPE_COLONY"], "min_states": 6,
        "req_tech": "pan_nationalism", "min_prestige": 85, "require_peace": True, "ai_forbid": True,
        "prestige": 210, "gdp_mult": 1.22, "army_bonus": 32000,
        "desc": "Liên bang lục địa Châu Phi thống nhất (cần Pan-nationalism & 6/7 bang).",
    },
    {
        "id": "AST", "flag_tag": "AST",
        "name": "Australia", "tag_title": "Australia",
        "color": (196, 152, 72),
        "states": ["STATE_NEW_SOUTH_WALES", "STATE_VICTORIA", "STATE_QUEENSLAND", "STATE_SOUTH_AUSTRALIA", "STATE_WESTERN_AUSTRALIA", "STATE_TASMANIA"],
        "must_own": ["STATE_NEW_SOUTH_WALES", "STATE_VICTORIA", "STATE_WESTERN_AUSTRALIA", "STATE_SOUTH_AUSTRALIA"], "min_states": 5,
        "req_tech": "nationalism", "min_prestige": 25, "forbid_subject": True, "require_peace": True,
        "prestige": 145, "gdp_mult": 1.18, "army_bonus": 16000,
        "desc": "Thịnh vượng chung Úc (Vic3): cần Chủ nghĩa Dân tộc, Độc lập & 5/6 bang Úc.",
    },
]

# ── BỘ GIẢI MÃ MÃ CỜ THÔNG MINH THEO BANG & TÊN QUỐC GIA (CHO LẬP CHƯ HẦU!) ──
STATE_TO_HISTORICAL_FLAG = {
    # Bắc Mỹ
    "STATE_BRITISH_COLUMBIA": ("CAN", "Canada"),
    "STATE_ONTARIO":          ("CAN", "Canada"),
    "STATE_ALBERTA":          ("CAN", "Canada"),
    "STATE_SASKATCHEWAN":     ("CAN", "Canada"),
    "STATE_MANITOBA":         ("CAN", "Canada"),
    "STATE_YUKON_TERRITORY":  ("CAN", "Canada"),
    "STATE_NORTHWEST_TERRITORIES": ("CAN", "Canada"),
    "STATE_NEW_BRUNSWICK":    ("CAN", "Canada"),
    "STATE_NEWFOUNDLAND":     ("CAN", "Newfoundland"),
    "STATE_QUEBEC":           ("QUE", "Quebec"),
    "STATE_TEXAS":            ("TEX", "Texas"),
    "STATE_CALIFORNIA":       ("CAL", "California"),
    "STATE_ALASKA":           ("ALA", "Alaska"),
    "STATE_OREGON":           ("ORG", "Oregon"),
    "STATE_WASHINGTON":       ("ORG", "Cascadia"),
    "STATE_MEXICO":           ("MEX", "Mexico"),
    "STATE_CUBA":             ("CUB", "Cuba"),
    "STATE_HAITI":            ("HAI", "Haiti"),
    # Nam Mỹ
    "STATE_RIO_DE_JANEIRO":   ("BRZ", "Brazil"),
    "STATE_BUENOS_AIRES":     ("ARG", "Argentina"),
    "STATE_SANTIAGO":         ("CHL", "Chile"),
    "STATE_LIMA":             ("PEU", "Peru"),
    "STATE_CUNDINAMARCA":     ("CLM", "Colombia"),
    "STATE_MIRANDA":          ("VNZ", "Venezuela"),
    "STATE_ECUADOR":          ("ECU", "Ecuador"),
    "STATE_LA_PAZ":           ("BOL", "Bolivia"),
    "STATE_URUGUAY":          ("URU", "Uruguay"),
    "STATE_PARAGUAY":         ("PRG", "Paraguay"),
    # Đông Nam Á & Châu Á
    "STATE_TONKIN":           ("DAI", "Dai Nam"),
    "STATE_ANNAM":            ("DAI", "Dai Nam"),
    "STATE_MEKONG":           ("DAI", "Cochinchina"),
    "STATE_CAMBODIA":         ("CAM", "Cambodia"),
    "STATE_LAOS":             ("LUA", "Laos"),
    "STATE_BANGKOK":          ("SIA", "Siam"),
    "STATE_PEGU":             ("BUR", "Burma"),
    "STATE_MANDALAY":         ("BUR", "Burma"),
    "STATE_SHAN_STATES":      ("BUR", "Shan"),
    "STATE_MALAYA":           ("JOH", "Malaysia"),
    "STATE_ACEH":             ("ACE", "Aceh"),
    "STATE_WEST_JAVA":        ("IDN", "Indonesia"),
    "STATE_CENTRAL_JAVA":     ("IDN", "Java"),
    "STATE_EAST_JAVA":        ("IDN", "Indonesia"),
    "STATE_NORTH_SUMATRA":    ("IDN", "Sumatra"),
    "STATE_SOUTH_SUMATRA":    ("IDN", "Sumatra"),
    "STATE_CELEBES":          ("IDN", "Sulawesi"),
    "STATE_NORTH_BORNEO":     ("BRU", "Brunei"),
    "STATE_WEST_BORNEO":      ("LAN", "Lanfang"),
    "STATE_EAST_BORNEO":      ("KTI", "Kalimantan"),
    "STATE_LUZON":            ("PHI", "Philippines"),
    "STATE_MINDANAO":         ("PHI", "Philippines"),
    "STATE_EASTERN_NEW_GUINEA": ("PPU", "Papua"),
    "STATE_WESTERN_NEW_GUINEA": ("PPU", "West Papua"),
    "STATE_SEOUL":            ("KOR", "Korea"),
    "STATE_KANTO":            ("JAP", "Japan"),
    "STATE_BEIJING":          ("CHI", "China"),
    "STATE_FORMOSA":          ("CHI", "Taiwan"),
    "STATE_DELHI":            ("IND", "India"),
    "STATE_WEST_BENGAL":      ("BEN", "Bengal"),
    "STATE_CEYLON":           ("CEY", "Ceylon"),
    "STATE_NEW_SOUTH_WALES":  ("AST", "Australia"),
    "STATE_VICTORIA":         ("AST", "Australia"),
    "STATE_WESTERN_AUSTRALIA":("AST", "Australia"),
    "STATE_NORTH_ISLAND":     ("NZL", "New Zealand"),
    "STATE_SOUTH_ISLAND":     ("NZL", "New Zealand"),
    # Châu Âu & Phi
    "STATE_MAZOVIA":          ("POL", "Poland"),
    "STATE_LESSER_POLAND":    ("POL", "Poland"),
    "STATE_KIEV":             ("UKR", "Ukraine"),
    "STATE_UUSIMAA":          ("FIN", "Finland"),
    "STATE_LEINSTER":         ("IRE", "Ireland"),
    "STATE_LOWLANDS":         ("SCO", "Scotland"),
    "STATE_HIGHLANDS":        ("SCO", "Scotland"),
    "STATE_BAVARIA":          ("BAV", "Bavaria"),
    "STATE_CENTRAL_HUNGARY":  ("HUN", "Hungary"),
    "STATE_BOHEMIA":          ("BOH", "Bohemia"),
    "STATE_CROATIA":          ("CRO", "Croatia"),
    "STATE_SOUTHERN_SERBIA":  ("SER", "Serbia"),
    "STATE_ATTICA":           ("GRE", "Greece"),
    "STATE_WALLACHIA":        ("ROM", "Romania"),
    "STATE_BULGARIA":         ("BUL", "Bulgaria"),
    "STATE_LOWER_EGYPT":      ("EGY", "Egypt"),
    "STATE_ALGIERS":          ("ALD", "Algeria"),
    "STATE_FEZ":              ("MOR", "Morocco"),
    "STATE_TUNIS":            ("TUN", "Tunisia"),
    "STATE_CAPE_COLONY":      ("SAF", "South Africa"),
    "STATE_AMHARA":           ("ETH", "Ethiopia"),
}

# Ánh xạ nhanh tên phổ biến (Việt / Anh) -> Flag ID
NAME_TO_FLAG_ALIASES = {
    "canada": "CAN", "quebec": "QUE", "texas": "TEX", "california": "CAL", "alaska": "ALA",
    "mexico": "MEX", "cuba": "CUB", "usa": "USA", "america": "USA", "mỹ": "USA",
    "brazil": "BRZ", "argentina": "ARG", "chile": "CHL", "peru": "PEU", "colombia": "CLM",
    "venezuela": "VNZ", "ecuador": "ECU", "bolivia": "BOL", "uruguay": "URU", "paraguay": "PRG",
    "malaysia": "JOH", "malaya": "JOH", "johore": "JOH", "singapore": "JOH",
    "vietnam": "DAI", "việt nam": "DAI", "dai nam": "DAI", "đại nam": "DAI",
    "cambodia": "CAM", "campuchia": "CAM", "laos": "LUA", "lào": "LUA",
    "siam": "SIA", "thailand": "SIA", "thái lan": "SIA", "burma": "BUR", "myanmar": "BUR",
    "indonesia": "IDN", "java": "IDN", "sumatra": "IDN", "brunei": "BRU", "aceh": "ACE",
    "philippines": "PHI", "papua": "PPU", "korea": "KOR", "triều tiên": "KOR", "hàn quốc": "KOR",
    "japan": "JAP", "nhật bản": "JAP", "china": "CHI", "trung quốc": "CHI", "india": "IND", "ấn độ": "IND",
    "australia": "AST", "úc": "AST", "new zealand": "NZL",
    "poland": "POL", "ba lan": "POL", "ukraine": "UKR", "finland": "FIN", "phần lan": "FIN",
    "ireland": "IRE", "scotland": "SCO", "germany": "GER", "đức": "GER", "prussia": "PRU",
    "france": "FRA", "pháp": "FRA", "britain": "GBR", "anh": "GBR", "italy": "ITA", "ý": "ITA",
    "spain": "SPA", "tây ban nha": "SPA", "portugal": "POR", "bồ đào nha": "POR",
    "russia": "RUS", "nga": "RUS", "sweden": "SWE", "norway": "NOR", "denmark": "DEN",
    "hungary": "HUN", "bohemia": "BOH", "czech": "BOH", "greece": "GRE", "hy lạp": "GRE",
    "romania": "ROM", "bulgaria": "BUL", "serbia": "SER", "croatia": "CRO", "turkey": "TUR",
    "egypt": "EGY", "ai cập": "EGY", "algeria": "ALD", "morocco": "MOR", "ethiopia": "ETH",
    "south africa": "SAF", "nam phi": "SAF", "iran": "PER", "persia": "PER", "arabia": "ARA",
}


def find_flag_png_path(flag_tag):
    """Tìm file cờ PNG thật trong data/flags/ cho một mã cờ `flag_tag` (ưu tiên Flag_<TAG>.png)."""
    if not flag_tag:
        return None
    t = str(flag_tag).strip().upper()
    if not t:
        return None
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fdir = os.path.join(base_dir, "data", "flags")
    if not os.path.exists(fdir):
        return None
    exact = os.path.join(fdir, f"Flag_{t}.png")
    if os.path.exists(exact):
        return exact
    # Case-insensitive fallback (trường hợp người dùng đặt flag_rom_emp.png / Flag_Rom_Emp.png)
    target_l = f"flag_{t.lower()}.png"
    prefix_l = f"flag_{t.lower()}_"
    fallback = None
    for fn in os.listdir(fdir):
        fl = fn.lower()
        if fl == target_l:
            return os.path.join(fdir, fn)
        if fallback is None and fl.startswith(prefix_l) and fl.endswith(".png") and "subject" not in fl:
            fallback = os.path.join(fdir, fn)
    return fallback


def load_flag_surface_by_tag(flag_tag, fallback_color=(120, 120, 120), emblem_seed=""):
    """Nạp pygame.Surface cờ thật từ data/flags/Flag_<flag_tag>.png; nếu chưa có file thì tạo cờ đẹp dự phòng."""
    import pygame
    p = find_flag_png_path(flag_tag)
    if p:
        try:
            return pygame.image.load(p).convert_alpha(), True
        except Exception:
            pass
    # Tạo cờ biểu tượng dự phòng trang nhã (khi chưa có file PNG tương ứng)
    fl = pygame.Surface((72, 48), pygame.SRCALPHA)
    fc = tuple(int(v) for v in fallback_color[:3])
    fl.fill(fc)
    pygame.draw.rect(fl, (235, 205, 85), (0, 0, 72, 5))
    pygame.draw.rect(fl, (235, 205, 85), (0, 43, 72, 5))
    pygame.draw.circle(fl, (242, 218, 108), (36, 24), 11, 2)
    pygame.draw.circle(fl, (235, 198, 72), (36, 24), 5)
    return fl, False


def suggest_puppet_flag_and_name(state, game_state=None):
    """Tự động gợi ý (flag_tag, suggested_name) từ vùng đất / bang được chọn."""
    st_name = getattr(state, "name", "") or ""
    st_disp = state.display_name if not callable(getattr(state, "display_name", None)) else state.display_name()
    if st_name in STATE_TO_HISTORICAL_FLAG:
        ftag, fname = STATE_TO_HISTORICAL_FLAG[st_name]
        if find_flag_png_path(ftag):
            return ftag, fname
    # Nếu bang có chủ cũ / core khác không phải người chơi -> dùng cờ chủ đất đó!
    p_tag = getattr(game_state, "player_tag", None) if game_state else None
    for c_tag in getattr(state, "core_owners", set()):
        if c_tag and c_tag != p_tag and find_flag_png_path(c_tag):
            from engine.country_names import get_country_display_name
            return c_tag, get_country_display_name(c_tag, st_disp)
    # Thử khớp từ tên bang (vd "Quebec", "Texas", "Malaya"...)
    low = st_disp.lower().strip()
    if low in NAME_TO_FLAG_ALIASES:
        ftag = NAME_TO_FLAG_ALIASES[low]
        if find_flag_png_path(ftag):
            return ftag, st_disp
    return "", st_disp


def resolve_flag_tag_from_text(text_val):
    """Từ tên quốc gia hoặc mã cờ người dùng gõ (vd 'Canada' hoặc 'CAN'), trả về Flag ID hợp lệ nếu tồn tại file cờ!"""
    if not text_val:
        return None
    raw = str(text_val).strip()
    if not raw:
        return None
    up = raw.upper()
    # 1. Nếu người dùng gõ thẳng mã cờ (CAN, USA, DAI, GER, ROM_EMP...)
    if find_flag_png_path(up):
        return up
    # 2. Khớp bảng tên phổ biến (Việt / Anh)
    low = raw.lower()
    if low in NAME_TO_FLAG_ALIASES:
        ft = NAME_TO_FLAG_ALIASES[low]
        if find_flag_png_path(ft):
            return ft
    # 3. Khớp trong COUNTRY_DISPLAY_NAMES
    import engine.country_names as cn_mod
    for c_tag, c_name in getattr(cn_mod, "COUNTRY_DISPLAY_NAMES", {}).items():
        if str(c_name).strip().lower() == low:
            if find_flag_png_path(c_tag):
                return c_tag
    return None


# Tag liên quan mặc định cho từng Formable (chỉ hiện các Formable thuộc khu vực / quốc gia liên quan!)
FORMABLE_ELIGIBLE_TAGS = {
    "ROM_EMP": {"ITA", "SAR", "SIC", "PAP", "TUS", "MOD", "PAR", "LUC", "BYZ", "GRE"},
    "GER":     {"PRU", "AUS", "BAV", "SAX", "HAN", "WUR", "BAD", "HES", "MEC", "OLD", "BRE", "HAM", "LUB", "SCH", "HOL", "BRA", "NAS", "ANH"},
    "SOV_EMP": {"RUS", "UKR", "BYE"},
    "ITA":     {"SAR", "SIC", "PAP", "TUS", "MOD", "PAR", "LUC", "VEN", "LOM"},
    "SCA":     {"SWE", "NOR", "DEN", "FIN", "ICL"},
    "IBE":     {"SPA", "POR", "CAT"},
    "INC":     {"DAI", "CAM", "LUA", "CHP", "SIA", "CMI"},
    "GCO":     {"CLM", "VNZ", "ECU", "PNM"},
    "SAM":     {"BRZ", "ARG", "CHL", "PEU", "BOL", "CLM", "VNZ", "ECU", "URU", "PRG", "GCO"},
    "IND":     {"BIC", "PAN", "SIN", "HYD", "MYS", "AWA", "NAG", "GWA", "TRA", "BHW", "JOD", "JAI", "MEW", "BIK", "BUN", "KUT", "BER", "MUG"},
    "ARA":     {"EGY", "HDJ", "NEJ", "YEM", "OMA", "ABU", "MOR", "TUN", "ALD", "TRI", "SYR", "IRQ"},
    "NAM_EMP": {"USA", "MEX", "CAN", "HBC", "QUE", "ONT", "NBS", "NVS", "ORG", "TEX", "CAL", "UCA"},
    "BYZ":     {"GRE", "ION"},
    "PLC":     {"POL", "KRA", "LIT"},
    "YUG":     {"SER", "MON", "CRO", "SLV", "BOS"},
    "KUK":     {"AUS", "HUN"},
    "HRE":     {"AUS", "PRU", "BAV", "SAX", "HAN", "WUR", "BAD", "BOH", "GER"},
    "EUR":     {"FRA", "PRU", "GER", "AUS", "ITA", "SAR", "SPA", "POR", "NET", "BEL", "SWI", "SWE", "DEN", "POL", "GRE", "KUK", "HRE"},
    "IDN":     {"ACE", "JOH", "BRU", "LAN", "KTI", "BLG", "DEI"},
    "SEA_FED": {"DAI", "SIA", "BUR", "CAM", "LUA", "CHP", "CMI", "JOH", "ACE", "BRU", "LAN", "KTI", "BLG", "PHI", "INC", "IDN"},
    "UNL":     {"NET", "BEL", "LUX"},
    "TUR_EMP": {"TUR", "BUK", "KHI", "KOK", "KZH", "AZB"},
    "PER_EMP": {"PER", "AFG", "KAL", "MAK"},
    "EAF_EMP": {"CHI", "JAP", "KOR", "DAI"},
    "AFR_EMP": {"EGY", "ETH", "MOR", "TUN", "ALD", "SAF", "ORA", "TRN", "SOK", "ZUL", "MAD", "LIB", "BEN", "OYO", "DAH"},
    "AST":     {"NSW", "WAS", "SAS", "TAS", "NZL", "AST"},
}


def _is_country_subject(tag, game_state):
    if not game_state:
        return False
    for c in getattr(game_state, "countries", {}).values():
        if tag in getattr(c, "subjects", set()):
            return True
    return False


def is_formable_relevant(country, formable, game_state, strict_tag_only=False):
    """Chỉ hiện Formable thuộc đúng lịch sử/khu vực của quốc gia:
    - Với AI (`strict_tag_only=True`): khóa chặt theo `FORMABLE_ELIGIBLE_TAGS` (không bao giờ để Anh->Ấn Độ hay Ottoman->Byzantine!).
    - Với Người chơi: tự động mở thêm Formable của các vùng đất lớn bạn vừa chinh phục TRỰC TIẾP
      (ví dụ Đức chiếm Áo -> mở thêm Austria-Hungary / HRE / các vùng lõi bạn vừa chinh phạt!).
    """
    if country is None or formable is None:
        return False
    fid = formable["id"]
    if fid in getattr(country, "formed_nations", set()):
        return True
    elig = FORMABLE_ELIGIBLE_TAGS.get(fid, set())
    if country.tag in elig:
        return True
    if strict_tag_only:
        return False
    # Nếu người chơi sở hữu TRỰC TIẾP (không tính chư hầu thuộc địa) >= 2 bang mục tiêu
    # HOẶC sở hữu TRỰC TIẾP 1 bang thủ đô cốt lõi (`must_own`, vd Vienna / Rome / Warsaw) -> mở Formable đó!
    direct_owned = 0
    owns_must_cap = False
    must_set = set(formable.get("must_own", []))
    for sn in formable.get("states", []):
        st = game_state.states.get(sn)
        if st is not None and getattr(st, "owner", None) == country.tag:
            direct_owned += 1
            if sn in must_set:
                owns_must_cap = True
    return (direct_owned >= 2) or owns_must_cap


def _country_controls_state(country_tag, st, game_state, include_subjects=True):
    """Kiểm tra quốc gia có kiểm soát phần lớn bang hay không."""
    if st is None:
        return False
    c = game_state.countries.get(country_tag)
    friendly = {country_tag} | (set(getattr(c, "subjects", set()) if c else set()) if include_subjects else set())
    if st.owner in friendly:
        return True
    owned_p = sum(1 for p in getattr(st, "provinces", []) if getattr(p, "owner", None) in friendly)
    return owned_p >= max(1, len(getattr(st, "provinces", [])) // 3)


def check_formable_status(country, formable, game_state, strict_for_ai=False):
    """Kiểm tra khắt khe chuẩn Victoria 3 Wiki:
    - Công nghệ (`nationalism` hoặc `pan_nationalism` = `nationalism` + >=4 công nghệ)
    - Đang Hòa bình (`require_peace`)
    - Hạng / Uy tín tối thiểu (`min_prestige`)
    - Độc lập (`forbid_subject`), Năm lịch sử (`min_year`), Thể chế (`req_gov_or_law`)
    - Tỷ lệ bang mục tiêu cao (~75-100%) + bắt buộc sở hữu toàn bộ bang lõi `must_own`!
    - AI bị cấm lập các siêu liên bang giả tưởng (`ai_forbid=True`).
    """
    fid = formable["id"]
    formed = getattr(country, "formed_nations", set())
    already_formed = fid in formed
    is_subj = _is_country_subject(country.tag, game_state)

    # 1. Ràng buộc tag & cấm AI lập siêu liên bang giả tưởng (Central Europe / Roman Empire / EUR...)
    elig = FORMABLE_ELIGIBLE_TAGS.get(fid, set())
    tag_ok = (country.tag in elig) if strict_for_ai else True
    if strict_for_ai and formable.get("ai_forbid", False):
        tag_ok = False

    # 2. Độc lập
    subj_ok = not (formable.get("forbid_subject", False) and is_subj)

    # 3. Hòa bình (Vic3 không cho lập quốc khi đang có chiến tranh)
    peace_ok = (not bool(getattr(country, "at_war_with", None))) if formable.get("require_peace", True) else True

    # 4. Công nghệ (Nationalism / Pan-nationalism chuẩn Vic3 Wiki!)
    techs = set(getattr(country, "technologies", []) or [])
    req_tech = formable.get("req_tech")
    tech_ok = True
    if req_tech == "nationalism":
        tech_ok = ("nationalism" in techs)
    elif req_tech == "pan_nationalism":
        tech_ok = ("pan_nationalism" in techs) or ("nationalism" in techs and len(techs) >= 8)
    elif req_tech:
        tech_ok = (req_tech in techs)

    # 5. Uy tín / Xếp hạng tối thiểu
    min_pres = float(formable.get("min_prestige", 0) or 0)
    pres_ok = (getattr(country, "prestige", 0.0) >= min_pres)

    # 6. Năm lịch sử
    cur_year = getattr(getattr(game_state, "current_date", None), "year", 1836)
    min_year = int(formable.get("min_year", 0) or 0)
    year_ok = (cur_year >= min_year)

    # 7. Chính thể / luật
    req_gov = formable.get("req_gov_or_law")
    gov_ok = True
    if req_gov:
        cur_gov = getattr(country, "government", "default")
        cur_gp = (getattr(country, "active_laws", {}) or {}).get("Governance Principles", "")
        gov_ok = (cur_gov in req_gov) or (cur_gp in req_gov)

    use_subjs = (country.tag in elig)
    owned_req = []
    missing_req = []
    for sn in formable["states"]:
        st = game_state.states.get(sn)
        if _country_controls_state(country.tag, st, game_state, include_subjects=use_subjs):
            owned_req.append(sn)
        else:
            missing_req.append(sn)

    must_ok = all(
        _country_controls_state(country.tag, game_state.states.get(sn), game_state, include_subjects=use_subjs)
        for sn in formable.get("must_own", [])
    )
    count_ok = len(owned_req) >= formable["min_states"]
    can_form = (not already_formed) and tag_ok and subj_ok and peace_ok and tech_ok and pres_ok and year_ok and gov_ok and must_ok and count_ok

    extra_block = ""
    if not subj_ok:
        extra_block = "Phải là quốc gia Độc lập (không phải Chư hầu)"
    elif not peace_ok:
        extra_block = "Phải đang trong trạng thái Hòa bình"
    elif not tech_ok:
        extra_block = "Cần Pan-nationalism (Dân tộc + >=4 CN)" if req_tech == "pan_nationalism" else "Cần Công nghệ: Chủ nghĩa Dân tộc"
    elif not pres_ok:
        extra_block = f"Cần Uy tín tối thiểu >= {int(min_pres)} (Hiện có {int(getattr(country, 'prestige', 0))})"
    elif not year_ok:
        extra_block = f"Yêu cầu từ năm {min_year} trở đi"
    elif not gov_ok:
        extra_block = "Cần luật Cộng hòa Hội đồng (Council Republic)"

    return {
        "can_form": can_form,
        "already_formed": already_formed,
        "owned_count": len(owned_req),
        "min_states": formable["min_states"],
        "owned_states": owned_req,
        "missing_states": missing_req,
        "must_ok": must_ok,
        "extra_block": extra_block,
    }


def form_nation(country, formable, game_state, silent_for_ai=False):
    """Thực thi thành lập Quốc gia Formable: đổi tên tiếng Anh thống nhất, lưu mã cờ bền vững, đổi màu bản đồ, cấp Core & thưởng!"""
    st = check_formable_status(country, formable, game_state)
    if not st["can_form"]:
        return False, "Chưa đủ lãnh thổ để thành lập quốc gia này!"

    if not hasattr(country, "formed_nations") or not isinstance(country.formed_nations, set):
        country.formed_nations = set()
    country.formed_nations.add(formable["id"])

    # Thống nhất tên quốc gia hoàn toàn bằng tiếng Anh (tag_title) để đồng bộ trên bản đồ, HUD & ngoại giao!
    en_name = formable.get("tag_title") or formable["name"]
    country.custom_display_name = en_name
    country.wiki_name = en_name
    country.country_tier = "Empire"

    import engine.country_names as cn_mod
    if not hasattr(cn_mod, "_CUSTOM_NAMES"):
        cn_mod._CUSTOM_NAMES = {}
    cn_mod._CUSTOM_NAMES[country.tag] = en_name

    # Đổi màu quốc gia trên bản đồ
    game_state.countries_data[country.tag] = list(formable["color"])
    country.color = tuple(formable["color"])

    # Lưu vĩnh viễn mã cờ Formable trên đối tượng Country (để không bao giờ bị mất khi cập nhật / đổi chính thể / lưu tải!)
    ftag = formable.get("flag_tag") or formable["id"]
    country.formed_flag_tag = ftag
    country.flag_source_tag = ftag

    # Cập nhật ngay bộ nhớ đệm cờ đang chạy
    import sys
    _ui = sys.modules.get("game_ui")
    if _ui and hasattr(_ui, "_flags"):
        fl_surf, _ = load_flag_surface_by_tag(ftag, fallback_color=formable["color"])
        _ui._flags[country.tag] = {"default": fl_surf}
        if hasattr(_ui, "invalidate_flag_caches"):
            _ui.invalidate_flag_caches()

    # Tự động sáp nhập các Chư hầu cùng nhóm văn hóa/lịch sử khi thống nhất (chuẩn Victoria 3 Wiki!)
    elig_tags = FORMABLE_ELIGIBLE_TAGS.get(formable["id"], set())
    if elig_tags:
        from engine.game_state import get_country_owned_states, transfer_owner_provinces_in_state
        from engine.releasables import archive_annexed_country
        for s_tag in list(getattr(country, "subjects", set())):
            if s_tag in elig_tags and s_tag in game_state.countries:
                sc_obj = game_state.countries[s_tag]
                s_sts = get_country_owned_states(game_state, s_tag)
                for st_s in s_sts:
                    transfer_owner_provinces_in_state(game_state, st_s, s_tag, country.tag)
                archive_annexed_country(game_state, sc_obj, state_names=[x.name for x in s_sts])
                country.treasury += max(0.0, sc_obj.treasury)
                country.army_size += int(sc_obj.army_size * 0.7)
                country.gdp = round(country.gdp + sc_obj.gdp * 0.85, 1)
                game_state.countries.pop(s_tag, None)
                game_state.countries_data.pop(s_tag, None)
                for c_any in game_state.countries.values():
                    c_any.subjects.discard(s_tag)
                    c_any.allies.discard(s_tag)
                    c_any.at_war_with.discard(s_tag)
                    c_any.relations.pop(s_tag, None)
                    if hasattr(c_any, "power_bloc"):
                        c_any.power_bloc.discard(s_tag)

    # Thưởng Uy tín, GDP, Quân lực & cấp Core toàn bộ các bang sở hữu!
    country.prestige += formable["prestige"]
    country.gdp = round(country.gdp * formable["gdp_mult"], 1)
    country.army_size += formable["army_bonus"]

    for s_obj in game_state.states.values():
        if s_obj.owner == country.tag:
            if not hasattr(s_obj, "core_owners") or not isinstance(s_obj.core_owners, set):
                s_obj.core_owners = set()
            s_obj.core_owners.add(country.tag)
            s_obj.assimilating = False
            s_obj.assimilation_progress = 100

    game_state.needs_map_update = True
    game_state.full_map_rebuild = True
    is_player = (country.tag == getattr(game_state, "player_tag", None))
    if is_player:
        game_state.last_event = {
            "title": f"THÀNH LẬP {en_name.upper()}!",
            "desc": (
                f"Một kỷ nguyên huy hoàng mới mở ra! Quốc gia của bạn chính thức tuyên bố thành lập {en_name}!\n\n"
                f"{formable['desc']}\n\n"
                f"Phần thưởng lịch sử:\n"
                f"- Uy tín +{formable['prestige']}\n"
                f"- GDP tăng +{int((formable['gdp_mult'] - 1) * 100)}%\n"
                f"- Quân đội +{formable['army_bonus'] // 1000}k tinh nhuệ\n"
                f"- Cấp Core toàn bộ lãnh thổ & cập nhật quốc kỳ mới!"
            ),
            "effect_text": f"Hoan hô {en_name}!",
        }
    elif not silent_for_ai:
        game_state.event_queue.append({
            "title": f"BIẾN ĐỘNG THẾ GIỚI: {en_name.upper()} RA ĐỜI!",
            "desc": (
                f"Một đế chế mới vừa trỗi dậy trên bản đồ thế giới: {en_name}!\n\n"
                f"{formable['desc']}\n\n"
                f"Các cường quốc đang theo dõi sát sao sự trỗi dậy của thế lực này."
            ),
            "type": "simple",
            "effect_text": "Ghi nhận",
        })
    return True, f"Đã thành lập {en_name}!"
