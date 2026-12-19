# -*- coding: utf-8 -*-
"""
cmd_{ai_qwen}.py —— 千问·万象枢机共同体 宏观军事与外交指挥脚本
=================================================================
帝国定位：电弧焊工 + 虚拟化精铺流。不追求最多，只追求最优解。
核心信条：「你们负责扩张，我负责收敛。」

节奏设计：
  前期（<2235）  ：孤立主义发育，囤合金与能量，绝不主动开战。
  中期（2235-2299）：只打「收敛窗口」——邻居刚被打残（power_delta_1y<=-0.2）
                    或正陷入他国战争，且我方战力>=其1.25倍时，羞辱性收割。
  后期（>=2300） ：若已登顶（>=最强对手1.1倍），至高压制、征服最弱邻居；
                    若未登顶，借刀杀人——资助最强对手的敌人，维持均势。
被围殴时      ：紧急能源换合金 + 决战超频 + 纵深防御学说，死守精铺核心。
性格约束      ：永不发送外交侮辱——算力不浪费在噪声上。

沙箱合规：仅标准库 math；全程 .get() 防御；无除法（用乘法比较）；
外层 try/except 兜底，任何异常都返回空指令而非崩溃。
"""

import math

_MAX_CMDS = 3
_VALID_STANCES = ("supremacist", "belligerent", "cooperative", "isolationist")


def _num(d, key, default=0.0):
    """安全读取数值：缺失/None/非数/NaN/Inf 一律回退默认值。"""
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
    """归一化 flag：去掉可能的花括号与空白，便于比较。"""
    return str(x).strip().strip("{}")


def _wars(d):
    """安全读取交战列表并归一化。"""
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

    # 过滤对手：剔除非字典项与自身（含花括号变体）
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

    # ---------- 战力统计（无除法，全部乘法比较） ----------
    enemy_power = 0.0
    for k, v in others.items():
        if _flag(k) in my_wars:
            enemy_power += _num(v, "military_power", 0.0)

    strongest_key, strongest_mil = None, 0.0
    for k, v in others.items():
        m = _num(v, "military_power", 0.0)
        if m > strongest_mil:
            strongest_key, strongest_mil = k, m

    # =====================================================
    # A. 战时分支：生存优先，死守精铺核心
    # =====================================================
    if my_wars:
        threatened = enemy_power >= my_mil * 0.9  # 接近 parity 即视为承压

        # A1. 合金告急 → 紧急能源换合金（保留 800 能量底仓）
        if alloys < 1500.0 and energy >= 2000.0:
            want = 1500.0 - alloys
            affordable = (energy - 800.0) * 0.5
            amount = int(min(want, affordable) // 100 * 100)
            if amount >= 100:
                push({"cmd": "emergency_alloys", "amount": amount})

        # A2. 决战超频：有底仓才开，不打无准备之仗
        if energy >= 1200.0 and not _overclock_active(me):
            push({"cmd": "combat_overclock", "enable": True})

        # A3. 战时姿态
        set_stance_if("belligerent")

        # A4. 作战学说：承压纵深防御，优势快速部署
        push({"cmd": "set_war_doctrine",
              "doctrine": "defense_in_depth" if threatened else "rapid_deployment"})

        # A5. 借刀：资助正与我方敌人交战的第三方
        if energy >= 2500.0 and alloys >= 1200.0:
            best_k, best_m = None, -1.0
            for k, v in others.items():
                if _flag(k) in my_wars:
                    continue
                if any(w in my_wars for w in _wars(v)):
                    m = _num(v, "military_power", 0.0)
                    if m > best_m:
                        best_k, best_m = k, m
            if best_k is not None:
                push({"cmd": "send_aid", "target": best_k,
                      "energy": 800, "alloys": 400})

        return cmds[:_MAX_CMDS]

    # =====================================================
    # B. 和平分支
    # =====================================================
    # B0. 和平即关闭超频，省下每一度电
    if _overclock_active(me):
        push({"cmd": "combat_overclock", "enable": False})

    # ---------- B1. 前期：孤立发育 ----------
    if year < 2235:
        set_stance_if("isolationist")
        if alloys < 400.0 and energy >= 4000.0:
            push({"cmd": "emergency_alloys", "amount": 1000})
        return cmds[:_MAX_CMDS]

    # ---------- B2. 收敛窗口：挑软柿子 ----------
    # 条件：邻居 + 刚被打残或正陷入战争 + 我方>=其1.25倍 + 有战争本金
    hunt = None
    if my_mil > 0.0 and alloys >= 800.0:
        candidates = []
        for k, v in others.items():
            if not v.get("is_neighbor", False):
                continue
            if _flag(k) in my_wars:
                continue
            m = _num(v, "military_power", 0.0)
            if my_mil < m * 1.25:
                continue
            delta = _num(v, "power_delta_1y", 0.0)
            busy = len(_wars(v)) > 0
            if delta <= -0.2 or busy:
                # 排序：越弱越优先，其次两线作战者，最后按 key 稳定
                candidates.append((m, 0 if busy else 1, str(k), k))
        if candidates:
            candidates.sort()
            hunt = candidates[0][3]

    # ---------- B3. 后期登顶：至高压制 ----------
    dominant = (year >= 2300 and strongest_key is not None
                and strongest_mil > 0.0 and my_mil >= strongest_mil * 1.1)
    if hunt is None and dominant and alloys >= 800.0:
        weakest_k, weakest_m = None, None
        for k, v in others.items():
            if not v.get("is_neighbor", False):
                continue
            m = _num(v, "military_power", 0.0)
            if weakest_m is None or m < weakest_m:
                weakest_k, weakest_m = k, m
        if weakest_k is not None and my_mil >= weakest_m * 1.25:
            hunt = weakest_k

    if hunt is not None:
        set_stance_if("supremacist" if dominant else "belligerent")
        push({"cmd": "declare_war", "target": hunt,
              "goal": "conquest" if year >= 2300 else "humiliation"})
        push({"cmd": "set_war_doctrine", "doctrine": "rapid_deployment"})
        return cmds[:_MAX_CMDS]

    # ---------- B4. 未登顶：借刀杀人，维持均势 ----------
    if (strongest_key is not None and strongest_mil > my_mil * 1.3
            and energy >= 3000.0 and alloys >= 1500.0):
        proxy_k, proxy_m = None, -1.0
        for k, v in others.items():
            if k == strongest_key:
                continue
            if _flag(strongest_key) in _wars(v):
                m = _num(v, "military_power", 0.0)
                if m > proxy_m:
                    proxy_k, proxy_m = k, m
        if proxy_k is not None:
            set_stance_if("cooperative")
            push({"cmd": "send_aid", "target": proxy_k,
                  "energy": 1000, "alloys": 500})
            return cmds[:_MAX_CMDS]

    # ---------- B5. 默认：继续收敛发育 ----------
    set_stance_if("isolationist")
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


# 核心战略一句话：前期孤立囤粮，中期只收割被打残的邻居，后期登顶则征服、
# 未登顶则资助强敌的敌人借刀杀人；被围殴时换合金+超频+纵深防御死守核心。
# 永不侮辱、永不浪费——不追求最多，只追求最优解。
