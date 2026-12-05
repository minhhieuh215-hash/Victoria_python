"""
engine/diplomacy.py
Gộp từ: diplomacy.py + war.py
"""


# ── WAR ──────────────────────────────────────────────────────────
class War:
    def __init__(self, attackers, defenders, wargoal):
        self.attackers      = set(attackers) if not isinstance(attackers, set) else attackers
        self.defenders      = set(defenders) if not isinstance(defenders, set) else defenders
        self.wargoal        = wargoal
        self.war_exhaustion = {}   # { TAG: float }
        self.battles        = []
        self.war_score      = 0    # + = attacker winning, - = defender winning

    def add_exhaustion(self, tag, amount):
        self.war_exhaustion[tag] = self.war_exhaustion.get(tag, 0) + amount

    def is_over(self):
        return abs(self.war_score) >= 100


# ── ALLIANCES ────────────────────────────────────────────────────
class Alliance:
    def __init__(self, tag1, tag2):
        self.members      = {tag1, tag2}
        self.created_date = None

    def add_member(self, tag):
        self.members.add(tag)


# ── DIPLOMATIC ACTIONS ───────────────────────────────────────────
class DiplomaticAction:

    @staticmethod
    def improve_relations(country, target, amount=5):
        country.relations[target] = min(100, country.relations.get(target, 0) + amount)
        return f"Quan hệ với {target} +{amount}"

    @staticmethod
    def worsen_relations(country, target, amount=5):
        country.relations[target] = max(-100, country.relations.get(target, 0) - amount)
        return f"Quan hệ với {target} -{amount}"

    @staticmethod
    def declare_war(declarer, target):
        if target in declarer.at_war_with:
            return False, "Đã trong tình trạng chiến tranh"
        if declarer.relations.get(target, 0) > -10:
            return False, "Quan hệ còn quá cao (cần < -10)"

        declarer.at_war_with.add(target)
        declarer.relations[target] = max(-100, declarer.relations.get(target, 0) - 50)

        # Gọi đồng minh
        allies_joined = []
        for ally_tag in getattr(declarer, "allies", set()):
            if ally_tag == target or ally_tag in declarer.at_war_with:
                continue
            allies_joined.append(ally_tag)

        msg = f"Tuyên chiến với {target}"
        if allies_joined:
            msg += f" (Đồng minh tham chiến: {', '.join(allies_joined)})"
        return True, msg

    @staticmethod
    def form_alliance(country1, country2):
        if country1.relations.get(country2.tag, 0) < 50:
            return False, "Quan hệ quá thấp (cần 50+)"
        if country2.relations.get(country1.tag, 0) < 50:
            return False, "Quan hệ quá thấp (cần 50+)"
        country1.allies.add(country2.tag)
        country2.allies.add(country1.tag)
        return True, f"Liên minh thành lập: {country1.tag} — {country2.tag}"

    @staticmethod
    def break_alliance(country1, country2):
        country1.allies.discard(country2.tag)
        country2.allies.discard(country1.tag)
        return True, f"Liên minh tan vỡ: {country1.tag} — {country2.tag}"


def can_diplomatically_vassalize(player, target, game_state, eff_rel=None, infl_avail=None):
    """Kiểm tra điều kiện chặt chẽ để Ép Chư hầu (Bảo hộ hòa bình) thay vì spam vô điều kiện."""
    from engine.influence import calculate_influence, INFLUENCE_COSTS
    from engine.infamy import ensure_infamy_attr

    if not player or not target or player.tag == target.tag:
        return False, "Mục tiêu không hợp lệ."

    if target.tag in getattr(player, "subjects", set()):
        return False, "Quốc gia này đã là chư hầu của bạn."

    # Kiểm tra xem bản thân người chơi hoặc mục tiêu có đang là chư hầu nước khác không
    for c_tag, c_obj in game_state.countries.items():
        subjs = getattr(c_obj, "subjects", set())
        if player.tag in subjs:
            return False, f"Bạn đang là chư hầu của {c_tag}, không thể thu phục chư hầu mới!"
        if target.tag in subjs:
            return False, f"Mục tiêu đã là chư hầu của {c_tag}!"

    if getattr(player, "at_war_with", None):
        return False, "Không thể ép chư hầu hòa bình khi bạn đang có chiến tranh!"
    if getattr(target, "at_war_with", None):
        return False, "Mục tiêu đang trong chiến tranh, không thể ép chư hầu lúc này!"

    # Không thể ép Cường quốc Top 8 (Great Power) làm chư hầu hòa bình
    ranked = sorted(
        (c for c in game_state.countries.values() if not getattr(c, "is_colonizable", False)),
        key=lambda x: getattr(x, "prestige", 0),
        reverse=True,
    )
    top8_tags = {c.tag for c in ranked[:8]}
    if target.tag in top8_tags:
        return False, "Không thể ép Cường quốc (Top 8) làm chư hầu hòa bình — chỉ có thể dùng Chiến tranh!"

    # Kiểm tra chênh lệch sức mạnh thực tế (mục tiêu phải <= 40% sức mạnh của bạn)
    p_pow = max(1.0, float(player.army_size) + float(player.prestige) * 400.0 + float(player.gdp) * 20.0)
    t_pow = max(1.0, float(target.army_size) + float(target.prestige) * 400.0 + float(target.gdp) * 20.0)
    ratio = t_pow / p_pow
    if ratio > 0.40:
        return False, f"Mục tiêu quá mạnh ({int(ratio * 100)}% sức mạnh của bạn — cần ≤ 40%)!"

    # Kiểm tra Quan hệ ngoại giao >= +50
    if eff_rel is None:
        eff_rel = int(player.relations.get(target.tag, 0))
    if eff_rel < 50:
        return False, f"Cần Quan hệ ≥ +50 để bảo hộ hòa bình (hiện {eff_rel:+d})!"

    # Kiểm tra Tai tiếng (Infamy < 50)
    inf_v = ensure_infamy_attr(player)
    if inf_v >= 50.0:
        return False, f"Tai tiếng quá cao ({inf_v:.1f} ≥ 50) — quốc tế không chấp nhận bảo hộ!"

    # Kiểm tra Điểm Ngoại giao
    v_cost = INFLUENCE_COSTS.get("vassalize", 50)
    if infl_avail is None:
        infl_avail = calculate_influence(player, game_state)["available"]
    if infl_avail < v_cost:
        return False, f"Thiếu Điểm Ngoại giao (cần {v_cost}, hiện còn {infl_avail})!"

    return True, f"Đủ điều kiện bảo hộ hòa bình (+8 Tai tiếng, -{v_cost} NG)"
