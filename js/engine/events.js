// js/engine/events.js

const SIMPLE_EVENTS = [
    {
        id: "harvest_good",
        title: "🌾 Mùa màng bội thu",
        desc: "Nông dân cả nước được mùa lớn, kho lương đầy ắp.",
        condition: (c) => c.population > 1,
        effect: (c) => { c.gdp *= 1.03; },
        effect_text: "GDP +3%",
        weight: 10,
        icon: "event_harvest"
    },
    {
        id: "harvest_bad",
        title: "🌧️ Khủng hoảng Mất mùa",
        desc: "Thiên tai hạn hán nghiêm trọng hoành hành khắp cả nước, nông dân mất mùa, kho lương trống rỗng. Dân chúng kêu than khắp nơi.",
        condition: (c) => c.population > 1,
        options: [
            {
                name: "Mở kho thóc cứu trợ khẩn cấp",
                effect_desc: "Kho bạc -40£, Dân số không đổi",
                action_type: "harvest_relief"
            },
            {
                name: "Mặc kệ dòng đời đẩy đưa",
                effect_desc: "Dân số -3%, Uy tín -5",
                action_type: "harvest_ignore"
            },
            {
                name: "Trưng thu cưỡng chế thóc lúa",
                effect_desc: "Kho bạc +20£, Dân số -5%, Uy tín -15",
                action_type: "harvest_exploit"
            }
        ],
        effect_text: "Ứng phó với mất mùa",
        weight: 6,
        icon: "event_famine"
    },
    {
        id: "gold_rush",
        title: "⛏️ Phát hiện vàng!",
        desc: "Thợ đào vàng tìm thấy mỏ vàng lớn ở vùng đất phía Tây.",
        condition: (c) => true,
        effect: (c) => { c.treasury += c.gdp * 0.1; },
        effect_text: "Kho bạc +10% GDP",
        weight: 4,
        icon: "event_gold"
    },
    {
        id: "revolt",
        title: "⚔️ Nổi loạn trong nước",
        desc: "Một nhóm nổi dậy chiếm giữ tỉnh biên giới phía Nam.",
        condition: (c) => c.army_size > 0,
        effect: (c) => { c.prestige = Math.max(0.0, c.prestige - 5); },
        effect_text: "Uy tín -5",
        weight: 5,
        icon: "event_revolt"
    },
    {
        id: "trade_boom",
        title: "📈 Thương mại phát triển",
        desc: "Các tuyến thương mại mở rộng, thương nhân ùn ùn kéo đến.",
        condition: (c) => c.gdp > 50,
        effect: (c) => { c.treasury += 20; },
        effect_text: "Kho bạc +20£",
        weight: 8,
        icon: "event_trade"
    },
    {
        id: "plague_simple",
        title: "🦠 Dịch bệnh bùng phát",
        desc: "Bệnh dịch lan rộng khắp các thành phố lớn.",
        condition: (c) => c.population > 5,
        effect: (c) => { c.population = Math.max(0.1, c.population * 0.98); },
        effect_text: "Dân số -2%",
        weight: 3,
        icon: "event_plague"
    },
    {
        id: "great_reform",
        title: "📜 Cải cách lớn",
        desc: "Quốc hội thông qua đạo luật cải cách quan trọng, lòng dân phấn khởi.",
        condition: (c) => c.treasury > 100,
        effect: (c) => { 
            c.prestige += 10;
            c.treasury = Math.max(0.0, c.treasury - 50);
        },
        effect_text: "Uy tín +10, Kho bạc -50£",
        weight: 4,
        icon: "event_reform"
    },
    {
        id: "military_parade",
        title: "🎖️ Cuộc diễu binh hoành tráng",
        desc: "Quân đội diễu binh qua thủ đô, khí thế hừng hực.",
        condition: (c) => c.army_size >= 10,
        effect: (c) => { c.prestige += 5; },
        effect_text: "Uy tín +5",
        weight: 6,
        icon: "event_military"
    },
    {
        id: "industrial_innovation",
        title: "🏭 Đổi mới công nghiệp",
        desc: "Một phát minh mới giúp tăng năng suất nhà máy.",
        condition: (c) => c.gdp > 100,
        effect: (c) => { c.gdp *= 1.05; },
        effect_text: "GDP +5%",
        weight: 7,
        icon: "event_industry"
    },
    {
        id: "diplomatic_victory",
        title: "🤝 Thắng lợi ngoại giao",
        desc: "Các nhà ngoại giao của ta đạt được thỏa thuận có lợi.",
        condition: (c) => c.relations && Object.keys(c.relations).length > 0,
        effect: (c) => { c.prestige += 8; },
        effect_text: "Uy tín +8",
        weight: 5,
        icon: "event_diplomacy"
    }
];

function isHistoricalEventTriggered(ev, country, gameState) {
    let trigger = ev.trigger || {};
    
    // Year check
    if (trigger.year !== undefined && gameState.current_date.year !== trigger.year) {
        return false;
    }
    if (trigger.year_min !== undefined && gameState.current_date.year < trigger.year_min) {
        return false;
    }
    if (trigger.year_max !== undefined && gameState.current_date.year > trigger.year_max) {
        return false;
    }

    // Country tag check
    if (trigger.country !== undefined && trigger.country !== country.tag) {
        return false;
    }

    // Tech check
    if (trigger.technology !== undefined) {
        if (!country.technologies || !country.technologies.includes(trigger.technology)) {
            return false;
        }
    }

    // State check
    if (trigger.has_state !== undefined) {
        let state = gameState.states[trigger.has_state];
        if (!state || state.owner !== country.tag) {
            return false;
        }
    }

    // Relations check
    if (trigger.relations_with !== undefined) {
        let val = (country.relations && country.relations[trigger.relations_with]) || 0;
        if (val <= (trigger.relations_min || 0)) {
            return false;
        }
    }

    return true;
}

function checkEvents(country, gameState) {
    // 20% chance per month
    if (Math.random() > 0.2) {
        return null;
    }

    // Try historical events (30% of the time)
    if (gameState.compiled_events && Math.random() < 0.3) {
        for (let evId in gameState.compiled_events) {
            // Prevent duplicate historical event fires if tracked
            if (gameState.fired_events && gameState.fired_events.includes(evId)) {
                continue;
            }
            let ev = gameState.compiled_events[evId];
            if (isHistoricalEventTriggered(ev, country, gameState)) {
                if (!gameState.fired_events) gameState.fired_events = [];
                gameState.fired_events.push(evId);
                return ev;
            }
        }
    }

    // Fallback to simple random events
    let eligible = SIMPLE_EVENTS.filter(e => e.condition(country));
    if (eligible.length === 0) return null;

    let totalWeight = eligible.reduce((acc, e) => acc + e.weight, 0);
    let roll = Math.random() * totalWeight;
    let currentWeight = 0;
    let event = eligible[0];

    for (let i = 0; i < eligible.length; i++) {
        currentWeight += eligible[i].weight;
        if (roll <= currentWeight) {
            event = eligible[i];
            break;
        }
    }

    let options = null;
    if (event.options) {
        options = event.options.map((opt, i) => ({
            index: i,
            name: opt.name,
            effect_desc: opt.effect_desc,
            action_type: opt.action_type
        }));
    }

    return {
        type: "simple",
        id: event.id,
        title: event.title,
        desc: event.desc,
        effect_text: event.effect_text,
        icon: event.icon,
        options: options
    };
}

function applyEventOption(gameState, event, optionIdx) {
    let player = gameState.player_country;
    if (!player) return "Không có thay đổi";

    if (event.type === "simple") {
        let simpleEv = SIMPLE_EVENTS.find(e => e.id === event.id);
        if (simpleEv) {
            if (simpleEv.options && optionIdx !== undefined) {
                let opt = simpleEv.options[optionIdx];
                if (opt.action_type === "harvest_relief") {
                    player.treasury = Math.max(0.0, player.treasury - 40);
                } else if (opt.action_type === "harvest_ignore") {
                    player.population = Math.max(0.1, player.population * 0.97);
                    player.prestige = Math.max(0.0, player.prestige - 5);
                } else if (opt.action_type === "harvest_exploit") {
                    player.treasury += 20;
                    player.population = Math.max(0.1, player.population * 0.95);
                    player.prestige = Math.max(0.0, player.prestige - 15);
                }
                return opt.effect_desc;
            } else if (simpleEv.effect) {
                simpleEv.effect(player);
                return simpleEv.effect_text;
            }
        }
    } else {
        // Historical event options application
        let opt = event.options[optionIdx];
        if (opt && opt.effect) {
            let effect = opt.effect;
            let results = [];
            
            if (effect.prestige !== undefined) {
                player.prestige += effect.prestige;
                results.push(`Uy tín ${effect.prestige >= 0 ? '+' : ''}${effect.prestige}`);
            }
            if (effect.treasury !== undefined) {
                player.treasury += effect.treasury;
                results.push(`Kho bạc ${effect.treasury >= 0 ? '+' : ''}${effect.treasury}£`);
            }
            if (effect.population !== undefined) {
                player.population *= (1 + effect.population / 100);
                results.push(`Dân số ${effect.population >= 0 ? '+' : ''}${effect.population}%`);
            }
            if (effect.tax_rate !== undefined) {
                let oldRate = player.tax_rate;
                player.tax_rate = Math.max(0.05, Math.min(0.4, player.tax_rate + effect.tax_rate));
                results.push(`Thuế suất ${player.tax_rate - oldRate >= 0 ? '+' : ''}${Math.round((player.tax_rate - oldRate) * 100)}%`);
            }
            if (effect.government !== undefined) {
                player.government = effect.government;
                results.push(`Chính phủ -> ${effect.government}`);
            }
            if (effect.change_relations !== undefined) {
                let rel = effect.change_relations;
                let target = rel.country;
                let val = rel.value;
                if (gameState.countries[target]) {
                    if (!player.relations) player.relations = {};
                    player.relations[target] = Math.max(-100, Math.min(100, (player.relations[target] || 0) + val));
                    results.push(`Quan hệ với ${target} ${val >= 0 ? '+' : ''}${val}`);
                }
            }
            if (effect.gdp_multiplier !== undefined) {
                player.gdp *= effect.gdp_multiplier;
                results.push(`GDP ${effect.gdp_multiplier - 1 >= 0 ? '+' : ''}${Math.round((effect.gdp_multiplier - 1) * 100)}%`);
            }
            
            return results.join(", ") || "Không có thay đổi";
        }
    }
    return "Sự kiện đã áp dụng";
}
