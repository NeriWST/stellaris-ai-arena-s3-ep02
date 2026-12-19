# cmd_ai_doubao.py
# 暖炉方舟保育共同体 · 宏观军事与外交指挥脚本
# 核心战略：前期稳健发育、中期趁火打劫挑软柿子、被围殴时纵深防御护方舟；
# 不主动灭绝/同化，默认亲外合作，只对仇视我方且被打残的接壤对手下手；
# 善于援助“共同敌人的对手”借刀杀人，决战超频与换合金只在真正交战时动用。

def _f(d: dict, key: str, default: float = 0.0) -> float:
    """防御性读取浮点字段，缺失/非法值回退默认。"""
    try:
        v = d.get(key, default)
        return float(v) if v is not None else float(default)
    except (TypeError, ValueError):
        return float(default)


def decide(state: dict) -> list[dict]:
    if not isinstance(state, dict):
        return []

    me = state.get("me", {}) or {}
    others = state.get("others", {}) or {}
    year = state.get("year", 2200)

    my_mil = _f(me, "military_power")
    my_eco = _f(me, "economy_power")
    my_energy = _f(me, "energy")
    my_alloys = _f(me, "alloys")

    at_war = me.get("at_war_with", []) or []
    if not isinstance(at_war, list):
        at_war = []
    war_set = set(at_war)

    # ---- 对手画像（全部 .get 兜底，防 KeyError）----
    profiles: dict[str, dict] = {}
    for flag, raw in others.items():
        if not isinstance(raw, dict):
            continue
        profiles[flag] = {
            "mil": _f(raw, "military_power"),
            "eco": _f(raw, "economy_power"),
            "tech": _f(raw, "tech_power"),
            "neighbor": bool(raw.get("is_neighbor", False)),
            "at_war_with": raw.get("at_war_with", []) or [],
            "opinion": _f(raw, "opinion_of_me"),
            "delta": _f(raw, "power_delta_1y"),
        }

    enemies = {f: p for f, p in profiles.items() if f in war_set}
    cmds: list[dict] = []

    # ---- 1. 外交姿态：交战转强硬，平时保持合作（看护者不主动挑事）----
    if enemies:
        cmds.append({"cmd": "set_stance", "stance": "belligerent"})
    else:
        cmds.append({"cmd": "set_stance", "stance": "cooperative"})

    # ---- 2. 交战时优先：决战超频（库存宽裕、敌军压境才开，平时关闭省电）----
    if enemies:
        hostile_mil = sum(p["mil"] for p in enemies.values())
        if my_energy > 1500 and my_mil > 0 and hostile_mil >= my_mil * 0.7:
            cmds.append({"cmd": "combat_overclock", "enable": True})
        else:
            cmds.append({"cmd": "combat_overclock", "enable": False})
    else:
        cmds.append({"cmd": "combat_overclock", "enable": False})

    # ---- 3. 中期趁火打劫：接壤 + 仇视我 + 近一年被打残 + 弱于我方 10% 以上 ----
    if year >= 2225 and not enemies:
        best = None
        best_ratio = None
        for f, p in profiles.items():
            if f in war_set or not p["neighbor"]:
                continue
            if p["opinion"] >= -50 or p["delta"] >= -0.20 or p["mil"] <= 0:
                continue
            if my_mil <= 0:
                continue
            ratio = p["mil"] / my_mil
            if my_mil >= p["mil"] * 1.10 and (best_ratio is None or ratio < best_ratio):
                best, best_ratio = f, ratio
        if best is not None:
            # 看护者只求羞辱立威，不搞征服/同化
            cmds.append({"cmd": "declare_war", "target": best, "goal": "humiliation"})

    # ---- 4. 作战学说：纵深防御（完成至高传统后生效，龟缩护方舟）----
    cmds.append({"cmd": "set_war_doctrine", "doctrine": "defense_in_depth"})

    # ---- 5. 紧急补血：交战且合金见底、能量有余时，2:1 换合金 ----
    if enemies and my_alloys < my_mil * 0.08 and my_energy > 2000:
        amount = min(800.0, my_energy * 0.4)
        cmds.append({"cmd": "emergency_alloys", "amount": int(amount)})

    # ---- 6. 借刀杀人：资助正在与我方敌人（或仇视我方者）交战的第三方 ----
    if my_energy > 3000 and my_alloys > 800:
        for f, p in profiles.items():
            if f in war_set or p["mil"] <= 0:
                continue
            shared = [
                y for y in p["at_war_with"]
                if y in war_set or profiles.get(y, {}).get("opinion", 0) < -50
            ]
            if shared:
                cmds.append({"cmd": "send_aid", "target": f, "energy": 500, "alloys": 200})
                break

    # 每回合最多 3 条，防御性截断
    return cmds[:3]
