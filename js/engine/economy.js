// js/engine/economy.js

class Market {
    static BASE_PRICES = {
        "grain": 2.0, "fish": 2.5, "meat": 4.0, "fruit": 3.0,
        "wood": 3.0, "coal": 4.0, "iron": 8.0, "steel": 15.0,
        "fabric": 5.0, "clothes": 12.0, "glass": 10.0,
        "tools": 12.0, "paper": 6.0, "furniture": 10.0,
        "opium": 20.0, "tea": 8.0, "coffee": 7.0, "sugar": 6.0,
        "oil": 15.0, "rubber": 18.0, "electricity": 25.0
    };

    constructor() {
        this.prices = { ...Market.BASE_PRICES };
        this.supply = {};
        this.demand = {};
        for (let good in Market.BASE_PRICES) {
            this.supply[good] = 1000.0;
            this.demand[good] = 1000.0;
        }
    }

    get_price(good) {
        return this.prices[good] || 1.0;
    }

    update_monthly(countries) {
        // Reset supply/demand
        for (let good in this.prices) {
            this.supply[good] = Math.max(100, this.supply[good] * 0.7);
            this.demand[good] = Math.max(100, this.demand[good] * 0.7);
        }

        // Accumulate from countries
        for (let tag in countries) {
            let country = countries[tag];
            if (country.production) {
                for (let good in country.production) {
                    this.supply[good] = (this.supply[good] || 0) + (country.production[good] || 0);
                }
            }
            if (country.consumption) {
                for (let good in country.consumption) {
                    this.demand[good] = (this.demand[good] || 0) + (country.consumption[good] || 0);
                }
            }
        }

        // Update prices
        for (let good in this.prices) {
            let ratio = this.demand[good] / Math.max(this.supply[good], 1);
            let target = Market.BASE_PRICES[good] * (0.5 + ratio * 0.5);
            target = Math.max(0.2 * Market.BASE_PRICES[good], Math.min(5.0 * Market.BASE_PRICES[good], target));
            this.prices[good] = Math.round((this.prices[good] * 0.8 + target * 0.2) * 100) / 100;
        }
    }
}

function calculateCountryGdp(country) {
    // base GDP from population (0.5 per million)
    let baseGdp = country.population * 0.5;

    // GDP from industrial production
    let industrialGdp = 0;
    if (country.production) {
        for (let good in country.production) {
            industrialGdp += (country.production[good] || 0) * 2;
        }
    }

    // Project: Industrial Subsidies (+10% industrial GDP)
    if (country.completed_projects && country.completed_projects.includes("industrial_subsidies")) {
        industrialGdp *= 1.10;
    }

    // Bonus from literacy (education)
    let literacyBonus = 1 + (country.literacy * 0.5);

    // Bonus from tech
    let techBonus = 1 + ((country.technologies ? country.technologies.length : 0) * 0.05);

    // Project multipliers
    let projectMult = 1.0;
    if (country.completed_projects) {
        if (country.completed_projects.includes("transcontinental_railway")) {
            projectMult += 0.15;
        }
        if (country.completed_projects.includes("industrial_subsidies")) {
            projectMult += 0.08;
        }
    }

    return (baseGdp + industrialGdp) * literacyBonus * techBonus * projectMult;
}

function calculateTaxIncome(country) {
    // Tax based on GDP and tax rate (boosted by 1.5 for gameplay balance)
    let taxFromGdp = country.gdp * country.tax_rate * 1.5;

    // Tax from wealthy pops (simplified model)
    let popTax = 0;
    if (country.pops) {
        country.pops.forEach(pop => {
            if (pop.type === 'aristocrats' || pop.type === 'capitalists') {
                popTax += pop.size * country.tax_rate * 0.5;
            }
        });
    }

    let totalTax = taxFromGdp + popTax;

    // Project bonuses
    if (country.completed_projects) {
        if (country.completed_projects.includes("agricultural_mechanization")) {
            totalTax *= 1.05; // +5% tax efficiency
        }
        if (country.completed_projects.includes("suez_canal")) {
            totalTax += 300.0; // Suez toll (+300 gold monthly)
        }
    }

    return totalTax;
}

function calculateExpenses(country, gameState) {
    // Army upkeep (0.4 gold per 1000 army units)
    let armyCost = country.army_size * 0.4;

    // Admin cost (0.4 gold per state)
    let stateCount = country.states ? Object.keys(country.states).length : 1;
    let adminCost = stateCount * 0.4;

    // Building upkeep costs
    let buildingCost = 0;
    if (country.states) {
        for (let stateName in country.states) {
            let state = country.states[stateName];
            if (state.buildings) {
                state.buildings.forEach(b => {
                    buildingCost += b.upkeep || 0;
                });
            }
        }
    }

    // Education cost
    let educationCost = country.literacy * 5;

    return armyCost + adminCost + buildingCost + educationCost;
}

function updatePopulationGrowth(country, gameState) {
    let growthRate = 0.001; // BASE_POP_GROWTH (0.1% monthly)
    if (gameState) {
        let age = gameState.current_age || "Age of Industrialisation";
        if (age === "Age of Revolution") {
            growthRate = 0.001;
        } else if (age === "Age of Industrialisation") {
            growthRate = 0.0015;
        } else if (age === "Age of Imperialism") {
            growthRate = 0.002;
        }
    }

    // Bonus from grain/food production
    if (country.production && (country.production['grain'] || 0) > 0) {
        growthRate += 0.0005;
    }

    // Bonus from medicine tech
    if (country.technologies && country.technologies.includes('medicine')) {
        growthRate += 0.0005;
    }

    // Project: agricultural mechanization (+0.05% monthly)
    if (country.completed_projects && country.completed_projects.includes("agricultural_mechanization")) {
        growthRate += 0.0005;
    }

    // Penalty from being at war
    if (country.at_war_with && country.at_war_with.length > 0) {
        growthRate -= 0.0002;
    }

    country.population *= (1 + growthRate);

    // Limit minimum pop size
    country.population = Math.max(0.1, country.population);
}

function updateMarketPrices(market, countries) {
    if (market && market.update_monthly) {
        market.update_monthly(countries);
    }
}

function monthlyEconomyTick(countries, market, playerTag, gameState) {
    let reports = {};

    for (let tag in countries) {
        let country = countries[tag];

        if (!country.completed_projects) country.completed_projects = [];

        // Project: Education Reform (+0.05% monthly literacy growth)
        if (country.completed_projects.includes("education_reform")) {
            country.literacy = Math.min(0.95, country.literacy + 0.0005);
        }

        // 1. Calculate GDP
        let oldGdp = country.gdp;
        country.gdp = calculateCountryGdp(country);

        // 2. Income and Expenses
        let income = calculateTaxIncome(country);
        
        // Difficulty adjustments
        let difficulty = gameState ? (gameState.difficulty || 'normal') : 'normal';
        if (tag === playerTag) {
            if (difficulty === 'easy') income *= 1.2;
            else if (difficulty === 'hard') income *= 0.8;
        } else {
            if (difficulty === 'hard') income *= 1.2;
            else if (difficulty === 'easy') income *= 0.9;
        }

        let expense = calculateExpenses(country, gameState);
        let netChange = income - expense;

        // 3. Update Treasury
        country.treasury += netChange;

        // 4. Update Population Growth
        updatePopulationGrowth(country, gameState);

        // 5. AI adjustments (tax rate auto balance)
        if (tag !== playerTag) {
            if (country.treasury < 50 && country.tax_rate < 0.3) {
                country.tax_rate = Math.min(0.3, country.tax_rate + 0.01);
            } else if (country.treasury > 500 && country.tax_rate > 0.05) {
                country.tax_rate = Math.max(0.05, country.tax_rate - 0.005);
            }
        }

        // 6. Report object
        reports[tag] = {
            income: income,
            expense: expense,
            delta: netChange,
            old_gdp: oldGdp,
            new_gdp: country.gdp
        };

        // 7. Update production from buildings in states
        if (country.states) {
            country.production = {};
            // Init goods
            for (let good in Market.BASE_PRICES) {
                country.production[good] = 0;
            }

            for (let stateName in country.states) {
                let state = country.states[stateName];
                if (state.buildings) {
                    state.buildings.forEach(building => {
                        let level = building.level || 1;
                        let baseProd = building.production || (level * 10);
                        
                        if (building.type === "farm" || building.type === "rye_farm") {
                            country.production['grain'] = (country.production['grain'] || 0) + baseProd;
                            country.production['fruit'] = (country.production['fruit'] || 0) + baseProd * 0.2;
                        } else if (building.type === "livestock_ranches") {
                            country.production['grain'] = (country.production['grain'] || 0) + baseProd * 0.5;
                            country.production['fruit'] = (country.production['fruit'] || 0) + baseProd * 0.5;
                        } else if (building.type === "cotton_plantation") {
                            country.production['fabric'] = (country.production['fabric'] || 0) + baseProd;
                        } else if (building.type === "vineyard") {
                            country.production['fruit'] = (country.production['fruit'] || 0) + baseProd * 1.5;
                        } else if (building.type === "mine" || building.type === "coal_mine") {
                            country.production['coal'] = (country.production['coal'] || 0) + baseProd;
                        } else if (building.type === "iron_mine") {
                            country.production['iron'] = (country.production['iron'] || 0) + baseProd;
                        } else if (building.type === "logging_camp") {
                            country.production['fabric'] = (country.production['fabric'] || 0) + baseProd * 0.5;
                        } else if (building.type === "factory" || building.type === "food_industry") {
                            country.production['grain'] = (country.production['grain'] || 0) + baseProd * 0.5;
                            country.production['fruit'] = (country.production['fruit'] || 0) + baseProd * 0.5;
                        } else if (building.type === "textile_mill") {
                            country.production['clothes'] = (country.production['clothes'] || 0) + baseProd * 0.8;
                            country.production['fabric'] = (country.production['fabric'] || 0) + baseProd * 0.2;
                        } else if (building.type === "steel_mill") {
                            country.production['iron'] = (country.production['iron'] || 0) + baseProd * 0.4;
                            country.production['coal'] = (country.production['coal'] || 0) + baseProd * 0.2;
                        } else if (building.type === "arms_industry") {
                            country.production['clothes'] = (country.production['clothes'] || 0) + baseProd * 0.3;
                        } else if (building.type === "university") {
                            country.literacy = Math.min(0.95, country.literacy + 0.001 * level);
                        } else if (building.type === "barracks") {
                            country.army_size += 1 * level;
                        } else if (building.type === "port") {
                            country.prestige += 0.05 * level;
                        } else if (building.type === "railway") {
                            country.prestige += 0.1 * level;
                        } else if (building.type === "skyscraper") {
                            country.prestige += 0.2 * level;
                        }
                    });
                }
            }
        }
    }

    // 8. Update global market prices
    updateMarketPrices(market, countries);

    return reports;
}
