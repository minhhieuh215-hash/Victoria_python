/**
 * js/pyodide_bridge.js
 * Load Pyodide, inject Python engine files, provide JS bridge.
 * 
 * Architecture:
 *   Pyodide (Python in WASM) ← runs all game logic
 *   JavaScript ← map rendering + UI only
 */

const PYODIDE_CDN = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js";

// Engine Python files to load (order matters - dependencies first)
const PYTHON_ENGINE_FILES = [
    "config.py",
    "models/__init__.py",
    "models/market.py",
    "models/pop.py",
    "models/army.py",
    "models/province.py",
    "models/state.py",
    "models/country.py",
    "engine/__init__.py",
    "engine/country_names.py",
    "engine/projects.py",
    "engine/economy.py",
    "engine/politics.py",
    "engine/diseases.py",
    "engine/events.py",
    "engine/game_state.py",
    "engine/web_adapter.py",
];

// Global state
let pyodide = null;
let gameStateReady = false;
let _gs = null; // Python game state object handle

// ── Loading UI ────────────────────────────────────────────────────────────────
function setLoadingStatus(msg, pct) {
    const bar = document.getElementById('loading-bar-fill');
    const txt = document.getElementById('loading-status-text');
    if (bar) bar.style.width = pct + '%';
    if (txt) txt.textContent = msg;
    console.log(`[Bridge] ${pct}% - ${msg}`);
}

// ── Boot Sequence ─────────────────────────────────────────────────────────────
async function initPyodide() {
    setLoadingStatus("Đang tải Pyodide (Python runtime)...", 5);

    // Load Pyodide script dynamically
    await new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = PYODIDE_CDN;
        s.onload = resolve;
        s.onerror = () => reject(new Error("Failed to load Pyodide from CDN"));
        document.head.appendChild(s);
    });

    setLoadingStatus("Khởi tạo Python runtime...", 15);
    pyodide = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/" });

    setLoadingStatus("Tải các module Python...", 30);
    await injectPythonFiles();

    setLoadingStatus("Đọc dữ liệu game...", 55);
    await loadGameData();

    setLoadingStatus("Sẵn sàng!", 100);
    gameStateReady = false; // Not started yet, just engine ready
    return true;
}

// ── Inject Python Files ───────────────────────────────────────────────────────
async function injectPythonFiles() {
    // Create directory structure in Pyodide's virtual FS
    pyodide.runPython(`
import os
os.makedirs('/home/pyodide/engine', exist_ok=True)
`);

    let done = 0;
    for (const filepath of PYTHON_ENGINE_FILES) {
        try {
            const resp = await fetch(filepath + `?v=${Date.now()}`);
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const code = await resp.text();

            // Write to Pyodide FS
            const pyPath = '/home/pyodide/' + filepath;
            const dirPath = pyPath.substring(0, pyPath.lastIndexOf('/'));
            
            pyodide.runPython(`
import os
os.makedirs('${dirPath}', exist_ok=True)
`);
            pyodide.FS.writeFile(pyPath, code, { encoding: 'utf8' });

            done++;
            const pct = 30 + Math.round((done / PYTHON_ENGINE_FILES.length) * 20);
            setLoadingStatus(`Tải ${filepath}...`, pct);
        } catch (e) {
            console.warn(`[Bridge] Could not load ${filepath}:`, e);
        }
    }

    // Set Python path to include /home/pyodide
    pyodide.runPython(`
import sys
sys.path.insert(0, '/home/pyodide')
`);
}

// ── Load Game Data (JSON) into Pyodide ───────────────────────────────────────
async function loadGameData() {
    // Load compiled JSON files
    const [countriesResp, statesResp, countriesFullResp] = await Promise.all([
        fetch('data/compiled_countries.json?v=' + Date.now()),
        fetch('data/compiled_states.json?v=' + Date.now()),
        fetch('data/countries_full.json?v=' + Date.now()),
    ]);

    const countriesJson = await countriesResp.text();
    const statesJson = await statesResp.text();
    const countriesFullJson = await countriesFullResp.text();

    // Store in Pyodide global scope
    pyodide.globals.set('_countries_json', countriesJson);
    pyodide.globals.set('_states_json', statesJson);
    pyodide.globals.set('_countries_full_json', countriesFullJson);

    // Also store as JS globals for map rendering
    window._countriesData = JSON.parse(countriesJson);
    window._countriesFullData = JSON.parse(countriesFullJson);
    window._statesData = JSON.parse(statesJson);
}

// ── Start Game ────────────────────────────────────────────────────────────────
async function pyStartGame(playerTag) {
    setLoadingStatus("Khởi tạo game state...", 80);

    pyodide.runPython(`
from engine.web_adapter import load_from_json, game_state_to_json
import sys, os

# Silence fake module warnings
import warnings
warnings.filterwarnings('ignore')

# Init events
from engine.events import init_events

# Load game state
_game_state = load_from_json(_countries_json, _states_json)
_game_state.player_tag = '${playerTag}'
_game_state = init_events(_game_state)

print(f'Game state ready. Player: {_game_state.player_tag}')
print(f'Countries: {len(_game_state.countries)}')
print(f'States: {len(_game_state.states)}')
`);

    gameStateReady = true;
    setLoadingStatus("Vào game!", 100);

    // Return initial state
    return pyGetGameState();
}

// ── Get Game State as JS Object ───────────────────────────────────────────────
function pyGetGameState() {
    if (!gameStateReady) return null;
    const jsonStr = pyodide.runPython(`
from engine.web_adapter import game_state_to_json
game_state_to_json(_game_state)
`);
    return JSON.parse(jsonStr);
}

// ── Next Turn ─────────────────────────────────────────────────────────────────
function pyNextTurn() {
    if (!gameStateReady) return null;
    pyodide.runPython(`_game_state.next_turn()`);
    return pyGetGameState();
}

// ── Dismiss Event ─────────────────────────────────────────────────────────────
function pyDismissEvent() {
    if (!gameStateReady) return null;
    pyodide.runPython(`
if _game_state.event_queue:
    _game_state.event_queue.pop(0)
`);
    return pyGetGameState();
}

// ── Apply Event Option ────────────────────────────────────────────────────────
function pyApplyEventOption(optionIdx) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
if _game_state.event_queue:
    ev = _game_state.event_queue[0]
    opts = ev.get('options', [])
    idx = ${optionIdx}
    if 0 <= idx < len(opts):
        opt = opts[idx]
        action = opt.get('action_type', '')
        target = ev.get('target_tag', '')
        victor = ev.get('victor_tag', '')
        if action and target and victor:
            _game_state.execute_peace_action(action, victor, target)
    _game_state.event_queue.pop(0)
`);
    return pyGetGameState();
}

// ── Diplomacy Actions ─────────────────────────────────────────────────────────
function pyImproveRelations(targetTag) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
pc = _game_state.player_country
tag = '${targetTag}'
if tag in _game_state.countries:
    pc.relations[tag] = min(100, pc.relations.get(tag, 0) + 15)
`);
    return pyGetGameState();
}

function pyDeclareWar(targetTag) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
pc = _game_state.player_country
tag = '${targetTag}'
if tag in _game_state.countries and tag not in pc.at_war_with:
    pc.at_war_with.add(tag)
    _game_state.countries[tag].at_war_with.add(_game_state.player_tag)
`);
    return pyGetGameState();
}

// ── Build ─────────────────────────────────────────────────────────────────────
function pyBuildInState(stateName, buildingType) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
from engine.web_adapter import Building
pc = _game_state.player_country
state_name = '${stateName}'
btype = '${buildingType}'

BUILDING_COSTS = {
    'rye_farm': 20, 'wheat_farms': 20, 'rice_farms': 20, 'livestock_ranches': 25,
    'logging_camp': 15, 'mine': 30, 'iron_mine': 35, 'lead_mining': 30,
    'sulfur_mining': 30, 'factory': 50, 'textile_mill': 45, 'steel_mill': 60,
    'arms_industry': 70, 'university': 80,
}
cost = BUILDING_COSTS.get(btype, 30)

if state_name in pc.states and pc.treasury >= cost:
    pc.treasury -= cost
    state = pc.states[state_name]
    # Check if building exists, level up
    for b in state.buildings:
        if b.type == btype:
            b.level += 1
            break
    else:
        state.buildings.append(Building(btype, 1, pc.tag))
`);
    return pyGetGameState();
}

// ── Enact Law ─────────────────────────────────────────────────────────────────
function pyEnactLaw(category, lawName) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
pc = _game_state.player_country
category = '${category}'
law_name = '${lawName}'
if not hasattr(pc, 'enacting_law') or not pc.enacting_law:
    pc.enacting_law = {
        'category': category,
        'law_name': law_name,
        'turns_left': 6,
    }
`);
    return pyGetGameState();
}

// ── National Project ──────────────────────────────────────────────────────────
function pyStartProject(projectKey) {
    if (!gameStateReady) return null;
    pyodide.runPython(`
from engine.projects import start_project, PROJECTS
pc = _game_state.player_country
key = '${projectKey}'
proj = PROJECTS.get(key)
if proj and pc.treasury >= proj['cost']:
    start_project(pc, key)
`);
    return pyGetGameState();
}

// ── Conscript ─────────────────────────────────────────────────────────────────
function pyConscript() {
    if (!gameStateReady) return null;
    pyodide.runPython(`
pc = _game_state.player_country
if pc.treasury >= 50:
    pc.treasury -= 50
    pc.army_size += 10
`);
    return pyGetGameState();
}

// ── Save/Load ─────────────────────────────────────────────────────────────────
function pySaveGame(saveName) {
    if (!gameStateReady) return false;
    const stateJson = pyGetGameState();
    const key = 'victoria_save_' + saveName;
    try {
        localStorage.setItem(key, JSON.stringify(stateJson));
        localStorage.setItem(key + '_meta', JSON.stringify({
            name: saveName,
            date: stateJson.date,
            player: stateJson.player_tag,
            timestamp: Date.now()
        }));
        return true;
    } catch (e) {
        console.error('Save failed:', e);
        return false;
    }
}

function pyListSaves() {
    const saves = [];
    for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.endsWith('_meta') && key.startsWith('victoria_save_')) {
            try {
                saves.push(JSON.parse(localStorage.getItem(key)));
            } catch {}
        }
    }
    return saves.sort((a, b) => b.timestamp - a.timestamp);
}

// ── Get country data for lobby ─────────────────────────────────────────────────
function getCountriesForLobby() {
    if (!window._countriesData) return [];
    const fullData = window._countriesFullData || {};
    
    // Count states owned by each country to ensure we only list playable starting countries
    const stateCounts = {};
    if (window._statesData) {
        Object.values(window._statesData).forEach(state => {
            const owner = state.owner;
            if (owner) {
                stateCounts[owner] = (stateCounts[owner] || 0) + 1;
            }
        });
    }

    const countries = Object.entries(window._countriesData)
        .filter(([tag, info]) => {
            // Must have exists_1836 == true AND own at least 1 state on the map
            return info.exists_1836 === true && stateCounts[tag] > 0;
        })
        .map(([tag, info]) => ({
            tag,
            name: info.name || tag,
            color: info.color || [100, 100, 100],
            type: info.type || 'recognized',
            gdp: info.gdp || 0,
            population: info.population || 0,
            army_size: info.army_size || 0,
            prestige: info.prestige || 0,
            capital: info.capital || 'Không rõ',
            cultures: info.cultures || 'Không rõ',
            state_religion: info.state_religion || 'Không rõ',
            country_tier: info.country_tier || 'City-State',
        }));

    // Sort: Great Powers first, then by prestige
    const typeOrder = { recognized: 0, colonial: 1, decentralized: 2, unrecognized: 3 };
    return countries.sort((a, b) => {
        const tA = typeOrder[a.type] ?? 2;
        const tB = typeOrder[b.type] ?? 2;
        if (tA !== tB) return tA - tB;
        return b.prestige - a.prestige;
    });
}

// Export to window
window.PyBridge = {
    init: initPyodide,
    startGame: pyStartGame,
    getState: pyGetGameState,
    nextTurn: pyNextTurn,
    dismissEvent: pyDismissEvent,
    applyEventOption: pyApplyEventOption,
    improveRelations: pyImproveRelations,
    declareWar: pyDeclareWar,
    buildInState: pyBuildInState,
    enactLaw: pyEnactLaw,
    startProject: pyStartProject,
    conscript: pyConscript,
    saveGame: pySaveGame,
    listSaves: pyListSaves,
    getCountriesForLobby,
    isReady: () => gameStateReady,
};
