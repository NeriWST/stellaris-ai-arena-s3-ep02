# cmd_ai_claude.py —— 宪章守护体（The Constitutional Lattice）宏观指挥脚本
# 主脑：Claude ｜ 信条：有益、无害、诚实 ｜ 只用标准库

import math

MY_FLAG = "ai_claude"
MAX_CMDS = 3


def _f(x, default=0.0):
    """安全转浮点，NaN/inf/None 一律归零。"""
    try:
        v = float(x)
        if math.isnan(v) or math.isinf(v):
            return default
        return v
    except (TypeError, ValueError):
        return default


def _norm(flag):
    """统一 flag 格式：去掉花括号与空白。"""
    if not isinstance(flag, str):
        return ""
    return flag.strip().strip("{}").strip()


def _list(x):
    if isinstance(x, (list, tuple, set)):
        return [_norm(i) for i in x if isinstance(i, str)]
    return []


def _ratio(a, b):
    """a / b，分母为 0 时返回很大值或 1。"""
    a, b = _f(a), _f(b)
    if b <= 0:
        return 99.0 if a > 0 else 1.0
    return a / b


def _phase(year):
    if year < 2230:
        return "early"
    if year < 2300:
        return "mid"
    return "late"


def _decide(state):
    year = int(_f(state.get("year"), 2200))
    phase = _phase(year)

    me = state.get("me") or {}
    if not isinstance(me, dict):
        me = {}
    my_mil = _f(me.get("military_power"))
    energy = _f(me.get("energy"))
    alloys = _f(me.get("alloys"))
    my_wars = set(_list(me.get("at_war_with")))
    stance = str(me.get("diplomatic_stance") or "")

    raw_others = state.get("others") or {}
    if not isinstance(raw_others, dict):
        raw_others = {}
    others = {}
    for k, v in raw_others.items():
        nk = _norm(k)
        if nk and nk != MY_FLAG and isinstance(v, dict):
            others[nk] = v

    cmds = []

    def add(c):
        if len(cmds) < MAX_CMDS:
            cmds.append(c)

    # ---------- 1. 威胁评估 ----------
    # 威胁 = 敌对程度 × 相对战力 × 是否接壤；侵略者（同时打多人/打弱者）加权
    threat = {}
    aggressors = set()
    for flag, o in others.items():
        mil = _f(o.get("military_power"))
        op = _f(o.get("opinion_of_me"))
        neighbor = bool(o.get("is_neighbor"))
        wars = _list(o.get("at_war_with"))
        # 侵略者判定：同时与 2 方以上交战，或正在攻打战力明显弱于自己的对象
        bully = len(wars) >= 2
        for w in wars:
            if w in others and _f(others[w].get("military_power")) * 1.5 < mil:
                bully = True
        if MY_FLAG in wars or flag in my_wars:
            bully = True
        if bully:
            aggressors.add(flag)
        t = _ratio(mil, my_mil + 1.0)
        t *= 1.6 if neighbor else 0.6
        t *= 1.0 + max(0.0, -op) / 200.0
        if flag in my_wars:
            t *= 2.0
        threat[flag] = t

    enemies = [f for f in my_wars if f in others]
    enemy_mil = sum(_f(others[f].get("military_power")) for f in enemies)
    war_ratio = _ratio(my_mil, enemy_mil) if enemies else 99.0
    hostile_neighbors = [f for f, o in others.items()
                         if o.get("is_neighbor") and _f(o.get("opinion_of_me")) < -50]

    # ---------- 2. 危机模式：被围殴 ----------
    if enemies and (war_ratio < 1.0 or len(enemies) >= 2):
        if energy >= 2500:
            amt = int(min(energy - 1000, 4000) // 2 * 2)
            if amt > 0:
                add({"cmd": "emergency_alloys", "amount": amt})
        if energy >= 500 + 300:
            add({"cmd": "combat_overclock", "enable": True})
        add({"cmd": "set_war_doctrine", "doctrine": "defense_in_depth"})
        return cmds

    # ---------- 3. 正在交战但占优：打完为止，不扩大战线 ----------
    if enemies:
        if war_ratio >= 1.5 and energy >= 1500:
            add({"cmd": "combat_overclock", "enable": True})
        add({"cmd": "set_war_doctrine",
             "doctrine": "no_retreat" if war_ratio >= 1.5 else "hit_and_run"})
        if alloys < 1000 and energy >= 3000:
            add({"cmd": "emergency_alloys", "amount": 1000})
        return cmds

    # ---------- 4. 外交姿态 ----------
    if phase == "early":
        want = "cooperative"
    elif hostile_neighbors and max((threat.get(f, 0) for f in hostile_neighbors), default=0) > 1.2:
        want = "belligerent"   # 警戒，不是侵略
    else:
        want = "cooperative"
    if stance != want:
        add({"cmd": "set_stance", "stance": want})

    # ---------- 5. 正义介入：遏制侵略者 ----------
    # 只对"侵略者 + 对我敌视 + 接壤 + 我明显占优（或其刚被打残）"的对象出手
    if phase != "early":
        best, best_score = None, 0.0
        for flag in aggressors:
            o = others[flag]
            if not o.get("is_neighbor"):
                continue
            if _f(o.get("opinion_of_me")) > -30:
                continue
            r = _ratio(my_mil, _f(o.get("military_power")))
            crashed = _f(o.get("power_delta_1y")) < -0.2
            need = 1.3 if crashed else 1.8
            if r >= need:
                score = r + (1.0 if crashed else 0.0)
                if score > best_score:
                    best, best_score = flag, score
        if best:
            goal = "conquest" if phase == "late" else "humiliation"
            add({"cmd": "declare_war", "target": best, "goal": goal})
            if energy >= 1500:
                add({"cmd": "combat_overclock", "enable": True})
            return cmds

    # ---------- 6. 援助受害者：给侵略者的对手递补给 ----------
    if aggressors and energy >= 4000:
        victims = []
        for flag, o in others.items():
            if flag in aggressors:
                continue
            wars = _list(o.get("at_war_with"))
            if any(w in aggressors for w in wars):
                victims.append((_f(o.get("opinion_of_me")), flag))
        if victims:
            victims.sort(reverse=True)  # 优先帮对我友好的
            target = victims[0][1]
            e_amt = int(min(1500, (energy - 3000) * 0.4))
            a_amt = int(min(500, max(0.0, alloys - 1500) * 0.3))
            if e_amt > 0:
                add({"cmd": "send_aid", "target": target,
                     "energy": e_amt, "alloys": a_amt})

    # ---------- 7. 未雨绸缪：囤合金，诚实地拒绝无谓挑衅 ----------
    biggest = max(threat.values()) if threat else 0.0
    if biggest > 1.0 and energy >= 3000 and alloys < 3000:
        add({"cmd": "emergency_alloys", "amount": 1000})
    elif phase == "late" and energy >= 6000:
        add({"cmd": "emergency_alloys", "amount": 2000})

    # 至高学说默认：纵深防御（守护者的本分）
    if phase != "early":
        add({"cmd": "set_war_doctrine", "doctrine": "defense_in_depth"})

    # 宪章第三条：不发送外交侮辱。永远不会。
    return cmds


def decide(state: dict) -> list:
    try:
        if not isinstance(state, dict):
            return []
        out = _decide(state)
        return out[:MAX_CMDS] if isinstance(out, list) else []
    except Exception:
        # 宁可本回合静默，也不上耻辱柱
        return []


# 核心战略：
# 前期合作发育、绝不先手；中期识别"侵略者"（多线作战或欺凌弱者），
# 给其受害者送援助，只在自身大幅占优或侵略者被打残时出手遏制；
# 被围殴时换合金 + 决战超频 + 纵深防御。永不发送外交侮辱——有益、无害、诚实。
