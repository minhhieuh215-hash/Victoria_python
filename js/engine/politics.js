// js/engine/politics.js

const GOVERNMENT_TYPES = {
    "default":           { name: "Mặc định", tax_bonus: 0.00, pop_happiness: 0.0,  prestige_gain: 0.1 },
    "absolute_monarchy": { name: "Quân chủ chuyên chế", tax_bonus: 0.05, pop_happiness: -0.1, prestige_gain: 0.2 },
    "republic":          { name: "Cộng hòa", tax_bonus: -0.02, pop_happiness: 0.2,  prestige_gain: 0.1 },
    "dictatorship":      { name: "Độc tài", tax_bonus: 0.08, pop_happiness: -0.2, prestige_gain: 0.0 },
    "theocracy":         { name: "Thần quyền", tax_bonus: 0.03, pop_happiness: 0.1,  prestige_gain: 0.3 },
    "communist":         { name: "Cộng sản", tax_bonus: 0.10, pop_happiness: -0.3, prestige_gain: -0.1 },
    "fascist":           { name: "Phát xít", tax_bonus: 0.07, pop_happiness: -0.25, prestige_gain: 0.0 }
};

const GOVT_LABELS = {
    "default": "Chính phủ lâm thời",
    "absolute_monarchy": "Quân chủ Chuyên chế",
    "republic": "Cộng hòa Dân chủ",
    "dictatorship": "Chế độ Độc tài",
    "theocracy": "Nhà nước Thần quyền",
    "communist": "Cộng hòa Xô Viết",
    "fascist": "Nhà nước Độc tài Quốc gia"
};

class InterestGroup {
    constructor(name, ideology, popsSupported) {
        this.name = name;
        this.ideology = ideology;
        this.pops_supported = popsSupported;
        this.clout = 0.0;
        this.opinion = 0;
        this.in_government = false;
    }

    calculateClout(country) {
        let total = 0;
        if (country.pops) {
            country.pops.forEach(pop => {
                if (this.pops_supported.includes(pop.type)) {
                    total += pop.size * (pop.political_power || 1);
                }
            });
        }
        this.clout = Math.min(100, (total / Math.max(country.population, 1)) * 100);
        return this.clout;
    }
}

function updateRegimeFromLaws(country) {
    if (!country.active_laws) country.active_laws = {};
    let govPrinciple = country.active_laws["Governance Principles"] || "Monarchy";
    let distPower = country.active_laws["Distribution of Power"] || "Autocracy";

    let newGov = "default";
    if (govPrinciple === "Monarchy" || govPrinciple === "Social Monarchy") {
        newGov = "absolute_monarchy";
    } else if (govPrinciple === "Presidential Republic" || govPrinciple === "Parliamentary Republic") {
        if (distPower === "Autocracy") {
            newGov = "dictatorship";
        } else {
            newGov = "republic";
        }
    } else if (govPrinciple === "Theocracy") {
        newGov = "theocracy";
    } else if (govPrinciple === "Council Republic") {
        newGov = "communist";
    } else if (govPrinciple === "Corporate State") {
        newGov = "fascist";
    } else if (govPrinciple === "Chiefdom" || govPrinciple === "Colonial Administration") {
        newGov = "default";
    }

    country.government = newGov;
}

function applyGovernmentBonus(country, playerTag, gameState) {
    let govKey = country.government || "default";
    let gov = GOVERNMENT_TYPES[govKey] || GOVERNMENT_TYPES["default"];
    
    // Base tax adjustment
    country.tax_rate = Math.max(0.05, Math.min(0.40, 0.15 + gov.tax_bonus));

    // Prestige gains
    let prestigeGain = gov.prestige_gain;
    let difficulty = gameState ? (gameState.difficulty || 'normal') : 'normal';
    if (playerTag && country.tag === playerTag) {
        if (difficulty === 'easy') prestigeGain *= 1.2;
        else if (difficulty === 'hard') prestigeGain *= 0.8;
    } else {
        if (difficulty === 'hard') prestigeGain *= 1.2;
    }

    country.prestige += prestigeGain;
}

function monthlyPoliticsTick(countries, playerTag, gameState) {
    for (let tag in countries) {
        let country = countries[tag];
        if (country.type === 'decentralized' || country.type === 'unrecognized' && country.states && Object.keys(country.states).length === 0) {
            continue; // Skip inactive / colonizable tags
        }

        // Apply regime modifiers
        updateRegimeFromLaws(country);
        applyGovernmentBonus(country, playerTag, gameState);

        // AI recruitment loop
        if (tag !== playerTag && country.treasury > 200 && Math.random() < 0.05) {
            country.army_size += 5;
            country.treasury -= 50;
        }
    }
}
