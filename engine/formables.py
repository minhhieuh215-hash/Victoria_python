"""
engine/formables.py
Hệ thống 25 Quốc gia Hợp nhất (Formable Nations) & Bộ giải mã Cờ thông minh theo Tên / Mã cờ / Vùng đất.
Mọi Formable đều tự động ưu tiên nạp ảnh thật từ: data/flags/Flag_<flag_tag>.png!
"""
import os

# ── 25 QUỐC GIA FORMABLE (TẤT CẢ ĐỀU CÓ flag_tag RÕ RÀNG ĐỂ BẠN THAY CỜ PNG TÙY THÍCH!) ──
# Quy ước file cờ: đặt ảnh PNG vào data/flags/Flag_<flag_tag>.png (ví dụ Flag_ROM_EMP.png, Flag_SOV_EMP.png, Flag_INC.png...)
FORMABLE_NATIONS = [
    # 1-12: Các Đế quốc & Liên bang cốt lõi
    {
        "id": "ROM_EMP", "flag_tag": "ROM_EMP",
        "name": "Đế quốc La Mã", "tag_title": "Roman Empire",
        "color": (168, 32, 48),
        "states": ["STATE_LAZIO", "STATE_LOMBARDY", "STATE_PIEDMONT", "STATE_CAMPANIA", "STATE_ILE_DE_FRANCE", "STATE_PROVENCE", "STATE_CASTILE", "STATE_CATALONIA", "STATE_ATTICA", "STATE_EASTERN_THRACE", "STATE_LOWER_EGYPT"],
        "must_own": ["STATE_LAZIO"], "min_states": 7,
        "prestige": 250, "gdp_mult": 1.25, "army_bonus": 35000,
        "desc": "Khôi phục vinh quang Đế chế La Mã trải dài khắp Địa Trung Hải.",
    },
    {
        "id": "GER", "flag_tag": "GER",
        "name": "Đế quốc Đức", "tag_title": "German Empire",
        "color": (72, 78, 86),
        "states": ["STATE_BRANDENBURG", "STATE_BAVARIA", "STATE_RHINELAND", "STATE_SAXONY", "STATE_HANNOVER", "STATE_SILESIA", "STATE_WURTTEMBERG", "STATE_WESTPHALIA"],
        "must_own": ["STATE_BRANDENBURG"], "min_states": 5,
        "prestige": 180, "gdp_mult": 1.20, "army_bonus": 25000,
        "desc": "Thống nhất các tiểu bang Đức thành cường quốc công nghiệp hàng đầu châu Âu.",
    },
    {
        "id": "SOV_EMP", "flag_tag": "SOV_EMP",
        "name": "Liên bang Xô Viết", "tag_title": "Soviet Union",
        "color": (196, 36, 36),
        "states": ["STATE_MOSCOW", "STATE_INGRIA", "STATE_KIEV", "STATE_MINSK", "STATE_VOLGA", "STATE_URAL", "STATE_CAUCASUS", "STATE_CRIMEA"],
        "must_own": ["STATE_MOSCOW"], "min_states": 5,
        "prestige": 220, "gdp_mult": 1.22, "army_bonus": 40000,
        "desc": "Thành lập Liên bang Xô Viết hùng mạnh vắt ngang lục địa Á - Âu.",
    },
    {
        "id": "ITA", "flag_tag": "ITA",
        "name": "Vương quốc Ý", "tag_title": "Kingdom of Italy",
        "color": (64, 156, 82),
        "states": ["STATE_PIEDMONT", "STATE_LOMBARDY", "STATE_VENETIA", "STATE_TUSCANY", "STATE_LAZIO", "STATE_CAMPANIA", "STATE_SICILY"],
        "must_own": [], "min_states": 5,
        "prestige": 140, "gdp_mult": 1.15, "army_bonus": 15000,
        "desc": "Hoàn thành công cuộc thống nhất bán đảo Ý (Risorgimento).",
    },
    {
        "id": "SCA", "flag_tag": "SCA",
        "name": "Liên minh Scandinavia", "tag_title": "Scandinavia",
        "color": (212, 168, 48),
        "states": ["STATE_SVEALAND", "STATE_GOTALAND", "STATE_OSTLANDET", "STATE_ZEALAND", "STATE_JUTLAND", "STATE_UUSIMAA"],
        "must_own": [], "min_states": 4,
        "prestige": 130, "gdp_mult": 1.14, "army_bonus": 14000,
        "desc": "Hợp nhất Thụy Điển, Na Uy, Đan Mạch và Phần Lan thành bá chủ Bắc Âu.",
    },
    {
        "id": "IBE", "flag_tag": "IBE",
        "name": "Liên minh Iberia", "tag_title": "Iberia",
        "color": (222, 178, 56),
        "states": ["STATE_CASTILE", "STATE_ANDALUSIA", "STATE_CATALONIA", "STATE_ARAGON", "STATE_ESTREMADURA", "STATE_BEIRA"],
        "must_own": [], "min_states": 4,
        "prestige": 135, "gdp_mult": 1.14, "army_bonus": 15000,
        "desc": "Thống nhất Tây Ban Nha và Bồ Đào Nha dưới một ngọn cờ Iberia.",
    },
    {
        "id": "INC", "flag_tag": "INC",
        "name": "Liên bang Đông Dương", "tag_title": "Indochina",
        "color": (162, 108, 62),
        "states": ["STATE_TONKIN", "STATE_ANNAM", "STATE_MEKONG", "STATE_CAMBODIA", "STATE_LAOS", "STATE_BANGKOK"],
        "must_own": ["STATE_TONKIN"], "min_states": 4,
        "prestige": 150, "gdp_mult": 1.18, "army_bonus": 18000,
        "desc": "Hợp nhất toàn cõi Đông Dương thành đại cường quốc Đông Nam Á.",
    },
    {
        "id": "GCO", "flag_tag": "GCO",
        "name": "Đại Colombia", "tag_title": "Gran Colombia",
        "color": (224, 192, 46),
        "states": ["STATE_CUNDINAMARCA", "STATE_ANTIOQUIA", "STATE_MIRANDA", "STATE_ZULIA", "STATE_ECUADOR", "STATE_PANAMA"],
        "must_own": [], "min_states": 4,
        "prestige": 145, "gdp_mult": 1.16, "army_bonus": 16000,
        "desc": "Tái lập giấc mơ Đại Colombia của Simón Bolívar tại Bắc Nam Mỹ.",
    },
    {
        "id": "SAM", "flag_tag": "SAM",
        "name": "Liên bang Nam Mỹ", "tag_title": "South American Union",
        "color": (52, 148, 92),
        "states": ["STATE_RIO_DE_JANEIRO", "STATE_SAO_PAULO", "STATE_BUENOS_AIRES", "STATE_LIMA", "STATE_SANTIAGO", "STATE_CUNDINAMARCA", "STATE_LA_PAZ"],
        "must_own": [], "min_states": 5,
        "prestige": 200, "gdp_mult": 1.20, "army_bonus": 28000,
        "desc": "Thống nhất toàn bộ lục địa Nam Mỹ thành siêu cường Tây Bán Cầu.",
    },
    {
        "id": "IND", "flag_tag": "IND",
        "name": "Đế quốc Ấn Độ", "tag_title": "Empire of India",
        "color": (222, 126, 46),
        "states": ["STATE_DELHI", "STATE_WEST_BENGAL", "STATE_EAST_BENGAL", "STATE_BOMBAY", "STATE_MADRAS", "STATE_PUNJAB", "STATE_HYDERABAD"],
        "must_own": [], "min_states": 5,
        "prestige": 195, "gdp_mult": 1.22, "army_bonus": 30000,
        "desc": "Thống nhất tiểu lục địa Ấn Độ với dân số và tài nguyên khổng lồ.",
    },
    {
        "id": "ARA", "flag_tag": "ARA",
        "name": "Liên bang Ả Rập", "tag_title": "Arabia",
        "color": (46, 132, 74),
        "states": ["STATE_LOWER_EGYPT", "STATE_BAGHDAD", "STATE_SYRIA", "STATE_NEJD", "STATE_PALESTINE", "STATE_YEMEN"],
        "must_own": [], "min_states": 4,
        "prestige": 135, "gdp_mult": 1.15, "army_bonus": 18000,
        "desc": "Khôi phục Đế quốc Ả Rập thống nhất Trung Đông và Bắc Phi.",
    },
    {
        "id": "NAM_EMP", "flag_tag": "NAM_EMP",
        "name": "Liên bang Bắc Mỹ", "tag_title": "North American Union",
        "color": (48, 92, 168),
        "states": ["STATE_NEW_YORK", "STATE_TEXAS", "STATE_CALIFORNIA", "STATE_ONTARIO", "STATE_QUEBEC", "STATE_MEXICO", "STATE_DISTRICT_OF_COLUMBIA"],
        "must_own": [], "min_states": 5,
        "prestige": 210, "gdp_mult": 1.22, "army_bonus": 30000,
        "desc": "Thống nhất toàn bộ lục địa Bắc Mỹ thành siêu cường số 1 toàn cầu.",
    },
    # 13-25: 13 Quốc gia Formable mở rộng mới!
    {
        "id": "BYZ", "flag_tag": "BYZ",
        "name": "Đế quốc Byzantine", "tag_title": "Byzantine Empire",
        "color": (128, 34, 118),
        "states": ["STATE_EASTERN_THRACE", "STATE_ATTICA", "STATE_MACEDONIA", "STATE_THESSALY", "STATE_HUDAVENDIGAR", "STATE_AYDIN", "STATE_ANKARA"],
        "must_own": ["STATE_EASTERN_THRACE"], "min_states": 5,
        "prestige": 185, "gdp_mult": 1.18, "army_bonus": 22000,
        "desc": "Phục hưng Đông La Mã tại Constantinople, làm chủ biển Aegean & Tiểu Á.",
    },
    {
        "id": "PLC", "flag_tag": "PLC",
        "name": "Liên bang Ba Lan - Litva", "tag_title": "Polish-Lithuanian Commonwealth",
        "color": (196, 78, 102),
        "states": ["STATE_MAZOVIA", "STATE_LESSER_POLAND", "STATE_GREATER_POLAND", "STATE_LITHUANIA", "STATE_MINSK", "STATE_WEST_GALICIA", "STATE_EAST_GALICIA"],
        "must_own": ["STATE_MAZOVIA"], "min_states": 4,
        "prestige": 155, "gdp_mult": 1.16, "army_bonus": 20000,
        "desc": "Tái lập Thịnh vượng chung Ba Lan - Litva hùng mạnh ở Đông Âu.",
    },
    {
        "id": "YUG", "flag_tag": "YUG",
        "name": "Liên bang Nam Tư", "tag_title": "Yugoslavia",
        "color": (64, 96, 152),
        "states": ["STATE_SOUTHERN_SERBIA", "STATE_NORTHERN_SERBIA", "STATE_CROATIA", "STATE_SLOVENIA", "STATE_BOSNIA", "STATE_MONTENEGRO"],
        "must_own": [], "min_states": 4,
        "prestige": 125, "gdp_mult": 1.14, "army_bonus": 15000,
        "desc": "Đoàn kết các dân tộc Nam Slav trên bán đảo Balkan.",
    },
    {
        "id": "KUK", "flag_tag": "KUK",
        "name": "Đế quốc Áo - Hung", "tag_title": "Austria-Hungary",
        "color": (218, 198, 118),
        "states": ["STATE_AUSTRIA", "STATE_BOHEMIA", "STATE_CENTRAL_HUNGARY", "STATE_TRANSDANUBIA", "STATE_CROATIA", "STATE_WEST_SLOVAKIA"],
        "must_own": ["STATE_AUSTRIA"], "min_states": 4,
        "prestige": 165, "gdp_mult": 1.16, "army_bonus": 22000,
        "desc": "Liên bang song trùng sông Danube hùng mạnh của Trung Âu.",
    },
    {
        "id": "HRE", "flag_tag": "HRE",
        "name": "Đế chế La Mã Thần thánh", "tag_title": "Holy Roman Empire",
        "color": (218, 182, 58),
        "states": ["STATE_BRANDENBURG", "STATE_AUSTRIA", "STATE_BOHEMIA", "STATE_BAVARIA", "STATE_RHINELAND", "STATE_LOMBARDY", "STATE_HOLLAND", "STATE_FLANDERS"],
        "must_own": [], "min_states": 6,
        "prestige": 240, "gdp_mult": 1.24, "army_bonus": 32000,
        "desc": "Hợp nhất toàn cõi Trung Âu thành siêu đế quốc cổ điển.",
    },
    {
        "id": "EUR", "flag_tag": "EUR",
        "name": "Liên bang Châu Âu", "tag_title": "European Federation",
        "color": (38, 72, 168),
        "states": ["STATE_ILE_DE_FRANCE", "STATE_BRANDENBURG", "STATE_LAZIO", "STATE_CASTILE", "STATE_HOLLAND", "STATE_FLANDERS", "STATE_AUSTRIA", "STATE_HOME_COUNTIES"],
        "must_own": [], "min_states": 6,
        "prestige": 280, "gdp_mult": 1.28, "army_bonus": 40000,
        "desc": "Siêu liên bang hợp nhất trái tim văn minh và công nghiệp Châu Âu.",
    },
    {
        "id": "IDN", "flag_tag": "IDN",
        "name": "Đế chế Nusantara (Indonesia)", "tag_title": "Indonesia",
        "color": (198, 56, 56),
        "states": ["STATE_WEST_JAVA", "STATE_CENTRAL_JAVA", "STATE_EAST_JAVA", "STATE_NORTH_SUMATRA", "STATE_SOUTH_SUMATRA", "STATE_CELEBES", "STATE_EAST_BORNEO", "STATE_MALAYA"],
        "must_own": [], "min_states": 5,
        "prestige": 150, "gdp_mult": 1.18, "army_bonus": 20000,
        "desc": "Thống nhất quần đảo Mã Lai - Indonesia kế thừa hào khí Majapahit.",
    },
    {
        "id": "SEA_FED", "flag_tag": "SEA_FED",
        "name": "Liên bang Đông Nam Á", "tag_title": "Southeast Asian Union",
        "color": (42, 138, 128),
        "states": ["STATE_TONKIN", "STATE_BANGKOK", "STATE_PEGU", "STATE_MALAYA", "STATE_WEST_JAVA", "STATE_LUZON", "STATE_CAMBODIA"],
        "must_own": [], "min_states": 5,
        "prestige": 195, "gdp_mult": 1.22, "army_bonus": 28000,
        "desc": "Đại liên bang hợp nhất cả Đông Nam Á lục địa và hải đảo.",
    },
    {
        "id": "UNL", "flag_tag": "UNL",
        "name": "Vương quốc Hà Lan Thống nhất", "tag_title": "United Netherlands",
        "color": (224, 128, 38),
        "states": ["STATE_HOLLAND", "STATE_FRIESLAND", "STATE_GELRE", "STATE_FLANDERS", "STATE_WALLONIA"],
        "must_own": ["STATE_HOLLAND"], "min_states": 4,
        "prestige": 130, "gdp_mult": 1.16, "army_bonus": 14000,
        "desc": "Thống nhất vùng Đất Thấp (Benelux) thành trung tâm thương mại đại dương.",
    },
    {
        "id": "TUR_EMP", "flag_tag": "TUR_EMP",
        "name": "Đại Đế chế Turan", "tag_title": "Turan Empire",
        "color": (62, 152, 186),
        "states": ["STATE_EASTERN_THRACE", "STATE_ANKARA", "STATE_AZERBAIJAN", "STATE_TURKMENIA", "STATE_UZBEKIA", "STATE_KIRGHIZIA", "STATE_AKMOLINSK"],
        "must_own": [], "min_states": 5,
        "prestige": 175, "gdp_mult": 1.18, "army_bonus": 26000,
        "desc": "Kết nối các dân tộc Đột Quyết từ Tiểu Á tới sâu trong thảo nguyên Trung Á.",
    },
    {
        "id": "PER_EMP", "flag_tag": "PER_EMP",
        "name": "Đại Đế quốc Ba Tư", "tag_title": "Greater Persia",
        "color": (162, 64, 148),
        "states": ["STATE_IRAKAJEMI", "STATE_FARS", "STATE_KHORASAN", "STATE_BAGHDAD", "STATE_KABUL", "STATE_AZERBAIJAN"],
        "must_own": ["STATE_IRAKAJEMI"], "min_states": 4,
        "prestige": 155, "gdp_mult": 1.16, "army_bonus": 20000,
        "desc": "Khôi phục đế quốc Ba Tư cổ đại từ Lưỡng Hà tới Afghanistan.",
    },
    {
        "id": "EAF_EMP", "flag_tag": "EAF_EMP",
        "name": "Liên bang Đông Á", "tag_title": "East Asian Federation",
        "color": (214, 162, 42),
        "states": ["STATE_BEIJING", "STATE_NANJING", "STATE_GUANGDONG", "STATE_KANTO", "STATE_KANSAI", "STATE_SEOUL", "STATE_FORMOSA"],
        "must_own": [], "min_states": 5,
        "prestige": 260, "gdp_mult": 1.26, "army_bonus": 45000,
        "desc": "Hợp nhất Trung Hoa, Nhật Bản và Triều Tiên thành siêu cường Đông Á.",
    },
    {
        "id": "AFR_EMP", "flag_tag": "AFR_EMP",
        "name": "Liên minh Toàn Phi", "tag_title": "Pan-African Union",
        "color": (56, 146, 72),
        "states": ["STATE_LOWER_EGYPT", "STATE_ALGIERS", "STATE_FEZ", "STATE_AMHARA", "STATE_CAPE_COLONY", "STATE_YORUBA_STATES", "STATE_KENYA"],
        "must_own": [], "min_states": 5,
        "prestige": 210, "gdp_mult": 1.22, "army_bonus": 32000,
        "desc": "Liên bang lục địa Châu Phi thống nhất giàu tài nguyên bậc nhất thế giới.",
    },
    {
        "id": "AST", "flag_tag": "AST",
        "name": "Liên bang Úc", "tag_title": "Australia",
        "color": (196, 152, 72),
        "states": ["STATE_NEW_SOUTH_WALES", "STATE_VICTORIA", "STATE_QUEENSLAND", "STATE_SOUTH_AUSTRALIA", "STATE_WESTERN_AUSTRALIA", "STATE_TASMANIA"],
        "must_own": [], "min_states": 4,
        "prestige": 145, "gdp_mult": 1.18, "army_bonus": 16000,
        "desc": "Hợp nhất các thuộc địa Anh tại châu Đại Dương thành Thịnh vượng chung Úc (Federation of Australia 1901).",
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
    "STATE_TONKIN":           ("DAI", "Đại Nam"),
    "STATE_ANNAM":            ("DAI", "Đại Nam"),
    "STATE_MEKONG":           ("DAI", "Nam Kỳ"),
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
    "ROM_EMP": {"ITA", "SAR", "SIC", "PAP", "TUS", "MOD", "PAR", "LUC", "FRA", "SPA", "POR", "GRE", "TUR", "BYZ", "EGY"},
    "GER":     {"PRU", "AUS", "BAV", "SAX", "HAN", "WUR", "BAD", "HES", "MEC", "OLD", "BRE", "HAM", "LUB", "SCH", "HOL", "BRA", "NAS", "ANH"},
    "SOV_EMP": {"RUS", "UKR", "BYE", "KZH", "GEO", "ARM", "AZB", "UZB", "BUK", "KHI", "KOK"},
    "ITA":     {"SAR", "SIC", "PAP", "TUS", "MOD", "PAR", "LUC", "VEN", "LOM"},
    "SCA":     {"SWE", "NOR", "DEN", "FIN", "ICL", "SCH"},
    "IBE":     {"SPA", "POR", "CAT"},
    "INC":     {"DAI", "CAM", "LUA", "CHP", "SIA", "CMI"},
    "GCO":     {"CLM", "VNZ", "ECU", "PNM"},
    "SAM":     {"BRZ", "ARG", "CHL", "PEU", "BOL", "CLM", "VNZ", "ECU", "URU", "PRG", "GCO"},
    "IND":     {"BIC", "PAN", "SIN", "HYD", "MYS", "AWA", "NAG", "GWA", "TRA", "BHW", "JOD", "JAI", "MEW", "BIK", "BUN", "KUT", "BER", "MUG", "NEP", "BHU"},
    "ARA":     {"EGY", "HDJ", "NEJ", "YEM", "OMA", "ABU", "MOR", "TUN", "ALD", "TRI", "SYR", "IRQ"},
    "NAM_EMP": {"USA", "MEX", "CAN", "HBC", "QUE", "ONT", "NBS", "NVS", "ORG", "TEX", "CAL", "UCA"},
    "BYZ":     {"GRE", "TUR", "SER", "BUL", "WAL", "MOL", "ION"},
    "PLC":     {"POL", "KRA", "LIT", "RUS", "PRU", "AUS"},
    "YUG":     {"SER", "MON", "CRO", "SLV", "BOS", "AUS", "TUR"},
    "KUK":     {"AUS", "HUN", "BOH", "CRO"},
    "HRE":     {"AUS", "PRU", "BAV", "SAX", "HAN", "WUR", "BAD", "BOH", "NET", "BEL", "SWI", "LUX", "GER"},
    "EUR":     {"FRA", "GBR", "PRU", "GER", "AUS", "ITA", "SAR", "SPA", "POR", "NET", "BEL", "SWI", "SWE", "DEN", "POL", "GRE", "KUK", "HRE"},
    "IDN":     {"DEI", "ACE", "JOH", "BRU", "LAN", "KTI", "BLG", "NET", "PHI"},
    "SEA_FED": {"DAI", "SIA", "BUR", "CAM", "LUA", "CHP", "CMI", "JOH", "ACE", "DEI", "BRU", "LAN", "KTI", "BLG", "PHI", "INC", "IDN"},
    "UNL":     {"NET", "BEL", "LUX"},
    "TUR_EMP": {"TUR", "PER", "BUK", "KHI", "KOK", "AFG", "KZH", "AZB"},
    "PER_EMP": {"PER", "AFG", "KAL", "MAK", "BUK", "KHI", "OMA"},
    "EAF_EMP": {"CHI", "JAP", "KOR", "TIB", "DAI", "MGL"},
    "AFR_EMP": {"EGY", "ETH", "MOR", "TUN", "ALD", "SAF", "ORA", "TRN", "SOK", "ZUL", "MAD", "LIB", "ASH", "BEN", "OYO", "CON", "KON"},
    "AST":     {"NSW", "WAS", "SAS", "TAS", "NZL", "AST"},
}


def is_formable_relevant(country, formable, game_state):
    """Chỉ hiện Formable thuộc các quốc gia liên quan (trùng eligible_tags, đang sở hữu >= 1 bang mục tiêu, hoặc đã thành lập)."""
    if country is None or formable is None:
        return False
    fid = formable["id"]
    if fid in getattr(country, "formed_nations", set()):
        return True
    elig = FORMABLE_ELIGIBLE_TAGS.get(fid, set())
    if country.tag in elig:
        return True
    # Hoặc nếu người chơi (hoặc chư hầu) đang kiểm soát ít nhất 1 bang lịch sử trong danh sách bang của Formable đó!
    for sn in formable.get("states", []):
        st = game_state.states.get(sn)
        if _country_controls_state(country.tag, st, game_state):
            return True
    return False


def _country_controls_state(country_tag, st, game_state):
    """Kiểm tra quốc gia (hoặc chư hầu của quốc gia đó!) có kiểm soát phần lớn bang hay không."""
    if st is None:
        return False
    c = game_state.countries.get(country_tag)
    friendly = {country_tag} | set(getattr(c, "subjects", set()) if c else set())
    if st.owner in friendly:
        return True
    owned_p = sum(1 for p in getattr(st, "provinces", []) if getattr(p, "owner", None) in friendly)
    return owned_p >= max(1, len(getattr(st, "provinces", [])) // 3)


def check_formable_status(country, formable, game_state):
    """Kiểm tra tiến độ sở hữu bang để thành lập quốc gia Formable."""
    formed = getattr(country, "formed_nations", set())
    already_formed = formable["id"] in formed

    owned_req = []
    missing_req = []
    for sn in formable["states"]:
        st = game_state.states.get(sn)
        if _country_controls_state(country.tag, st, game_state):
            owned_req.append(sn)
        else:
            missing_req.append(sn)

    must_ok = all(_country_controls_state(country.tag, game_state.states.get(sn), game_state) for sn in formable.get("must_own", []))
    count_ok = len(owned_req) >= formable["min_states"]
    can_form = (not already_formed) and must_ok and count_ok

    return {
        "can_form": can_form,
        "already_formed": already_formed,
        "owned_count": len(owned_req),
        "min_states": formable["min_states"],
        "owned_states": owned_req,
        "missing_states": missing_req,
        "must_ok": must_ok,
    }


def form_nation(country, formable, game_state):
    """Thực thi thành lập Quốc gia Formable: đổi tên, đổi cờ PNG thật theo `flag_tag`, đổi màu bản đồ, cấp Core & thưởng!"""
    st = check_formable_status(country, formable, game_state)
    if not st["can_form"]:
        return False, "Chưa đủ lãnh thổ để thành lập quốc gia này!"

    if not hasattr(country, "formed_nations") or not isinstance(country.formed_nations, set):
        country.formed_nations = set()
    country.formed_nations.add(formable["id"])

    # Đổi tên hiển thị (CHỈ ghi vào _CUSTOM_NAMES để Reset game mới sạch 100%!)
    country.custom_display_name = formable["name"]
    country.wiki_name = formable["name"]
    country.country_tier = "Empire"

    import engine.country_names as cn_mod
    if not hasattr(cn_mod, "_CUSTOM_NAMES"):
        cn_mod._CUSTOM_NAMES = {}
    cn_mod._CUSTOM_NAMES[country.tag] = formable["name"]

    # Đổi màu quốc gia trên bản đồ
    game_state.countries_data[country.tag] = list(formable["color"])
    country.color = tuple(formable["color"])

    # Đổi Quốc kỳ sang cờ Formable (ưu tiên tuyệt đối file data/flags/Flag_<flag_tag>.png!)
    import sys
    _ui = sys.modules.get("game_ui")
    if _ui and hasattr(_ui, "_flags"):
        ftag = formable.get("flag_tag") or formable["id"]
        fl_surf, _ = load_flag_surface_by_tag(ftag, fallback_color=formable["color"])
        _ui._flags[country.tag] = {"default": fl_surf}
        if hasattr(_ui, "invalidate_flag_caches"):
            _ui.invalidate_flag_caches()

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
    game_state.last_event = {
        "title": f"THÀNH LẬP {formable['name'].upper()}!",
        "desc": (
            f"Một kỷ nguyên huy hoàng mới mở ra! Quốc gia của bạn chính thức tuyên bố thành lập {formable['name']}!\n\n"
            f"{formable['desc']}\n\n"
            f"Phần thưởng lịch sử:\n"
            f"- Uy tín +{formable['prestige']}\n"
            f"- GDP tăng +{int((formable['gdp_mult'] - 1) * 100)}%\n"
            f"- Quân đội +{formable['army_bonus'] // 1000}k tinh nhuệ\n"
            f"- Cấp Core toàn bộ lãnh thổ & cập nhật quốc kỳ mới!"
        ),
        "effect_text": f"Hoan hô {formable['name']}!",
    }
    return True, f"Đã thành lập {formable['name']}!"
