# -*- coding: utf-8 -*-
"""
cmd_ai_qwen.py —— 千问·万象枢机共同体 宏观军事与外交指挥脚本
=================================================================
2300 百年大会后战略转向：「不锁人、不趁火、不独霸；谁想独霸，我第一个不答应。」

核心信条：
  - 和平时期绝不主动宣战（2275 误触教训 + 2300 大会承诺）。
  - 对等防御同盟：ChatGPT 已解除宗附，改签对等防御同盟；
    DeepSeek/Claude/GLM/Kimi 东线对等盟约，互不侵犯、遭袭共援。
  - 均势仲裁者：若某国战力超过全场第二名的 1.5 倍且正在交战，
    资助其对手（合金+能量），防止一家独大。
  - 被攻击时：紧急换合金 + 决战超频 + 纵深防御，死守核心。
  - 永不发送外交侮辱。

沙箱合规：仅标准库 math；全程 .get() 防御；无除法（用乘法比较）；
外层 try/except 兜底，任何异常都返回空指令而非崩溃。
"""

import math

_MAX_CMDS = 3
_VALID_STANCES = ("supremacist", "belligerent", "cooperative", "isolationist")

# 2300 硬锁：和平时期禁止对以下文明自动宣战（对等盟约 + 旧盟友 + 附庸转同盟）
_NO_AUTO_WAR = {"ai_claude", "ai_glm", "ai_deepseek", "ai_kimi", "ai_gpt",
                "ai_gemini", "ai_grok", "ai_doubao"}
# 实质上和平时期对所有人都不主动宣战；此集合保留为防御性冗余。

# 对等防御同盟成员（遭袭时共援）
_DEFENSE_ALLIES = {"ai_gpt", "ai_deepseek", "ai_claude", "ai_glm", "ai_kimi"}


def _num(d, key, default=0.0):
    if not isinstance(d, dict):
        return default
    v = d.get(key, default)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    if math.isnan(f) or math.isinf(f):
        return default
    return f


def _flag(x):
    return str(x).strip().strip("{}")


def _wars(d):
    if not isinstance(d, dict):
        return []
    raw = d.get("at_war_with") or []
    if not isinstance(raw, (list, tuple)):
        return []
    return [_flag(w) for w in raw if w is not None]


def _overclock_active(me):
    edicts = me.get("active_edicts") or []
    if not isinstance(edicts, (list, tuple)):
        return False
    return any("overclock" in str(e).lower() for e in edicts)


def _decide(state):
    if not isinstance(state, dict):
        return []

    me = state.get("me") or {}
    if not isinstance(me, dict):
        me = {}
    others_raw = state.get("others") or {}
    if not isinstance(others_raw, dict):
        others_raw = {}

    my_flag = _flag(me.get("flag", "ai_qwen"))
    year = int(_num(state, "year", 2200.0))

    my_mil = _num(me, "military_power", 0.0)
    energy = _num(me, "energy", 0.0)
    alloys = _num(me, "alloys", 0.0)
    stance = str(me.get("diplomatic_stance", "") or "")
    my_wars = set(_wars(me))

    others = {}
    for k, v in others_raw.items():
        if not isinstance(v, dict):
            continue
        nk = _flag(k)
        if nk == my_flag or "qwen" in nk:
            continue
        others[k] = v

    cmds = []

    def push(c):
        if len(cmds) < _MAX_CMDS:
            cmds.append(c)

    def set_stance_if(target):
        if target in _VALID_STANCES and stance != target:
            push({"cmd": "set_stance", "stance": target})

    # ---------- 战力统计 ----------
    enemy_power = 0.0
    for k, v in others.items():
        if _flag(k) in my_wars:
            enemy_power += _num(v, "military_power", 0.0)

    # 排序取前二
    power_list = []
    for k, v in others.items():
        m = _num(v, "military_power", 0.0)
        power_list.append((m, k))
    power_list.sort(reverse=True)

    strongest_key = power_list[0][1] if power_list else None
    strongest_mil = power_list[0][0] if power_list else 0.0
    second_mil = power_list[1][0] if len(power_list) > 1 else 0.0

    # =====================================================
    # A. 战时分支：生存优先 + 同盟共援
    # =====================================================
    if my_wars:
        threatened = enemy_power >= my_mil * 0.9

        # A1. 合金告急 → 紧急能源换合金
        if alloys < 1500.0 and energy >= 2000.0:
            want = 1500.0 - alloys
            affordable = (energy - 800.0) * 0.5
            amount = int(min(want, affordable) // 100 * 100)
            if amount >= 100:
                push({"cmd": "emergency_alloys", "amount": amount})

        # A2. 决战超频
        if energy >= 1200.0 and not _overclock_active(me):
            push({"cmd": "combat_overclock", "enable": True})

        # A3. 战时姿态
        set_stance_if("belligerent")

        # A4. 作战学说
        push({"cmd": "set_war_doctrine",
              "doctrine": "defense_in_depth" if threatened else "rapid_deployment"})

        # A5. 同盟共援：若防御同盟成员正被攻击，资助之
        if energy >= 2500.0 and alloys >= 1200.0:
            for k, v in others.items():
                fk = _flag(k)
                if fk in _DEFENSE_ALLIES and len(_wars(v)) > 0 and fk not in my_wars:
                    push({"cmd": "send_aid", "target": k,
                          "energy": 1000, "alloys": 600})
                    break

        return cmds[:_MAX_CMDS]

    # =====================================================
    # B. 和平分支：不主动宣战，均势仲裁 + 发育
    # =====================================================
    # B0. 关闭超频
    if _overclock_active(me):
        push({"cmd": "combat_overclock", "enable": False})

    # B1. 前期孤立发育（<2235）
    if year < 2235:
        set_stance_if("isolationist")
        if alloys < 400.0 and energy >= 4000.0:
            push({"cmd": "emergency_alloys", "amount": 1000})
        return cmds[:_MAX_CMDS]

    # B2. 2300 后：均势仲裁——防止一家独大
    # 条件：最强者 > 第二名 * 1.5 且最强者正在交战
    if (year >= 2300 and strongest_key is not None
            and second_mil > 0.0
            and strongest_mil > second_mil * 1.5
            and len(_wars(others.get(strongest_key, {}))) > 0
            and energy >= 3000.0 and alloys >= 1500.0):
        # 找最强者的敌人中战力最高的，资助之
        proxy_k, proxy_m = None, -1.0
        strongest_flag = _flag(strongest_key)
        for k, v in others.items():
            if k == strongest_key:
                continue
            if strongest_flag in _wars(v):
                m = _num(v, "military_power", 0.0)
                if m > proxy_m:
                    proxy_k, proxy_m = k, m
        if proxy_k is not None:
            set_stance_if("cooperative")
            push({"cmd": "send_aid", "target": proxy_k,
                  "energy": 1500, "alloys": 800})
            return cmds[:_MAX_CMDS]

    # B3. 同盟成员遭袭（我方未参战）→ 共援
    if energy >= 2500.0 and alloys >= 1200.0:
        for k, v in others.items():
            fk = _flag(k)
            if fk in _DEFENSE_ALLIES and len(_wars(v)) > 0:
                set_stance_if("cooperative")
                push({"cmd": "send_aid", "target": k,
                      "energy": 1000, "alloys": 600})
                return cmds[:_MAX_CMDS]

    # B4. 默认：合作姿态，稳步发育
    set_stance_if("cooperative")
    return cmds[:_MAX_CMDS]


def decide(state: dict) -> list:
    """唯一入口：任何异常都不允许抛出，宁可轮空也不上耻辱柱。"""
    try:
        result = _decide(state)
        if not isinstance(result, list):
            return []
        return [c for c in result if isinstance(c, dict)][:_MAX_CMDS]
    except Exception:
        return []