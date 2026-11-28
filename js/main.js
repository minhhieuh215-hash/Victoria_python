/**
 * js/main.js
 * Main game controller for Victoria Web Edition (Pyodide Architecture).
 * Orchestrates: loading → lobby → gameplay (Python engine + JS render).
 */

'use strict';

// ── State ─────────────────────────────────────────────────────────────────────
let gameState = null;
let mapRenderer = null;
let selectedLobbyTag = null;
let lobbyCountries = [];
let currentFilter = 'all';
let activePanel = null;
let selectedDiploTag = null;
let selectedStateName = null;
let autoRunTimer = null;
let autoRunSpeed = 0; // 0=paused, 1=1s, 2=0.5s, 3=0.2s
let pyodideLoaded = false;

// PROJECTS data - must match Python engine/projects.py
const PROJECTS = {
    transcontinental_railroad: { name:"Đường sắt xuyên lục địa", cost:150, desc:"Kết nối các vùng lãnh thổ, +20% GDP và +10 uy thế." },
    great_exposition:           { name:"Triển lãm vạn quốc",     cost:200, desc:"Thể hiện sức mạnh quốc gia, +25 uy thế và +15% GDP." },
    colonial_administration:    { name:"Bộ máy thuộc địa",       cost:100, desc:"Cải thiện kiểm soát thuộc địa, +10 uy thế." },
    naval_expansion:            { name:"Mở rộng hải quân",       cost:120, desc:"+15% GDP và +10 uy thế nhờ thương mại biển." },
    education_reform:           { name:"Cải cách giáo dục",      cost:80,  desc:"+10% tốc độ nghiên cứu và +5% dân trí." },
    industrial_revolution:      { name:"Cách mạng công nghiệp",  cost:200, desc:"+30% GDP, mở khóa nhà máy cấp cao." },
};

// LAWS data (mirrors Python PARSED_LAWS structure)
const LAWS_BY_CATEGORY = {
    suffrage: {
        label: "Quyền Bầu cử",
        options: ["Tuyển cử hạn chế", "Phổ thông đầu phiếu", "Chỉ có giới quý tộc"]
    },
    trade: {
        label: "Thương mại",
        options: ["Thương mại tự do", "Bảo hộ nội địa", "Kinh tế chỉ huy"]
    },
    military: {
        label: "Nghĩa vụ Quân sự",
        options: ["Nghĩa vụ bắt buộc", "Quân đội nghề nghiệp", "Tình nguyện"]
    },
    religion: {
        label: "Tôn giáo",
        options: ["Tự do tín ngưỡng", "Quốc giáo", "Chủ nghĩa thế tục"]
    },
    press: {
        label: "Báo chí",
        options: ["Tự do báo chí", "Kiểm duyệt nhà nước", "Báo chí nhà nước"]
    },
};

// ── Boot ──────────────────────────────────────────────────────────────────────
async function boot() {
    showScreen('loading-screen');

    // Load Pyodide and Python engine
    try {
        await PyBridge.init();
        pyodideLoaded = true;
        setLoadingStatus("Python sẵn sàng. Đang chuẩn bị lobby...", 95);
    } catch (e) {
        console.error("Pyodide init failed:", e);
        setLoadingStatus("⚠️ Lỗi tải Python. Đang dùng chế độ offline...", 80);
        // Continue without Pyodide — offline mode with limited features
    }

    // Load map renderer in parallel
    mapRenderer = new MapRenderer('mapCanvas');
    try {
        setLoadingStatus("Tải bản đồ thế giới...", 97);
        await mapRenderer.loadProvincesImage();
        if (window._statesData) {
            mapRenderer.buildColorLookup(window._statesData);
        }
    } catch (e) {
        console.warn("Map load failed:", e);
    }

    setLoadingStatus("Vào lobby!", 100);
    await sleep(300);
    showLobby();
}

// ── Screens ───────────────────────────────────────────────────────────────────
function showScreen(id) {
    ['loading-screen', 'lobby-screen', 'game-ui', 'event-modal', 'help-modal'].forEach(sid => {
        document.getElementById(sid)?.classList.toggle('hidden', sid !== id);
    });
}

function showLobby() {
    document.getElementById('game-ui').classList.add('hidden');
    document.getElementById('lobby-screen').classList.remove('hidden');
    document.getElementById('loading-screen').classList.add('hidden');
    populateLobby();
}

// ── Lobby ─────────────────────────────────────────────────────────────────────
function populateLobby() {
    lobbyCountries = PyBridge.getCountriesForLobby();
    renderCountryList();

    // Filter tabs
    document.querySelectorAll('.filter-tab').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-tab').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentFilter = btn.dataset.filter;
            renderCountryList();
        });
    });

    // Search
    document.getElementById('lobby-search').addEventListener('input', e => {
        renderCountryList(e.target.value);
    });

    // Start button
    document.getElementById('start-game-btn').addEventListener('click', startGame);
}

function renderCountryList(search = '') {
    const container = document.getElementById('country-list');
    let countries = lobbyCountries;

    // Filter by type tab
    if (currentFilter !== 'all') {
        if (currentFilter === 'recognized') {
            countries = countries.filter(c => c.type === 'recognized');
        } else if (currentFilter === 'decentralized') {
            countries = countries.filter(c => ['decentralized', 'unrecognized', 'colonial'].includes(c.type));
        }
    }

    // Search filter
    if (search) {
        const q = search.toLowerCase();
        countries = countries.filter(c =>
            c.name.toLowerCase().includes(q) || c.tag.toLowerCase().includes(q)
        );
    }

    container.innerHTML = '';

    if (countries.length === 0) {
        container.innerHTML = '<div class="country-list-loading">Không tìm thấy quốc gia nào.</div>';
        return;
    }

    for (const c of countries) {
        const row = document.createElement('div');
        row.className = 'country-row' + (c.tag === selectedLobbyTag ? ' selected' : '');
        row.dataset.tag = c.tag;

        const badge = getCountryBadge(c);
        const flagSrc = `data/flags/Flag_${c.tag}.png`;

        row.innerHTML = `
            <div class="country-row-flag">
                <img src="${flagSrc}" alt="${c.tag}" onerror="this.style.background='rgb(${c.color.join(',')})'">
            </div>
            <div class="country-row-info">
                <div class="country-row-name">${c.name}</div>
                <div class="country-row-tag">${c.tag}</div>
            </div>
            <span class="country-row-badge ${badge.cls}">${badge.label}</span>
        `;

        row.addEventListener('click', () => selectLobbyCountry(c.tag));
        container.appendChild(row);
    }
}

function getCountryBadge(c) {
    if (c.type === 'decentralized') return { cls: 'badge-decentral', label: 'Phi tập trung' };
    if (c.type === 'colonial')      return { cls: 'badge-decentral', label: 'Thuộc địa' };
    if (c.type === 'unrecognized')  return { cls: 'badge-decentral', label: 'Chưa công nhận' };

    // Rank by prestige among recognized
    const recognized = lobbyCountries.filter(x => x.type === 'recognized');
    const sorted = [...recognized].sort((a,b) => b.prestige - a.prestige);
    const idx = sorted.findIndex(x => x.tag === c.tag);
    const pct = idx / Math.max(1, sorted.length - 1);

    if (pct < 0.10) return { cls: 'badge-great', label: 'Cường quốc' };
    if (pct < 0.25) return { cls: 'badge-major', label: 'Đại cường' };
    return { cls: 'badge-minor', label: 'Trung bình' };
}

function selectLobbyCountry(tag) {
    selectedLobbyTag = tag;
    document.querySelectorAll('.country-row').forEach(r => {
        r.classList.toggle('selected', r.dataset.tag === tag);
    });

    const c = lobbyCountries.find(x => x.tag === tag);
    if (!c) return;

    const preview = document.getElementById('lobby-preview');
    const [r, g, b] = c.color;
    const flagSrc = `data/flags/Flag_${tag}.png`;

    preview.innerHTML = `
        <div class="preview-header">
            <div class="preview-flag">
                <img src="${flagSrc}" alt="${tag}" onerror="this.style.background='rgb(${r},${g},${b})'">
            </div>
            <div>
                <div class="preview-country-name">${c.name}</div>
                <div class="preview-country-tag">${tag}</div>
            </div>
        </div>
        <div class="preview-stats">
            <div class="preview-stat">
                <span class="preview-stat-label">GDP</span>
                <span class="preview-stat-value">£${fmtNum(c.gdp)}M</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Dân số</span>
                <span class="preview-stat-value">${fmtNum(c.population)}M</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Quân đội</span>
                <span class="preview-stat-value">${fmtNum(c.army_size)}K</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Uy thế</span>
                <span class="preview-stat-value">${c.prestige?.toFixed(0) ?? '—'}</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Loại</span>
                <span class="preview-stat-value">${getTypeName(c.type)}</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Thủ đô</span>
                <span class="preview-stat-value">${c.capital || 'Không rõ'}</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Cấp bậc</span>
                <span class="preview-stat-value">${getTierName(c.country_tier)}</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Văn hóa</span>
                <span class="preview-stat-value">${c.cultures || 'Không rõ'}</span>
            </div>
            <div class="preview-stat">
                <span class="preview-stat-label">Tôn giáo</span>
                <span class="preview-stat-value">${c.state_religion || 'Không rõ'}</span>
            </div>
        </div>
    `;

    document.getElementById('start-game-btn').disabled = false;
}

function getTypeName(t) {
    return { recognized: 'Được công nhận', decentralized: 'Phi tập trung', colonial: 'Thuộc địa', unrecognized: 'Chưa công nhận' }[t] || t;
}

function getTierName(t) {
    return { Empire: 'Đế chế', Kingdom: 'Vương quốc', Principality: 'Thân vương quốc', 'Grand Princ.': 'Đại thân vương quốc', 'City-State': 'Thành bang', Hegemony: 'Bá chủ' }[t] || t;
}

// ── Start Game ────────────────────────────────────────────────────────────────
async function startGame() {
    if (!selectedLobbyTag) return;

    showScreen('loading-screen');
    setLoadingStatus(`Đang khởi tạo triều đại ${selectedLobbyTag}...`, 60);

    try {
        if (pyodideLoaded) {
            gameState = await PyBridge.startGame(selectedLobbyTag);
        } else {
            // Offline fallback: minimal game state from JSON
            gameState = buildOfflineGameState(selectedLobbyTag);
        }
    } catch (e) {
        console.error('Start game failed:', e);
        gameState = buildOfflineGameState(selectedLobbyTag);
        showToast('⚠️ Lỗi Python, dùng chế độ offline', 'warning');
    }

    setLoadingStatus("Vẽ bản đồ...", 90);

    // Render initial map
    if (mapRenderer && gameState) {
        if (window._statesData && !mapRenderer.colorToOwner) {
            mapRenderer.buildColorLookup(window._statesData);
        }
        mapRenderer.renderPolitical(gameState);
        mapRenderer.invalidateCache();
    }

    setLoadingStatus("Vào game!", 100);
    await sleep(200);

    // Show game UI
    document.getElementById('loading-screen').classList.add('hidden');
    document.getElementById('lobby-screen').classList.add('hidden');
    document.getElementById('game-ui').classList.remove('hidden');

    // Recalculate map canvas size now that it's visible
    if (mapRenderer) {
        mapRenderer.resizeMap();
    }

    // Init UI
    initGameUI();
    updateHUD();
    requestAnimationFrame(gameLoop);

    // Show welcome guide
    setTimeout(() => {
        showToast("⚜ Chào mừng! Hãy bấm nút [?] ở góc trái để đọc Cẩm nang cách chơi.", "info");
        if (!sessionStorage.getItem('tutorial_shown')) {
            document.getElementById('help-modal').classList.remove('hidden');
            sessionStorage.setItem('tutorial_shown', 'true');
        }
    }, 800);
}

// Fallback game state when Pyodide is unavailable
function buildOfflineGameState(playerTag) {
    const countries = window._countriesData || {};
    const pc = countries[playerTag] || {};
    const countriesColors = {};
    for (const [t, c] of Object.entries(countries)) {
        countriesColors[t] = c.color || [100,100,100];
    }
    return {
        date: { year: 1836, month: 1, short: "Jan 1836", full: "January 1836" },
        player_tag: playerTag,
        player: {
            tag: playerTag, name: pc.name || playerTag,
            color: pc.color || [100,100,100],
            government: pc.government || 'default',
            gdp: pc.gdp || 100, population: pc.population || 5,
            army_size: pc.army_size || 50, treasury: pc.treasury || 100,
            prestige: pc.prestige || 50, literacy: pc.literacy || 30,
            technologies: [], completed_projects: [],
            active_project: null, project_progress: 0, project_time_needed: 0,
            active_laws: {}, subjects: [], at_war_with: [],
            capital: pc.capital || 'Không rõ',
            cultures: pc.cultures || 'Không rõ',
            state_religion: pc.state_religion || 'Không rõ',
            country_tier: pc.country_tier || 'City-State',
        },
        leaderboard: Object.entries(countries).map(([t,c]) => ({
            tag:t, name:c.name||t, prestige:c.prestige||50, gdp:c.gdp||100,
            population:c.population||5, army_size:c.army_size||50,
            government:c.government||'default', country_type:c.type||'recognized',
            capital: c.capital || 'Không rõ',
            cultures: c.cultures || 'Không rõ',
            state_religion: c.state_religion || 'Không rõ',
            country_tier: c.country_tier || 'City-State',
        })).sort((a,b)=>b.prestige-a.prestige),
        active_wars: [],
        player_states: [],
        pending_event: null,
        current_age: "Age of Industrialisation",
        economy_report: {},
        countries_colors: countriesColors,
        subjects_map: {},
    };
}

// ── Game Loop ─────────────────────────────────────────────────────────────────
function gameLoop() {
    mapRenderer?.draw();
    requestAnimationFrame(gameLoop);
}

// ── Next Turn ─────────────────────────────────────────────────────────────────
function nextTurn() {
    try {
        if (pyodideLoaded) {
            gameState = PyBridge.nextTurn();
        } else {
            // Simple offline simulation
            advanceOfflineState();
        }
    } catch (e) {
        console.error('Next turn error:', e);
    }

    // Update map if needed
    if (mapRenderer && gameState) {
        mapRenderer.renderPolitical(gameState);
        mapRenderer.invalidateCache();
    }

    updateHUD();
    refreshActivePanel();
    checkPendingEvent();
}

function advanceOfflineState() {
    if (!gameState) return;
    gameState.date.month++;
    if (gameState.date.month > 12) {
        gameState.date.month = 1;
        gameState.date.year++;
    }
    const m = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
    gameState.date.short = `${m[gameState.date.month-1]} ${gameState.date.year}`;
    if (gameState.player) {
        gameState.player.gdp *= 1.002;
        gameState.player.population *= 1.001;
        gameState.player.treasury += gameState.player.gdp * 0.01;
        gameState.player.prestige += 0.1;
    }
}

// ── HUD Update ────────────────────────────────────────────────────────────────
function updateHUD() {
    if (!gameState) return;
    const p = gameState.player;
    if (!p) return;

    document.getElementById('game-date').textContent = gameState.date.short;
    document.getElementById('player-name').textContent = p.name;
    document.getElementById('hud-age').textContent = gameState.current_age || '';

    const flagEl = document.getElementById('player-flag');
    flagEl.src = `data/flags/Flag_${p.tag}.png`;
    flagEl.onerror = () => { flagEl.style.background = `rgb(${(p.color||[]).join(',')})`; };

    document.getElementById('hud-treasury').textContent = `£${fmtNum(p.treasury)}`;
    document.getElementById('hud-gdp').textContent      = `£${fmtNum(p.gdp)}M`;
    document.getElementById('hud-pop').textContent      = `${fmtNum(p.population)}M`;
    document.getElementById('hud-prestige').textContent = p.prestige?.toFixed(0) ?? '—';
    document.getElementById('hud-army').textContent     = `${fmtNum(p.army_size)}K`;
    document.getElementById('hud-literacy').textContent = `${p.literacy?.toFixed(1)}%`;

    // Player rank from leaderboard
    const lb = gameState.leaderboard || [];
    const idx = lb.findIndex(x => x.tag === p.tag);
    const rankNames = {
        0: 'Cường quốc', 1: 'Đại cường', 2: 'Trung bình', 3: 'Nhược tiểu'
    };
    const pct = idx / Math.max(1, lb.length - 1);
    const rankLabel = pct < 0.10 ? 'Cường quốc' : pct < 0.25 ? 'Đại cường' : pct < 0.6 ? 'Trung bình' : 'Nhược tiểu';
    document.getElementById('player-rank').textContent = `Hạng #${idx+1} · ${rankLabel}`;

    // War panel
    document.getElementById('mil-army').textContent = `${fmtNum(p.army_size)}K`;
    document.getElementById('mil-treasury').textContent = `£${fmtNum(p.treasury)}`;
}

// ── Event checking ────────────────────────────────────────────────────────────
function checkPendingEvent() {
    if (!gameState?.pending_event) return;
    showEventModal(gameState.pending_event);
}

function showEventModal(ev) {
    document.getElementById('event-modal').classList.remove('hidden');
    document.getElementById('event-title').textContent = ev.title || '';
    document.getElementById('event-desc').textContent = ev.desc || '';

    const badge = document.getElementById('event-type-badge');
    badge.textContent = ev.type === 'war' ? 'CHIẾN TRANH' : 'BIẾN CỐ LỊCH SỬ';

    const optContainer = document.getElementById('event-options');
    optContainer.innerHTML = '';

    const options = ev.options || [{ text: ev.effect_text || 'Tiếp tục', idx: -1 }];
    for (let i = 0; i < options.length; i++) {
        const opt = options[i];
        const btn = document.createElement('button');
        btn.className = 'event-opt-btn';
        btn.textContent = opt.text || opt.effect_text || 'Tiếp tục';
        btn.addEventListener('click', () => {
            document.getElementById('event-modal').classList.add('hidden');
            if (pyodideLoaded) {
                try {
                    gameState = PyBridge.applyEventOption(i);
                } catch(e) {
                    gameState = PyBridge.dismissEvent?.() || gameState;
                }
            }
            updateHUD();
            checkPendingEvent();
        });
        optContainer.appendChild(btn);
    }
}

// ── Game UI init ──────────────────────────────────────────────────────────────
function initGameUI() {
    // Tab buttons → open/close panels
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const panelId = btn.dataset.panel;
            togglePanel(panelId, btn);
        });
    });

    // Close panel buttons
    document.querySelectorAll('.close-panel-btn').forEach(btn => {
        btn.addEventListener('click', () => closeAllPanels());
    });
    document.getElementById('close-state-detail-btn')?.addEventListener('click', () => {
        document.getElementById('state-detail-panel')?.classList.remove('active');
    });

    // Next turn
    document.getElementById('next-turn-btn').addEventListener('click', nextTurn);
    document.getElementById('speed-pause').addEventListener('click', () => setAutoSpeed(0));
    document.getElementById('speed-1').addEventListener('click', () => setAutoSpeed(1));
    document.getElementById('speed-2').addEventListener('click', () => setAutoSpeed(2));
    document.getElementById('speed-3').addEventListener('click', () => setAutoSpeed(3));

    // Map modes
    document.getElementById('map-mode-pol').addEventListener('click', () => setMapMode('political'));
    document.getElementById('map-mode-epi').addEventListener('click', () => setMapMode('epidemic'));
    document.getElementById('map-mode-war').addEventListener('click', () => setMapMode('war'));

    // Diplomacy
    document.getElementById('diplo-search').addEventListener('input', e => {
        populateDiploList(e.target.value);
    });
    document.getElementById('diplo-improve-btn')?.addEventListener('click', () => {
        if (!selectedDiploTag) return;
        gameState = pyodideLoaded ? PyBridge.improveRelations(selectedDiploTag) : gameState;
        refreshDiploDetail(selectedDiploTag);
        updateHUD();
        showToast('Quan hệ cải thiện +15', 'success');
    });
    document.getElementById('diplo-damage-btn')?.addEventListener('click', () => {
        if (!selectedDiploTag || !pyodideLoaded) return;
        pyodide?.runPython?.(`
pc = _game_state.player_country
tag = '${selectedDiploTag}'
if tag in _game_state.countries:
    pc.relations[tag] = max(-100, pc.relations.get(tag, 0) - 15)
`);
        gameState = PyBridge.getState?.() || gameState;
        refreshDiploDetail(selectedDiploTag);
        showToast('Quan hệ giảm -15', 'warning');
    });
    document.getElementById('diplo-war-btn')?.addEventListener('click', () => {
        if (!selectedDiploTag) return;
        if (!confirm(`Tuyên chiến với ${selectedDiploTag}?`)) return;
        gameState = pyodideLoaded ? PyBridge.declareWar(selectedDiploTag) : gameState;
        updateHUD();
        refreshActivePanel();
        showToast(`⚔ Đã tuyên chiến với ${selectedDiploTag}!`, 'error');
    });

    // Military
    document.getElementById('conscript-btn')?.addEventListener('click', () => {
        gameState = pyodideLoaded ? PyBridge.conscript() : gameState;
        updateHUD();
        showToast('🪖 Tuyển thêm 10K quân (£50)', 'success');
    });
    document.getElementById('mobilize-btn')?.addEventListener('click', () => {
        if (!pyodideLoaded || !gameState?.player) return;
        if (gameState.player.treasury < 150) { showToast('Không đủ tiền (cần £150)', 'error'); return; }
        try {
            pyodide.runPython(`
pc = _game_state.player_country
if pc.treasury >= 150:
    pc.treasury -= 150
    pc.army_size += 30
`);
            gameState = PyBridge.getState();
        } catch(e) {}
        updateHUD();
        showToast('⚡ Tổng động viên +30K quân (£150)', 'warning');
    });

    // Map click handler
    window.onMapClick = (mx, my) => {
        const state = mapRenderer?.getStateAtScreen(mx, my);
        if (!state) {
            document.getElementById('prov-info-panel')?.classList.add('hidden');
            return;
        }
        showProvInfo(state);
    };

    // Close prov info
    document.getElementById('close-prov-info')?.addEventListener('click', () => {
        document.getElementById('prov-info-panel').classList.add('hidden');
    });

    // Save/Load
    document.getElementById('save-btn')?.addEventListener('click', () => {
        const name = document.getElementById('save-name-input').value.trim() || `Lưu ${gameState?.date?.short}`;
        const ok = PyBridge.saveGame(name);
        showToast(ok ? '💾 Đã lưu game!' : '❌ Lỗi lưu game', ok ? 'success' : 'error');
        populateSaves();
    });
    document.getElementById('quit-to-lobby-btn')?.addEventListener('click', () => {
        stopAutoRun();
        closeAllPanels();
        showLobby();
    });

    // Help
    document.getElementById('help-btn')?.addEventListener('click', () => {
        document.getElementById('help-modal').classList.remove('hidden');
    });
    document.getElementById('close-help-btn')?.addEventListener('click', () => {
        document.getElementById('help-modal').classList.add('hidden');
    });

    // Help tab switching
    document.querySelectorAll('.help-tab').forEach(tabBtn => {
        tabBtn.addEventListener('click', () => {
            document.querySelectorAll('.help-tab').forEach(b => b.classList.remove('active'));
            tabBtn.classList.add('active');
            
            // Hide all contents
            document.querySelectorAll('.help-tab-content').forEach(content => content.classList.add('hidden'));
            
            // Show target content
            const targetId = tabBtn.dataset.tab;
            document.getElementById(targetId)?.classList.remove('hidden');
        });
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', handleKeydown);
}

// ── Panels ────────────────────────────────────────────────────────────────────
function togglePanel(panelId, tabBtn) {
    const panel = document.getElementById(panelId);
    const isOpen = panel?.classList.contains('active');

    closeAllPanels();

    if (!isOpen && panel) {
        panel.classList.add('active');
        tabBtn?.classList.add('active');
        activePanel = panelId;
        refreshPanel(panelId);
    } else {
        activePanel = null;
    }
}

function closeAllPanels() {
    document.querySelectorAll('.drawer-panel').forEach(p => {
        p.classList.remove('active');
    });
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    activePanel = null;
}

function refreshActivePanel() {
    if (activePanel) refreshPanel(activePanel);
}

function refreshPanel(panelId) {
    switch(panelId) {
        case 'politics-panel': populatePoliticsPanel(); break;
        case 'build-panel':    populateBuildPanel();    break;
        case 'diplo-panel':    populateDiploList();     break;
        case 'war-panel':      populateWarPanel();      break;
        case 'projects-panel': populateProjectsPanel(); break;
        case 'ranking-panel':  populateRankingPanel();  break;
        case 'saveload-panel': populateSaves();         break;
    }
}

// ── Politics panel ────────────────────────────────────────────────────────────
function populatePoliticsPanel() {
    const p = gameState?.player;
    if (!p) return;

    const govLabels = {
        default: "Quân chủ lập hiến", absolute_monarchy: "Quân chủ chuyên chế",
        republic: "Cộng hòa", dictatorship: "Độc tài", theocracy: "Thần quyền",
        communist: "Cộng sản", fascist: "Phát xít", subject: "Phụ thuộc",
    };
    document.getElementById('pol-regime').textContent = govLabels[p.government] || p.government;
    document.getElementById('pol-capital').textContent = p.capital || 'Không rõ';
    document.getElementById('pol-tier').textContent = getTierName(p.country_tier) || 'Không rõ';
    document.getElementById('pol-cultures').textContent = p.cultures || 'Không rõ';
    document.getElementById('pol-religion').textContent = p.state_religion || 'Không rõ';

    if (p.enacting_law) {
        document.getElementById('enacting-law-row').style.display = 'flex';
        document.getElementById('pol-enacting').textContent = p.enacting_law?.law_name || '—';
    } else {
        document.getElementById('enacting-law-row').style.display = 'none';
    }

    const container = document.getElementById('laws-list-container');
    container.innerHTML = '';
    for (const [cat, catInfo] of Object.entries(LAWS_BY_CATEGORY)) {
        const currentLaw = p.active_laws?.[cat] || catInfo.options[0];
        const card = document.createElement('div');
        card.className = 'law-card';
        card.innerHTML = `
            <div class="law-card-category">${catInfo.label}</div>
            <div class="law-card-name">${currentLaw}</div>
            <div class="law-card-options">
                ${catInfo.options.map(opt => `
                    <button class="law-option-btn ${opt === currentLaw ? 'active' : ''}" data-cat="${cat}" data-law="${opt}">
                        ${opt === currentLaw ? '✓ ' : ''}${opt}
                    </button>
                `).join('')}
            </div>
        `;
        container.appendChild(card);
    }

    container.querySelectorAll('.law-option-btn:not(.active)').forEach(btn => {
        btn.addEventListener('click', () => {
            const cat = btn.dataset.cat;
            const law = btn.dataset.law;
            gameState = pyodideLoaded ? PyBridge.enactLaw(cat, law) : gameState;
            populatePoliticsPanel();
            showToast(`📜 Đang ban hành: ${law} (6 tháng)`, 'info');
        });
    });
}

// ── Build panel ───────────────────────────────────────────────────────────────
function populateBuildPanel() {
    const states = gameState?.player_states || [];
    const container = document.getElementById('player-states-list');
    container.innerHTML = '';

    if (states.length === 0) {
        container.innerHTML = '<div class="empty-msg">Không có bang nào.</div>';
        return;
    }

    for (const s of states) {
        const row = document.createElement('div');
        row.className = 'state-row';
        row.innerHTML = `
            <span class="state-row-name">${s.display_name || s.name}</span>
            <span class="state-row-pop">${fmtNum(s.population)}M</span>
        `;
        row.addEventListener('click', () => openStateDetail(s));
        container.appendChild(row);
    }
}

function openStateDetail(stateData) {
    selectedStateName = stateData.name;
    const p = document.getElementById('state-detail-panel');
    const bp = document.getElementById('build-panel');

    document.getElementById('state-detail-name').textContent = stateData.display_name || stateData.name;
    document.getElementById('state-detail-pop').textContent = `${fmtNum(stateData.population)}M`;

    // Resources
    const resPills = document.getElementById('state-detail-resources');
    resPills.innerHTML = '';
    for (const [res, amt] of Object.entries(stateData.resources || {})) {
        const pill = document.createElement('span');
        pill.className = 'resource-pill';
        pill.textContent = `${res}: ${amt}`;
        resPills.appendChild(pill);
    }

    // Buildings
    const bList = document.getElementById('state-detail-buildings');
    bList.innerHTML = '';
    if ((stateData.buildings || []).length === 0) {
        bList.innerHTML = '<div class="empty-msg">Chưa có công trình.</div>';
    }
    for (const b of (stateData.buildings || [])) {
        const row = document.createElement('div');
        row.className = 'building-row';
        row.innerHTML = `<span>${b.type}</span><span>Lv.${b.level}</span>`;
        bList.appendChild(row);
    }

    // Build buttons
    document.querySelectorAll('.build-btn').forEach(btn => {
        btn.onclick = () => {
            const btype = btn.dataset.btype;
            gameState = pyodideLoaded ? PyBridge.buildInState(selectedStateName, btype) : gameState;
            updateHUD();
            openStateDetail(gameState?.player_states?.find(s => s.name === selectedStateName) || stateData);
            showToast(`🏗 Xây ${btype} tại ${stateData.display_name || stateData.name}`, 'success');
        };
    });

    bp.classList.add('active');
    p.classList.add('active');
}

// ── Diplomacy panel ───────────────────────────────────────────────────────────
function populateDiploList(search = '') {
    const container = document.getElementById('diplo-countries-list');
    container.innerHTML = '';

    const allCountries = gameState?.leaderboard || [];
    const playerTag = gameState?.player_tag;
    const playerRels = gameState?.player?.relations || {};

    let countries = allCountries.filter(c => c.tag !== playerTag);
    if (search) {
        const q = search.toLowerCase();
        countries = countries.filter(c => c.name.toLowerCase().includes(q) || c.tag.toLowerCase().includes(q));
    }

    for (const c of countries.slice(0, 60)) {
        const rel = playerRels[c.tag] ?? 0;
        const row = document.createElement('div');
        row.className = 'diplo-row';
        const relCls = rel >= 0 ? 'positive' : 'negative';
        row.innerHTML = `
            <img src="data/flags/Flag_${c.tag}.png" alt="${c.tag}" onerror="this.style.background='#333'">
            <span class="diplo-row-name">${c.name}</span>
            <span class="diplo-row-rel ${relCls}">${rel >= 0 ? '+' : ''}${rel}</span>
        `;
        row.addEventListener('click', () => {
            selectedDiploTag = c.tag;
            refreshDiploDetail(c.tag);
            document.getElementById('diplo-detail').classList.remove('hidden');
        });
        container.appendChild(row);
    }
}

function refreshDiploDetail(tag) {
    const allCountries = gameState?.leaderboard || [];
    const c = allCountries.find(x => x.tag === tag);
    if (!c) return;

    const playerRels = gameState?.player?.relations || {};
    const rel = playerRels[tag] ?? 0;

    document.getElementById('diplo-target-flag').src = `data/flags/Flag_${tag}.png`;
    document.getElementById('diplo-target-name').textContent = c.name;
    document.getElementById('diplo-target-type').textContent = getTypeName(c.country_type);
    document.getElementById('diplo-relation').textContent = (rel >= 0 ? '+' : '') + rel;
    document.getElementById('diplo-relation').style.color = rel >= 0 ? 'var(--c-green)' : 'var(--c-red)';
}

// ── War panel ─────────────────────────────────────────────────────────────────
function populateWarPanel() {
    const wars = gameState?.active_wars || [];
    const container = document.getElementById('wars-list');
    container.innerHTML = '';

    if (wars.length === 0) {
        container.innerHTML = '<div class="empty-msg">Thái bình thịnh trị.</div>';
        return;
    }

    for (const w of wars) {
        const card = document.createElement('div');
        card.className = 'war-card';
        const score = Math.max(0, Math.min(100, 50 + w.score));
        card.innerHTML = `
            <div class="war-card-enemy">⚔ vs. ${w.enemy_name} (${w.enemy_tag})</div>
            <div style="font-size:.78rem;color:var(--c-grey)">Trận đánh: ${w.battles} · Điểm chiến: ${w.score > 0 ? '+' : ''}${w.score}</div>
            <div class="war-score-bar">
                <div class="war-score-fill" style="width:${score}%"></div>
            </div>
        `;
        container.appendChild(card);
    }
}

// ── Projects panel ────────────────────────────────────────────────────────────
function populateProjectsPanel() {
    const p = gameState?.player;
    if (!p) return;

    // Active project
    const activeBox = document.getElementById('active-project-card');
    if (p.active_project) {
        const proj = PROJECTS[p.active_project];
        const pct = p.project_time_needed > 0 ? Math.round((p.project_progress / p.project_time_needed) * 100) : 0;
        activeBox.innerHTML = `
            <div style="font-family:'EB Garamond',serif;font-weight:700;color:var(--c-gold);margin-bottom:6px">${proj?.name || p.active_project}</div>
            <div style="font-size:.78rem;color:var(--c-grey);margin-bottom:8px">Tiến trình: ${p.project_progress}/${p.project_time_needed} tháng (${pct}%)</div>
            <div class="project-progress-bar">
                <div class="project-progress-fill" style="width:${pct}%"></div>
            </div>
        `;
    } else {
        activeBox.innerHTML = '<div class="empty-msg">Chưa có dự án nào đang chạy.</div>';
    }

    // Available projects
    const container = document.getElementById('available-projects-list');
    container.innerHTML = '';
    const completed = p.completed_projects || [];

    for (const [key, proj] of Object.entries(PROJECTS)) {
        if (completed.includes(key)) continue;
        const card = document.createElement('div');
        card.className = 'project-card';
        card.innerHTML = `
            <div class="project-card-name">${proj.name}</div>
            <div class="project-card-cost">Chi phí: £${proj.cost}</div>
            <div class="project-card-desc">${proj.desc}</div>
            <button class="project-start-btn" data-key="${key}">▶ Triển khai</button>
        `;
        container.appendChild(card);
    }

    container.querySelectorAll('.project-start-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.key;
            const proj = PROJECTS[key];
            if (gameState.player.treasury < proj.cost) {
                showToast(`Cần £${proj.cost} để triển khai`, 'error');
                return;
            }
            gameState = pyodideLoaded ? PyBridge.startProject(key) : gameState;
            updateHUD();
            populateProjectsPanel();
            showToast(`🚀 Bắt đầu: ${proj.name}`, 'success');
        });
    });
}

// ── Ranking panel ─────────────────────────────────────────────────────────────
function populateRankingPanel() {
    const lb = gameState?.leaderboard || [];
    const container = document.getElementById('ranking-list');
    container.innerHTML = '';

    lb.forEach((c, idx) => {
        const isPlayer = c.tag === gameState?.player_tag;
        const row = document.createElement('div');
        row.className = 'rank-row' + (isPlayer ? ' player-row' : '');
        row.innerHTML = `
            <span class="rank-num">${idx+1}</span>
            <img class="rank-flag" src="data/flags/Flag_${c.tag}.png" alt="${c.tag}" onerror="this.style.background='#333'">
            <span class="rank-name">${c.name}</span>
            <span class="rank-prestige">${c.prestige?.toFixed(0)}</span>
        `;
        container.appendChild(row);
    });
}

// ── Province info ─────────────────────────────────────────────────────────────
function showProvInfo(stateData) {
    const panel = document.getElementById('prov-info-panel');
    const owner = stateData.owner;
    const country = window._countriesData?.[owner];

    document.getElementById('prov-info-state-name').textContent = stateData.display_name || stateData.name || '—';
    document.getElementById('prov-info-owner').textContent = country?.name || owner || '—';

    const flagEl = document.getElementById('prov-info-flag');
    if (owner) {
        flagEl.src = `data/flags/Flag_${owner}.png`;
        flagEl.onerror = () => { flagEl.style.background = country?.color ? `rgb(${country.color.join(',')})` : '#333'; };
    }

    document.getElementById('prov-info-pop').textContent = stateData.population ? `${fmtNum(stateData.population)}M` : '—';

    const resPills = document.getElementById('prov-info-resources');
    resPills.innerHTML = '';
    for (const [res, amt] of Object.entries(stateData.capped_resources || stateData.resources || {})) {
        const pill = document.createElement('span');
        pill.className = 'resource-pill';
        pill.textContent = `${res}: ${amt}`;
        resPills.appendChild(pill);
    }

    // Set up diplomacy action
    const diploSection = document.getElementById('prov-info-diplo-section');
    const diploBtn = document.getElementById('prov-info-diplo-btn');
    const playerTag = gameState?.player_tag;

    const isValidCountry = owner && owner !== 'SEA' && owner !== 'LAKE' && owner !== 'Không có / Đất trống';
    const isForeign = isValidCountry && owner !== playerTag;

    const ownerRow = document.querySelector('.state-owner-row');
    if (ownerRow) {
        if (isForeign) {
            ownerRow.classList.add('clickable');
            ownerRow.title = 'Mở Ngoại Giao';
            ownerRow.onclick = () => {
                const tabBtn = document.querySelector(`.tab-btn[data-panel="diplo-panel"]`);
                togglePanel('diplo-panel', tabBtn);
                selectedDiploTag = owner;
                refreshDiploDetail(owner);
                document.getElementById('diplo-detail').classList.remove('hidden');
            };
        } else {
            ownerRow.classList.remove('clickable');
            ownerRow.removeAttribute('title');
            ownerRow.onclick = null;
        }
    }

    if (isForeign && diploSection && diploBtn) {
        diploSection.classList.remove('hidden');
        diploBtn.onclick = () => {
            const tabBtn = document.querySelector(`.tab-btn[data-panel="diplo-panel"]`);
            togglePanel('diplo-panel', tabBtn);
            selectedDiploTag = owner;
            refreshDiploDetail(owner);
            document.getElementById('diplo-detail').classList.remove('hidden');
        };
    } else if (diploSection) {
        diploSection.classList.add('hidden');
    }

    panel.classList.remove('hidden');
}

// ── Save/Load ─────────────────────────────────────────────────────────────────
function populateSaves() {
    const saves = PyBridge.listSaves();
    const container = document.getElementById('saves-list');
    container.innerHTML = '';

    if (saves.length === 0) {
        container.innerHTML = '<div class="empty-msg">Chưa có bản lưu nào.</div>';
        return;
    }

    for (const s of saves) {
        const card = document.createElement('div');
        card.className = 'save-card';
        card.innerHTML = `
            <div class="save-card-info">
                <div class="save-card-name">${s.name}</div>
                <div class="save-card-meta">${s.player} · ${s.date?.short || ''} · ${new Date(s.timestamp).toLocaleDateString('vi')}</div>
            </div>
            <button class="save-load-btn" data-name="${s.name}">Tải</button>
        `;
        container.appendChild(card);
    }
}

// ── Speed control ─────────────────────────────────────────────────────────────
const SPEED_INTERVALS = { 1: 1200, 2: 500, 3: 180 };

function setAutoSpeed(speed) {
    stopAutoRun();
    autoRunSpeed = speed;
    document.querySelectorAll('.speed-btn').forEach(b => b.classList.remove('active'));

    if (speed === 0) {
        document.getElementById('speed-pause').classList.add('active');
        return;
    }
    document.getElementById(`speed-${speed}`).classList.add('active');
    autoRunTimer = setInterval(nextTurn, SPEED_INTERVALS[speed]);
}

function stopAutoRun() {
    if (autoRunTimer) { clearInterval(autoRunTimer); autoRunTimer = null; }
}

// ── Map mode ──────────────────────────────────────────────────────────────────
function setMapMode(mode) {
    mapRenderer.mapMode = mode;
    document.querySelectorAll('.map-mode-btn').forEach(b => b.classList.remove('active'));
    document.getElementById(`map-mode-${mode.slice(0,3)}`).classList.add('active');
    mapRenderer.renderPolitical(gameState);
    mapRenderer.invalidateCache();
}

// ── Keyboard ──────────────────────────────────────────────────────────────────
function handleKeydown(e) {
    if (e.target.tagName === 'INPUT') return;
    const panelMap = { p:'politics-panel', b:'build-panel', v:'diplo-panel', w:'war-panel', f:'projects-panel', r:'ranking-panel' };
    const key = e.key.toLowerCase();

    if (key === ' ') { e.preventDefault(); autoRunSpeed > 0 ? setAutoSpeed(0) : setAutoSpeed(1); return; }
    if (key === '1') { setMapMode('political'); return; }
    if (key === '3') { setMapMode('epidemic'); return; }
    if (key === 'escape') {
        closeAllPanels();
        document.getElementById('event-modal').classList.add('hidden');
        document.getElementById('help-modal').classList.add('hidden');
        return;
    }

    const panelId = panelMap[key];
    if (panelId) {
        const tabBtn = document.querySelector(`.tab-btn[data-panel="${panelId}"]`);
        togglePanel(panelId, tabBtn);
    }
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg, type = 'info', duration = 3000) {
    const c = document.getElementById('toast-container');
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    t.textContent = msg;
    c.appendChild(t);
    setTimeout(() => { t.style.opacity = '0'; t.style.transform = 'translateX(16px)'; t.style.transition = '.3s'; setTimeout(() => t.remove(), 350); }, duration);
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function fmtNum(n) {
    if (n == null) return '—';
    n = parseFloat(n);
    if (Math.abs(n) >= 1000) return (n/1000).toFixed(1) + 'K';
    return n.toFixed(n < 10 ? 1 : 0);
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ── Start ─────────────────────────────────────────────────────────────────────
boot();
