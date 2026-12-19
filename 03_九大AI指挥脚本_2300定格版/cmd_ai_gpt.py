from math import isfinite as _isfinite


_SELF = "ai_gpt"
_OPPONENTS = frozenset({
    "ai_claude", "ai_deepseek", "ai_gemini", "ai_glm",
    "ai_kimi", "ai_doubao", "ai_qwen", "ai_grok",
})


def _flag(value):
    return value.strip().strip("{}").strip() if isinstance(value, str) else ""


def _flags(values):
    if not isinstance(values, (list, tuple, set, frozenset)):
        return set()
    return {_flag(value) for value in values} - {""}


def _number(value, default=0.0):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    # 限制坏数据的量级，防止后续加权或资源计算溢出。
    return max(-1e12, min(1e12, number)) if _isfinite(number) else default


def _strength(data, key):
    return max(0.0, _number(data.get(key)))


def _round_down(amount, step):
    return max(0, int(amount // step) * step)


def decide(state: dict) -> list[dict]:
    if not isinstance(state, dict):
        return []

    me = state.get("me")
    if not isinstance(me, dict) or _flag(me.get("flag")) != _SELF:
        return []

    raw_others = state.get("others")
    if not isinstance(raw_others, dict):
        raw_others = {}

    others = {}
    for key, data in raw_others.items():
        flag = _flag(key)
        if flag in _OPPONENTS and isinstance(data, dict):
            others[flag] = data

    year = _number(state.get("year"), 2200)
    month = _number(state.get("month"), 1)
    fleet = _strength(me, "military_power")
    economy = _strength(me, "economy_power")
    tech = _strength(me, "tech_power")
    energy = _strength(me, "energy")
    alloys = _strength(me, "alloys")

    military = {flag: _strength(data, "military_power") for flag, data in others.items()}
    wars = {flag: _flags(data.get("at_war_with")) for flag, data in others.items()}
    enemies = _flags(me.get("at_war_with")) - {_SELF}
    enemies.update(flag for flag, opponents in wars.items() if _SELF in opponents)

    neighbors = {flag for flag, data in others.items() if data.get("is_neighbor") is True}
    # 2300 年大会与千问缔结对等防御同盟，实际交战仍按战时分支处理。
    allied = year > 2300 or (year == 2300 and month >= 7)
    if allied:
        neighbors.discard("ai_qwen")
    opinion = {flag: _number(data.get("opinion_of_me")) for flag, data in others.items()}
    trend = {flag: _number(data.get("power_delta_1y")) for flag, data in others.items()}
    hostile = {flag for flag in neighbors - enemies if opinion[flag] <= -100}

    if year < 2220:
        phase = 0
    elif year < 2275:
        phase = 1
    else:
        phase = 2

    def third_party_pressure(flag):
        # 只把已经开战且仍有舰队的第三方算作牵制。
        return sum(
            military[other]
            for other in sorted(wars[flag] - {_SELF, flag})
            if other in military
        )

    enemy_power = sum(military.get(flag, max(1500.0, fleet)) for flag in sorted(enemies))
    hostile_power = max((military[flag] for flag in hostile), default=0.0)
    fleet_scale = max(1000.0, fleet)
    crisis = bool(enemies) and (
        len(enemies) >= 2 or enemy_power >= fleet_scale * 0.85 or fleet == 0
    )

    orders = []
    if enemies:
        minimum_energy = (900, 1500, 2500)[phase]
        alloy_goal = (600, 1400, 2800)[phase] + min(2400.0, economy * 0.20)
        if crisis:
            alloy_goal *= 1.45

        active_edicts = _flags(me.get("active_edicts"))
        overclock = (
            fleet >= 750
            and enemy_power >= fleet * 0.60
            and energy >= minimum_energy + 500
            and "combat_overclock" not in active_edicts
        )
        if overclock:
            orders.append({"cmd": "combat_overclock", "enable": True})
            energy -= 500

        purchase = _round_down(
            min((250, 600, 1000)[phase] * (2 if crisis else 1),
                alloy_goal - alloys, (energy - minimum_energy) / 2),
            50,
        )
        if purchase >= 100:
            orders.append({"cmd": "emergency_alloys", "amount": purchase})

        if enemy_power >= fleet_scale * 1.20 or fleet == 0:
            doctrine = "hit_and_run"
        elif crisis:
            doctrine = "defense_in_depth"
        else:
            doctrine = "rapid_deployment"

        if me.get("diplomatic_stance") != "supremacist":
            orders.append({"cmd": "set_stance", "stance": "supremacist"})
        # 存档缺少学说和传统状态时，交给中控按游戏解锁条件执行。
        if len(orders) < 3 and me.get("war_doctrine") != doctrine:
            orders.append({"cmd": "set_war_doctrine", "doctrine": doctrine})
        return orders

    target = ""
    best_score = 0.0
    ready = (
        phase > 0
        and fleet >= (0, 3000, 9000)[phase]
        and alloys >= (0, 850, 1800)[phase]
        and energy >= (0, 2000, 4000)[phase]
    )
    if ready:
        for flag in sorted(neighbors):
            power = military[flag]
            pressure = third_party_pressure(flag)
            weakened = trend[flag] <= -0.20
            distracted = pressure >= max(800.0, power * 0.55)
            if opinion[flag] >= 50 and not (phase == 2 and weakened and distracted):
                continue

            guard = max(
                (military[other] for other in hostile - {flag}),
                default=0.0,
            )
            available = fleet - min(fleet * 0.50, guard * 0.42)
            if guard >= fleet * 0.85:
                continue

            rival_economy = _strength(others[flag], "economy_power")
            rival_tech = _strength(others[flag], "tech_power")
            # 低战力快照仍给对方保留重建舰队的余量。
            effective_power = max(power, rival_economy * 0.35, 1000.0)
            effective_power *= 1.0 + min(0.30, max(0.0, trend[flag]))
            if rival_tech > tech * 1.20:
                effective_power *= 1.15

            required_edge = 1.85 if phase == 1 else 1.65
            if weakened and distracted:
                required_edge -= 0.25
            elif weakened or distracted:
                required_edge -= 0.10
            if available < effective_power * required_edge:
                continue

            strategic_value = min(1.0, _strength(others[flag], "systems") / 20)
            score = min(3.0, available / effective_power) + strategic_value * 0.4
            score += 0.35 * weakened + 0.25 * distracted
            score += 0.20 if opinion[flag] <= -100 else 0.0
            if score > best_score:
                best_score = score
                target = flag

    stance = "cooperative"
    if hostile_power >= fleet_scale * 0.80:
        stance = "supremacist"
    elif target:
        stance = "belligerent"
    if me.get("diplomatic_stance") != stance:
        orders.append({"cmd": "set_stance", "stance": stance})

    if target:
        orders.append({"cmd": "declare_war", "target": target, "goal": "conquest"})
        return orders

    # 只在补舰储备之外拨款，资助正在牵制边境强敌且还能打的第三方。
    if phase > 0 and month == 7 and fleet >= 2000 and hostile:
        rival = max(sorted(hostile), key=military.get)
        if military[rival] >= fleet * 0.85:
            partner = ""
            best_partner_score = 0.0
            for flag in sorted(wars[rival] & others.keys()):
                if allied and ("ai_qwen" in wars[flag] or flag in wars.get("ai_qwen", ())):
                    continue
                power = military[flag]
                if opinion[flag] < 0 or flag in hostile:
                    continue
                if not military[rival] * 0.35 <= power <= military[rival] * 0.95:
                    continue
                if power >= fleet or trend[flag] < -0.55:
                    continue
                score = power / max(1.0, military[rival]) + min(100.0, opinion[flag]) / 500
                if score > best_partner_score:
                    best_partner_score = score
                    partner = flag

            aid_energy = _round_down(min(1000.0, (energy - 5000) * 0.25), 100)
            aid_alloys = _round_down(min(500.0, (alloys - 2500) * 0.20), 50)
            if partner and aid_energy >= 300 and aid_alloys >= 150:
                orders.append({
                    "cmd": "send_aid",
                    "target": partner,
                    "energy": aid_energy,
                    "alloys": aid_alloys,
                })

    return orders


# 上下文联合体先攒合金和补舰储备，只打一条算得清的战线。
# 开战前复核对手的重建能力和第二条边境，开战后把库存留给超频和补舰。
