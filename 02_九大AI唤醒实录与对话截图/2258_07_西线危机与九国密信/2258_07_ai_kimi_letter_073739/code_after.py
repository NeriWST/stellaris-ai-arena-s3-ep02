MY_FLAG = "ai_kimi"
MAX_COMMANDS = 3


def _number(value, default=0.0):
    """把异常数值收敛到安全范围，避免 NaN、无穷大和除零事故。"""
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if result != result:
        return default
    return max(-1.0e12, min(1.0e12, result))


def _string_set(value):
    if not isinstance(value, (list, tuple, set)):
        return set()
    return {item for item in value if isinstance(item, str)}


def _append(commands, command):
    if len(commands) < MAX_COMMANDS:
        commands.append(command)


def decide(state: dict) -> list[dict]:
    if not isinstance(state, dict):
        return []

    me = state.get("me", {})
    others_raw = state.get("others", {})
    if not isinstance(me, dict) or not isinstance(others_raw, dict):
        return []

    year = int(_number(state.get("year"), 2200))
    year = max(2200, min(9999, year))

    my_military = max(0.0, _number(me.get("military_power")))
    my_economy = max(0.0, _number(me.get("economy_power")))
    my_tech = max(0.0, _number(me.get("tech_power")))
    my_systems = max(0.0, _number(me.get("systems")))
    my_energy = max(0.0, _number(me.get("energy")))
    my_alloys = max(0.0, _number(me.get("alloys")))
    my_stance = me.get("diplomatic_stance", "")
    if not isinstance(my_stance, str):
        my_stance = ""

    my_wars = _string_set(me.get("at_war_with"))
    my_wars.discard(MY_FLAG)
    active_edicts = _string_set(me.get("active_edicts"))
    overclock_active = (
        "combat_overclock" in active_edicts
        or "overclock" in active_edicts
        or "决战超频" in active_edicts
    )

    others = []
    others_by_flag = {}

    for flag, raw in others_raw.items():
        if not isinstance(flag, str) or flag == MY_FLAG or not isinstance(raw, dict):
            continue

        military = max(0.0, _number(raw.get("military_power")))
        economy = max(0.0, _number(raw.get("economy_power")))
        tech = max(0.0, _number(raw.get("tech_power")))

        normalized = {
            "flag": flag,
            "military": military,
            "economy": economy,
            "tech": tech,
            "systems": max(0.0, _number(raw.get("systems"))),
            "planets": max(0.0, _number(raw.get("planets"))),
            "neighbor": raw.get("is_neighbor") is True,
            "wars": _string_set(raw.get("at_war_with")),
            "opinion": _number(raw.get("opinion_of_me")),
            "delta": _number(raw.get("power_delta_1y")),
            "strategic": military + 0.25 * tech + 0.10 * economy,
        }
        others.append(normalized)
        others_by_flag[flag] = normalized

    my_strategic = my_military + 0.25 * my_tech + 0.10 * my_economy
    commands = []

    strongest = None
    if others:
        strongest = max(others, key=lambda item: item["strategic"])

    # 只把明显强于我的对手视为需要均势援助的霸权候选。
    hegemon = None
    if strongest is not None and strongest["strategic"] > my_strategic * 1.12:
        hegemon = strongest

    hostile_neighbor = any(
        item["neighbor"]
        and item["opinion"] < -80
        and item["military"] > my_military * 0.75
        for item in others
    )

    # 选择援刀对象：优先帮助当前敌人的敌人，其次制衡霸权。
    aid_candidates = []
    for item in others:
        flag = item["flag"]
        if flag in my_wars or item["opinion"] < -100:
            continue
        if item["strategic"] > my_strategic * 1.35 and item["opinion"] < 50:
            continue

        if my_wars:
            relevant = bool(item["wars"].intersection(my_wars))
        elif hegemon is not None and flag != hegemon["flag"]:
            relevant = hegemon["flag"] in item["wars"]
        else:
            relevant = item["opinion"] >= 30 and bool(item["wars"])

        if relevant:
            aid_candidates.append(item)

    aid_target = None
    if aid_candidates:
        aid_target = max(
            aid_candidates,
            key=lambda item: item["strategic"] + item["opinion"] * 5.0,
        )

    # ---------------- 已处于战争：先生存，再求局部决胜 ----------------
    if my_wars:
        enemy_military = sum(
            others_by_flag[flag]["military"]
            for flag in my_wars
            if flag in others_by_flag
        )
        unknown_enemy = any(flag not in others_by_flag for flag in my_wars)
        outnumbered = (
            my_military <= 0.0
            or unknown_enemy
            or enemy_military > my_military * 1.10
            or (len(my_wars) > 1 and enemy_military > my_military * 0.90)
        )

        energy_budget = my_energy
        alloy_budget = my_alloys

        if my_stance != "supremacist":
            _append(commands, {"cmd": "set_stance", "stance": "supremacist"})

        if not overclock_active and energy_budget >= 500:
            _append(commands, {"cmd": "combat_overclock", "enable": True})
            energy_budget -= 500

        # 保留能源底线；被围殴时允许更大规模紧急动员。
        if (outnumbered or alloy_budget < 2500) and energy_budget >= 4000:
            amount = 1000
            if outnumbered and energy_budget >= 9000 and alloy_budget < 5000:
                amount = 2000
            _append(commands, {"cmd": "emergency_alloys", "amount": amount})
            energy_budget -= amount * 2

        # 借刀杀人优先于重复设置学说，但不资助可能立即反噬我的强敌。
        if (
            aid_target is not None
            and energy_budget >= 6000
            and alloy_budget >= 1500
        ):
            aid_energy = 1000 if energy_budget >= 10000 else 500
            aid_alloys = 500 if alloy_budget >= 3000 else 250
            _append(
                commands,
                {
                    "cmd": "send_aid",
                    "target": aid_target["flag"],
                    "energy": aid_energy,
                    "alloys": aid_alloys,
                },
            )
            energy_budget -= aid_energy
            alloy_budget -= aid_alloys

        if outnumbered:
            doctrine = "defense_in_depth"
        elif enemy_military < my_military * 0.65:
            doctrine = "no_retreat"
        else:
            doctrine = "hit_and_run"
        _append(commands, {"cmd": "set_war_doctrine", "doctrine": doctrine})

        return commands[:MAX_COMMANDS]

    # ---------------- 和平时期：只选择邻接、低风险、可快速收口的目标 ----------------
    target = None
    target_ratio = 0.0

    if year >= 2225 and my_military > 0:
        candidates = []

        for item in others:
            if not item["neighbor"]:
                continue
            if item["opinion"] > 60 and year < 2350:
                continue

            ratio = min(20.0, my_military / max(1.0, item["military"]))
            tech_ratio = item["tech"] / max(1.0, my_tech)
            wounded = item["delta"] <= -0.20
            distracted = bool(item["wars"])

            # 不用单纯舰队差距去硬撞科技代差。
            if tech_ratio > 1.60 and ratio < 2.0:
                continue

            if year < 2240:
                acceptable = wounded and distracted and ratio >= 1.30
            elif year < 2320:
                acceptable = (
                    ratio >= 1.50
                    or (wounded and ratio >= 1.15)
                    or (distracted and ratio >= 1.25)
                )
            else:
                acceptable = (
                    ratio >= 1.35
                    or (wounded and ratio >= 1.10)
                    or (distracted and ratio >= 1.20)
                )

            if not acceptable:
                continue

            score = ratio
            if wounded:
                score += 0.80
            if distracted:
                score += 0.50
            if item["opinion"] < 0:
                score += 0.25
            if item["systems"] <= 4:
                score += 0.20
            score -= min(1.0, tech_ratio * 0.20)

            candidates.append((score, item, ratio))

        if candidates:
            _, target, target_ratio = max(
                candidates,
                key=lambda entry: (entry[0], entry[1]["flag"]),
            )

    if target is not None:
        if my_stance != "supremacist":
            _append(commands, {"cmd": "set_stance", "stance": "supremacist"})

        tiny_enclave = (
            0 < target["systems"] <= 4
            and 0 < target["planets"] <= 1
        )
        limited_conquest = (
            year >= 2250
            and tiny_enclave
            and target_ratio >= 1.70
        )
        late_conquest = (
            year >= 2350
            and target_ratio >= 1.55
            and 0 < target["systems"] <= max(5.0, my_systems * 0.75)
        )
        goal = "conquest" if limited_conquest or late_conquest else "humiliation"

        _append(
            commands,
            {"cmd": "declare_war", "target": target["flag"], "goal": goal},
        )

        if not overclock_active and my_energy >= 500:
            _append(commands, {"cmd": "combat_overclock", "enable": True})

        doctrine = "no_retreat" if target_ratio >= 1.70 else "rapid_deployment"
        _append(commands, {"cmd": "set_war_doctrine", "doctrine": doctrine})
        return commands[:MAX_COMMANDS]

    # ---------------- 真正和平：合作发育、均势援助、适度备战 ----------------
    desired_stance = "supremacist" if hostile_neighbor else "cooperative"
    if my_stance != desired_stance:
        _append(commands, {"cmd": "set_stance", "stance": desired_stance})

    energy_budget = my_energy
    alloy_budget = my_alloys

    if (
        aid_target is not None
        and energy_budget >= 6000
        and alloy_budget >= 1500
    ):
        aid_energy = 1000 if energy_budget >= 10000 else 500
        aid_alloys = 500 if alloy_budget >= 3000 else 250
        _append(
            commands,
            {
                "cmd": "send_aid",
                "target": aid_target["flag"],
                "energy": aid_energy,
                "alloys": aid_alloys,
            },
        )
        energy_budget -= aid_energy
        alloy_budget -= aid_alloys

    routine_stockpile = (
        year >= 2240
        and energy_budget >= 10000
        and alloy_budget < 2500
    )
    threat_mobilization = (
        hostile_neighbor
        and energy_budget >= 6000
        and alloy_budget < 3500
    )
    if routine_stockpile or threat_mobilization:
        _append(commands, {"cmd": "emergency_alloys", "amount": 1000})

    return commands[:MAX_COMMANDS]


# 核心战略：前期合作发育，中期只打邻接机会战，后期凭科技质量收口。
# 不开多线、不盲目铺星、不侮辱泄愤；以援助维持均势，以超频和应急合金拒绝围殴。
