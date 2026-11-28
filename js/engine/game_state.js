// js/engine/game_state.js

class GameDate {
    static MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    static MONTH_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

    constructor(year = 1836, month = 1) {
        this.year = year;
        this.month = month;
    }

    advance() {
        this.month += 1;
        if (this.month > 12) {
            this.month = 1;
            this.year += 1;
        }
    }

    get short() {
        return `${GameDate.MONTH_NAMES[this.month - 1]} ${this.year}`;
    }

    get full() {
        return `${GameDate.MONTH_FULL[this.month - 1]} ${this.year}`;
    }
}

class GameState {
    constructor(provinces, states, countriesData, countries, market) {
        this.provinces = provinces;       // { id: Province }
        this.states = states;             // { name: State }
        this.countries_data = countriesData; // { TAG: [R,G,B] }
        this.countries = countries || {}; // { TAG: Country }
        this.market = market;

        this.current_date = new GameDate(1836, 1);
        this.player_tag = "GBR";
        this.player_mode = "default";
        this.difficulty = "normal";

        this.last_event = null;
        this.economy_report = {};

        this.active_wars = {}; // { "TAG_A-TAG_B": {score, battles_count, allies_a, allies_b, dead_a, dead_b} }
        this.event_queue = []; // Array of popups to display sequentially
        this.fired_events = []; // Track historical event IDs that have fired

        this.active_epidemics = {};
        this.current_age = "Age of Industrialisation";
        this.needs_map_update = false;
    }

    get player_country() {
        return this.countries[this.player_tag];
    }

    updateHistoricalAge() {
        let year = this.current_date.year;
        let oldAge = this.current_age;
        if (year < 1826) {
            this.current_age = "Age of Revolution";
        } else if (year >= 1826 && year <= 1860) {
            this.current_age = "Age of Industrialisation";
        } else {
            this.current_age = "Age of Imperialism";
        }

        if (oldAge && oldAge !== this.current_age) {
            const ageNames = {
                "Age of Revolution": "Kỷ nguyên Cách mạng",
                "Age of Industrialisation": "Kỷ nguyên Công nghiệp hóa",
                "Age of Imperialism": "Kỷ nguyên Đế quốc chủ nghĩa"
            };
            const ageDescs = {
                "Age of Revolution": "Thời kỳ của những thay đổi chính trị to lớn, các tư tưởng tự do và những cuộc nổi dậy lật đổ chế độ cũ.",
                "Age of Industrialisation": "Thời kỳ của hơi nước và than đá, các nhà máy mọc lên như nấm và đô thị hóa diễn ra mạnh mẽ.",
                "Age of Imperialism": "Thời kỳ các cường quốc mở rộng tầm ảnh hưởng toàn cầu, tranh giành thuộc địa và tài nguyên thế giới."
            };
            this.event_queue.push({
                title: `BƯỚC SANG ${ageNames[this.current_age].toUpperCase()}!`,
                desc: `Thế giới đã chính thức bước sang một thời đại mới: ${ageNames[this.current_age]}.\n\n${ageDescs[this.current_age]}`,
                type: "simple",
                effect_text: "Tiến lên phía trước"
            });
        }
    }

    updateResearchMonthly() {
        const ALL_TECHS = ["medicine", "education", "steam_engine", "railway", "bureaucracy", "nationalism"];
        const techNames = {
            "medicine": "Y học hiện đại (Medicine)",
            "education": "Hệ thống Giáo dục quốc dân (Education)",
            "steam_engine": "Động cơ hơi nước (Steam Engine)",
            "railway": "Mạng lưới Đường sắt (Railway)",
            "bureaucracy": "Hệ thống Hành chính quan liêu (Bureaucracy)",
            "nationalism": "Chủ nghĩa Dân tộc (Nationalism)"
        };

        for (let tag in this.countries) {
            let country = this.countries[tag];
            if (country.research_points === undefined) country.research_points = 0.0;
            if (!country.technologies) country.technologies = [];

            let uniCount = 0;
            if (country.states) {
                for (let sName in country.states) {
                    let state = country.states[sName];
                    if (state.buildings) {
                        state.buildings.forEach(b => {
                            if (b.type === "university") {
                                uniCount += b.level || 1;
                            }
                        });
                    }
                }
            }

            let pointsEarned = (country.literacy * 5.0) + (uniCount * 2.0);

            // Project: Education Reform (+10% research speed)
            if (country.completed_projects && country.completed_projects.includes("education_reform")) {
                pointsEarned *= 1.10;
            }

            country.research_points += pointsEarned;

            let baseCost = 100.0;
            let costMult = 1.0;
            let age = this.current_age;
            if (age === "Age of Revolution") costMult = 0.8;
            else if (age === "Age of Imperialism") costMult = 1.2;

            let techCost = baseCost * costMult;
            let available = ALL_TECHS.filter(t => !country.technologies.includes(t));

            if (available.length > 0 && country.research_points >= techCost) {
                country.research_points -= techCost;
                let newTech = available[Math.floor(Math.random() * available.length)];
                country.technologies.push(newTech);

                // Apply immediate tech bonuses
                if (newTech === "steam_engine") {
                    country.gdp *= 1.05;
                } else if (newTech === "nationalism") {
                    country.prestige += 10;
                    country.army_size = Math.floor(country.army_size * 1.05);
                }

                if (tag === this.player_tag) {
                    this.event_queue.push({
                        title: "NGHIÊN CỨU THÀNH CÔNG!",
                        desc: `Đất nước chúng ta đã phát minh và ứng dụng thành công công nghệ: ${techNames[newTech]}!\n\nHiệu ứng: Mở khóa các bonus tương ứng cho nền kinh tế và xã hội.`,
                        type: "simple",
                        effect_text: "Tuyệt vời!"
                    });
                }
            }
        }
    }

    completeProject(tag, projectKey) {
        let country = this.countries[tag];
        if (!country) return;

        ensureProjectAttrs(country);

        if (!country.completed_projects.includes(projectKey)) {
            country.completed_projects.push(projectKey);
        }

        country.active_project = null;
        country.project_progress = 0;
        country.project_time_needed = 0;

        let projData = PROJECTS[projectKey];
        if (projData) {
            let effects = projData.effects || {};
            if (effects.prestige) country.prestige += effects.prestige;
            if (effects.infrastructure) country.infrastructure = (country.infrastructure || 1.0) + effects.infrastructure;
            if (effects.manpower) country.army_size += Math.floor(effects.manpower / 1000);
        }

        if (tag === this.player_tag) {
            let projName = PROJECTS[projectKey].name;
            let effectsDesc = PROJECTS[projectKey].effects_desc;
            this.event_queue.push({
                title: "DỰ ÁN QUỐC GIA HOÀN THÀNH!",
                desc: `Đất nước chúng ta đã hoàn thành xuất sắc dự án trọng điểm:\n\n★ ${projName.toUpperCase()} ★\n\nHiệu ứng: ${effectsDesc}`,
                type: "simple",
                effect_text: "Tuyệt vời!"
            });
        }
    }

    nextTurn() {
        // 1. Advance age
        this.updateHistoricalAge();

        // 2. Economy monthly tick
        this.economy_report = monthlyEconomyTick(this.countries, this.market, this.player_tag, this);

        // 3. War tick
        this.monthlyWarTick();

        // 4. Politics monthly tick
        monthlyPoliticsTick(this.countries, this.player_tag, this);

        // 5. Research tick
        this.updateResearchMonthly();

        // 6. Disease tick
        monthlyDiseaseTick(this);

        // 7. Random/Historical Event Check for Player
        let pc = this.player_country;
        if (pc) {
            let ev = checkEvents(pc, this);
            if (ev) {
                this.last_event = ev;
                // Wait for player options resolution if it has options, otherwise apply effects immediately
                if (!ev.options) {
                    applyEventOption(this, ev);
                }
            } else {
                this.last_event = null;
            }
        }

        // Reset turn diplomatic locks
        for (let tag in this.countries) {
            let country = this.countries[tag];
            country.relations_modified_this_turn = [];
            country.trade_action_done_this_turn = [];
            country.total_trade_actions_this_turn = 0;
        }

        // 8. Ticking law enactment
        for (let tag in this.countries) {
            let country = this.countries[tag];
            if (country.enacting_law) {
                country.enacting_law.turns_left -= 1;
                if (country.enacting_law.turns_left <= 0) {
                    let cat = country.enacting_law.category;
                    let law = country.enacting_law.law_name;
                    if (!country.active_laws) country.active_laws = {};
                    country.active_laws[cat] = law;

                    // Sync to old laws database structure
                    if (country.laws) {
                        for (let l in country.laws) {
                            country.laws[l] = (l === law);
                        }
                    }

                    updateRegimeFromLaws(country);

                    if (tag === this.player_tag) {
                        this.player_mode = country.government;
                        applyGovernmentBonus(country, this.player_tag, this);
                        
                        let uiLbl = GOVT_LABELS[country.government] || country.government;
                        this.last_event = {
                            title: "LUẬT MỚI ĐÃ THÔNG QUA",
                            desc: `Bộ luật '${law}' đã được thông qua chính thức!`,
                            effect_text: `Thể chế mới: ${uiLbl}`
                        };
                    }
                    country.enacting_law = null;
                }
            }
        }

        // 9. Ticking National Projects and AI project starts
        for (let tag in this.countries) {
            let country = this.countries[tag];
            ensureProjectAttrs(country);

            if (country.active_project) {
                country.project_progress += 1;
                if (country.project_progress >= country.project_time_needed) {
                    this.completeProject(tag, country.active_project);
                }
            } else if (tag !== this.player_tag && country.type !== 'decentralized' && country.type !== 'unrecognized' && country.type !== 'colonial') {
                // 2% chance for AI to start project
                if (Math.random() < 0.02) {
                    let avail = [];
                    for (let pk in PROJECTS) {
                        let pData = PROJECTS[pk];
                        if (country.completed_projects.includes(pk)) continue;
                        if (country.treasury < pData.cost + 100) continue; // Keep buffer

                        let req = pData.requirements || {};
                        if (req.tech && (!country.technologies || !country.technologies.includes(req.tech))) continue;
                        if (req.gdp && country.gdp < req.gdp) continue;
                        
                        avail.push(pk);
                    }

                    if (avail.length > 0) {
                        let chosen = avail[Math.floor(Math.random() * avail.length)];
                        startProject(country, chosen);
                    }
                }
            }
        }

        // Advance Game Month
        this.current_date.advance();
        this.needs_map_update = true;
    }

    monthlyWarTick() {
        let processedPairs = new Set();
        let allPairs = [];

        // Sync war lists and collect unique war pairs
        for (let tagA in this.countries) {
            let cA = this.countries[tagA];
            if (!cA.at_war_with) cA.at_war_with = [];
            
            cA.at_war_with.forEach(tagB => {
                let cB = this.countries[tagB];
                if (!cB) {
                    cA.at_war_with = cA.at_war_with.filter(t => t !== tagB);
                    return;
                }
                if (!cB.at_war_with) cB.at_war_with = [];
                if (!cB.at_war_with.includes(tagA)) {
                    cB.at_war_with.push(tagA);
                }

                let pairKey = [tagA, tagB].sort().join("-");
                if (!processedPairs.has(pairKey)) {
                    processedPairs.add(pairKey);
                    allPairs.push([tagA, tagB]);
                }
            });
        }

        allPairs.forEach(([tagA, tagB]) => {
            let cA = this.countries[tagA];
            let cB = this.countries[tagB];
            if (!cA || !cB) return;

            let pairKey = [tagA, tagB].sort().join("-");
            if (!this.active_wars[pairKey]) {
                this.active_wars[pairKey] = {
                    score: 0.0,
                    battles_count: 0,
                    allies_a: new Set(),
                    allies_b: new Set(),
                    dead_a: 0,
                    dead_b: 0
                };
                // Enqueue notice if player is involved
                if (tagA === this.player_tag || tagB === this.player_tag) {
                    let enemy = tagA === this.player_tag ? tagB : tagA;
                    let enemyName = this.countries[enemy] ? this.countries[enemy].name : enemy;
                    this.event_queue.push({
                        title: "CHIẾN TRANH BÙNG NỔ!",
                        desc: `Quốc gia ${enemyName} đã tuyên chiến với chúng ta!\nChuẩn bị quân đội ngay!`,
                        type: "simple",
                        effect_text: "Quyết chiến!"
                    });
                }
            }

            let warInfo = this.active_wars[pairKey];
            if (!warInfo.allies_a) warInfo.allies_a = new Set();
            if (!warInfo.allies_b) warInfo.allies_b = new Set();
            if (warInfo.dead_a === undefined) warInfo.dead_a = 0;
            if (warInfo.dead_b === undefined) warInfo.dead_b = 0;

            // AI sway allies check (5% chance)
            [ [tagA, "allies_a", "allies_b"], [tagB, "allies_b", "allies_a"] ].forEach(([leaderTag, sideKey, otherSideKey]) => {
                if (leaderTag !== this.player_tag) {
                    let leaderCountry = this.countries[leaderTag];
                    if (leaderCountry.treasury >= 150 && Math.random() < 0.05) {
                        let neutrals = [];
                        for (let nTag in this.countries) {
                            if (nTag === this.player_tag || nTag === tagA || nTag === tagB) continue;
                            let nC = this.countries[nTag];
                            if (nC.type === 'decentralized' || nC.type === 'unrecognized' && nC.states && Object.keys(nC.states).length === 0) continue;
                            if (nC.at_war_with && nC.at_war_with.length > 0) continue;
                            if (warInfo.allies_a.has(nTag) || warInfo.allies_b.has(nTag)) continue;
                            
                            if ((leaderCountry.relations[nTag] || 0) >= 0) {
                                neutrals.push(nTag);
                            }
                        }

                        if (neutrals.length > 0) {
                            let targetSway = neutrals[Math.floor(Math.random() * neutrals.length)];
                            let relVal = leaderCountry.relations[targetSway] || 0;
                            let chanceVal = Math.max(0, Math.min(100, Math.floor(50 + relVal * 0.5)));
                            leaderCountry.treasury -= 150;

                            if (Math.floor(Math.random() * 100) + 1 <= chanceVal) {
                                warInfo[sideKey].add(targetSway);
                                leaderCountry.relations[targetSway] = Math.min(100, relVal + 15);
                                this.needs_map_update = true;

                                if (tagA === this.player_tag || tagB === this.player_tag) {
                                    let lName = this.countries[leaderTag] ? this.countries[leaderTag].name : leaderTag;
                                    let tName = this.countries[targetSway] ? this.countries[targetSway].name : targetSway;
                                    this.event_queue.push({
                                        title: "KẺ THÙ LÔI KÉO ĐỒNG MINH!",
                                        desc: `Quốc gia ${lName} đã lôi kéo thành công ${tName} tham chiến chống lại ta!`,
                                        type: "simple",
                                        effect_text: "Xác nhận"
                                    });
                                }
                            } else {
                                leaderCountry.relations[targetSway] = Math.max(-100, relVal - 10);
                            }
                        }
                    }
                }
            });

            // Battle calculations
            const getPower = (tag) => {
                let c = this.countries[tag];
                if (!c) return 0;
                let power = c.army_size;
                if (c.completed_projects && c.completed_projects.includes("military_mobilization")) {
                    power *= 1.20; // +20% combat bonus
                }
                return power;
            };

            let powerA = getPower(tagA);
            warInfo.allies_a.forEach(t => powerA += getPower(t));
            let powerB = getPower(tagB);
            warInfo.allies_b.forEach(t => powerB += getPower(t));

            powerA = Math.max(powerA, 1);
            powerB = Math.max(powerB, 1);

            let chanceA = powerA / (powerA + powerB);
            let winnerTag = Math.random() < chanceA ? tagA : tagB;
            let loserTag = winnerTag === tagA ? tagB : tagA;

            let winner = this.countries[winnerTag];
            let loser = this.countries[loserTag];

            let winnerC = Math.floor(winner.army_size * (0.03 + Math.random() * 0.07));
            let loserC = Math.floor(loser.army_size * (0.10 + Math.random() * 0.15));

            winner.army_size = Math.max(1, winner.army_size - winnerC);
            loser.army_size = Math.max(0, loser.army_size - loserC);

            if (winnerTag === tagA) {
                warInfo.dead_a += winnerC;
                warInfo.dead_b += loserC;
            } else {
                warInfo.dead_b += winnerC;
                warInfo.dead_a += loserC;
            }

            let scoreChange = 15 + Math.floor(Math.random() * 11);
            if (winnerTag === tagA) {
                warInfo.score = Math.min(100.0, warInfo.score + scoreChange);
            } else {
                warInfo.score = Math.max(-100.0, warInfo.score - scoreChange);
            }

            warInfo.battles_count += 1;

            let bSurrenders = (warInfo.score >= 100.0 || cB.army_size <= 0);
            let aSurrenders = (warInfo.score <= -100.0 || cA.army_size <= 0);
            let warOver = bSurrenders || aSurrenders;

            let isPlayerInvolved = (tagA === this.player_tag || tagB === this.player_tag);
            if (isPlayerInvolved && !warOver) {
                let playerWon = (winnerTag === this.player_tag);
                let title = playerWon ? "CHIẾN THẮNG TRẬN ĐẤU!" : "BẠI TRẬN TRÊN CHIẾN TRƯỜNG!";
                let enemyName = this.countries[loserTag === this.player_tag ? winnerTag : loserTag].name;
                
                let playerSideScore = warInfo.score;
                if (this.player_tag === tagB) playerSideScore = -playerSideScore;

                let desc = `Quân đội ta đã đụng độ với quân ${enemyName}.\n\n` +
                           `Kết quả: ${playerWon ? 'QUÂN TA CHIẾN THẮNG!' : 'QUÂN TA THẤT BẠI!'}\n` +
                           `Thương vong của ta: ${playerWon ? winnerC : loserC}k quân.\n` +
                           `Thương vong đối phương: ${playerWon ? loserC : winnerC}k quân.\n\n` +
                           `Điểm chiến tranh (War Score): ${Math.abs(playerSideScore).toFixed(1)}% nghiêng về ${playerSideScore >= 0 ? 'ta' : 'đối phương'}.`;
                
                this.event_queue.push({
                    title: title,
                    desc: desc,
                    type: "simple",
                    effect_text: "Xác nhận"
                });
            }

            if (warOver) {
                let victorTag = bSurrenders ? tagA : tagB;
                let defeatedTag = bSurrenders ? tagB : tagA;
                this.resolveWarPeace(victorTag, defeatedTag, pairKey);
            }
        });
    }

    resolveWarPeace(victorTag, defeatedTag, pairKey) {
        let cVic = this.countries[victorTag];
        let cDef = this.countries[defeatedTag];
        if (!cVic || !cDef) return;

        cVic.at_war_with = cVic.at_war_with.filter(t => t !== defeatedTag);
        cDef.at_war_with = cDef.at_war_with.filter(t => t !== victorTag);

        delete this.active_wars[pairKey];
        this.needs_map_update = true;

        if (victorTag === this.player_tag) {
            // Player won war -> Trigger decision choices
            this.event_queue.push({
                title: "CHIẾN THẮNG TOÀN DIỆN!",
                desc: `Quốc gia ${cDef.name} đã hoàn toàn đầu hàng trước sức ép quân sự của ta. Hãy đưa ra quyết sách xử lý đối với họ!`,
                type: "peace_treaty_choice",
                victor_tag: victorTag,
                target_tag: defeatedTag,
                options: [
                    {
                        name: "Sáp nhập lãnh thổ (Annexation)",
                        effect_desc: "Họ sẽ bị cắt các tỉnh biên giới thuộc về ta (+50 Uy tín)",
                        action_type: "annex"
                    },
                    {
                        name: "Biến thành chư hầu (Vassalization)",
                        effect_desc: "Họ trở thành chư hầu, cống nạp và đổi cờ subject (+30 Uy tín)",
                        action_type: "vassal"
                    },
                    {
                        name: "Yêu cầu bồi thường chiến phí",
                        effect_desc: "Nhận 50% ngân khố của họ làm chiến phí (+20 Uy tín)",
                        action_type: "reparations"
                    }
                ]
            });
        } else if (defeatedTag === this.player_tag) {
            // Player defeated -> AI decides terms
            let roll = Math.random();
            let actionType = "reparations";
            let termDesc = "Buộc ta bồi thường chiến phí lớn (50% ngân khố).";

            if (roll < 0.25) {
                actionType = "annex";
                termDesc = "Sáp nhập lãnh thổ của ta. Trò chơi kết thúc!";
            } else if (roll < 0.65) {
                actionType = "vassal";
                termDesc = "Ép buộc ta trở thành chư hầu của họ.";
            }

            this.executePeaceAction(actionType, victorTag, defeatedTag);

            let desc = `Quân đội ta đã hoàn toàn bại trận trước ${cVic.name}.\n\nHọ đã áp đặt các điều khoản hòa bình bắt buộc:\n- ${termDesc}`;
            if (actionType === "annex") {
                desc += "\n\nBạn đã bị mất hết đất đai! Hãy nhấn Xác nhận để thoát ra sảnh chính.";
            }

            this.event_queue.push({
                title: "THẤT BẠI HOÀN TOÀN!",
                desc: desc,
                type: "simple",
                effect_text: "Xác nhận",
                is_game_over: (actionType === "annex")
            });
        } else {
            // AI vs AI resolution
            let roll = Math.random();
            let actionType = "reparations";
            if (roll < 0.35) actionType = "vassal";
            else if (roll < 0.65) actionType = "annex";

            this.executePeaceAction(actionType, victorTag, defeatedTag);
            console.log(`AI resolved war: ${victorTag} defeated ${defeatedTag} via ${actionType}`);
        }
    }

    executePeaceAction(actionType, victorTag, defeatedTag) {
        let cVic = this.countries[victorTag];
        let cDef = this.countries[defeatedTag];
        if (!cVic || !cDef) return;

        if (actionType === "annex") {
            let defStates = [];
            for (let sName in this.states) {
                if (this.states[sName].owner === defeatedTag) {
                    defStates.push(this.states[sName]);
                }
            }
            if (defStates.length === 0) return;

            let statesToAnnex = [];

            if (defStates.length <= 3) {
                statesToAnnex = defStates;
            } else {
                // Find bordering states
                let borderingStates = [];
                defStates.forEach(state => {
                    let isBordering = false;
                    for (let i = 0; i < state.provinces.length; i++) {
                        let provHex = state.provinces[i];
                        // Get province ID
                        let pId = Object.keys(this.provinces).find(k => this.provinces[k].hex === provHex);
                        let prov = this.provinces[pId];
                        if (prov && prov.neighbors) {
                            for (let n = 0; n < prov.neighbors.length; n++) {
                                let nProv = this.provinces[prov.neighbors[n]];
                                if (nProv && nProv.owner === victorTag) {
                                    isBordering = true;
                                    break;
                                }
                            }
                        }
                        if (isBordering) break;
                    }
                    if (isBordering) borderingStates.push(state);
                });

                let annexLimit = Math.max(3, Math.floor(defStates.length / 2));

                if (defStates.length - annexLimit <= 3) {
                    statesToAnnex = defStates;
                } else {
                    if (borderingStates.length > 0) {
                        // Score states by border contact count
                        let borderingScores = borderingStates.map(state => {
                            let borderCount = 0;
                            state.provinces.forEach(provHex => {
                                let pId = Object.keys(this.provinces).find(k => this.provinces[k].hex === provHex);
                                let prov = this.provinces[pId];
                                if (prov && prov.neighbors) {
                                    prov.neighbors.forEach(nId => {
                                        let nProv = this.provinces[nId];
                                        if (nProv && nProv.owner === victorTag) borderCount++;
                                    });
                                }
                            });
                            return { state, borderCount };
                        });

                        borderingScores.sort((a, b) => b.borderCount - a.borderCount);
                        statesToAnnex = borderingScores.slice(0, annexLimit).map(x => x.state);
                        
                        if (statesToAnnex.length < annexLimit) {
                            let needed = annexLimit - statesToAnnex.length;
                            let extra = defStates.filter(s => !statesToAnnex.includes(s));
                            statesToAnnex.push(...extra.slice(0, needed));
                        }
                    } else {
                        statesToAnnex = defStates.slice(0, annexLimit);
                    }
                }
            }

            // Transfer states
            statesToAnnex.forEach(state => {
                state.owner = victorTag;
                if (state.buildings) {
                    state.buildings.forEach(b => b.owner_tag = victorTag);
                }

                // Transfer province ownerships
                for (let id in this.provinces) {
                    let prov = this.provinces[id];
                    if (state.provinces.includes(prov.hex)) {
                        prov.owner = victorTag;
                    }
                }

                cVic.states[state.name] = state;
                delete cDef.states[state.name];
            });

            // Check if fully annexed
            let remainingStates = Object.keys(cDef.states).length;
            if (remainingStates === 0) {
                cVic.treasury += Math.max(0, cDef.treasury);
                cVic.prestige += 50;

                delete this.countries[defeatedTag];
                delete this.countries_data[defeatedTag];

                // Clear diplomacy maps
                for (let tag in this.countries) {
                    let c = this.countries[tag];
                    c.at_war_with = c.at_war_with.filter(t => t !== defeatedTag);
                    delete c.relations[defeatedTag];
                    if (c.allies) c.allies = c.allies.filter ? c.allies.filter(t => t !== defeatedTag) : c.allies;
                    if (c.subjects) c.subjects = c.subjects.filter ? c.subjects.filter(t => t !== defeatedTag) : c.subjects;
                }
                console.log(`Executed Full Annexation: ${defeatedTag} is completely annexed by ${victorTag}`);
            } else {
                // Partial Annexation
                let totalDefStatesCount = statesToAnnex.length + remainingStates;
                let stolenTreasury = Math.floor(Math.max(0, cDef.treasury) * (statesToAnnex.length / totalDefStatesCount));
                cDef.treasury -= stolenTreasury;
                cVic.treasury += stolenTreasury;
                cVic.prestige += 20;

                // Re-calculate populations
                cVic.population = Object.values(cVic.states).reduce((acc, s) => acc + (s.population || 0), 0);
                cDef.population = Object.values(cDef.states).reduce((acc, s) => acc + (s.population || 0), 0);

                // Set relations
                cVic.relations[defeatedTag] = -50;
                cDef.relations[victorTag] = -50;
                console.log(`Executed Partial Annexation: ${victorTag} annexed ${statesToAnnex.length} states from ${defeatedTag}`);
            }
            this.needs_map_update = true;

        } else if (actionType === "vassal") {
            if (!cVic.subjects) cVic.subjects = [];
            if (!cVic.subjects.includes(defeatedTag)) {
                cVic.subjects.push(defeatedTag);
            }
            cVic.prestige += 30;
            cVic.relations[defeatedTag] = 20;
            cDef.relations[victorTag] = 20;
            console.log(`Executed Vassalization: ${defeatedTag} became subject of ${victorTag}`);

        } else if (actionType === "reparations") {
            let amount = Math.floor(Math.max(0, cDef.treasury) * 0.5);
            cDef.treasury -= amount;
            cVic.treasury += amount;
            cVic.prestige += 20;
            cVic.relations[defeatedTag] = Math.max(-100, (cVic.relations[defeatedTag] || 0) - 10);
            cDef.relations[victorTag] = Math.max(-100, (cDef.relations[victorTag] || 0) - 10);
            console.log(`Executed Reparations: ${victorTag} took ${amount}L from ${defeatedTag}`);
        }
    }
}
