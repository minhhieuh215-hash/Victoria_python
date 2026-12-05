"""
engine/law_effects.py
Du lieu tieng Viet day du dau cho:
1. Diem loi (+) / Bat loi (-) & hieu ung cua tat ca luat Chinh tri (Victoria 3 style)
2. Danh muc cong trinh da dang theo nhom (Age of History 3 style)
"""

# ── 1. CHÍNH TRỊ & LUẬT PHÁP: ĐIỂM LỢI / BẤT LỢI ─────────────────────────
# Mỗi luật: (ten_tieng_viet, diem_loi, diem_bat_loi, {stat_bonus})
LAW_DETAILS = {
    # Governance Principles
    "Monarchy": ("Quân chủ", "+15% Uy tín, +20% Quyền lực triều đình", "-10% Tốc độ cải cách, dễ bất mãn ở thời đại mới", {"prestige": 5}),
    "Presidential Republic": ("Cộng hòa Tổng thống", "+15% Hiệu quả hành chính, +10% Tăng trưởng GDP", "-15% Quyền lực tập trung, giảm Uy tín quý tộc", {"gdp_mult": 1.02}),
    "Parliamentary Republic": ("Cộng hòa Nghị viện", "+20% Ổn định xã hội, +15% Tốc độ nghiên cứu", "-20% Quyền lực cá nhân, khó tuyên chiến nhanh", {"literacy": 0.005}),
    "Theocracy": ("Thần quyền", "+25% Ổn định tôn giáo, +15% Quyền lực", "-20% Tốc độ nghiên cứu khoa học, giảm di cư", {"prestige": 3}),
    "Council Republic": ("Cộng hòa Hội đồng", "+25% Sản lượng công nhân, +20% Bình đẳng", "-25% Đầu tư tư bản, quan hệ xấu với nước quân chủ", {"gdp_mult": 1.01}),
    "Corporate State": ("Nhà nước Tập đoàn", "+20% Quyền lực & Công nghiệp nặng, +15% Quân sự", "-20% Tự do dân chủ, tăng bất mãn tầng lớp trí thức", {"gdp_mult": 1.02, "army": 2000}),

    # Distribution of Power
    "Autocracy": ("Chuyên chế", "+30% Quyền lực (Authority), dễ kiểm soát luật", "-15% Dân trí, tăng nguy cơ nổi loạn về sau", {"prestige": 2}),
    "Oligarchy": ("Đầu sỏ (Quý tộc)", "+15% Quyền lực, +10% Đầu tư tầng lớp giàu", "-10% Mức sống dân nghèo", {"treasury": 50}),
    "Landowner Voting": ("Bầu cử Địa chủ", "+15% Ổn định quý tộc, +10% Thuế đất", "-10% Ảnh hưởng công nhân & tư sản", {"treasury": 40}),
    "Wealth Voting": ("Bầu cử theo Tài sản", "+15% Tăng trưởng công nghiệp, +10% Thuế", "-15% Quyền lực, dân nghèo ít quyền lợi", {"gdp_mult": 1.02}),
    "Universal Suffrage": ("Phổ thông Đầu phiếu", "+25% Ổn định chính trị, +15% Di cư & Dân trí", "-30% Quyền lực, tốn chi phí phúc lợi", {"literacy": 0.005}),
    "Single-Party State": ("Độc đảng", "+20% Quyền lực, +15% Tốc độ xây dựng", "-15% Tự do ngôn luận, giảm nghiên cứu", {"army": 2000}),
    "Anarchy": ("Vô chính phủ", "+30% Bình đẳng & Tự chủ địa phương", "-40% Quyền lực tập trung, khó kiểm soát thu thuế", {"pop_mult": 1.01}),

    # Citizenship
    "National Supremacy": ("Dân tộc Thượng tôn", "+20% Quyền lực, +10% Sĩ khí quân đội", "-20% Thu hút nhập cư, vùng chiếm đóng dễ nổi loạn", {"army": 1500}),
    "Racial Segregation": ("Phân biệt Chủng tộc", "+10% Quyền lực, +5% Sĩ khí", "-15% Nhập cư, giảm hiệu suất vùng thuộc địa", {}),
    "Cultural Exclusion": ("Loại trừ Văn hóa", "+10% Đồng hóa văn hóa, cân bằng ổn định", "-10% Nhập cư từ châu lục khác", {}),
    "Multiculturalism": ("Đa văn hóa", "+35% Thu hút nhập cư, -30% Nổi loạn vùng chiếm", "-25% Quyền lực, quý tộc bảo thủ phản đối", {"pop_mult": 1.02}),

    # Church and State
    "State Religion": ("Quốc giáo", "+20% Quyền lực, +10% Ổn định tầng lớp nông dân", "-15% Tốc độ nghiên cứu, phân biệt tôn giáo khác", {}),
    "Freedom of Conscience": ("Tự do Tín ngưỡng", "+10% Nghiên cứu, +10% Thu hút dân cư", "-10% Quyền lực tôn giáo", {"literacy": 0.003}),
    "Total Separation": ("Tách biệt Nhà thờ", "+25% Tốc độ nghiên cứu & Học thức", "-20% Quyền lực, giảm ảnh hưởng giáo sĩ", {"literacy": 0.006}),

    # Bureaucracy
    "Hereditary Bureaucrats": ("Quan chức Thế tập", "-15% Lương quan chức (tiết kiệm ngân sách)", "-20% Hiệu quả thu thuế & hành chính", {"treasury": 60}),
    "Appointed Bureaucrats": ("Quan chức Bổ nhiệm", "+15% Hiệu quả thu thuế, +10% Hành chính", "+10% Chi phí duy trì bộ máy nhà nước", {"gdp_mult": 1.01}),
    "Elected Bureaucrats": ("Quan chức Dân cử", "+25% Hiệu quả hành chính, giảm tham nhũng", "+20% Chi phí hành chính, giảm quyền lực", {"gdp_mult": 1.02}),

    # Army Model
    "Peasant Levies": ("Dân binh Nông dân", "-30% Chi phí nuôi quân thời bình", "-25% Sức chiến đấu, thương vong cao khi đánh trận", {"treasury": 80}),
    "Professional Army": ("Quân đội Chuyên nghiệp", "+25% Sức mạnh chiến đấu, +15% Sĩ khí", "+25% Chi phí nuôi quân hàng tháng", {"army": 3000}),
    "Mass Conscription": ("Tổng động viên Đại chúng", "+50% Giới hạn quân dự bị, +5,000 quân ngay", "+35% Chi phí chiến tranh, giảm dân số lao động", {"army": 5000}),

    # Navy Model
    "Merchant Navy": ("Thương thuyền", "+15% Thu nhập thương mại biển", "-20% Sức mạnh hạm đội chiến đấu", {"treasury": 100}),
    "Professional Navy": ("Hải quân Chuyên nghiệp", "+20% Sức mạnh hạm đội & Uy tín biển", "+20% Chi phí bảo trì tàu chiến", {"prestige": 6}),
    "Capital Fleet": ("Hạm đội Chủ lực", "+25% Uy tín hàng hải, +20% Sức mạnh biển", "+25% Chi phí đóng và bảo trì tàu", {"prestige": 8}),
    "Diplomatic Fleet": ("Hạm đội Ngoại giao", "+20% Ảnh hưởng ngoại giao & Thuộc địa", "+15% Chi phí bảo trì hải quân", {"prestige": 5}),

    # Internal Security
    "No Home Affairs": ("Không An ninh Nội địa", "Tiết kiệm 100% chi phí an ninh", "Dễ bị cách mạng & nổi loạn lan rộng", {}),
    "National Guard": ("Vệ binh Quốc gia", "+20% Phòng thủ nội địa, +2,000 quân", "+15% Chi phí quân sự, giảm nhẹ tự do", {"army": 2000}),
    "Secret Police": ("Mật vụ", "-35% Tốc độ tích tụ nổi loạn, +15% Quyền lực", "+20% Chi phí hành chính, -10% Dân trí", {"prestige": -2}),
    "Guaranteed Liberties": ("Đảm bảo Quyền Tự do", "-30% Bất mãn dân chúng, +15% Học thức", "-20% Quyền lực tập trung", {"literacy": 0.005}),

    # Economic System
    "Traditionalism": ("Kinh tế Truyền thống", "+10% Sản lượng nông nghiệp tự cung", "-25% Hiệu quả thuế & xây dựng công nghiệp", {}),
    "Agrarianism": ("Trọng nông", "+25% Sản lượng trang trại & tăng dân số", "-10% Tốc độ công nghiệp hóa đô thị", {"pop_mult": 1.015}),
    "Interventionism": ("Nhà nước Can thiệp", "+15% Sản lượng nhà máy, chủ động xây mọi công trình", "+10% Chi phí trợ cấp công nghiệp", {"gdp_mult": 1.025}),
    "Laissez-Faire": ("Tự do Thị trường", "+30% Tăng trưởng GDP & Đầu tư tư bản", "-20% Khả năng nhà nước can thiệp, thuế thấp", {"gdp_mult": 1.04}),
    "Command Economy": ("Kinh tế Kế hoạch", "+35% Nguồn thu công trình quốc doanh", "+30% Chi phí quan liêu, mất đầu tư tư nhân", {"treasury": 180}),

    # Trade Policy
    "Mercantilism": ("Chủ nghĩa Trọng thương", "+20% Thuế quan xuất nhập khẩu", "-10% Khối lượng giao thương quốc tế", {"treasury": 80}),
    "Protectionism": ("Bảo hộ Mậu dịch", "+20% Bảo vệ nhà máy nội địa & thuế quan", "+10% Giá nguyên liệu nhập khẩu", {"gdp_mult": 1.015}),
    "Free Trade": ("Thương mại Tự do", "+30% Giao thương & tăng trưởng GDP nhanh", "Mất hoàn toàn nguồn thu từ thuế quan", {"gdp_mult": 1.03}),

    # Taxation
    "Land-Based Taxation": ("Thuế Điền thổ", "Ổn định ở nước nông nghiệp, ít tốn hành chính", "Nguồn thu thấp khi đất nước công nghiệp hóa", {}),
    "Per-Capita Taxation": ("Thuế Đầu người", "+20% Nguồn thu ngân sách ổn định", "-10% Mức sống tầng lớp nghèo", {"treasury": 120}),
    "Proportional Taxation": ("Thuế Tỷ lệ Thu nhập", "+30% Nguồn thu ngân sách từ công nghiệp", "Yêu cầu bộ máy hành chính tốt", {"treasury": 180}),
    "Graduated Taxation": ("Thuế Lũy tiến", "+35% Ngân sách, +15% Mức sống dân nghèo", "-15% Tốc độ tích lũy vốn tầng lớp giàu", {"treasury": 200}),

    # Land Reform
    "Serfdom": ("Nông nô", "+15% Thu nhập địa chủ/quý tộc", "-30% Dân trí, dân không thể chuyển thành công nhân", {}),
    "Tenant Farmers": ("Tá điền", "+10% Sản lượng nông nghiệp, dân được di chuyển", "Quý tộc vẫn giữ nhiều quyền lực đất đai", {"pop_mult": 1.01}),
    "Commercialized Agriculture": ("Nông nghiệp Thương mại", "+25% Sản lượng nông nghiệp & GDP", "Tăng phân hóa giàu nghèo nông thôn", {"gdp_mult": 1.02}),
    "Homesteading": ("Cấp đất Tự do", "+25% Mức sống nông dân, +15% Tăng dân số", "Giảm nguồn thu từ tầng lớp địa chủ", {"pop_mult": 1.02}),

    # Colonization
    "No Colonial Affairs": ("Không Thuộc địa", "Không tốn chi phí mở rộng hải ngoại", "Không thể khai phá vùng đất hoang", {}),
    "Colonial Exploitation": ("Khai thác Thuộc địa", "Khai phá được đất vượt biển, +25% thuế thuộc địa", "+25% Bất mãn thuộc địa, cần Cảng biển", {"treasury": 100}),
    "Colonial Resettlement": ("Định cư Thuộc địa", "Khai phá vượt biển, +25% dân số vùng khai phá", "Tốn thêm thời gian & ngân sách định cư", {"pop_mult": 1.015}),
    "Frontier Colonization": ("Khai phá Biên cương", "Khai phá nhanh vùng đất hoang liền kề biên giới", "Chỉ khai phá được vùng giáp ranh đất liền", {"prestige": 5}),

    # Policing
    "No Police": ("Không Cảnh sát", "Không tốn chi phí duy trì", "Tội phạm và bất ổn xã hội cao hơn", {}),
    "Local Police Force": ("Cảnh sát Địa phương", "-15% Bất mãn xã hội, chi phí thấp", "Tăng nhẹ quyền lực quý tộc địa phương", {}),
    "Dedicated Police Force": ("Cảnh sát Chuyên trách", "-30% Bất mãn & nổi loạn toàn quốc", "+15% Chi phí hành chính hàng tháng", {"prestige": 3}),

    # Education System
    "No Schools": ("Không Trường học", "Không tốn ngân sách giáo dục", "Tỷ lệ biết chữ tăng cực chậm", {}),
    "Religious Schools": ("Trường Tôn giáo", "+15% Tốc độ xóa mù chữ, chi phí rẻ", "Tăng ảnh hưởng giáo sĩ, hạn chế khoa học cao", {"literacy": 0.008}),
    "Private Schools": ("Trường Tư thục", "+20% Học thức tầng lớp trung/thượng lưu", "Dân nghèo ít cơ hội học tập", {"literacy": 0.01}),
    "Public Schools": ("Trường Công lập", "+35% Học thức & Tốc độ nghiên cứu toàn dân", "+25% Chi phí giáo dục ngân sách", {"literacy": 0.018}),

    # Health System
    "No Health System": ("Không Y tế Công", "Không tốn ngân sách y tế", "Dịch bệnh gây thương vong cao, tăng dân chậm", {}),
    "Charity Hospitals": ("Bệnh viện Từ thiện", "+10% Tăng dân số, giảm nhẹ dịch bệnh", "Hiệu quả hạn chế ở đô thị lớn", {"pop_mult": 1.01}),
    "Private Health Insurance": ("Bảo hiểm Y tế Tư", "+15% Mức sống tầng lớp giàu & trung lưu", "Dân nghèo ít được chăm sóc y tế", {"pop_mult": 1.01}),
    "Public Health Insurance": ("Y tế Công cộng", "+25% Tăng trưởng dân số, kháng dịch bệnh mạnh", "+25% Chi phí phúc lợi xã hội", {"pop_mult": 1.025}),

    # Human Rights
    "No Freedom of Speech": ("Cấm Tự do Ngôn luận", "+20% Quyền lực, kiểm soát dư luận", "-20% Tốc độ nghiên cứu công nghệ", {}),
    "Censorship": ("Kiểm duyệt", "+10% Quyền lực, hạn chế kích động", "-10% Tốc độ nghiên cứu", {}),
    "Right of Assembly": ("Quyền Hội họp", "+10% Nghiên cứu & Ổn định chính trị", "-10% Quyền lực tập trung", {"literacy": 0.004}),
    "Protected Speech": ("Bảo vệ Ngôn luận", "+25% Tốc độ lan truyền công nghệ", "-20% Quyền lực, khó đàn áp phong trào", {"literacy": 0.008}),

    "No Workers' Rights": ("Không Quyền Lao động", "+10% Lợi nhuận chủ nhà máy", "Công nhân bất mãn cao, tai nạn lao động nhiều", {}),
    "Workplace Safety Regulations": ("An toàn Lao động", "+15% Mức sống công nhân, giảm tử vong", "+10% Chi phí vận hành nhà máy", {"pop_mult": 1.01}),
    "Regulatory Bodies": ("Cơ quan Giám sát", "+10% An toàn & ổn định công nghiệp", "+5% Chi phí quản lý", {}),
    "Workers' Protections": ("Bảo vệ Người lao động", "+25% Mức sống & giảm mạnh nổi loạn công nhân", "+20% Chi phí lương nhà máy", {"pop_mult": 1.015}),

    "Child Labor Allowed": ("Cho phép Lao động Trẻ em", "+10% Nhân công giá rẻ đầu game", "-20% Tốc độ tăng tỷ lệ biết chữ", {}),
    "Restricted Child Labor": ("Hạn chế Lao động Trẻ em", "+10% Học thức, giảm bất mãn", "-5% Nhân công giá rẻ", {"literacy": 0.005}),
    "Compulsory Primary School": ("Phổ cập Tiểu học", "+25% Tốc độ tăng Học thức & Nghiên cứu", "+15% Chi phí giáo dục, giảm nhân công trẻ", {"literacy": 0.012}),

    "Legal Guardianship": ("Giám hộ Pháp lý", "+10% Tỷ lệ sinh tự nhiên", "-15% Tỷ lệ lực lượng lao động", {}),
    "Women in the Workplace": ("Phụ nữ Tham gia Lao động", "+20% Lực lượng lao động & GDP", "-5% Tỷ lệ sinh tự nhiên", {"gdp_mult": 1.02}),
    "Women's Suffrage": ("Quyền Bầu cử Phụ nữ", "+25% Lao động, +15% Uy tín & Ổn định", "-10% Tỷ lệ sinh", {"gdp_mult": 1.025, "prestige": 5}),

    "No Social Security": ("Không An sinh Xã hội", "Tiết kiệm tối đa ngân sách", "Dân nghèo dễ rơi vào đói nghèo & nổi loạn", {}),
    "Poor Laws": ("Luật Trợ cấp Nghèo", "+10% Ổn định xã hội, giảm đói nghèo", "+10% Chi phí ngân sách", {}),
    "Old Age Pension": ("Lương hưu Tuổi già", "+25% Mức sống toàn dân, rất ít nổi loạn", "+25% Chi phí phúc lợi hàng tháng", {"prestige": 6}),

    "Closed Borders": ("Đóng cửa Biên giới", "+15% Quyền lực, không bị chảy máu dân số", "Không nhận được dân nhập cư", {}),
    "Migration Controls": ("Kiểm soát Nhập cư", "+10% Ổn định văn hóa", "Hạn chế người nhập cư từ văn hóa khác", {}),
    "No Migration Controls": ("Mở cửa Tự do", "+30% Thu hút dân nhập cư giàu kỹ năng", "Có thể mất dân nếu mức sống thấp", {"pop_mult": 1.015}),

    "Debt Slavery": ("Nô lệ vì Nợ", "+10% Sản lượng đồn điền sơ khai", "-25% Uy tín quốc tế, dân trí rất thấp", {}),
    "Legacy Slavery": ("Nô lệ Truyền thống", "+10% Sản lượng nông trang", "-20% Uy tín, dễ bùng nổ nội chiến", {}),
    "Slavery Banned": ("Bãi bỏ Nô lệ", "+20% Uy tín, +15% Tăng trưởng công nghiệp & Học thức", "Chủ đồn điền mất lợi ích ngắn hạn", {"prestige": 10, "literacy": 0.006}),

    "Guild System": ("Hệ thống Phường hội", "+10% Ổn định thợ thủ công", "-10% Tốc độ hiện đại hóa nhà máy", {}),
    "Labor Movement Banned": ("Cấm Công đoàn", "+10% Quyền lực & lợi nhuận chủ xưởng", "+20% Nguy cơ đình công & cách mạng", {}),
    "Legalized Unions": ("Hợp pháp hóa Công đoàn", "+15% Mức sống & năng suất công nhân", "+10% Chi phí tiền lương", {"gdp_mult": 1.015}),
    "Workplace Councils": ("Hội đồng Công xưởng", "+20% Năng suất & ổn định tầng lớp lao động", "-15% Quyền lực tư bản", {"gdp_mult": 1.02}),
}

CATEGORY_VI_NAMES = {
    "Governance Principles": "Thể chế Chính trị",
    "Distribution of Power": "Phân bổ Quyền lực",
    "Citizenship": "Quyền Công dân",
    "Church and State": "Nhà nước & Tôn giáo",
    "Bureaucracy": "Bộ máy Hành chính",
    "Army Model": "Mô hình Quân đội",
    "Navy Model": "Mô hình Hải quân",
    "Internal Security": "An ninh Nội địa",
    "Economic System": "Hệ thống Kinh tế",
    "Trade Policy": "Chính sách Thương mại",
    "Taxation": "Hệ thống Thuế",
    "Land Reform": "Cải cách Ruộng đất",
    "Colonization": "Chính sách Thuộc địa",
    "Policing": "Lực lượng Cảnh sát",
    "Education System": "Hệ thống Giáo dục",
    "Health System": "Hệ thống Y tế",
    "Free Speech": "Tự do Ngôn luận",
    "Labor Rights": "Quyền Lao động",
    "Children's Rights": "Quyền Trẻ em",
    "Rights of Women": "Quyền Phụ nữ",
    "Welfare": "Phúc lợi Xã hội",
    "Migration": "Chính sách Nhập cư",
    "Slavery": "Chế độ Nô lệ",
    "Labor Associations": "Tổ chức Lao động",
}


def get_law_info(law_name: str):
    """Trả về (tên tiếng Việt, điểm lợi, điểm bất lợi, dict hiệu ứng)."""
    if law_name in LAW_DETAILS:
        return LAW_DETAILS[law_name]
    return (law_name, "+5% Ổn định quản trị", "Chưa có bất lợi đáng kể", {})


def apply_law_change_effects(country, law_name: str):
    """Áp dụng hiệu ứng trực tiếp khi người chơi thông qua luật mới."""
    _, _, _, eff = get_law_info(law_name)
    if not eff:
        return
    if "prestige" in eff:
        country.prestige = max(0, country.prestige + eff["prestige"])
    if "treasury" in eff:
        country.treasury += eff["treasury"]
    if "army" in eff:
        country.army_size = max(1000, country.army_size + eff["army"])
    if "literacy" in eff:
        country.literacy = min(1.0, max(0.01, country.literacy + eff["literacy"]))
    if "gdp_mult" in eff:
        country.gdp = round(country.gdp * eff["gdp_mult"], 2)
    if "pop_mult" in eff:
        country.population = round(country.population * eff["pop_mult"], 3)


# ── 2. DANH MỤC CÔNG TRÌNH KIỂU AGE OF HISTORY 3 (THEO TAB) ──────────────
# category: "economy" | "industry" | "military" | "admin"
# Mỗi mục: {btype, name, cat, cost, max_lvl, effect_short, desc, icon_key, accent}
AOH3_BUILDINGS = [
    # --- KINH TẾ & NÔNG NGHIỆP ---
    {"btype": "rye_farm",          "name": "Trang trại Lúa mì",  "cat": "economy",  "cost": 50,  "max_lvl": 5, "effect_short": "+8 Sản lượng, +Tăng dân",     "desc": "Tăng sản lượng lương thực & tốc độ tăng dân số bang",   "icon_key": "grain",  "accent": (95, 185, 95)},
    {"btype": "livestock_ranches", "name": "Trại Chăn nuôi",     "cat": "economy",  "cost": 55,  "max_lvl": 4, "effect_short": "+9 Thực phẩm, +Mức sống",     "desc": "Cung cấp thịt và gia súc cho thị trường",               "icon_key": "meat",   "accent": (125, 175, 90)},
    {"btype": "cotton_plantation", "name": "Đồn điền Bông",      "cat": "economy",  "cost": 60,  "max_lvl": 4, "effect_short": "+10 Nguyên liệu Dệt",         "desc": "Cung cấp bông vải cho ngành dệt may",                   "icon_key": "fabric", "accent": (150, 195, 120)},
    {"btype": "vineyard",          "name": "Đồn điền Nho",       "cat": "economy",  "cost": 65,  "max_lvl": 4, "effect_short": "+11 Hàng xa xỉ, +Thuế",       "desc": "Sản xuất rượu vang và trái cây giá trị cao",            "icon_key": "fruit",  "accent": (155, 110, 175)},
    {"btype": "tea_plantation",    "name": "Đồn điền Trà & Cà phê","cat":"economy", "cost": 70,  "max_lvl": 4, "effect_short": "+12 Xuất khẩu, +GDP",         "desc": "Trồng cây công nghiệp xuất khẩu giá trị cao",           "icon_key": "tea",    "accent": (85, 175, 125)},
    {"btype": "logging_camp",      "name": "Trại cưa Gỗ",        "cat": "economy",  "cost": 80,  "max_lvl": 5, "effect_short": "+12 Gỗ xây dựng",             "desc": "Khai thác lâm sản phục vụ xây dựng & đóng tàu",        "icon_key": "wood",   "accent": (165, 125, 75)},
    {"btype": "local_market",      "name": "Chợ Thương mại",     "cat": "economy",  "cost": 110, "max_lvl": 3, "effect_short": "+16 Thương mại, +Thuế",       "desc": "Tăng lưu thông hàng hóa và nguồn thu thuế địa phương",  "icon_key": "coffee", "accent": (215, 175, 65)},
    {"btype": "bank",              "name": "Ngân hàng Thương mại","cat":"economy",  "cost": 220, "max_lvl": 2, "effect_short": "+26 GDP, +10 Uy tín",         "desc": "Huy động vốn, tăng mạnh thu nhập thuế và GDP quốc gia", "icon_key": "gold",   "accent": (235, 195, 55)},

    # --- CÔNG NGHIỆP & HẠ TẦNG ---
    {"btype": "coal_mine",         "name": "Mỏ Than đá",         "cat": "industry", "cost": 100, "max_lvl": 5, "effect_short": "+14 Nhiên liệu, +GDP",        "desc": "Cung cấp than đá cho nhà máy và đường sắt",             "icon_key": "coal",   "accent": (140, 145, 155)},
    {"btype": "iron_mine",         "name": "Mỏ Quặng sắt",       "cat": "industry", "cost": 100, "max_lvl": 5, "effect_short": "+14 Quặng sắt, +GDP",         "desc": "Khai thác nguyên liệu cốt lõi cho luyện thép & vũ khí", "icon_key": "iron",   "accent": (175, 145, 120)},
    {"btype": "food_industry",     "name": "CN Thực phẩm",       "cat": "industry", "cost": 180, "max_lvl": 4, "effect_short": "+20 GDP, +Tăng dân",          "desc": "Chế biến thực phẩm quy mô công nghiệp",                 "icon_key": "grain",  "accent": (195, 155, 80)},
    {"btype": "textile_mill",      "name": "Nhà máy Dệt may",    "cat": "industry", "cost": 190, "max_lvl": 4, "effect_short": "+22 GDP, +Hàng tiêu dùng",    "desc": "Sản xuất quần áo xuất khẩu sinh lời cao",               "icon_key": "clothes","accent": (110, 165, 210)},
    {"btype": "steel_mill",        "name": "Nhà máy Thép",       "cat": "industry", "cost": 240, "max_lvl": 4, "effect_short": "+28 GDP, +Công nghiệp nặng",  "desc": "Xương sống của nền công nghiệp và quân sự hiện đại",    "icon_key": "steel",  "accent": (150, 175, 200)},
    {"btype": "chemical_plant",    "name": "Nhà máy Hóa chất",   "cat": "industry", "cost": 260, "max_lvl": 3, "effect_short": "+30 GDP, +Phân bón & Đạn",    "desc": "Sản xuất phân bón hiện đại và hóa chất công nghiệp",    "icon_key": "glass",  "accent": (120, 195, 175)},
    {"btype": "railway",           "name": "Mạng lưới Đường sắt","cat": "industry", "cost": 200, "max_lvl": 3, "effect_short": "+15 GDP, +10 Uy tín, Hạ tầng","desc": "Tăng hiệu suất toàn bộ nhà máy & vận chuyển quân",     "icon_key": "coal",   "accent": (210, 145, 70)},
    {"btype": "power_plant",       "name": "Nhà máy Điện",       "cat": "industry", "cost": 320, "max_lvl": 2, "effect_short": "+38 GDP, +15 Uy tín",         "desc": "Điện khí hóa đô thị, bùng nổ năng suất sản xuất",      "icon_key": "tools",  "accent": (245, 210, 80)},
    {"btype": "port",              "name": "Cảng biển Thương mại","cat":"industry", "cost": 150, "max_lvl": 3, "effect_short": "+12 Giao thương, +5 Uy tín",  "desc": "Mở rộng vận tải biển và xuất nhập khẩu",                "icon_key": "fish",   "accent": (80, 155, 215)},

    # --- QUÂN SỰ & PHÒNG THỦ ---
    {"btype": "barracks",          "name": "Doanh trại",         "cat": "military", "cost": 140, "max_lvl": 5, "effect_short": "+3,000 Quân ngay, +Tuyển quân","desc": "Tăng quy mô quân đội thường trực và dự bị chiến tranh", "icon_key": "tools",  "accent": (205, 80, 75)},
    {"btype": "arms_industry",     "name": "Nhà máy Vũ khí",     "cat": "military", "cost": 240, "max_lvl": 4, "effect_short": "+22 GDP, +2,000 Quân",        "desc": "Chế tạo súng trường, đại bác nâng sức mạnh chiến đấu",  "icon_key": "steel",  "accent": (195, 105, 70)},
    {"btype": "fort",              "name": "Pháo đài Phòng thủ", "cat": "military", "cost": 180, "max_lvl": 4, "effect_short": "+12% Phòng thủ Mặt trận",     "desc": "Giảm thương vong và làm chậm bước tiến quân địch",      "icon_key": "iron",   "accent": (165, 130, 95)},
    {"btype": "military_academy",  "name": "Học viện Quân sự",   "cat": "military", "cost": 280, "max_lvl": 2, "effect_short": "+4,000 Quân, +15% Tấn công",  "desc": "Đào tạo sĩ quan tinh nhuệ giúp thắng trận dễ hơn",      "icon_key": "tools",  "accent": (220, 120, 65)},
    {"btype": "supply_depot",      "name": "Kho Hậu cần Quân sự","cat": "military", "cost": 160, "max_lvl": 3, "effect_short": "-10% Tổn thất, +1,500 Quân",  "desc": "Đảm bảo lương thực và đạn dược cho chiến tuyến",        "icon_key": "grain",  "accent": (175, 145, 85)},
    {"btype": "shipyard",          "name": "Xưởng Đóng tàu",     "cat": "military", "cost": 220, "max_lvl": 3, "effect_short": "+15 GDP, +12 Uy tín Hải quân","desc": "Đóng tàu chiến chủ lực và tàu vận tải",                "icon_key": "wood",   "accent": (85, 145, 200)},

    # --- HÀNH CHÍNH & TRI THỨC ---
    {"btype": "school",            "name": "Trường Phổ thông",   "cat": "admin",    "cost": 120, "max_lvl": 4, "effect_short": "+0.8% Học thức, +Nghiên cứu", "desc": "Phổ cập giáo dục, tăng nhanh tỷ lệ biết chữ",           "icon_key": "paper",  "accent": (105, 180, 230)},
    {"btype": "university",        "name": "Trường Đại học",     "cat": "admin",    "cost": 280, "max_lvl": 3, "effect_short": "+1.5% Học thức, +2 Nghiên cứu","desc": "Tăng mạnh điểm nghiên cứu công nghệ mỗi tháng",         "icon_key": "paper",  "accent": (125, 165, 245)},
    {"btype": "hospital",          "name": "Bệnh viện Trung ương","cat":"admin",    "cost": 180, "max_lvl": 3, "effect_short": "+Tăng dân nhanh, Kháng dịch", "desc": "Nâng cao mức sống và giảm thiệt hại khi có dịch bệnh",  "icon_key": "opium",  "accent": (95, 205, 155)},
    {"btype": "admin_office",      "name": "Tòa Hành chính",     "cat": "admin",    "cost": 160, "max_lvl": 3, "effect_short": "+18 Thuế & Hiệu quả quản trị","desc": "Nâng cao hiệu quả thu thuế và năng lực hành chính",     "icon_key": "paper",  "accent": (190, 160, 100)},
    {"btype": "skyscraper",        "name": "Tòa nhà Biểu tượng", "cat": "admin",    "cost": 480, "max_lvl": 1, "effect_short": "+25 Uy tín, +35 GDP",         "desc": "Biểu tượng phồn vinh tầm vóc cường quốc",               "icon_key": "glass",  "accent": (235, 195, 70)},
]
