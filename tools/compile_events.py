import os
import json
import sys
import io

# Force UTF-8 stdout/stderr on Windows to prevent Unicode print crashes
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add root directory to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.events import load_historical_events, load_all_localization, LOCALIZATION_DICT, translate_key

def main():
    print("Loading localization...")
    load_all_localization()
    
    # Save compiled localization database
    loc_out = os.path.join("data", "compiled_localization.json")
    with open(loc_out, "w", encoding="utf-8") as f:
        json.dump(LOCALIZATION_DICT, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(LOCALIZATION_DICT)} localization keys to {loc_out}")

    print("Loading historical events...")
    events = load_historical_events()
    
    compiled_events = {}
    for ev_id, ev in events.items():
        # Clean title and desc using translate_key
        title = translate_key(ev.title)
        desc = translate_key(ev.desc)
        
        options_compiled = []
        for i, opt in enumerate(ev.options):
            opt_name = translate_key(opt.get("name", "Tiếp tục"))
            # Generate static effect description
            effect = opt.get("effect", {})
            effects_desc_list = []
            if "prestige" in effect:
                effects_desc_list.append(f"Uy tín {effect['prestige']:+d}")
            if "treasury" in effect:
                effects_desc_list.append(f"Kho bạc {effect['treasury']:+d}£")
            if "population" in effect:
                effects_desc_list.append(f"Dân số {effect['population']:+d}%")
            if "tax_rate" in effect:
                effects_desc_list.append(f"Thuế suất {effect['tax_rate']:+.0%}")
            if "government" in effect:
                effects_desc_list.append(f"Thể chế chính phủ -> {effect['government']}")
            if "change_relations" in effect:
                rel = effect["change_relations"]
                effects_desc_list.append(f"Quan hệ với {rel['country']} {rel['value']:+d}")
            if "gdp_multiplier" in effect:
                effects_desc_list.append(f"GDP {(effect['gdp_multiplier']-1)*100:+.0f}%")
                
            effect_desc = ", ".join(effects_desc_list) if effects_desc_list else "Không có thay đổi"
            
            options_compiled.append({
                "index": i,
                "name": opt_name,
                "effect_desc": effect_desc,
                "effect": effect
            })
            
        compiled_events[ev_id] = {
            "id": ev_id,
            "title": title,
            "desc": desc,
            "icon": ev.icon,
            "type": ev.event_type,
            "trigger": ev.trigger,
            "options": options_compiled
        }
        
    events_out = os.path.join("data", "compiled_events.json")
    with open(events_out, "w", encoding="utf-8") as f:
        json.dump(compiled_events, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(compiled_events)} compiled events to {events_out}")

if __name__ == "__main__":
    main()
