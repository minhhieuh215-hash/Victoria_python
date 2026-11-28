import os
import json
import sys
import random
from PIL import Image

# Add root directory to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.map_loader import load_provinces, load_states
from engine.country_loader import load_countries, load_countries_full
from engine.history_loader import load_state_history
from engine.economy import init_countries
from engine.state_resource_loader import load_state_resources
from engine.country_names import init_country_names

def rgb_to_hex(rgb):
    return "{:02X}{:02X}{:02X}".format(rgb[0], rgb[1], rgb[2])

def main():
    print("Initializing compiler...")
    
    # 1. Load data using standard engine methods
    provinces = load_provinces()
    states = load_states(provinces)
    color_to_province = {prov.color: prov for prov in provinces.values()}
    
    countries_data = load_countries()   # { TAG: (R,G,B) }
    display_names = init_country_names() # { TAG: English Name }
    load_state_history(color_to_province)
    countries_full = load_countries_full()
    
    countries_obj = init_countries(countries_data, countries_full)
    state_resources = load_state_resources() # { STATE_NAME: StateInfo }

    # 2. Filter countries
    starting_subjects = {
        "GBR": ["CAN", "AST", "CEY"],
        "FRA": ["ALD"],
        "SPA": ["CUB"],
    }
    
    starting_owners = set()
    for prov in provinces.values():
        owner = getattr(prov, 'owner', None)
        if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
            starting_owners.add(owner)
            
    for subj_list in starting_subjects.values():
        for s in subj_list:
            starting_owners.add(s)
            
    special_tags = {"CSA", "CAL", "GER", "ITA"}
    allowed_tags = starting_owners | special_tags
    
    countries_obj = {tag: country for tag, country in countries_obj.items() if tag in allowed_tags}
    countries_data = {tag: color for tag, color in countries_data.items() if tag in allowed_tags}
    countries_full = {tag: info for tag, info in countries_full.items() if tag in allowed_tags}

    # Set up overlord-subject relations
    starting_subjects_full = {
        "GBR": ["CAN", "AST", "CEY", "MKT"],
        "FRA": ["ALD"],
        "SPA": ["CUB"],
        "USA": ["ITR"],
    }
    for overlord_tag, subject_tags in starting_subjects_full.items():
        if overlord_tag in countries_obj:
            for s_tag in subject_tags:
                if s_tag in countries_obj:
                    countries_obj[overlord_tag].subjects.add(s_tag)

    # 3. Determine state ownership
    for state in states:
        owner_counts = {}
        for prov in state.provinces:
            owner = getattr(prov, 'owner', None)
            if owner and owner not in ("SEA", "LAKE", "Không có / Đất trống"):
                owner_counts[owner] = owner_counts.get(owner, 0) + 1
        if owner_counts:
            state.owner = max(owner_counts, key=lambda x: owner_counts[x])
        else:
            state.owner = "Không có / Đất trống"

    # Set up country states
    for country in countries_obj.values():
        country.states = {s.name: s for s in states if s.owner == country.tag}
        num_states = len(country.states)
        if num_states > 0:
            state_pop = country.population / num_states
            for state in country.states.values():
                state.population = state_pop
                num_provs = len(state.provinces)
                if num_provs > 0:
                    prov_pop_count = int((state_pop * 1000000) / num_provs)
                    for prov in state.provinces:
                        prov.population = prov_pop_count

    for prov in provinces.values():
        if not getattr(prov, 'population', 0):
            if prov.owner == "Không có / Đất trống" or not prov.owner:
                prov.population = random.randint(5000, 50000)
            elif prov.owner in ("SEA", "LAKE"):
                prov.population = 0

    # 4. Compile Adjacency/Neighbors directly from provinces.png
    print("Compiling province adjacencies from image...")
    img = Image.open("data/map_data/provinces.png")
    img_rgb = img.convert("RGB")
    width, height = img.size
    pixels = img_rgb.load()
    
    adjacencies = {}  # { hex: set(hex) }
    
    # We scan with step 2 for efficiency, checking right and down pixels
    for y in range(0, height - 1, 2):
        for x in range(0, width - 1, 2):
            c1 = pixels[x, y]
            if c1 == (0, 0, 0):
                continue
            h1 = rgb_to_hex(c1)
            
            # Check right
            c2 = pixels[x + 1, y]
            if c2 != (0, 0, 0) and c1 != c2:
                h2 = rgb_to_hex(c2)
                adjacencies.setdefault(h1, set()).add(h2)
                adjacencies.setdefault(h2, set()).add(h1)
                
            # Check bottom
            c3 = pixels[x, y + 1]
            if c3 != (0, 0, 0) and c1 != c3:
                h3 = rgb_to_hex(c3)
                adjacencies.setdefault(h1, set()).add(h3)
                adjacencies.setdefault(h3, set()).add(h1)
                
    img.close()
    
    # Convert sets to lists for JSON serialization
    compiled_adjacencies = {k: list(v) for k, v in adjacencies.items()}
    out_adj_path = os.path.join("data", "compiled_adjacencies.json")
    with open(out_adj_path, "w", encoding="utf-8") as f:
        json.dump(compiled_adjacencies, f, indent=2)
    print(f"Saved compiled adjacencies with {len(compiled_adjacencies)} entries.")

    # 5. Serialize States
    compiled_states = {}
    for state in states:
        s_info = state_resources.get(state.name)
        capped_resources = {}
        arable_land = 0
        arable_resources = []
        traits = []
        has_port = False
        has_city = False
        
        if s_info:
            capped_resources = s_info.capped_resources
            arable_land = s_info.arable_land
            arable_resources = s_info.arable_resources
            traits = s_info.traits
            has_port = s_info.has_port
            has_city = s_info.has_city

        province_hexes = [rgb_to_hex(prov.color) for prov in state.provinces]
        
        province_owners = {}
        for prov in state.provinces:
            p_hex = rgb_to_hex(prov.color)
            p_owner = getattr(prov, 'owner', None)
            if p_owner:
                province_owners[p_hex] = p_owner

        is_sea = any(getattr(prov, 'is_sea', False) for prov in state.provinces)
        is_lake = any(getattr(prov, 'is_lake', False) for prov in state.provinces)

        compiled_states[state.name] = {
            "name": state.name,
            "display_name": state.name.replace("STATE_", "").replace("_", " ").title(),
            "owner": state.owner,
            "is_sea": is_sea,
            "is_lake": is_lake,
            "population": getattr(state, 'population', 0.0),
            "provinces": province_hexes,
            "province_owners": province_owners,
            "capped_resources": capped_resources,
            "arable_land": arable_land,
            "arable_resources": arable_resources,
            "traits": traits,
            "has_port": has_port,
            "has_city": has_city
        }

    # 6. Serialize Countries
    compiled_countries = {}
    for tag, c in countries_obj.items():
        overlord = None
        for ol_tag, ol_c in countries_obj.items():
            if tag in ol_c.subjects:
                overlord = ol_tag
                break

        compiled_countries[tag] = {
            "tag": tag,
            "name": display_names.get(tag, tag),
            "color": list(c.color),
            "type": c.country_type,
            "gdp": c.gdp,
            "population": c.population,
            "army_size": c.army_size,
            "treasury": c.treasury,
            "prestige": c.prestige,
            "literacy": c.literacy,
            "subjects": list(c.subjects),
            "overlord": overlord,
            "laws": c.laws,
            "government": c.government,
            "technologies": c.technologies,
            "completed_projects": c.completed_projects,
            "wiki_name": getattr(c, "wiki_name", tag),
            "country_tier": getattr(c, "country_tier", "City-State"),
            "capital": getattr(c, "capital", "Không rõ"),
            "cultures": getattr(c, "cultures", "Không rõ"),
            "state_religion": getattr(c, "state_religion", "Không rõ"),
            "exists_1836": getattr(c, "exists_1836", True)
        }

    # 7. Save outputs to data directory
    out_states_path = os.path.join("data", "compiled_states.json")
    out_countries_path = os.path.join("data", "compiled_countries.json")

    with open(out_states_path, "w", encoding="utf-8") as f:
        json.dump(compiled_states, f, indent=2, ensure_ascii=False)
        
    with open(out_countries_path, "w", encoding="utf-8") as f:
        json.dump(compiled_countries, f, indent=2, ensure_ascii=False)

    print(f"Compilation finished! Saved {len(compiled_states)} states and {len(compiled_countries)} countries.")

if __name__ == "__main__":
    main()
