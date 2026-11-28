"""
engine/web_adapter.py
Adapter để chạy Python engine trong Pyodide (browser).
Thay thế file loaders (map_loader, country_loader...) bằng JSON readers.
"""
import json
import sys

# ── Fake modules để tránh import lỗi ──────────────────────────────────────────
class _FakeModule:
    """Module giả để tránh ImportError khi pygame/PIL không có."""
    def __getattr__(self, name):
        return _FakeModule()
    def __call__(self, *a, **kw):
        return _FakeModule()
    def __contains__(self, item):
        return False
    def __iter__(self):
        return iter([])
    def __len__(self):
        return 0
    def __bool__(self):
        return True

# Fake game_ui để game_state.py không bị lỗi import
class _FakeGameUI(_FakeModule):
    PARSED_LAWS = {}
    # _flags phải là dict thật vì game_state.py dùng "tag not in ui._flags"
    # Với web_adapter, ta cho phép tất cả countries (không filter theo flag)
    class _AllDict:
        """Dict giả trả về True cho mọi 'in' check → allow all countries."""
        def __contains__(self, item): return True
        def __getitem__(self, key):   return {}
        def get(self, key, default=None): return default
    _flags = _AllDict()
    GOVT_LABELS = {
        "default": "Quân chủ lập hiến",
        "absolute_monarchy": "Quân chủ chuyên chế",
        "republic": "Cộng hòa",
        "dictatorship": "Độc tài",
        "theocracy": "Thần quyền",
        "communist": "Cộng sản",
        "fascist": "Phát xít",
        "subject": "Phụ thuộc",
    }
    def update_regime_from_laws(self, country):
        pass

sys.modules.setdefault('game_ui', _FakeGameUI())
sys.modules.setdefault('pygame', _FakeModule())
sys.modules.setdefault('PIL', _FakeModule())
sys.modules.setdefault('PIL.Image', _FakeModule())
sys.modules.setdefault('numpy', _FakeModule())

from models import Province, State, Building, Country, Market

# ── Load từ compiled JSON ─────────────────────────────────────────────────────
def load_from_json(countries_json_str, states_json_str):
    """
    Khởi tạo GameState từ compiled JSON strings.
    Được gọi từ JS thông qua Pyodide.
    """
    from engine.game_state import GameState

    countries_data_raw = json.loads(countries_json_str)
    states_data_raw = json.loads(states_json_str)

    # Find active owners on map to filter simulation size and avoid lag
    starting_owners = set()
    for s_name, s_data in states_data_raw.items():
        owner = s_data.get('owner', None)
        if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
            starting_owners.add(owner)
            
    starting_subjects = {
        "GBR": ["CAN", "AST", "CEY", "MKT"],
        "FRA": ["ALD"],
        "SPA": ["CUB"],
        "USA": ["ITR"],
    }
    for subj_list in starting_subjects.values():
        for s in subj_list:
            starting_owners.add(s)

    # Build countries_data: { TAG: [R,G,B] }
    countries_data = {}
    for tag, info in countries_data_raw.items():
        if tag in starting_owners:
            c = info.get('color', [100, 100, 100])
            countries_data[tag] = [int(v) for v in c[:3]]

    # Build Country objects
    countries_obj = {}
    for tag, info in countries_data_raw.items():
        if tag in starting_owners:
            c = info.get('color', [100, 100, 100])
            color = tuple(int(v) for v in c[:3])
            c_type = info.get('type', 'recognized')
            country = Country(tag, color, c_type)
            country.name = info.get('name', tag)
            country.gdp = float(info.get('gdp', 100.0))
            country.population = float(info.get('population', 5.0))
            country.army_size = int(info.get('army_size', 50))
            country.treasury = float(info.get('treasury', 100.0))
            country.prestige = float(info.get('prestige', 50.0))
            country.literacy = float(info.get('literacy', 0.30))
            
            # Wiki details
            country.wiki_name = info.get('wiki_name', country.name)
            country.country_tier = info.get('country_tier', 'City-State')
            country.capital = info.get('capital', 'Không rõ')
            country.cultures = info.get('cultures', 'Không rõ')
            country.state_religion = info.get('state_religion', 'Không rõ')
            country.exists_1836 = info.get('exists_1836', True)
            
            # Relationships and active laws
            country.subjects = set(info.get('subjects', []))
            country.overlord = info.get('overlord', None)
            country.active_laws = info.get('laws', {})
            country.government = info.get('government', 'default')
            country.technologies = list(info.get('technologies', []))
            country.completed_projects = list(info.get('completed_projects', []))
            
            countries_obj[tag] = country

    # Set up relations (init to 0 for all pairs)
    all_tags = list(countries_obj.keys())
    for tag, country in countries_obj.items():
        for other_tag in all_tags:
            if other_tag != tag:
                country.relations[other_tag] = 0

    # Build Province objects (minimal — just color/owner from states)
    provinces = {}
    color_to_province = {}
    prov_id = 1

    # Build State objects and link to provinces (hex colors as province stand-ins)
    states_dict = {}
    for state_name, s_data in states_data_raw.items():
        state = State(state_name)
        state.owner = s_data.get('owner', None)
        state.population = float(s_data.get('population', 0))
        state.arable_land = s_data.get('arable_land', 0)
        state.capped_resources = s_data.get('capped_resources', {})

        # Create lightweight province stubs from hex colors
        province_owners = s_data.get('province_owners', {})
        for hex_color in s_data.get('provinces', []):
            try:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                color = (r, g, b)
            except Exception:
                continue

            if color not in color_to_province:
                prov = Province(prov_id, color)
                prov.owner = province_owners.get(hex_color, state.owner)
                prov.is_sea = s_data.get('is_sea', False) or (prov.owner == "SEA")
                prov.is_lake = s_data.get('is_lake', False) or (prov.owner == "LAKE")
                prov_id += 1
                provinces[prov.id] = prov
                color_to_province[color] = prov

            prov = color_to_province[color]
            state.provinces.append(prov)

        # Load buildings using correct constructor signature
        for b_data in s_data.get('buildings', []):
            btype = b_data.get('type', 'farm')
            level = b_data.get('level', 1)
            b = Building(f"{btype}_{state.name}", btype, level, state.name)
            b.owner_tag = state.owner
            state.buildings.append(b)

        states_dict[state_name] = state

    # Link states to countries
    for tag, country in countries_obj.items():
        country.states = {
            s.name: s for s in states_dict.values() if s.owner == tag
        }
        # Recalculate pop from states
        total_pop = sum(s.population for s in country.states.values())
        if total_pop > 0:
            country.population = total_pop

    # Set subject/overlord relationships
    for tag, country in countries_obj.items():
        for subj_tag in list(country.subjects):
            if subj_tag in countries_obj:
                countries_obj[subj_tag].overlord = tag

    market = Market()

    gs = GameState(
        provinces=provinces,
        states=states_dict,
        countries_data=countries_data,
        countries_obj=countries_obj,
        market=market
    )
    return gs


def game_state_to_dict(gs):
    """Serialize GameState thành dict có thể JSON-ify để gửi sang JS."""
    pc = gs.player_country

    player_data = None
    if pc:
        player_data = {
            "tag": gs.player_tag,
            "name": pc.name,
            "color": list(pc.color),
            "government": pc.government,
            "gdp": round(pc.gdp, 2),
            "population": round(pc.population, 2),
            "army_size": pc.army_size,
            "treasury": round(pc.treasury, 2),
            "prestige": round(pc.prestige, 1),
            "literacy": round(pc.literacy * 100, 1),
            "technologies": pc.technologies,
            "completed_projects": pc.completed_projects,
            "active_project": pc.active_project,
            "project_progress": pc.project_progress,
            "project_time_needed": pc.project_time_needed,
            "active_laws": pc.active_laws,
            "subjects": list(pc.subjects),
            "at_war_with": list(pc.at_war_with),
            "capital": getattr(pc, "capital", "Không rõ"),
            "cultures": getattr(pc, "cultures", "Không rõ"),
            "state_religion": getattr(pc, "state_religion", "Không rõ"),
            "country_tier": getattr(pc, "country_tier", "City-State"),
        }

    # Leaderboard: all countries sorted by prestige
    leaderboard = []
    for tag, country in gs.countries.items():
        leaderboard.append({
            "tag": tag,
            "name": country.name,
            "prestige": round(country.prestige, 1),
            "gdp": round(country.gdp, 1),
            "population": round(country.population, 2),
            "army_size": country.army_size,
            "government": country.government,
            "country_type": country.country_type,
            "capital": getattr(country, "capital", "Không rõ"),
            "cultures": getattr(country, "cultures", "Không rõ"),
            "state_religion": getattr(country, "state_religion", "Không rõ"),
            "country_tier": getattr(country, "country_tier", "City-State"),
        })
    leaderboard.sort(key=lambda x: -x["prestige"])

    # Active wars involving player
    active_wars = []
    for pair, w_info in gs.active_wars.items():
        if isinstance(pair, (list, tuple)):
            pair_list = list(pair)
        else:
            pair_list = list(pair)

        if gs.player_tag in pair_list:
            enemy = pair_list[0] if pair_list[1] == gs.player_tag else pair_list[1]
            enemy_country = gs.countries.get(enemy)
            active_wars.append({
                "enemy_tag": enemy,
                "enemy_name": enemy_country.name if enemy_country else enemy,
                "score": round(w_info.get("score", 0.0), 1),
                "battles": w_info.get("battles_count", 0),
            })

    # Player states data
    player_states = []
    if pc:
        for s_name, state in pc.states.items():
            player_states.append({
                "name": s_name,
                "display_name": state.display_name,
                "population": round(state.population, 2),
                "owner": state.owner,
                "buildings": [{"type": b.type, "level": b.level} for b in state.buildings],
                "resources": state.capped_resources,
            })

    # Event queue (first event in queue)
    pending_event = None
    if gs.event_queue:
        ev = gs.event_queue[0]
        pending_event = {
            "title": ev.get("title", ""),
            "desc": ev.get("desc", ""),
            "type": ev.get("type", "simple"),
            "effect_text": ev.get("effect_text", "OK"),
            "options": ev.get("options", None),
            "target_tag": ev.get("target_tag", None),
        }

    return {
        "date": {"year": gs.current_date.year, "month": gs.current_date.month,
                 "short": gs.current_date.short, "full": gs.current_date.full},
        "player_tag": gs.player_tag,
        "player": player_data,
        "leaderboard": leaderboard,
        "active_wars": active_wars,
        "player_states": player_states,
        "pending_event": pending_event,
        "current_age": gs.current_age,
        "economy_report": gs.economy_report if isinstance(gs.economy_report, dict) else {},
        # Map update flag
        "countries_colors": {
            tag: list(country.color) for tag, country in gs.countries.items()
        },
        "subjects_map": {
            tag: list(country.subjects) for tag, country in gs.countries.items()
            if country.subjects
        },
    }


def game_state_to_json(gs):
    """Serialize GameState thành JSON string."""
    return json.dumps(game_state_to_dict(gs), ensure_ascii=False)
