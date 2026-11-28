# models/state.py - sửa lại
"""
models/state.py
Gộp từ: state.py + building.py
"""

# ── BUILDING ─────────────────────────────────────────────────────
class Building:
    STATS = {
        # Old structures (for compatibility)
        "farm":              {"production": 8,  "cost": 50,  "upkeep_ratio": 0.02},
        "mine":              {"production": 12, "cost": 100, "upkeep_ratio": 0.02},
        "factory":           {"production": 18, "cost": 200, "upkeep_ratio": 0.02},

        # New structures
        "rye_farm":          {"production": 8,  "cost": 50,  "upkeep_ratio": 0.02},
        "livestock_ranches": {"production": 8,  "cost": 50,  "upkeep_ratio": 0.02},
        "cotton_plantation": {"production": 8,  "cost": 50,  "upkeep_ratio": 0.02},
        "vineyard":          {"production": 10, "cost": 60,  "upkeep_ratio": 0.02},
        "coal_mine":         {"production": 12, "cost": 100, "upkeep_ratio": 0.02},
        "iron_mine":         {"production": 12, "cost": 100, "upkeep_ratio": 0.02},
        "logging_camp":      {"production": 10, "cost": 80,  "upkeep_ratio": 0.02},
        "gold_mine":         {"production": 24, "cost": 150, "upkeep_ratio": 0.02},
        "oil_extraction":    {"production": 20, "cost": 200, "upkeep_ratio": 0.02},
        "lead_mine":         {"production": 12, "cost": 100, "upkeep_ratio": 0.02},
        "sulfur_mine":       {"production": 12, "cost": 100, "upkeep_ratio": 0.02},
        "rubber_plantation": {"production": 10, "cost": 60,  "upkeep_ratio": 0.02},
        "opium_plantation":  {"production": 10, "cost": 60,  "upkeep_ratio": 0.02},
        "coffee_plantation": {"production": 8,  "cost": 60,  "upkeep_ratio": 0.02},
        "tea_plantation":    {"production": 8,  "cost": 60,  "upkeep_ratio": 0.02},
        
        "food_industry":     {"production": 18, "cost": 200, "upkeep_ratio": 0.02},
        "textile_mill":      {"production": 18, "cost": 200, "upkeep_ratio": 0.02},
        "steel_mill":        {"production": 24, "cost": 250, "upkeep_ratio": 0.02},
        "arms_industry":     {"production": 20, "cost": 250, "upkeep_ratio": 0.02},
        
        "barracks":          {"production": 0,  "cost": 140, "upkeep_ratio": 0.02},
        "university":        {"production": 0,  "cost": 280, "upkeep_ratio": 0.02},
        "port":              {"production": 12, "cost": 150, "upkeep_ratio": 0.02},
        "railway":           {"production": 15, "cost": 200, "upkeep_ratio": 0.02},
        "skyscraper":        {"production": 35, "cost": 480, "upkeep_ratio": 0.02},

        # AoH3-style expanded buildings
        "local_market":      {"production": 16, "cost": 110, "upkeep_ratio": 0.015},
        "bank":              {"production": 26, "cost": 220, "upkeep_ratio": 0.02},
        "chemical_plant":    {"production": 30, "cost": 260, "upkeep_ratio": 0.02},
        "power_plant":       {"production": 38, "cost": 320, "upkeep_ratio": 0.025},
        "fort":              {"production": 0,  "cost": 180, "upkeep_ratio": 0.02},
        "military_academy":  {"production": 0,  "cost": 280, "upkeep_ratio": 0.025},
        "supply_depot":      {"production": 4,  "cost": 160, "upkeep_ratio": 0.015},
        "shipyard":          {"production": 15, "cost": 220, "upkeep_ratio": 0.02},
        "school":            {"production": 0,  "cost": 120, "upkeep_ratio": 0.015},
        "hospital":          {"production": 0,  "cost": 180, "upkeep_ratio": 0.02},
        "admin_office":      {"production": 18, "cost": 160, "upkeep_ratio": 0.015},
    }

    def __init__(self, name, btype, level=1, state_name=""):
        self.name       = name
        self.type       = btype
        self.level      = level
        self.state_name = state_name
        self.owner_tag  = None

    @property
    def production(self):
        return self.STATS.get(self.type, {}).get("production", 0) * self.level

    @property
    def cost(self):
        return self.STATS.get(self.type, {}).get("cost", 50) * self.level

    @property
    def upkeep(self):
        return self.cost * self.STATS.get(self.type, {}).get("upkeep_ratio", 0.02)

    @property
    def effect(self):
        if self.type == "university":       return {"literacy":          0.008 * self.level}
        if self.type == "school":           return {"literacy":          0.004 * self.level}
        if self.type == "barracks":         return {"army":              3     * self.level}
        if self.type == "military_academy": return {"army":              4     * self.level, "prestige": 5 * self.level}
        if self.type == "supply_depot":     return {"army":              1.5   * self.level}
        if self.type == "hospital":         return {"population_growth": 0.0025 * self.level}
        if self.type in ("farm", "rye_farm", "livestock_ranches", "cotton_plantation", "vineyard", "opium_plantation", "coffee_plantation", "tea_plantation", "rubber_plantation"):
            return {"population_growth": 0.001 * self.level}
        if self.type in ("port", "gold_mine", "oil_extraction"):
            return {"prestige": 5 * self.level}
        if self.type in ("railway", "bank"):
            return {"prestige": 10 * self.level}
        if self.type in ("shipyard", "power_plant"):
            return {"prestige": 12 * self.level}
        if self.type == "skyscraper":       return {"prestige":          25    * self.level}
        return {}


# ── STATE ─────────────────────────────────────────────────────────
class State:
    def __init__(self, name):
        self.name       = name
        self.provinces  = []       # list of Province objects
        self.owner      = None     # TAG của quốc gia sở hữu
        self.buildings  = []       # list of Building objects
        self.population = 0
        self.gdp        = 0
        self.arable_land = 0
        self.capped_resources = {}
        self.core_owners = set()          # Tập các TAG coi bang này là Lãnh thổ Lõi (Core)
        self.assimilating = False         # Đang tiến hành Đồng hóa (Incorporating)
        self.assimilation_progress = 0    # 0..100%
        self.happiness = 72.0             # 0..100% Hạnh phúc dân cư trong bang

    def add_building(self, btype, level=1) -> Building:
        """Thêm công trình vào bang hoặc tăng cấp độ nếu đã tồn tại"""
        existing = self.get_buildings_by_type(btype)
        if existing:
            existing[0].level += level
            return existing[0]
        else:
            b = Building(f"{btype}_{self.name}", btype, level, self.name)
            b.owner_tag = self.owner
            self.buildings.append(b)
            return b

    def remove_building(self, index):
        """Xóa công trình"""
        if 0 <= index < len(self.buildings):
            return self.buildings.pop(index)
        return None

    def total_production(self) -> float:
        return sum(b.production for b in self.buildings)

    def total_upkeep(self) -> float:
        return sum(b.upkeep for b in self.buildings)
    
    def get_buildings_by_type(self, btype):
        """Lọc công trình theo loại"""
        return [b for b in self.buildings if b.type == btype]
    
    @property
    def display_name(self):
        """Tên hiển thị đẹp"""
        return self.name.replace("STATE_", "").replace("_", " ").title()