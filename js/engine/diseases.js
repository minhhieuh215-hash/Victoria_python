// js/engine/diseases.js

const DISEASE_TEMPLATES = [
    {
        name: "Đậu mùa (Smallpox)",
        beginning_year: 1800,
        end_year: 2000,
        duration_min: 5,
        duration_extra: 12,
        outbreak_chance: 0.02,
        death_rate_min: 0.003,
        death_rate_max: 0.012,
        devastation_increase: 0.15,
        color: [87, 219, 75],
        desc: "Bệnh đậu mùa lây lan mạnh qua đường hô hấp, gây sốt cao và phát ban đỏ khắp cơ thể."
    },
    {
        name: "Sởi (Measles)",
        beginning_year: 1800,
        end_year: 2000,
        duration_min: 4,
        duration_extra: 10,
        outbreak_chance: 0.02,
        death_rate_min: 0.001,
        death_rate_max: 0.006,
        devastation_increase: 0.08,
        color: [255, 183, 25],
        desc: "Bệnh sởi bùng phát ở các khu vực đông dân cư, ảnh hưởng lớn đến trẻ em và lực lượng lao động."
    },
    {
        name: "Lao phổi (Tuberculosis)",
        beginning_year: 1800,
        end_year: 2000,
        duration_min: 6,
        duration_extra: 16,
        outbreak_chance: 0.015,
        death_rate_min: 0.002,
        death_rate_max: 0.008,
        devastation_increase: 0.12,
        color: [8, 97, 56],
        desc: "Bệnh lao tàn phá các khu vực đô thị chật hẹp, khiến thể trạng người bệnh suy yếu dần."
    },
    {
        name: "Kiết lỵ (Dysentery)",
        beginning_year: 1800,
        end_year: 2000,
        duration_min: 4,
        duration_extra: 8,
        outbreak_chance: 0.02,
        death_rate_min: 0.0015,
        death_rate_max: 0.005,
        devastation_increase: 0.05,
        color: [4, 78, 147],
        desc: "Dịch tả lây lan qua nguồn nước ô nhiễm, hoành hành tại các khu trại lính và khu phố nghèo."
    },
    {
        name: "Sốt vàng da (Yellow Fever)",
        beginning_year: 1800,
        end_year: 1910,
        duration_min: 5,
        duration_extra: 10,
        outbreak_chance: 0.015,
        death_rate_min: 0.004,
        death_rate_max: 0.015,
        devastation_increase: 0.18,
        color: [232, 104, 39],
        desc: "Căn bệnh nhiệt đới do muỗi truyền bệnh, gây tổn hại gan nặng nề tại các vùng đầm lầy ven biển."
    },
    {
        name: "Cúm mùa (Influenza)",
        beginning_year: 1800,
        end_year: 2000,
        duration_min: 3,
        duration_extra: 8,
        outbreak_chance: 0.03,
        death_rate_min: 0.0005,
        death_rate_max: 0.002,
        devastation_increase: 0.03,
        color: [202, 215, 199],
        desc: "Dịch cúm lan truyền nhanh chóng theo mùa gió, gây ảnh hưởng diện rộng nhưng tỷ lệ tử vong thấp."
    },
    {
        name: "Cái chết đen (Plague)",
        beginning_year: 1800,
        end_year: 1900,
        duration_min: 8,
        duration_extra: 20,
        outbreak_chance: 0.005,
        death_rate_min: 0.01,
        death_rate_max: 0.04,
        devastation_increase: 0.3,
        color: [117, 30, 124],
        desc: "Trận dịch hạch tàn khốc lây lan qua bọ chét và chuột, gieo rắc nỗi kinh hoàng và chết chóc khủng khiếp."
    }
];

function monthlyDiseaseTick(gameState) {
    if (!gameState.active_epidemics) gameState.active_epidemics = {};

    // 1. Tick active epidemics
    let activeKeys = Object.keys(gameState.active_epidemics);
    activeKeys.forEach(dName => {
        let epi = gameState.active_epidemics[dName];
        epi.turns_left -= 1;

        if (epi.turns_left <= 0) {
            delete gameState.active_epidemics[dName];
            gameState.event_queue.push({
                title: "DỊCH BỆNH KẾT THÚC",
                desc: `Trận đại dịch '${dName}' hoành hành bấy lâu nay cuối cùng đã bị đẩy lùi hoàn toàn.`,
                type: "simple",
                effect_text: "Thở phào nhẹ nhõm"
            });
            gameState.needs_map_update = true;
            return;
        }

        // Spread to neighboring provinces
        let currentInfected = Array.from(epi.provinces);
        let newInfections = [];

        currentInfected.forEach(provId => {
            let prov = gameState.provinces[provId];
            if (!prov) return;
            
            // In JS, prov.neighbors is list of neighboring province IDs
            let neighbors = prov.neighbors || [];
            neighbors.forEach(neighborId => {
                if (epi.provinces.has(neighborId) || newInfections.includes(neighborId)) {
                    return;
                }
                let neighborProv = gameState.provinces[neighborId];
                if (neighborProv && !neighborProv.is_sea && !neighborProv.is_lake) {
                    let spreadChance = 0.12 * (epi.spread_modifier || 1.0);
                    if (Math.random() < spreadChance) {
                        newInfections.push(neighborId);
                    }
                }
            });
        });

        if (newInfections.length > 0) {
            newInfections.forEach(id => epi.provinces.add(id));
            gameState.needs_map_update = true;
        }
    });

    // 2. Outbreak check
    let activeCount = Object.keys(gameState.active_epidemics).length;
    if (activeCount === 0 && Math.random() < 0.04) {
        let currentYear = gameState.current_date.year;
        let eligible = DISEASE_TEMPLATES.filter(d => d.beginning_year <= currentYear && currentYear <= d.end_year);

        if (eligible.length > 0) {
            // Pick a disease weighted by outbreak chance
            let totalWeight = eligible.reduce((acc, d) => acc + d.outbreak_chance, 0);
            let roll = Math.random() * totalWeight;
            let currentWeight = 0;
            let disease = eligible[0];

            for (let i = 0; i < eligible.length; i++) {
                currentWeight += eligible[i].outbreak_chance;
                if (roll <= currentWeight) {
                    disease = eligible[i];
                    break;
                }
            }

            // Find a center province with a valid owner
            let landProvinces = [];
            for (let id in gameState.provinces) {
                let p = gameState.provinces[id];
                if (!p.is_sea && !p.is_lake && p.owner && p.owner !== "SEA" && p.owner !== "LAKE" && p.owner !== "Không có / Đất trống") {
                    landProvinces.push(p);
                }
            }

            if (landProvinces.length > 0) {
                let outbreakCenter = landProvinces[Math.floor(Math.random() * landProvinces.length)];
                let infectedSet = new Set();
                infectedSet.add(outbreakCenter.id);

                // Add 1-2 neighbors
                let neighbors = outbreakCenter.neighbors || [];
                for (let i = 0; i < neighbors.length; i++) {
                    let nId = neighbors[i];
                    let nProv = gameState.provinces[nId];
                    if (nProv && !nProv.is_sea && !nProv.is_lake && Math.random() < 0.5) {
                        infectedSet.add(nId);
                        if (infectedSet.size >= 3) break;
                    }
                }

                let duration = disease.duration_min + Math.floor(Math.random() * (disease.duration_extra + 1));
                let dName = disease.name;

                gameState.active_epidemics[dName] = {
                    provinces: infectedSet,
                    turns_left: duration,
                    template: disease,
                    spread_modifier: 1.0,
                    death_rate_modifier: 1.0,
                    player_notified: false
                };
                gameState.needs_map_update = true;

                // Notify player of outbreak
                let ownerDisp = gameState.countries[outbreakCenter.owner] ? gameState.countries[outbreakCenter.owner].name : outbreakCenter.owner;
                gameState.event_queue.push({
                    title: "ĐẠI DỊCH BÙNG PHÁT!",
                    desc: `Đại dịch '${dName}' nguy hiểm đã bùng phát tại vùng lãnh thổ của ${ownerDisp}!\n\nChi tiết: ${disease.desc}\nDự báo dịch bệnh sẽ kéo dài khoảng ${duration} tháng.`,
                    type: "simple",
                    effect_text: "Phòng chống dịch"
                });
            }
        }
    }

    // 3. Trigger events if disease hits player territory
    let playerTag = gameState.player_tag;
    for (let dName in gameState.active_epidemics) {
        let epi = gameState.active_epidemics[dName];
        let template = epi.template || DISEASE_TEMPLATES[0];
        let playerInfected = false;

        epi.provinces.forEach(pId => {
            let pObj = gameState.provinces[pId];
            if (pObj && pObj.owner === playerTag) {
                playerInfected = true;
            }
        });

        if (playerInfected && !epi.player_notified) {
            epi.player_notified = true;

            // Push choices to event queue
            gameState.event_queue.push({
                title: `ĐẠI DỊCH LAN ĐẾN: ${dName.toUpperCase()}!`,
                desc: `Đại dịch '${dName}' đã chính thức lây lan vào lãnh thổ nước ta!\n\nChi tiết: ${template.desc}\nChúng ta cần đưa ra các quyết sách khẩn cấp để đối phó với cuộc khủng hoảng này.`,
                type: "disease_choice",
                disease_name: dName,
                options: [
                    {
                        name: "Áp dụng cách ly các vùng nhiễm bệnh",
                        effect_desc: "Kho bạc -50£, giảm 50% tốc độ lây lan",
                        action_type: "quarantine"
                    },
                    {
                        name: "Hỗ trợ y tế & cấp dưỡng dân sinh",
                        effect_desc: "Kho bạc -80£, giảm 50% tỷ lệ tử vong",
                        action_type: "medical_support"
                    },
                    {
                        name: "Mặc kệ dịch bệnh tự sinh tự diệt",
                        effect_desc: "Uy tín -15, Đại dịch tàn phá nặng nề",
                        action_type: "ignore"
                    }
                ],
                icon: "event_plague"
            });
        }
    }

    // 4. Apply damage to pops and increase devastation
    for (let dName in gameState.active_epidemics) {
        let epi = gameState.active_epidemics[dName];
        let template = epi.template || DISEASE_TEMPLATES[0];

        let deathMin = template.death_rate_min;
        let deathMax = template.death_rate_max;
        let devInc = template.devastation_increase;

        epi.provinces.forEach(provId => {
            let prov = gameState.provinces[provId];
            if (!prov) return;

            let deathRate = (deathMin + Math.random() * (deathMax - deathMin)) * (epi.death_rate_modifier || 1.0);
            
            // Kill pop in province
            let popVal = prov.population || 50000;
            prov.population = Math.max(10, Math.floor(popVal * (1.0 - deathRate)));

            // Devastation
            let devMult = (epi.spread_modifier || 1.0) < 1.0 ? 0.5 : 1.0;
            prov.devastation = Math.min(100.0, (prov.devastation || 0.0) + devInc * 100.0 * devMult);
        });
    }

    // 5. Re-aggregate province populations into states and countries
    for (let stateName in gameState.states) {
        let state = gameState.states[stateName];
        let statePop = 0;
        
        // Accumulate pop from matching provinces
        for (let id in gameState.provinces) {
            let prov = gameState.provinces[id];
            // Match hex to state province color map
            if (state.provinces.includes(prov.hex)) {
                statePop += prov.population;
            }
        }
        state.population = statePop / 1000000.0; // In millions
    }

    for (let tag in gameState.countries) {
        let country = gameState.countries[tag];
        let totalPop = 0;
        for (let sName in gameState.states) {
            let s = gameState.states[sName];
            if (s.owner === tag) {
                totalPop += s.population;
            }
        }
        country.population = totalPop;
    }
}

function handleDiseaseChoice(gameState, optionIdx, diseaseName) {
    let player = gameState.player_country;
    let epi = gameState.active_epidemics[diseaseName];
    if (!player || !epi) return;

    if (optionIdx === 0) { // quarantine
        player.treasury = Math.max(0.0, player.treasury - 50);
        epi.spread_modifier = 0.5;
    } else if (optionIdx === 1) { // medical support
        player.treasury = Math.max(0.0, player.treasury - 80);
        epi.death_rate_modifier = 0.5;
    } else if (optionIdx === 2) { // ignore
        player.prestige = Math.max(0.0, player.prestige - 15);
    }
}
