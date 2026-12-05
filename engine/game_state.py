"""Trạng thái trung tâm của toàn bộ game."""
from config import START_YEAR, START_MONTH

class GameDate:
    MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun",
                   "Jul","Aug","Sep","Oct","Nov","Dec"]
    MONTH_FULL  = ["January","February","March","April","May","June",
                   "July","August","September","October","November","December"]

    def __init__(self, year=START_YEAR, month=START_MONTH):
        self.year  = year
        self.month = month

    def advance(self):
        self.month += 1
        if self.month > 12:
            self.month = 1
            self.year += 1

    @property
    def short(self):
        return f"{self.MONTH_NAMES[self.month-1]} {self.year}"

    @property
    def full(self):
        return f"{self.MONTH_FULL[self.month-1]} {self.year}"

    def __repr__(self):
        return self.short


class GameState:
    def __init__(self, provinces, states, countries_data,
                 countries_obj=None, market=None):
        self.provinces      = provinces       # { id: Province }
        self.states         = states          # { name: State }
        self.countries_data = countries_data  # { TAG: [R,G,B] }
        self.countries      = countries_obj or {}  # { TAG: Country }
        self.market         = market

        self.current_date   = GameDate()
        self.player_tag     = "GBR"
        self.player_mode    = "default"

        # Log sự kiện gần nhất (hiện trong sidebar)
        self.last_event     = None   # dict hoặc None
        self.economy_report = {}     # { TAG: {income,expense,...} }
        
        # Events system
        self.historical_events = {}
        self.simple_events = []
        
        # War and Battle system
        self.active_wars = {}  # { (tag_a, tag_b): {score, battles_count} }
        self.event_queue = []  # Queue of popups to show sequentially
        self.discovered_resources = {}  # { state_name: {resource_type_keys} }

        # Epidemic/Disease System
        self.active_epidemics = {}
        # Historical Age System
        self.current_age = "Age of Industrialisation"

        # Welcome popup event for Turn 1
        self.event_queue.append({
            "type": "simple",
            "id": "welcome_event",
            "title": "⚜ CHÀO MỪNG QUÂN VƯƠNG ⚜",
            "desc": "Chào mừng ngài đã lên nắm quyền trị vì đất nước bước vào kỷ nguyên công nghiệp hóa đầy biến động từ năm 1836.\n\nHãy đầu tư Xây dựng (nhấn B), cải cách Chính trị (nhấn P), hoặc cải thiện Ngoại giao (nhấn V) để đưa đất nước trở thành Cường quốc uy thế số 1 thế giới.\n\nNhấn nút [Cách Chơi] hoặc phím [?] trên màn hình bất cứ lúc nào để xem Cẩm nang Hướng dẫn chi tiết!",
            "effect_text": "Chúc ngài may mắn trị vì quốc gia!",
            "options": [
                {
                    "index": 0,
                    "name": "Bắt đầu cuộc hành trình",
                    "effect_desc": "",
                    "effect": None
                }
            ]
        })

    @property
    def player_country(self):
        return self.countries.get(self.player_tag)

    def update_historical_age(self):
        # Cập nhật Thời kỳ Lịch sử (Age)
        year = self.current_date.year
        old_age = getattr(self, "current_age", None)
        if year < 1826:
            self.current_age = "Age of Revolution"
        elif 1826 <= year <= 1860:
            self.current_age = "Age of Industrialisation"
        else:
            self.current_age = "Age of Imperialism"

        # Nếu đổi thời kỳ thì tạo popup thông báo
        if old_age and old_age != self.current_age:
            age_names = {
                "Age of Revolution": "Kỷ nguyên Cách mạng",
                "Age of Industrialisation": "Kỷ nguyên Công nghiệp hóa",
                "Age of Imperialism": "Kỷ nguyên Đế quốc chủ nghĩa"
            }
            age_descs = {
                "Age of Revolution": "Thời kỳ của những thay đổi chính trị to lớn, các tư tưởng tự do và những cuộc nổi dậy lật đổ chế độ cũ.",
                "Age of Industrialisation": "Thời kỳ của hơi nước và than đá, các nhà máy mọc lên như nấm và đô thị hóa diễn ra mạnh mẽ.",
                "Age of Imperialism": "Thời kỳ các cường quốc mở rộng tầm ảnh hưởng toàn cầu, tranh giành thuộc địa và tài nguyên thế giới."
            }
            self.event_queue.append({
                "title": f"BƯỚC SANG {age_names[self.current_age].upper()}!",
                "desc": f"Thế giới đã chính thức bước sang một thời đại mới: {age_names[self.current_age]}.\n\n{age_descs[self.current_age]}",
                "type": "simple",
                "effect_text": "Tiến lên phía trước"
            })

    def update_research_monthly(self):
        """Chạy tiến trình Nghiên cứu Công nghệ 3 nhánh (Công nghiệp / Quân sự / Xã hội) mỗi tháng."""
        from engine.technology import tick_research_monthly
        tick_research_monthly(self)

    def complete_project(self, tag, project_key):
        """Hoàn thành dự án quốc gia và áp dụng hiệu ứng."""
        country = self.countries.get(tag)
        if not country:
            return
            
        from engine.projects import ensure_project_attrs, PROJECTS
        ensure_project_attrs(country)
        
        if project_key not in country.completed_projects:
            country.completed_projects.append(project_key)
            
        country.active_project = None
        country.project_progress = 0
        country.project_time_needed = 0
        
        proj_data = PROJECTS.get(project_key)
        if proj_data:
            effects = proj_data.get("effects", {})
            if "prestige" in effects:
                country.prestige += effects["prestige"]
            if "infrastructure" in effects:
                country.infrastructure += effects["infrastructure"]
            if "manpower" in effects:
                # army_size lưu theo đơn vị binh sĩ (vd 55000 = 55k)
                country.army_size += int(effects["manpower"])
            if "literacy_gain" in effects:
                country.literacy = min(1.0, getattr(country, "literacy", 0.2) + float(effects["literacy_gain"]))
            if "pop_boost_pct" in effects:
                pct = float(effects["pop_boost_pct"])
                for st in self.states.values():
                    if st.owner == tag:
                        st.population = round(st.population * (1.0 + pct), 3)
                country.population = sum(s.population for s in self.states.values() if s.owner == tag)
            if "gdp_growth_bonus" in effects:
                country.gdp = round(country.gdp * (1.0 + float(effects["gdp_growth_bonus"]) * 2.0), 1)
                
        if tag == self.player_tag and proj_data:
            proj_name = proj_data["name"]
            effects_desc = proj_data["effects_desc"]
            self.event_queue.append({
                "title": "DỰ ÁN QUỐC GIA HOÀN THÀNH!",
                "desc": f"Đất nước chúng ta đã hoàn thành xuất sắc dự án trọng điểm:\n\n★ {proj_name.upper()} ★\n\nHiệu ứng: {effects_desc}",
                "type": "simple",
                "effect_text": "Tuyệt vời!"
            })

    def ensure_compat_attrs(self):
        """Tự động bổ sung các thuộc tính mới còn thiếu khi tải file save từ phiên bản cũ."""
        if not hasattr(self, "active_epidemics") or self.active_epidemics is None:
            self.active_epidemics = {}
        if not hasattr(self, "discovered_resources") or self.discovered_resources is None:
            self.discovered_resources = {}
        if not hasattr(self, "current_age") or not self.current_age:
            self.current_age = "Age of Industrialisation"
        if not hasattr(self, "event_queue") or self.event_queue is None:
            self.event_queue = []
        if not hasattr(self, "active_wars") or self.active_wars is None:
            self.active_wars = {}
        if not hasattr(self, "economy_report") or self.economy_report is None:
            self.economy_report = {}
        if not hasattr(self, "pending_peace_conference"):
            self.pending_peace_conference = None
        if not hasattr(self, "commodity_rankings"):
            self.commodity_rankings = {}
        if not hasattr(self, "dirty_provinces") or not isinstance(self.dirty_provinces, set):
            self.dirty_provinces = set()
        if not hasattr(self, "dirty_tags") or not isinstance(self.dirty_tags, set):
            self.dirty_tags = set()
        if not hasattr(self, "full_map_rebuild"):
            self.full_map_rebuild = False
        if not hasattr(self, "dormant_countries") or not isinstance(self.dormant_countries, dict):
            self.dormant_countries = {}
        for c in getattr(self, "countries", {}).values():
            for attr, dv in [
                ("trade_agreements", set), ("non_aggression_pacts", set),
                ("defense_pacts", set), ("expelled_diplomats", set),
                ("guarantees", set), ("power_bloc", set), ("subjects", set),
                ("allies", set), ("at_war_with", set), ("active_laws", dict),
                ("active_colonies", dict), ("technologies", list),
                ("completed_projects", list), ("production", dict), ("consumption", dict),
                ("improving_relations", set), ("damaging_relations", set),
            ]:
                if not hasattr(c, attr) or getattr(c, attr) is None:
                    setattr(c, attr, dv())
            if not hasattr(c, "leads_bloc"):
                c.leads_bloc = False
            if not hasattr(c, "research_points"):
                c.research_points = 0.0
            if not hasattr(c, "unrest"):
                c.unrest = 5.0
            from engine.technology import ensure_tech_attrs
            from engine.army_system import ensure_navy_and_air
            ensure_tech_attrs(c)
            ensure_navy_and_air(c)
            if not hasattr(c, "army_doctrine"):
                c.army_doctrine = "elite"
            # Khôi phục tên Tiếng Anh chuẩn & mã cờ Formable bền vững (kể cả khi tải save cũ!)
            from engine.formables import FORMABLE_NATIONS
            _vi_to_en_form = {f["name"]: f.get("tag_title", f["name"]) for f in FORMABLE_NATIONS}
            _vi_to_en_form.update({
                "Đế chế La Mã Thần thánh": "Central Europe",
                "Đế chế Đức": "German Empire",
                "Đế chế La Mã": "Roman Empire",
                "Đế chế Nga - Xô Viết": "Soviet Union",
                "Vương quốc Ý": "Italy",
                "Liên bang Scandinavia": "Scandinavia",
                "Liên bang Iberia": "Iberia",
                "Liên bang Đông Dương": "Indochina",
                "Đại Colombia": "Gran Colombia",
                "Liên bang Nam Mỹ": "Federation of the Americas",
                "Đế chế Ấn Độ": "India",
                "Liên bang Ả Rập": "Arabia",
                "Liên bang Bắc Mỹ": "North American Federation",
                "Đế chế Byzantine": "Byzantium",
                "Thịnh vượng chung Ba Lan - Litva": "Polish-Lithuanian Commonwealth",
                "Liên bang Nam Tư": "Yugoslavia",
                "Đế chế Áo - Hung": "Austria-Hungary",
                "Liên minh Châu Âu": "European Federation",
                "Liên bang Indonesia": "Indonesia",
                "Liên bang Đông Nam Á": "Southeast Asian Federation",
                "Vương quốc Hạ Địa": "United Netherlands",
                "Đế chế Turan": "Turan",
                "Đế chế Ba Tư": "Persian Empire",
                "Liên bang Đông Á": "East Asian Federation",
                "Liên minh Châu Phi": "Pan-African Union",
                "Thịnh vượng chung Úc": "Australia",
            })
            _id_to_ftag = {f["id"]: (f.get("flag_tag") or f["id"]) for f in FORMABLE_NATIONS}
            custom_nm = getattr(c, "custom_display_name", None)
            if custom_nm in _vi_to_en_form:
                custom_nm = _vi_to_en_form[custom_nm]
                c.custom_display_name = custom_nm
                c.wiki_name = custom_nm
            if custom_nm:
                import engine.country_names as _cn
                if hasattr(_cn, "_CUSTOM_NAMES"):
                    _cn._CUSTOM_NAMES[c.tag] = custom_nm
            formed_set = getattr(c, "formed_nations", None)
            if formed_set and not getattr(c, "formed_flag_tag", None):
                last_fid = next(iter(formed_set))
                if last_fid in _id_to_ftag:
                    c.formed_flag_tag = _id_to_ftag[last_fid]
                    c.flag_source_tag = c.formed_flag_tag
        # Đồng bộ thuộc tính Core / Đồng hóa / Hạnh phúc & tự sửa lỗi dân số bị nhân 1,000,000 từ bản dịch bệnh cũ!
        fixed_pop_owners = set()
        for st in getattr(self, "states", {}).values():
            if getattr(st, "population", 0) > 1000.0:
                st.population = max(0.05, round(st.population / 1_000_000.0, 3))
                if st.owner:
                    fixed_pop_owners.add(st.owner)
            if not hasattr(st, "core_owners") or not isinstance(st.core_owners, set):
                st.core_owners = {st.owner} if st.owner else set()
            elif len(st.core_owners) == 0 and st.owner:
                st.core_owners.add(st.owner)
            if not hasattr(st, "assimilating"):
                st.assimilating = False
            if not hasattr(st, "assimilation_progress"):
                st.assimilation_progress = 100 if (st.owner and st.owner in st.core_owners) else 0
            if not hasattr(st, "happiness"):
                st.happiness = 72.0
        for own_t in fixed_pop_owners:
            c_fix = self.countries.get(own_t)
            if c_fix:
                c_fix.population = max(0.1, round(sum(s.population for s in self.states.values() if s.owner == own_t), 2))
        for c in getattr(self, "countries", {}).values():
            if getattr(c, "population", 0) > 1000.0:
                c.population = max(0.5, round(c.population / 1_000_000.0, 2))
            from engine.focus_tree import ensure_focus_attrs
            ensure_focus_attrs(c)
            if not hasattr(c, "auto_recruit_enabled"):
                c.auto_recruit_enabled = True
            if not hasattr(c, "auto_deploy_armies"):
                c.auto_deploy_armies = False

        from engine.armies_map import ensure_armies_attrs
        ensure_armies_attrs(self)
        if not hasattr(self, "diplomatic_letters") or not isinstance(self.diplomatic_letters, list):
            self.diplomatic_letters = []

        # Sửa dữ liệu save cũ: nếu một chư hầu trực tiếp của người chơi (trừ BIC lịch sử) vẫn đang giữ chư hầu khác (vd NET -> DEI), tự động trao trả độc lập!
        pc_chk = getattr(self, "player_country", None)
        if pc_chk:
            for sub_t in list(getattr(pc_chk, "subjects", set()) or set()):
                if sub_t == "BIC":
                    continue
                sub_c = self.countries.get(sub_t)
                if sub_c and getattr(sub_c, "subjects", None):
                    release_subjects_on_subjugation(self, sub_t)

    def next_turn(self):
        """Tiến 1 tháng: kinh tế → chính trị → sự kiện."""
        self.ensure_compat_attrs()
        from engine.economy  import monthly_economy_tick
        from engine.politics import monthly_politics_tick
        from engine.events   import check_events, apply_event
        from engine.diseases import monthly_disease_tick

        # Cập nhật Thời kỳ Lịch sử (Age)
        self.update_historical_age()

        self.economy_report = monthly_economy_tick(
            self.countries, self.market, self.player_tag, game_state=self)

        # Trình tự chiến đấu quân sự hàng tháng
        self.monthly_war_tick()

        monthly_politics_tick(self.countries, self.player_tag, game_state=self)

        # Cập nhật tiến trình nghiên cứu công nghệ & Cây Trọng tâm Quốc gia (Focus Tree)
        self.update_research_monthly()
        from engine.focus_tree import tick_focus_monthly
        tick_focus_monthly(self)

        # Cập nhật dịch bệnh hàng tháng
        monthly_disease_tick(self)

        # Kiểm tra sự kiện cho người chơi
        pc = self.player_country
        if pc:
            # ✅ SỬA: Truyền self (game_state) vào, không phải self.current_date
            ev = check_events(pc, self)
            if ev:
                apply_event(ev, pc)
                self.last_event = ev
            else:
                self.last_event = None

        # Reset once-per-turn actions & tick gradual Diplomacy (+2 / -2 mỗi lượt thay vì cộng liền!)
        for tag, country in list(self.countries.items()):
            if hasattr(country, 'relations_modified_this_turn'):
                country.relations_modified_this_turn.clear()
            if hasattr(country, 'trade_action_done_this_turn'):
                country.trade_action_done_this_turn.clear()
            if hasattr(country, 'total_trade_actions_this_turn'):
                country.total_trade_actions_this_turn = 0

            # Cải thiện quan hệ dần (+2 mỗi lượt, tự dừng khi đạt +100 hoặc xảy ra chiến tranh)
            imp_set = getattr(country, "improving_relations", None)
            if imp_set:
                for t_rel in list(imp_set):
                    t_obj = self.countries.get(t_rel)
                    if not t_obj or t_rel in country.at_war_with:
                        imp_set.discard(t_rel)
                        continue
                    cur_v = int(country.relations.get(t_rel, 0))
                    new_v = min(100, cur_v + 2)
                    country.relations[t_rel] = new_v
                    t_obj.relations[tag] = new_v
                    if new_v >= 100:
                        imp_set.discard(t_rel)

            # Làm xấu quan hệ dần (-2 mỗi lượt, tự dừng khi đạt -100)
            dmg_set = getattr(country, "damaging_relations", None)
            if dmg_set:
                for t_rel in list(dmg_set):
                    t_obj = self.countries.get(t_rel)
                    if not t_obj:
                        dmg_set.discard(t_rel)
                        continue
                    cur_v = int(country.relations.get(t_rel, 0))
                    new_v = max(-100, cur_v - 2)
                    country.relations[t_rel] = new_v
                    t_obj.relations[tag] = new_v
                    if new_v <= -100:
                        dmg_set.discard(t_rel)

        # Ticking Interest Groups & Timed Law Enactment for all countries
        from engine.interest_groups import monthly_factions_and_law_tick
        for tag, country in list(self.countries.items()):
            if getattr(country, "is_colonizable", False):
                continue
            monthly_factions_and_law_tick(country, self, is_player=(tag == self.player_tag))

        # Private Companies Auto-Build for player
        if pc:
            from engine.companies import run_company_auto_build
            run_company_auto_build(pc, self)

        # Wasteland Colonization monthly progress
        from engine.colonization import tick_colonization
        tick_colonization(self)

        # State Assimilation (Đồng hóa đất chiếm) & Happiness + Army Morale/Org Recovery
        from engine.army_system import ensure_army_composition
        for tag, country in list(self.countries.items()):
            if getattr(country, "is_colonizable", False):
                continue
            comp = ensure_army_composition(country)
            if not country.at_war_with:
                comp["morale"] = min(100.0, comp.get("morale", 100.0) + 12.0)
            comp["organization"] = min(100.0, comp.get("organization", 100.0) + 8.0)

        for st in self.states.values():
            own = st.owner
            if not own or own not in self.countries:
                continue
            c_own = self.countries[own]
            is_core = own in getattr(st, "core_owners", set())
            # Tính hạnh phúc bang dựa trên Core, Bất ổn, Công trình & Chiến tranh
            target_hap = 74.0 if is_core else 48.0
            if c_own.at_war_with:
                target_hap -= 8.0
            target_hap -= getattr(c_own, "unrest", 5.0) * 0.35
            for b in getattr(st, "buildings", []):
                if b.type in ("hospital", "school", "university", "local_market", "rye_farm"):
                    target_hap += 2.2 * b.level
            target_hap = max(15.0, min(98.0, target_hap))
            st.happiness = round(getattr(st, "happiness", 70.0) * 0.7 + target_hap * 0.3, 1)

            if getattr(st, "assimilating", False) and not is_core:
                if c_own.treasury >= 20:
                    c_own.treasury -= 20
                    st.assimilation_progress = min(100, getattr(st, "assimilation_progress", 0) + 18)
                    if st.assimilation_progress >= 100:
                        st.core_owners.add(own)
                        st.assimilating = False
                        st.happiness = min(95.0, st.happiness + 18.0)
                        if own == self.player_tag:
                            st_disp = st.display_name if not callable(getattr(st, "display_name", None)) else st.display_name()
                            self.event_queue.append({
                                "title": f"ĐỒNG HÓA HOÀN TẤT: {st_disp.upper()}!",
                                "desc": f"Bang {st_disp} đã chính thức trở thành Lãnh thổ Lõi (Core) của quốc gia!\n\nHiệu quả thu thuế đạt 100% và hạnh phúc dân cư tăng mạnh (+18%).",
                                "type": "simple",
                                "effect_text": f"Core mới: {st_disp}",
                            })

        # Ticking national projects and AI selection
        import random
        from engine.projects import ensure_project_attrs, PROJECTS
        
        for tag, country in self.countries.items():
            ensure_project_attrs(country)
            
            # Progress active project
            if country.active_project:
                country.project_progress += 1
                if country.project_progress >= country.project_time_needed:
                    self.complete_project(tag, country.active_project)
            
            # AI starting projects
            elif tag != self.player_tag and country.country_type not in ('decentralized', 'unrecognized', 'colonial'):
                # Check if this AI country has a flag
                import sys
                ui = sys.modules.get('game_ui')
                if ui and hasattr(ui, '_flags'):
                    if tag not in ui._flags:
                        continue
                
                # 2% chance per month to start a project (chỉ chọn trong các dự án phù hợp quốc gia)
                if random.random() < 0.02:
                    from engine.projects import get_available_projects, start_project
                    avail = []
                    for pk, p_data in get_available_projects(country, self):
                        if pk in country.completed_projects:
                            continue
                        if country.treasury < p_data["cost"] + 150:  # Keep reserve
                            continue
                        req = p_data.get("requirements", {})
                        req_tech = req.get("tech")
                        if req_tech and req_tech not in getattr(country, "technologies", []):
                            continue
                        req_gdp = req.get("gdp")
                        if req_gdp and country.gdp < req_gdp:
                            continue
                        avail.append(pk)
                    
                    if avail:
                        chosen = random.choice(avail)
                        start_project(country, chosen, game_state=self)

        # Kiểm tra phát hiện tài nguyên ẩn, AI Chiến lược hàng tháng, Liên bang Úc 1901 & Danh tiếng Xấu (Infamy)
        self.check_resource_discovery()
        from engine.ai import run_ai_monthly_tick
        run_ai_monthly_tick(self)
        self.check_australia_federation_1901()
        from engine.infamy import monthly_infamy_tick
        monthly_infamy_tick(self)

        self.current_date.advance()

    def check_australia_federation_1901(self):
        """Sự kiện lịch sử 1/1/1901: Thành lập Liên bang Úc (Commonwealth of Australia) từ NSW, WAS, SAS, TAS!"""
        if getattr(self, "_australia_federated_1901", False):
            return
        if self.current_date.year < 1901:
            return
        self._australia_federated_1901 = True

        gbr = self.countries.get("GBR")
        aus_colonies = ["NSW", "WAS", "SAS", "TAS"]
        active_aus = [t for t in aus_colonies if t in self.countries and (not gbr or t in getattr(gbr, "subjects", set()) or t == self.player_tag)]
        if len(active_aus) < 2:
            return

        # Nếu người chơi là 1 thuộc địa Úc -> hợp nhất về nước người chơi và đổi tên thành Australia; ngược lại tạo/hợp nhất vào AST (chư hầu GBR)!
        from models.country import Country
        from engine.formables import load_flag_surface_by_tag
        import engine.country_names as cn_mod, sys

        if self.player_tag in active_aus:
            target_tag = self.player_tag
        else:
            target_tag = "AST"
            if target_tag not in self.countries:
                c_ast = Country("AST", (196, 152, 72), "colonial")
                c_ast.wiki_name = "Australia"
                c_ast.country_tier = "Kingdom"
                c_ast.treasury = 500.0
                c_ast.prestige = 60.0
                c_ast.literacy = 0.72
                self.countries["AST"] = c_ast
                self.countries_data["AST"] = [196, 152, 72]

        c_target = self.countries[target_tag]
        c_target.custom_display_name = "Australia"
        c_target.wiki_name = "Australia"
        if not hasattr(cn_mod, "_CUSTOM_NAMES"):
            cn_mod._CUSTOM_NAMES = {}
        cn_mod._CUSTOM_NAMES[target_tag] = "Australia"

        merged_cnt = 0
        for old_t in active_aus:
            if old_t == target_tag:
                continue
            c_old = self.countries.get(old_t)
            if not c_old:
                continue
            for st in get_country_owned_states(self, old_t):
                transfer_owner_provinces_in_state(self, st, old_t, target_tag)
            c_target.treasury += max(0.0, c_old.treasury)
            c_target.army_size += c_old.army_size
            c_target.gdp = round(c_target.gdp + c_old.gdp, 1)
            c_target.population = round(c_target.population + c_old.population, 2)
            self.countries.pop(old_t, None)
            self.countries_data.pop(old_t, None)
            for c_any in self.countries.values():
                c_any.subjects.discard(old_t)
                c_any.allies.discard(old_t)
                c_any.at_war_with.discard(old_t)
                c_any.relations.pop(old_t, None)
                if hasattr(c_any, "power_bloc"):
                    c_any.power_bloc.discard(old_t)
            merged_cnt += 1

        if gbr and target_tag != "GBR":
            gbr.subjects.add(target_tag)
            gbr.allies.add(target_tag)
            c_target.allies.add("GBR")

        _ui = sys.modules.get("game_ui")
        if _ui and hasattr(_ui, "_flags"):
            fl_ast, _ = load_flag_surface_by_tag("AST", fallback_color=(36, 72, 148))
            _ui._flags[target_tag] = {"default": fl_ast}
            if hasattr(_ui, "invalidate_flag_caches"):
                _ui.invalidate_flag_caches()

        self.needs_map_update = True
        if self.player_tag in ("GBR", target_tag) or merged_cnt > 0:
            self.event_queue.append({
                "title": "THÀNH LẬP LIÊN BANG ÚC (1901)!",
                "desc": (
                    "Ngày 1 tháng 1 năm 1901 đánh dấu cột mốc lịch sử: các thuộc địa New South Wales, "
                    "Western Australia, South Australia và Tasmania đã chính thức hợp nhất thành "
                    "Thịnh vượng chung Úc (Commonwealth of Australia)!"
                ),
                "type": "simple",
                "effect_text": "Liên bang Úc ra đời!",
            })

    def check_resource_discovery(self):
        """Kiểm tra ngẫu nhiên việc phát hiện tài nguyên ẩn (Vàng, Dầu mỏ) hàng tháng."""
        import random
        from engine.state_resource_loader import load_state_resources
        
        # Load state resources global cache if not already loaded
        import sys
        ui = sys.modules.get('game_ui')
        state_resources = getattr(ui, '_state_resources', None)
        if not state_resources:
            state_resources = load_state_resources()
            if ui:
                ui._state_resources = state_resources

        if not state_resources:
            return

        year = self.current_date.year
        
        # Mốc năm phát hiện: Vàng từ 1845, Dầu mỏ từ 1860, Cao su từ 1875
        discovery_types = []
        if year >= 1845:
            discovery_types.append(("bg_gold_mining", "Vàng", "Mỏ Vàng"))
        if year >= 1860:
            discovery_types.append(("bg_oil_extraction", "Dầu mỏ", "Giếng Dầu"))
        if year >= 1875:
            discovery_types.append(("bg_rubber_plantations", "Cao su", "Đồn điền Cao su"))

        if not discovery_types:
            return

        # Chỉ có 2% cơ hội phát hiện mỗi tháng trên toàn cầu
        if random.random() > 0.02:
            return

        # Chọn ngẫu nhiên loại tài nguyên cần khám phá
        res_key, res_name, b_name = random.choice(discovery_types)
        
        # Tìm tất cả các bang có tiềm năng tài nguyên này nhưng chưa được phát hiện
        eligible_states = []
        for state_name, state_info in state_resources.items():
            cap = state_info.capped_resources.get(res_key, 0)
            if cap > 0:
                discovered = self.discovered_resources.setdefault(state_name, set())
                if res_key not in discovered:
                    state_obj = self.states.get(state_name)
                    if state_obj and state_obj.owner:
                        eligible_states.append((state_name, state_obj))

        if not eligible_states:
            return

        # Chọn ngẫu nhiên 1 bang
        state_name, state_obj = random.choice(eligible_states)
        self.discovered_resources[state_name].add(res_key)
        
        # Bắn popup sự kiện nếu thuộc về nước người chơi
        state_display = getattr(state_obj, 'display_name', state_name)
        if callable(state_display):
            state_display = state_display()
            
        if state_obj.owner == self.player_tag:
            self.event_queue.append({
                "title": f"PHÁT HIỆN {res_name.upper()} MỚI!",
                "desc": f"Một trữ lượng {res_name} lớn vừa được phát hiện tại bang {state_display}!\n\nGiờ đây bạn đã có thể bắt đầu xây dựng {b_name} tại vùng này.",
                "type": "simple",
                "effect_text": "Tuyệt vời!"
            })
            print(f"Discovered {res_name} in player's state {state_name}!")

    def monthly_war_tick(self):
        import random
        from engine.country_names import get_country_display_name

        processed_pairs = set()
        all_pairs = []

        # Đồng bộ hóa at_war_with và thu thập các cặp chiến tranh
        for tag_a, c_a in list(self.countries.items()):
            for tag_b in list(c_a.at_war_with):
                if tag_b not in self.countries:
                    c_a.at_war_with.discard(tag_b)
                    continue
                c_b = self.countries[tag_b]
                if tag_a not in c_b.at_war_with:
                    c_b.at_war_with.add(tag_a)

                pair = tuple(sorted([tag_a, tag_b]))
                if pair not in processed_pairs:
                    processed_pairs.add(pair)
                    # LUÔN dùng cặp đã sắp xếp (pair[0], pair[1]) để bên A / bên B khớp 100% với draw_war_panel!
                    all_pairs.append((pair[0], pair[1]))

        for tag_a, tag_b in all_pairs:
            if tag_a not in self.countries or tag_b not in self.countries:
                continue
            c_a = self.countries[tag_a]
            c_b = self.countries[tag_b]

            pair = (tag_a, tag_b)
            if pair not in self.active_wars:
                # Tự động triệu tập cả Đồng minh lẫn Chư hầu (Vassals) của 2 phe vào chiến tranh!
                init_allies_a = {
                    t for t in (getattr(c_a, "allies", set()) | getattr(c_a, "subjects", set()))
                    if t in self.countries and t not in (tag_a, tag_b) and not self.countries[t].is_colonizable
                }
                init_allies_b = {
                    t for t in (getattr(c_b, "allies", set()) | getattr(c_b, "subjects", set()))
                    if t in self.countries and t not in (tag_a, tag_b) and t not in init_allies_a and not self.countries[t].is_colonizable
                }
                self.active_wars[pair] = {
                    "score": 0.0,
                    "battles_count": 0,
                    "allies_a": init_allies_a,
                    "allies_b": init_allies_b,
                    "dead_a": 0,
                    "dead_b": 0,
                    "battles": [],
                    # Victoria 3 Frontline & War Support fields
                    "war_support_a": 100.0,
                    "war_support_b": 100.0,
                    "front_progress": 0.0,       # -100 (side B advancing) .. +100 (side A advancing)
                    "stance_a": "advance",       # "advance" | "defend"
                    "stance_b": "advance",
                    "mobilized_a": False,
                    "mobilized_b": False,
                    "war_goal_a": "conquer_state",  # "conquer_state" | "reparations" | "vassal" | "annex"
                    "war_goal_b": "conquer_state",
                    "occupied_by_a": [],         # state names of B occupied by A
                    "occupied_by_b": [],         # state names of A occupied by B
                }
                # Enqueue a breakout popup if player is involved
                if tag_a == self.player_tag or tag_b == self.player_tag:
                    other_tag = tag_b if tag_a == self.player_tag else tag_a
                    self.event_queue.append({
                        "title": "CHIẾN TRANH BÙNG NỔ!",
                        "desc": f"Quốc gia {get_country_display_name(other_tag, other_tag)} đã bước vào chiến tranh với chúng ta!\nMở bảng Chiến tranh để Tổng động viên, ra lệnh Mặt trận (Tấn công / Phòng thủ) và chọn Mục tiêu chiến tranh!",
                        "type": "simple",
                        "effect_text": "Quyết chiến!"
                    })

            war_info = self.active_wars[pair]
            war_info.setdefault("allies_a", set())
            war_info.setdefault("allies_b", set())
            war_info.setdefault("dead_a", 0)
            war_info.setdefault("dead_b", 0)
            war_info.setdefault("battles", [])
            war_info.setdefault("war_support_a", 100.0)
            war_info.setdefault("war_support_b", 100.0)
            war_info.setdefault("front_progress", 0.0)
            war_info.setdefault("stance_a", "advance")
            war_info.setdefault("stance_b", "advance")
            war_info.setdefault("mobilized_a", False)
            war_info.setdefault("mobilized_b", False)
            war_info.setdefault("war_goal_a", "conquer_state")
            war_info.setdefault("war_goal_b", "conquer_state")
            war_info.setdefault("occupied_by_a", [])
            war_info.setdefault("occupied_by_b", [])

            # AI swaying allies logic
            for leader_tag, side_key, other_side_key in [(tag_a, "allies_a", "allies_b"), (tag_b, "allies_b", "allies_a")]:
                if leader_tag != self.player_tag:
                    leader_country = self.countries[leader_tag]
                    if leader_country.treasury >= 150 and random.random() < 0.05:
                        neutrals = []
                        for n_tag, n_c in self.countries.items():
                            if n_tag in (self.player_tag, tag_a, tag_b) or n_c.is_colonizable:
                                continue
                            if n_c.at_war_with:
                                continue
                            if n_tag in war_info["allies_a"] or n_tag in war_info["allies_b"]:
                                continue
                            if leader_country.relations.get(n_tag, 0) >= 0:
                                neutrals.append(n_tag)
                        if neutrals:
                            target_sway = random.choice(neutrals)
                            rel_val = leader_country.relations.get(target_sway, 0)
                            chance_val = max(0, min(100, int(50 + rel_val * 0.5)))
                            leader_country.treasury -= 150
                            if random.randint(1, 100) <= chance_val:
                                war_info[side_key].add(target_sway)
                                leader_country.relations[target_sway] = min(100, rel_val + 15)
                                self.needs_map_update = True
                                if tag_a == self.player_tag or tag_b == self.player_tag:
                                    self.event_queue.append({
                                        "title": "KE THU LOI KEO DONG MINH!",
                                        "desc": f"Quoc gia {get_country_display_name(leader_tag, leader_tag)} da loi keo thanh cong {get_country_display_name(target_sway, target_sway)} tham chien chong lai ta!",
                                        "type": "simple",
                                        "effect_text": "Xac nhan"
                                    })
                            else:
                                leader_country.relations[target_sway] = max(-100, rel_val - 10)

            # Đấu trận theo cơ chế 3 Quân chủng Victoria 3 (Lục quân + Yểm trợ Hải quân & Không quân!)
            from engine.economy import compute_bloc_bonuses
            from engine.army_system import (
                calculate_formation_stats, ensure_army_composition,
                calculate_navy_stats, calculate_air_stats,
            )
            def get_modified_power(tag, countries, stance="advance", mobilized=False):
                c = countries.get(tag)
                if not c:
                    return 0.0, {"capture_speed": 1.0, "casualty_mult": 1.0, "kill_rate": 1.0, "mob_cost": 0}
                fstats = calculate_formation_stats(c, stance=stance, mobilized=mobilized)
                pwr = fstats["combat_power"] * compute_bloc_bonuses(c)["army_mult"]
                if hasattr(c, 'completed_projects') and "military_mobilization" in c.completed_projects:
                    pwr *= 1.20
                return max(1.0, pwr), fstats

            stance_a = war_info.get("stance_a", "advance")
            stance_b = war_info.get("stance_b", "advance")
            mob_a = war_info.get("mobilized_a", False)
            mob_b = war_info.get("mobilized_b", False)

            pwr_a_main, fstats_a = get_modified_power(tag_a, self.countries, stance_a, mob_a)
            pwr_b_main, fstats_b = get_modified_power(tag_b, self.countries, stance_b, mob_b)
            power_a = pwr_a_main + sum(get_modified_power(t, self.countries, "advance", False)[0] for t in war_info["allies_a"])
            power_b = pwr_b_main + sum(get_modified_power(t, self.countries, "advance", False)[0] for t in war_info["allies_b"])

            # Ưu thế Hải quân (Pháo kích bờ biển + Phong tỏa kinh tế địch) & Ưu thế Trên không!
            ns_a = calculate_navy_stats(c_a)
            ns_b = calculate_navy_stats(c_b)
            if ns_a["naval_power"] > ns_b["naval_power"] * 1.15 and ns_a["total_ships"] > 0:
                sea_adv = min(0.25, (ns_a["naval_power"] - ns_b["naval_power"]) / max(100.0, ns_a["naval_power"] + ns_b["naval_power"]) * 0.40)
                power_a *= (1.0 + sea_adv)
                blk_drain = min(90.0, ns_a["blockade_power"] * 2.5)
                c_b.treasury -= blk_drain
                war_info["war_support_b"] = max(-100.0, war_info["war_support_b"] - min(3.5, ns_a["blockade_power"] * 0.08))
            elif ns_b["naval_power"] > ns_a["naval_power"] * 1.15 and ns_b["total_ships"] > 0:
                sea_adv = min(0.25, (ns_b["naval_power"] - ns_a["naval_power"]) / max(100.0, ns_a["naval_power"] + ns_b["naval_power"]) * 0.40)
                power_b *= (1.0 + sea_adv)
                blk_drain = min(90.0, ns_b["blockade_power"] * 2.5)
                c_a.treasury -= blk_drain
                war_info["war_support_a"] = max(-100.0, war_info["war_support_a"] - min(3.5, ns_b["blockade_power"] * 0.08))

            as_a = calculate_air_stats(c_a)
            as_b = calculate_air_stats(c_b)
            if as_a["air_power"] > as_b["air_power"] * 1.15 and as_a["total_wings"] > 0:
                air_adv = min(0.30, (as_a["air_power"] - as_b["air_power"]) / max(80.0, as_a["air_power"] + as_b["air_power"]) * 0.45)
                power_a *= (1.0 + air_adv)
            elif as_b["air_power"] > as_a["air_power"] * 1.15 and as_b["total_wings"] > 0:
                air_adv = min(0.30, (as_b["air_power"] - as_a["air_power"]) / max(80.0, as_a["air_power"] + as_b["air_power"]) * 0.45)
                power_b *= (1.0 + air_adv)

            power_a = max(power_a, 1.0)
            power_b = max(power_b, 1.0)

            # Tỷ lệ thắng thực tế: chênh lệch quân số & hỏa lực lớn sẽ áp đảo tuyệt đối (500k áp đảo 2k ~99.9%)!
            pa_w = power_a ** 1.65
            pb_w = power_b ** 1.65
            chance_a = pa_w / max(1.0, pa_w + pb_w)
            winner_tag = tag_a if random.random() < chance_a else tag_b
            loser_tag = tag_b if winner_tag == tag_a else tag_a

            winner = self.countries[winner_tag]
            loser = self.countries[loser_tag]
            win_pwr = power_a if winner_tag == tag_a else power_b
            lose_pwr = power_b if winner_tag == tag_a else power_a

            # Thiệt hại quân số thực tế: Sát thương phe thua gây ra BỊ GIỚI HẠN bởi quy mô & hỏa lực phe thua!
            # (2k quân địch KHÔNG BAO GIỜ có thể giết 40k quân của đội quân 500k hiện đại!)
            win_stance = stance_a if winner_tag == tag_a else stance_b
            win_fs = fstats_a if winner_tag == tag_a else fstats_b
            lose_fs = fstats_b if winner_tag == tag_a else fstats_a

            pwr_ratio_lw = max(0.02, min(1.4, lose_pwr / max(1.0, win_pwr)))
            overwhelm_mult = min(3.4, max(1.0, (win_pwr / max(1.0, lose_pwr)) ** 0.45))

            max_enemy_can_inflict = loser.army_size * random.uniform(0.10, 0.26) * (0.40 + 0.60 * pwr_ratio_lw)
            raw_winner_c = min(winner.army_size * random.uniform(0.015, 0.045), max_enemy_can_inflict)
            winner_c = max(0, int(raw_winner_c * win_fs["casualty_mult"] * lose_fs["kill_rate"]))

            raw_loser_c = loser.army_size * random.uniform(0.10, 0.24) * overwhelm_mult
            loser_c = max(1, int(raw_loser_c * lose_fs["casualty_mult"] * win_fs["kill_rate"]))
            loser_c = min(loser.army_size, loser_c)

            winner.army_size = max(1000, winner.army_size - winner_c)
            loser.army_size = max(0, loser.army_size - loser_c)
            # Cập nhật Sĩ khí (Morale) sau giao tranh
            w_comp = ensure_army_composition(winner)
            l_comp = ensure_army_composition(loser)
            w_comp["morale"] = max(25.0, min(100.0, w_comp.get("morale", 100.0) - (2.0 if overwhelm_mult >= 2.0 else 5.0)))
            l_comp["morale"] = max(10.0, l_comp.get("morale", 100.0) - (16.0 * min(1.8, overwhelm_mult)))
            # Trừ chi phí tùy chọn Động viên (Mobilization Options) khi đang tác chiến
            c_a.treasury -= fstats_a.get("mob_cost", 0)
            c_b.treasury -= fstats_b.get("mob_cost", 0)

            if winner_tag == tag_a:
                war_info["dead_a"] += winner_c
                war_info["dead_b"] += loser_c
            else:
                war_info["dead_b"] += winner_c
                war_info["dead_a"] += loser_c

            # Tiến độ Mặt trận: quân áp đảo vượt trội tiến công nhanh hơn nhiều!
            base_step = random.uniform(16.0, 28.0) if win_stance in ("advance", "rapid_advance") else random.uniform(5.0, 12.0)
            adv_step = base_step * win_fs["capture_speed"] * min(2.2, max(1.0, (win_pwr / max(1.0, lose_pwr)) ** 0.22))
            newly_occupied_name = None
            if winner_tag == tag_a:
                war_info["front_progress"] = min(100.0, war_info["front_progress"] + adv_step)
                war_info["score"] = min(100.0, war_info["score"] + adv_step * 0.55)
                # Khi mặt trận tiến đủ 35% mỗi nấc -> chiếm 1 bang của đối phương!
                target_states = [s_name for s_name in getattr(c_b, "states", {}) if s_name not in war_info["occupied_by_a"]]
                if target_states and war_info["front_progress"] >= 35.0 and win_stance in ("advance", "rapid_advance"):
                    occ_st = target_states[0]
                    war_info["occupied_by_a"].append(occ_st)
                    war_info["front_progress"] = max(0.0, war_info["front_progress"] - 35.0)
                    newly_occupied_name = c_b.states[occ_st].display_name if occ_st in c_b.states else occ_st
            else:
                war_info["front_progress"] = max(-100.0, war_info["front_progress"] - adv_step)
                war_info["score"] = max(-100.0, war_info["score"] - adv_step * 0.55)
                target_states = [s_name for s_name in getattr(c_a, "states", {}) if s_name not in war_info["occupied_by_b"]]
                if target_states and war_info["front_progress"] <= -35.0 and win_stance in ("advance", "rapid_advance"):
                    occ_st = target_states[0]
                    war_info["occupied_by_b"].append(occ_st)
                    war_info["front_progress"] = min(0.0, war_info["front_progress"] + 35.0)
                    newly_occupied_name = c_a.states[occ_st].display_name if occ_st in c_a.states else occ_st

            # Cập nhật War Support (+100 -> -100 kiểu Victoria 3) + hiệu ứng Bao vây Kinh tế (Blockade)
            occ_ratio_b = len(war_info["occupied_by_a"]) / max(1, len(getattr(c_b, "states", {})))
            occ_ratio_a = len(war_info["occupied_by_b"]) / max(1, len(getattr(c_a, "states", {})))
            ws_drop_a = (4.0 if winner_tag == tag_a else 14.0) + occ_ratio_a * 22.0 + (7.0 if stance_b == "blockade" else 0.0)
            ws_drop_b = (4.0 if winner_tag == tag_b else 14.0) + occ_ratio_b * 22.0 + (7.0 if stance_a == "blockade" else 0.0)
            if stance_a == "blockade":
                c_b.treasury -= 75
            if stance_b == "blockade":
                c_a.treasury -= 75
            war_info["war_support_a"] = max(-100.0, war_info["war_support_a"] - ws_drop_a)
            war_info["war_support_b"] = max(-100.0, war_info["war_support_b"] - ws_drop_b)

            # Chi phí duy trì Tổng động viên
            if mob_a:
                c_a.treasury = max(0, c_a.treasury - 40)
            if mob_b:
                c_b.treasury = max(0, c_b.treasury - 40)

            war_info["battles_count"] += 1
            score_change = int(round(adv_step * 0.55))

            # Đặt tên trận đánh theo tên bang thực tế của 2 nước tham chiến!
            local_places = []
            for st_obj in list(getattr(c_b, "states", {}).values()) + list(getattr(c_a, "states", {}).values()):
                dn = st_obj.display_name if not callable(getattr(st_obj, "display_name", None)) else st_obj.display_name()
                if dn:
                    local_places.append(dn)
            if newly_occupied_name:
                battle_name = f"Chiến tuyến {newly_occupied_name}"
            elif local_places:
                battle_name = f"Trận {random.choice(local_places)}"
            else:
                battle_name = f"Mặt trận {get_country_display_name(loser_tag, loser_tag)}"
            war_info["battles"].append({
                "name": battle_name,
                "winner": winner_tag,
                "winner_c": winner_c,
                "loser": loser_tag,
                "loser_c": loser_c,
                "score_change": score_change,
                "new_score": war_info["score"],
                "occupied": newly_occupied_name,
            })

            # Đầu hàng khi War Support chạm -100, Score chạm 100, hoặc hết quân
            b_surrenders = (war_info["war_support_b"] <= -100.0 or war_info["score"] >= 100.0 or c_b.army_size <= 0)
            a_surrenders = (war_info["war_support_a"] <= -100.0 or war_info["score"] <= -100.0 or c_a.army_size <= 0)
            war_is_over = b_surrenders or a_surrenders

            # Chỉ gửi popup ngắn gọn khi chiếm được bang mới (đỡ spam popup mỗi tháng như bản cũ!)
            is_player_involved = (tag_a == self.player_tag or tag_b == self.player_tag)
            if is_player_involved and not war_is_over and newly_occupied_name:
                player_won = (winner_tag == self.player_tag)
                title = f"CHIẾM ĐÓNG BANG {newly_occupied_name.upper()}!" if player_won else f"MẤT BANG {newly_occupied_name.upper()}!"
                desc = (
                    f"{'Quân đội ta đã đột phá chiến tuyến và chiếm giữ' if player_won else 'Quân địch đã chọc thủng phòng tuyến và chiếm'} bang {newly_occupied_name}!\n"
                    f"Thương vong trận đánh: Ta {winner_c if player_won else loser_c:,} | Địch {loser_c if player_won else winner_c:,}.\n"
                    f"Mở bảng Chiến tranh để xem War Support và đàm phán Hòa ước nhận đất!"
                )
                self.event_queue.append({
                    "title": title,
                    "desc": desc,
                    "type": "simple",
                    "effect_text": "Tiếp tục chiến dịch"
                })

            if war_is_over:
                victor_tag = tag_a if b_surrenders else tag_b
                defeated_tag = tag_b if b_surrenders else tag_a
                self.resolve_war_peace(victor_tag, defeated_tag, pair)

        # Bước 3: Di chuyển quân đoàn thực tế trên bản đồ & Giao tranh chiến thuật HOI4/AoH3
        from engine.armies_map import ensure_state_graph_and_centers, resolve_map_battles_and_movement_tick
        ensure_state_graph_and_centers(self)
        resolve_map_battles_and_movement_tick(self)

    def resolve_war_peace(self, victor_tag, defeated_tag, pair):
        import random
        from engine.country_names import get_country_display_name

        c_vic = self.countries[victor_tag]
        c_def = self.countries[defeated_tag]
        war_info = self.active_wars.get(pair, {})
        occ_states = list(war_info.get("occupied_by_a", []) if pair[0] == victor_tag else war_info.get("occupied_by_b", []))

        if victor_tag == self.player_tag:
            # Người chơi thắng toàn diện -> Mở Hội nghị Hòa ước đa lựa chọn với tối đa 100 Điểm Chiến tranh!
            init_terms = set()
            if victor_tag in getattr(c_def, "subjects", set()):
                init_terms.add("grant_independence")
            self.pending_peace_conference = {
                "victor_tag": victor_tag,
                "target_tag": defeated_tag,
                "war_score": 100,
                "occupied_states": occ_states,
                "pair": pair,
                "forced": True,
                "selected_states": set(occ_states),
                "selected_terms": init_terms,
            }
            return

        # Tắt tình trạng chiến tranh cho trường hợp AI thắng & xử lý xả/reset Tai tiếng sau chiến tranh
        c_vic.at_war_with.discard(defeated_tag)
        c_def.at_war_with.discard(victor_tag)
        ended_war_info = self.active_wars.pop(pair, war_info)
        from engine.infamy import handle_post_war_infamy_reset
        handle_post_war_infamy_reset(self, victor_tag=victor_tag, loser_tag=defeated_tag, war_info=ended_war_info)
        self.needs_map_update = True

        if defeated_tag == self.player_tag:
            # Người chơi bại trận -> AI áp đặt điều khoản
            roll = random.random()
            if roll < 0.25:
                action_type = "annex"
                term_desc = "Sáp nhập toàn bộ lãnh thổ của ta. Trò chơi kết thúc!"
            elif roll < 0.65:
                action_type = "vassal"
                term_desc = f"Ép buộc ta trở thành chư hầu của họ."
            else:
                action_type = "reparations"
                term_desc = f"Buộc ta bồi thường chiến phí lớn (50% ngân khố)."

            opt = {
                "action_type": action_type,
                "victor_tag": victor_tag,
                "target_tag": defeated_tag
            }
            execute_custom_peace_action(self, opt)

            desc = f"Quân đội ta đã hoàn toàn bại trận trước {get_country_display_name(victor_tag)}.\n\nHọ đã áp đặt các điều khoản hòa bình bắt buộc:\n- {term_desc}"
            if action_type == "annex":
                desc += "\n\nBạn đã bị mất hết đất đai! Hãy nhấn Xác nhận để thoát ra sảnh chính."

            self.event_queue.append({
                "title": "THẤT BẠI HOÀN TOÀN!",
                "desc": desc,
                "type": "simple",
                "effect_text": "Xác nhận",
                "is_game_over": (action_type == "annex")
            })
        else:
            # AI đấu với AI -> Tự động giải quyết ngẫu nhiên
            roll = random.random()
            if roll < 0.35:
                action_type = "vassal"
            elif roll < 0.65:
                action_type = "reparations"
            else:
                action_type = "annex"

            opt = {
                "action_type": action_type,
                "victor_tag": victor_tag,
                "target_tag": defeated_tag
            }
            execute_custom_peace_action(self, opt)
            print(f"AI resolved war: {victor_tag} defeated {defeated_tag} via {action_type}")

    def __repr__(self):
        return f"<GameState {self.current_date} player={self.player_tag}>"


def transfer_owner_provinces_in_state(game_state, state, from_tag, to_tag):
    """CHỈ chuyển giao các tỉnh trong `state` thực sự thuộc `from_tag` sang `to_tag`!
    Tránh tuyệt đối lỗi Mỹ sáp nhập Texas lại nuốt luôn tỉnh của Mexico hay đất chưa khai phá nằm chung bang!
    Đồng thời ghi nhận các tỉnh thay đổi vào `game_state.dirty_provinces` để vá bản đồ cục bộ siêu nhanh!
    """
    moved = 0
    dirty_provs = getattr(game_state, "dirty_provinces", None)
    if not isinstance(dirty_provs, set):
        dirty_provs = set()
        game_state.dirty_provinces = dirty_provs
    dirty_tags = getattr(game_state, "dirty_tags", None)
    if not isinstance(dirty_tags, set):
        dirty_tags = set()
        game_state.dirty_tags = dirty_tags
    for p in getattr(state, "provinces", []):
        if getattr(p, "owner", None) == from_tag:
            p.owner = to_tag
            moved += 1
            if getattr(p, "color", None):
                dirty_provs.add(p.color)
    if moved == 0:
        return 0
    if from_tag:
        dirty_tags.add(from_tag)
    if to_tag:
        dirty_tags.add(to_tag)

    # Cập nhật lại state.owner theo nước giữ nhiều tỉnh nhất trong bang (ưu tiên nước có chủ quyền)
    counts = {}
    for p in state.provinces:
        o = getattr(p, "owner", None)
        if o and o not in ("SEA", "LAKE", "Không có / Đất trống"):
            counts[o] = counts.get(o, 0) + 1
    if counts:
        state.owner = max(counts.items(), key=lambda x: x[1])[0]
    else:
        state.owner = to_tag

    c_from = game_state.countries.get(from_tag)
    c_to = game_state.countries.get(to_tag)
    if c_to is not None:
        c_to.states[state.name] = state
    if c_from is not None:
        still_in_st = any(getattr(p, "owner", None) == from_tag for p in state.provinces)
        if not still_in_st:
            c_from.states.pop(state.name, None)
    for b in getattr(state, "buildings", []):
        if b.owner_tag == from_tag or state.owner == to_tag:
            b.owner_tag = state.owner
    return moved


def get_country_owned_states(game_state, tag):
    """Trả về tất cả các bang mà `tag` thực sự sở hữu ít nhất 1 tỉnh (hỗ trợ cả bang bị chia như Texas!)."""
    res = []
    for st in game_state.states.values():
        if any(getattr(p, "owner", None) == tag for p in getattr(st, "provinces", [])):
            res.append(st)
    return res


def grant_independence(game_state, overlord_tag, subject_tag, keep_ally=False):
    """Trao trả độc lập chính thức cho một Chư hầu (gỡ khỏi subjects/power_bloc, gỡ cờ Canton & cập nhật biên giới đậm)."""
    c_ov = game_state.countries.get(overlord_tag)
    c_sub = game_state.countries.get(subject_tag)
    if not c_ov or not c_sub:
        return False, "Không tìm thấy quốc gia!"
    if subject_tag not in getattr(c_ov, "subjects", set()):
        return False, "Quốc gia này không phải chư hầu của mẫu quốc này!"

    c_ov.subjects.discard(subject_tag)
    if hasattr(c_ov, "power_bloc"):
        c_ov.power_bloc.discard(subject_tag)
    if keep_ally:
        c_ov.allies.add(subject_tag)
        c_sub.allies.add(overlord_tag)
    else:
        c_ov.allies.discard(subject_tag)
        c_sub.allies.discard(overlord_tag)

    import sys
    _ui_mod = sys.modules.get("game_ui")
    if _ui_mod and hasattr(_ui_mod, "invalidate_flag_caches"):
        _ui_mod.invalidate_flag_caches()
    game_state.needs_map_update = True
    game_state.full_map_rebuild = True
    return True, "Đã chính thức giành Độc lập!"


def annex_vassal(game_state, overlord_tag, vassal_tag):
    """Kêu gọi / Sáp nhập Chư hầu vào lãnh thổ mẫu quốc — CHỈ chuyển đúng các tỉnh của chư hầu!"""
    c_ov = game_state.countries.get(overlord_tag)
    c_vs = game_state.countries.get(vassal_tag)
    if not c_ov or not c_vs or vassal_tag not in getattr(c_ov, "subjects", set()):
        return False, "Quốc gia này không phải chư hầu của bạn!"

    v_states = get_country_owned_states(game_state, vassal_tag)
    moved_states = 0
    for st in v_states:
        if transfer_owner_provinces_in_state(game_state, st, vassal_tag, overlord_tag) > 0:
            moved_states += 1

    c_ov.treasury += max(0, int(c_vs.treasury))
    c_ov.army_size += int(c_vs.army_size * 0.6)
    c_ov.prestige += 15
    from engine.infamy import add_infamy
    add_infamy(c_ov, 10.0, f"Sáp nhập chư hầu ({moved_states} bang)", game_state)
    c_ov.population = sum(s.population for s in game_state.states.values() if s.owner == overlord_tag)
    c_ov.gdp += round(c_vs.gdp * 0.8, 1)

    release_subjects_on_subjugation(game_state, vassal_tag)
    from engine.releasables import archive_annexed_country
    archive_annexed_country(game_state, c_vs, state_names=[s.name for s in v_states])
    game_state.countries.pop(vassal_tag, None)
    game_state.countries_data.pop(vassal_tag, None)
    for c in game_state.countries.values():
        c.at_war_with.discard(vassal_tag)
        c.relations.pop(vassal_tag, None)
        c.allies.discard(vassal_tag)
        c.subjects.discard(vassal_tag)
        if hasattr(c, "power_bloc"):
            c.power_bloc.discard(vassal_tag)

    import sys
    _ui = sys.modules.get("game_ui")
    if _ui and hasattr(_ui, "invalidate_flag_caches"):
        _ui.invalidate_flag_caches()
    game_state.needs_map_update = True
    return True, f"Đã sáp nhập chư hầu ({moved_states} bang, +£{max(0, int(c_vs.treasury))})!"


def release_puppet_from_state(game_state, overlord_tag, state, custom_name, flag_tag=None, revive_tag=None, release_all_homeland=False):
    """Thiết lập / Khôi phục Quốc gia Chư hầu từ vùng đất sở hữu:
    - Nếu truyền `revive_tag` (vd CIR, UBD, CHC, POL, SCO, CAN, JAB... từ danh mục quốc gia gốc chưa có trên bản đồ):
      khôi phục ĐÚNG TAG, ĐÚNG MÀU BẢN ĐỒ GỐC, ĐÚNG CỜ THẬT và hỗ trợ giao toàn bộ vùng lịch sử (`release_all_homeland=True`)!
    - Nếu không truyền `revive_tag`: tạo chư hầu tùy chỉnh mới (P01, P02...).
    """
    import random
    from models.country import Country
    from engine.releasables import get_dormant_country_info

    c_ov = game_state.countries.get(overlord_tag)
    if not c_ov or state is None:
        return False, "Không hợp lệ!"

    my_states = get_country_owned_states(game_state, overlord_tag)
    if len(my_states) <= 1:
        return False, "Bạn cần giữ lại ít nhất 1 bang chính quốc!"

    rev_tag = str(revive_tag or "").strip().upper()
    dorm_info = get_dormant_country_info(rev_tag, game_state) if rev_tag else None
    if rev_tag and rev_tag not in game_state.countries and dorm_info is not None:
        new_tag = rev_tag
        new_col = tuple(int(v) for v in dorm_info.get("color", (128, 128, 128))[:3])
        if not custom_name:
            custom_name = dorm_info.get("name", rev_tag)
        if not flag_tag:
            flag_tag = dorm_info.get("flag_tag") or rev_tag
    else:
        # Tạo TAG duy nhất (P01, P02, ...)
        idx = 1
        while f"P{idx:02d}" in game_state.countries or f"P{idx:02d}" in game_state.countries_data:
            idx += 1
        new_tag = f"P{idx:02d}"
        ov_col = game_state.countries_data.get(overlord_tag, [120, 120, 120])
        rng = random.Random(hash(str(custom_name) + new_tag) & 0xFFFFFFFF)
        new_col = (
            max(45, min(225, (int(ov_col[0]) + rng.randint(35, 95)) % 220 + 25)),
            max(45, min(225, (int(ov_col[1]) + rng.randint(35, 95)) % 220 + 25)),
            max(45, min(225, (int(ov_col[2]) + rng.randint(35, 95)) % 220 + 25)),
        )

    ctype_new = dorm_info.get("country_type", "colonial") if dorm_info else "colonial"
    if ctype_new == "decentralized":
        ctype_new = "unrecognized"

    puppet = Country(new_tag, new_col, ctype_new)
    puppet.government = c_ov.government
    puppet.wiki_name = custom_name
    puppet.custom_display_name = custom_name
    puppet.country_tier = "Principality"
    puppet.treasury = 250.0
    puppet.army_size = 5000
    puppet.prestige = 15.0
    puppet.literacy = max(0.15, c_ov.literacy * 0.85)
    puppet.active_laws = dict(getattr(c_ov, "active_laws", {}))

    game_state.countries[new_tag] = puppet
    game_state.countries_data[new_tag] = list(new_col)

    import engine.country_names as cn_mod
    if hasattr(cn_mod, "COUNTRY_NAMES"):
        cn_mod.COUNTRY_NAMES[new_tag] = custom_name
    if not hasattr(cn_mod, "_CUSTOM_NAMES"):
        cn_mod._CUSTOM_NAMES = {}
    cn_mod._CUSTOM_NAMES[new_tag] = custom_name

    # Xác định các bang cần chuyển giao (1 bang đang chọn HOẶC toàn bộ bang lịch sử của quốc gia này mà bạn đang giữ!)
    states_to_give = [state]
    if release_all_homeland and dorm_info:
        hl_names = set(dorm_info.get("homeland_states", set()))
        for st_m in my_states:
            if st_m.name != state.name and st_m.name in hl_names:
                if len(my_states) - len(states_to_give) > 1:
                    states_to_give.append(st_m)

    moved_total = 0
    released_state_cnt = 0
    for st_g in states_to_give:
        mv = transfer_owner_provinces_in_state(game_state, st_g, overlord_tag, new_tag)
        if mv > 0:
            moved_total += mv
            released_state_cnt += 1
            if not hasattr(st_g, "core_owners") or not isinstance(st_g.core_owners, set):
                st_g.core_owners = set()
            st_g.core_owners.add(new_tag)

    if moved_total == 0:
        game_state.countries.pop(new_tag, None)
        game_state.countries_data.pop(new_tag, None)
        return False, "Không có tỉnh nào thuộc chủ quyền của bạn trong bang này!"

    puppet.population = max(0.2, round(sum(getattr(s, "population", 0.3) for s in states_to_give), 2))
    puppet.gdp = max(10.0, round(sum(max(8.0, getattr(s, "gdp", 12.0)) for s in states_to_give), 1))
    # Gỡ khỏi dormant vì đã hồi sinh trên bản đồ
    if hasattr(game_state, "dormant_countries"):
        game_state.dormant_countries.pop(new_tag, None)

    # Gắn làm Chư hầu + Đồng minh + Thành viên Khối Liên minh!
    c_ov.subjects.add(new_tag)
    c_ov.allies.add(new_tag)
    puppet.allies.add(overlord_tag)
    if not hasattr(c_ov, "power_bloc"):
        c_ov.power_bloc = set()
    c_ov.power_bloc.add(new_tag)
    c_ov.relations[new_tag] = 75
    puppet.relations[overlord_tag] = 75
    c_ov.prestige += 12

    # Nạp & khóa vĩnh viễn cờ thật theo Mã cờ / Tag khôi phục / Tên (get_flag tự gắn Canton Mẫu quốc!)
    from engine.formables import resolve_flag_tag_from_text, suggest_puppet_flag_and_name, load_flag_surface_by_tag
    chosen_ftag = (flag_tag or "").strip().upper()
    if not chosen_ftag:
        chosen_ftag = resolve_flag_tag_from_text(custom_name) or ""
    if not chosen_ftag:
        chosen_ftag, _ = suggest_puppet_flag_and_name(state, game_state)
    puppet.flag_source_tag = chosen_ftag or new_tag

    import sys
    _ui = sys.modules.get("game_ui")
    if _ui and hasattr(_ui, "_flags"):
        fl_surf, _ = load_flag_surface_by_tag(puppet.flag_source_tag, fallback_color=new_col)
        _ui._flags[new_tag] = {"default": fl_surf}
        if hasattr(_ui, "invalidate_flag_caches"):
            _ui.invalidate_flag_caches()

    game_state.needs_map_update = True
    return True, f"Đã thành lập chư hầu '{custom_name}' [{new_tag}] ({released_state_cnt} bang, {moved_total} tỉnh)!"


def execute_custom_peace_action(game_state, opt):
    action_type = opt.get("action_type")
    victor_tag = opt.get("victor_tag")
    defeated_tag = opt.get("target_tag")

    c_vic = game_state.countries.get(victor_tag)
    c_def = game_state.countries.get(defeated_tag)
    if not c_vic or not c_def:
        return

    if action_type == "conquer_occupied":
        occ_names = opt.get("occupied_states") or []
        states_to_take = [
            game_state.states[sn] for sn in occ_names
            if sn in game_state.states and any(getattr(p, "owner", None) == defeated_tag for p in game_state.states[sn].provinces)
        ]
        if not states_to_take:
            enemy_states = get_country_owned_states(game_state, defeated_tag)
            if enemy_states:
                states_to_take = [enemy_states[0]]
        for st in states_to_take:
            transfer_owner_provinces_in_state(game_state, st, defeated_tag, victor_tag)

        rep_gold = max(50, int(max(0, c_def.treasury) * 0.25))
        c_vic.treasury += rep_gold
        c_def.treasury = max(0, c_def.treasury - rep_gold)
        c_vic.prestige += 15 + 5 * len(states_to_take)

        # End war cleanly
        c_vic.at_war_with.discard(defeated_tag)
        c_def.at_war_with.discard(victor_tag)
        pair = tuple(sorted((victor_tag, defeated_tag)))
        game_state.active_wars.pop(pair, None)

        if len(get_country_owned_states(game_state, defeated_tag)) == 0:
            if defeated_tag in game_state.countries:
                del game_state.countries[defeated_tag]
            if defeated_tag in game_state.countries_data:
                del game_state.countries_data[defeated_tag]
            for c in game_state.countries.values():
                c.at_war_with.discard(defeated_tag)
                c.relations.pop(defeated_tag, None)
                c.allies.discard(defeated_tag)

        game_state.needs_map_update = True
        return

    if action_type == "annex":
        all_states = get_country_owned_states(game_state, defeated_tag)
        if not all_states:
            return

        if len(all_states) <= 3:
            states_to_annex = all_states
        else:
            bordering_states = []
            for state in all_states:
                is_bordering = False
                for prov in state.provinces:
                    for neighbor_id in getattr(prov, "neighbors", []):
                        neighbor_prov = game_state.provinces.get(neighbor_id)
                        if neighbor_prov and neighbor_prov.owner == victor_tag:
                            is_bordering = True
                            break
                    if is_bordering:
                        break
                if is_bordering:
                    bordering_states.append(state)

            annex_limit = max(3, len(all_states) // 2)
            
            # Milestone: if they are left with <= 3 states, we annex them completely!
            if len(all_states) - annex_limit <= 3:
                states_to_annex = all_states
            else:
                if bordering_states:
                    bordering_scores = []
                    for state in bordering_states:
                        border_count = 0
                        for prov in state.provinces:
                            for neighbor_id in getattr(prov, "neighbors", []):
                                neighbor_prov = game_state.provinces.get(neighbor_id)
                                if neighbor_prov and neighbor_prov.owner == victor_tag:
                                    border_count += 1
                        bordering_scores.append((border_count, state))
                    bordering_scores.sort(key=lambda x: x[0], reverse=True)
                    states_to_annex = [item[1] for item in bordering_scores[:annex_limit]]
                    if len(states_to_annex) < annex_limit:
                        needed = annex_limit - len(states_to_annex)
                        extra_states = [s for s in all_states if s not in states_to_annex]
                        states_to_annex.extend(extra_states[:needed])
                else:
                    states_to_annex = all_states[:annex_limit]

        # 1-3. CHỈ chuyển giao các tỉnh thực sự thuộc `defeated_tag` (không nuốt đất của nước khác nằm chung bang!)
        for state in states_to_annex:
            transfer_owner_provinces_in_state(game_state, state, defeated_tag, victor_tag)

        # 4. Kiểm tra xem có bị sát nhập hoàn toàn hay không
        fully_annexed = (len(get_country_owned_states(game_state, defeated_tag)) == 0)
        
        if fully_annexed:
            from engine.releasables import archive_annexed_country
            archive_annexed_country(game_state, c_def, state_names=[s.name for s in states_to_annex])
            c_vic.treasury += max(0, c_def.treasury)
            c_vic.prestige += 50
            
            if defeated_tag in game_state.countries:
                del game_state.countries[defeated_tag]
            if defeated_tag in game_state.countries_data:
                del game_state.countries_data[defeated_tag]

            # Dọn dẹp quan hệ
            for c in game_state.countries.values():
                c.at_war_with.discard(defeated_tag)
                c.relations.pop(defeated_tag, None)
                c.allies.discard(defeated_tag)
                c.subjects.discard(defeated_tag)
                
            print(f"Executed Full Annexation: {defeated_tag} is completely annexed by {victor_tag}")
        else:
            # Cắt đất (sát nhập một phần)
            stolen_treasury = int(max(0, c_def.treasury) * (len(states_to_annex) / (len(states_to_annex) + len(c_def.states))))
            c_def.treasury -= stolen_treasury
            c_vic.treasury += stolen_treasury
            c_vic.prestige += 20
            
            # Cập nhật dân số và gdp của các country
            c_vic.population = sum(s.population for s in c_vic.states.values())
            c_vic.gdp = sum(s.gdp for s in c_vic.states.values())
            c_def.population = sum(s.population for s in c_def.states.values())
            c_def.gdp = sum(s.gdp for s in c_def.states.values())
            
            # Hòa giải
            c_vic.at_war_with.discard(defeated_tag)
            c_def.at_war_with.discard(victor_tag)
            c_vic.relations[defeated_tag] = -50
            c_def.relations[victor_tag] = -50
            
            print(f"Executed Partial Annexation: {victor_tag} annexed {len(states_to_annex)} states from {defeated_tag}")

        game_state.needs_map_update = True

    elif action_type == "vassal":
        _, freed_subs = make_vassal(game_state, victor_tag, defeated_tag, rel_boost=20)
        c_vic.prestige += 30
        print(f"Executed Vassalization: {defeated_tag} became subject & ally of {victor_tag} (freed: {freed_subs})")

    elif action_type == "reparations":
        amount = int(max(0, c_def.treasury) * 0.5)
        c_def.treasury -= amount
        c_vic.treasury += amount
        c_vic.prestige += 20
        c_vic.relations[defeated_tag] = -10
        c_def.relations[victor_tag] = -10
        print(f"Executed Reparations: {victor_tag} took {amount}L from {defeated_tag}")


def release_subjects_on_subjugation(game_state, target_tag):
    """Giải phóng toàn bộ chư hầu của `target_tag` thành quốc gia độc lập khi `target_tag` bị ép làm chư hầu hoặc bị sáp nhập.
    Ví dụ: Khi Hà Lan (NET) trở thành chư hầu, Đông Ấn Hà Lan (DEI) tự động độc lập thay vì vẫn làm chư hầu bậc 2!
    """
    from engine.country_names import get_country_display_name
    c_target = game_state.countries.get(target_tag)
    if not c_target:
        return []
    old_subjects = list(getattr(c_target, "subjects", set()) or set())
    freed_names = []
    for sub_tag in old_subjects:
        if sub_tag not in game_state.countries:
            c_target.subjects.discard(sub_tag)
            continue
        ok, _ = grant_independence(game_state, target_tag, sub_tag, keep_ally=False)
        if ok:
            freed_names.append(get_country_display_name(sub_tag, sub_tag))
    return freed_names


def make_vassal(game_state, overlord_tag, target_tag, rel_boost=20):
    """Đặt `target_tag` làm chư hầu của `overlord_tag` & tự động trao trả độc lập cho mọi chư hầu cũ của `target_tag`."""
    c_ov = game_state.countries.get(overlord_tag)
    c_tg = game_state.countries.get(target_tag)
    if not c_ov or not c_tg or overlord_tag == target_tag:
        return False, []

    # 1. Gỡ khỏi mẫu quốc cũ nếu có
    for other_t, other_c in game_state.countries.items():
        if other_t != overlord_tag and target_tag in getattr(other_c, "subjects", set()):
            other_c.subjects.discard(target_tag)
            if hasattr(other_c, "power_bloc"):
                other_c.power_bloc.discard(target_tag)

    # 2. Giải phóng toàn bộ thuộc địa / chư hầu của mục tiêu (vd Hà Lan -> Dutch East Indies độc lập!)
    freed_names = release_subjects_on_subjugation(game_state, target_tag)

    # 3. Thiết lập quan hệ chư hầu & đồng minh mới
    c_ov.subjects.add(target_tag)
    c_ov.allies.add(target_tag)
    c_tg.allies.add(overlord_tag)
    if not hasattr(c_ov, "power_bloc") or not isinstance(c_ov.power_bloc, set):
        c_ov.power_bloc = set()
    c_ov.power_bloc.add(target_tag)
    if rel_boost:
        cur_r = int(c_ov.relations.get(target_tag, 0))
        new_r = min(100, cur_r + rel_boost)
        c_ov.relations[target_tag] = new_r
        c_tg.relations[overlord_tag] = new_r

    import sys
    _ui_mod = sys.modules.get("game_ui")
    if _ui_mod and hasattr(_ui_mod, "invalidate_flag_caches"):
        _ui_mod.invalidate_flag_caches()
    game_state.needs_map_update = True
    return True, freed_names


def compute_peace_conference_budget_and_costs(c_vic, c_def, enemy_states, occ_set, base_war_score):
    """Tính ngân sách Điểm Hòa ước & giá từng bang động theo Quy mô Đế quốc địch + Uy tín + Công nghệ.
    Giúp các đại cường uy tín cao khi thắng cường quốc lớn (như Nga 60+ bang) có thể chiếm 12-25+ bang hợp lý thay vì chỉ 3 bang!
    """
    n_states = max(1, len(enemy_states))
    prestige = float(getattr(c_vic, "prestige", 0.0))
    techs = set(getattr(c_vic, "technologies", []) or [])

    # 1. Thưởng điểm Hòa ước theo Uy tín (tối đa +60đ) & Công nghệ Dân tộc/Đế quốc (+25đ)
    prestige_bonus = int(min(60, max(0, (prestige - 30.0) * 0.22)))
    tech_bonus = (15 if "nationalism" in techs else 0) + (15 if "pan_nationalism" in techs else 0)
    # Nếu chiếm đóng nhiều bang thực địa -> cộng thêm điểm chiếm đóng
    occ_bonus = min(30, len(occ_set) * 3)
    max_pts = int(max(15, base_war_score) + prestige_bonus + tech_bonus + occ_bonus)

    # 2. Giá cơ sở mỗi bang giảm theo quy mô đế quốc địch (Nga 61 bang -> ~6-7đ; nước 5 bang -> ~24đ)
    base_unocc = max(6.0, min(28.0, 118.0 / (max(3.0, float(n_states)) ** 0.72)))
    # Giảm giá theo Uy tín cao (tối đa -30%) và Chủ nghĩa Dân tộc (-15%)
    prestige_disc = min(0.30, max(0.0, (prestige - 50.0) / 1000.0))
    tech_disc = 0.15 if ("nationalism" in techs or "pan_nationalism" in techs) else 0.0
    cost_mult = max(0.55, 1.0 - prestige_disc - tech_disc)

    unocc_cost = max(4, int(round(base_unocc * cost_mult)))
    occ_cost = max(3, int(round(unocc_cost * 0.52)))

    def state_cost_fn(st_name):
        return occ_cost if st_name in occ_set else unocc_cost

    return {
        "max_pts": max_pts,
        "base_ws": int(base_war_score),
        "prestige_bonus": prestige_bonus,
        "tech_bonus": tech_bonus,
        "occ_bonus": occ_bonus,
        "occ_cost": occ_cost,
        "unocc_cost": unocc_cost,
        "state_cost_fn": state_cost_fn,
    }


def execute_peace_conference(game_state, victor_tag, target_tag, selected_states, selected_terms, pair=None):
    """Thực thi Hội nghị Hòa ước đa điều khoản bằng Điểm Chiến tranh (Warscore)."""
    from engine.country_names import get_country_display_name

    c_vic = game_state.countries.get(victor_tag)
    c_def = game_state.countries.get(target_tag)
    if not c_vic or not c_def:
        return []

    summary = []
    # Kết thúc chiến tranh trước & xả/reset Tai tiếng nếu đây là Chiến tranh Trừng phạt / Pariah (>=100)!
    c_vic.at_war_with.discard(target_tag)
    c_def.at_war_with.discard(victor_tag)
    if pair is None:
        pair = tuple(sorted((victor_tag, target_tag)))
    ended_war_info = game_state.active_wars.pop(pair, None)
    is_wp = (not selected_states and not selected_terms)
    from engine.infamy import handle_post_war_infamy_reset
    handle_post_war_infamy_reset(
        game_state,
        victor_tag=victor_tag,
        loser_tag=target_tag,
        is_white_peace=is_wp,
        war_info=ended_war_info,
    )

    enemy_states_all = get_country_owned_states(game_state, target_tag)
    full_annex = "full_annex" in selected_terms

    # Ràng buộc chống sáp nhập toàn bộ phi thực tế khi Uy tín quá thấp (trừ nước nhỏ <= 2 bang)
    if full_annex and len(enemy_states_all) > 2 and c_vic.prestige < 40:
        full_annex = False
        summary.append("Không đủ Uy tín (>=40) để Sáp nhập hoàn toàn quốc gia lớn")

    if full_annex:
        states_to_take = list(enemy_states_all)
    else:
        states_to_take = [
            game_state.states[sn] for sn in selected_states
            if sn in game_state.states and any(getattr(p, "owner", None) == target_tag for p in game_state.states[sn].provinces)
        ]

    # 1. CHỈ chuyển giao các tỉnh thực sự thuộc `target_tag` trong các bang được chọn (KHÔNG nuốt đất nước thứ 3 / đất hoang!)
    from engine.infamy import add_infamy
    t_disp_inf = get_country_display_name(target_tag, target_tag)
    if states_to_take:
        taken_cnt = 0
        for st in states_to_take:
            if transfer_owner_provinces_in_state(game_state, st, target_tag, victor_tag) > 0:
                taken_cnt += 1
        if taken_cnt > 0:
            summary.append(f"Sáp nhập {taken_cnt} vùng lãnh thổ")
            c_vic.prestige += 8 + 4 * taken_cnt
            inf_gain = min(45.0, 35.0 if full_annex else taken_cnt * 12.0)
            add_infamy(c_vic, inf_gain, f"Sáp nhập {taken_cnt} bang từ {t_disp_inf}", game_state)
            summary.append(f"Tai tiếng +{inf_gain:.0f}")

    # Kiểm tra nước bại trận có còn tỉnh nào trên bản đồ không
    fully_gone = (len(get_country_owned_states(game_state, target_tag)) == 0)
    if fully_gone:
        freed_on_annex = release_subjects_on_subjugation(game_state, target_tag)
        from engine.releasables import archive_annexed_country
        archive_annexed_country(game_state, c_def, state_names=[s.name for s in states_to_take])
        c_vic.treasury += max(0, int(c_def.treasury))
        c_vic.prestige += 25
        game_state.countries.pop(target_tag, None)
        game_state.countries_data.pop(target_tag, None)
        for c in game_state.countries.values():
            c.at_war_with.discard(target_tag)
            c.relations.pop(target_tag, None)
            c.allies.discard(target_tag)
            c.subjects.discard(target_tag)
            if hasattr(c, "power_bloc"):
                c.power_bloc.discard(target_tag)
        summary.append(f"Sáp nhập hoàn toàn {get_country_display_name(target_tag, target_tag)}")
        if freed_on_annex:
            summary.append(f"Các thuộc địa cũ tự động độc lập: {', '.join(freed_on_annex[:4])}")
    else:
        # 2. Bồi thường chiến phí
        if "reparations" in selected_terms:
            amt = max(80, int(max(0, c_def.treasury) * 0.5))
            c_def.treasury = max(0, c_def.treasury - amt)
            c_vic.treasury += amt
            c_vic.prestige += 12
            summary.append(f"Bồi thường +£{amt:,}")

        # 2.5. Giành Độc lập (khi Chư hầu thắng Mẫu quốc trong Chiến tranh Độc lập!)
        if "grant_independence" in selected_terms and victor_tag in getattr(c_def, "subjects", set()):
            grant_independence(game_state, target_tag, victor_tag, keep_ally=False)
            c_vic.prestige += 25
            summary.append(f"Giành Độc lập hoàn toàn khỏi {t_disp_inf} (+25 Uy tín)")

        # 3. Ép làm Chư hầu (tự động vào cả Liên minh & Khối của ta + GIẢI PHÓNG mọi chư hầu cũ của địch như DEI!)
        if "vassal" in selected_terms:
            _, freed_subs = make_vassal(game_state, victor_tag, target_tag, rel_boost=25)
            c_vic.prestige += 22
            add_infamy(c_vic, 15.0, f"Ép {t_disp_inf} làm Chư hầu", game_state)
            summary.append("Trở thành Chư hầu & Thành viên Liên minh")
            if freed_subs:
                summary.append(f"Thuộc địa cũ tự động độc lập: {', '.join(freed_subs[:4])}")

        # 4. Giải giáp quân đội
        if "disarm" in selected_terms:
            cut = int(c_def.army_size * 0.60)
            c_def.army_size = max(1000, c_def.army_size - cut)
            c_vic.prestige += 10
            summary.append(f"Giải giáp -{cut // 1000}k quân địch")

        # 5. Áp đặt Thể chế chính phủ
        if "regime_change" in selected_terms:
            c_def.government = c_vic.government
            c_vic.relations[target_tag] = min(100, c_vic.relations.get(target_tag, 0) + 35)
            c_def.relations[victor_tag] = c_vic.relations[target_tag]
            c_vic.prestige += 12
            summary.append("Áp đặt thể chế chính phủ")

        # 6. Mở cửa Thị trường & Hiệp ước Thương mại
        if "open_market" in selected_terms:
            c_vic.trade_agreements.add(target_tag)
            c_def.trade_agreements.add(victor_tag)
            c_vic.treasury += 120
            c_vic.gdp += 5
            c_vic.prestige += 8
            summary.append("Mở cửa thị trường (+£120, +5 GDP)")

        # Cập nhật lại Dân số / GDP
        c_vic.population = sum(s.population for s in c_vic.states.values())
        c_vic.gdp = max(c_vic.gdp, sum(s.gdp for s in c_vic.states.values()))
        c_def.population = sum(s.population for s in c_def.states.values())
        c_def.gdp = sum(s.gdp for s in c_def.states.values())

    if not summary:
        summary.append("Hòa bình Trắng (White Peace)")

    game_state.needs_map_update = True
    return summary