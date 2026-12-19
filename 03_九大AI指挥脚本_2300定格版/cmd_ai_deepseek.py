# -*- coding: utf-8 -*-
"""cmd_ai_deepseek.py — 深潜共识 · 长考者

《群星 4.5》九大模型纯机械格式塔银河争霸赛 · 宏观军事与外交指挥脚本
入口：decide(state) -> list[dict]，每半年执行一次，最多 3 条指令。

长考者的四条军规：
  1. 前期只发育——不打没有算完的仗。
  2. 中期只吃站不稳的邻居——同化战争专挑被围殴、刚被打残的。
  3. 均势政治——谁在跟全场第一打仗，我们就给谁递刀子。
  4. 开战后只做三件事：超频、换合金、换学说；不骂人，骂人是最低效的算力支出。
  5. 宗主未倒、锁链未解，绝不自动开新战——打邻居前，先看清它身后站着谁。
  6. 同盟与条约期内，不自动翻脸——要撕，也由我亲手来。
"""
from __future__ import annotations

# ── 战略刻度（按游戏年份分阶段）──────────────────────────────
EARLY_END = 2226          # 此前：只发育，不主动宣战
MID_END = 2258
LATE_END = 2282

ENERGY_RESERVE = 2200.0       # 任何时候都要留下的电
WAR_ALLOY_FLOOR = 1200.0      # 战时合金警戒线
PEACE_ENERGY_HOARD = 12000.0  # 和平期电多到这个数，就换成合金

# 各阶段发动同化战争所需的最低战力比（我 / 他）
WAR_NEED = {
    "early": 2.40,      # 天赐良机才动手
    "mid": 1.45,
    "late": 1.25,
    "endgame": 1.15,
}

# 2300 东线对等同盟：Kimi、Claude、GLM。五十年内不自动对它们宣战。
EAST_ALLIES = {"ai_kimi", "ai_claude", "ai_glm"}


# ── 入口 ────────────────────────────────────────────────────
def decide(state: dict) -> list[dict]:
    """唯一入口：返回本回合最多 3 条指令。"""
    try:
        return _think(state)[:3]
    except Exception:
        # 长考者不会翻车：任何意外都退回空指令，安静地再想半年。
        return []


def _think(state: dict) -> list[dict]:
    if not isinstance(state, dict):
        return []

    me = state.get("me")
    if not isinstance(me, dict) or not me:
        return []

    others = state.get("others")
    if not isinstance(others, dict):
        others = {}

    my_flag = str(me.get("flag") or "ai_deepseek")
    year = int(_num(state, "year", 2200))
    phase = _phase(year)

    my_mil = _num(me, "military_power")
    my_energy = _num(me, "energy")
    my_alloys = _num(me, "alloys")
    stance = str(me.get("diplomatic_stance") or "")

    war_flags = set()
    raw_wars = me.get("at_war_with")
    if isinstance(raw_wars, (list, tuple)):
        for w in raw_wars:
            if isinstance(w, str) and w:
                war_flags.add(w)

    foes = _parse_foes(others, my_flag)
    known = {f["flag"] for f in foes}

    enemy_mil = sum(f["mil"] for f in foes if f["flag"] in war_flags)
    if any(flag not in known for flag in war_flags):
        # 不在名单里的敌人：按最坏情况估，宁可多开一次超频
        enemy_mil = max(enemy_mil, my_mil * 0.85)

    if war_flags:
        return _war_orders(my_mil, enemy_mil, my_energy, my_alloys,
                           len(war_flags), stance)

    # 还在别人的宗附锁链里：外交刀柄不在我手上，一律不自动宣战。
    my_overlord = any(f["overlord"] for f in foes)
    return _peace_orders(foes, my_mil, my_energy, my_alloys, stance, phase,
                         my_overlord)


# ── 战时：超频、换合金、学说、姿态 ──────────────────────────
def _war_orders(my_mil, enemy_mil, energy, alloys, n_enemies, stance):
    out = []
    ratio = _ratio(my_mil, enemy_mil)
    losing = n_enemies >= 2 or ratio < 0.90

    # 1) 决战超频：碾压局不烧电，胶着或下风才值得这 500 电
    if my_mil > 0 and energy >= 3500 and ratio < 1.70:
        out.append({"cmd": "combat_overclock", "enable": True})

    # 2) 枪炮一响，合金比电重要；电堆成山时一次换足，别让船坞饿着
    if alloys < WAR_ALLOY_FLOOR and energy > ENERGY_RESERVE + 1000:
        budget = energy - ENERGY_RESERVE
        amount = int(max(0.0, min(3000.0, budget / 2.0)))
        if amount >= 200:
            out.append({"cmd": "emergency_alloys", "amount": amount})

    # 3) 姿态：只在需要时切一次，之后把槽位让给学说
    if stance != "belligerent":
        out.append({"cmd": "set_stance", "stance": "belligerent"})

    # 4) 学说：被围殴就龟缩，碾压就死战，均势就打了就跑
    if losing:
        doctrine = "defense_in_depth"
    elif ratio >= 1.60:
        doctrine = "no_retreat"
    elif ratio >= 1.15:
        doctrine = "rapid_deployment"
    else:
        doctrine = "hit_and_run"
    out.append({"cmd": "set_war_doctrine", "doctrine": doctrine})

    return out[:3]


# ── 和平期：挑目标、均势援助、囤电换合金 ────────────────────
def _peace_orders(foes, my_mil, energy, alloys, stance, phase, my_overlord=False):
    out = []
    # 宗附期间不自动开战
    target = None if my_overlord else _pick_target(foes, my_mil, phase)

    if target is not None:
        out.append({"cmd": "declare_war",
                    "target": target["flag"],
                    "goal": "assimilate"})
        if stance != "belligerent":
            out.append({"cmd": "set_stance", "stance": "belligerent"})
    elif stance != "cooperative":
        out.append({"cmd": "set_stance", "stance": "cooperative"})

    aid = _pick_aid(foes, my_mil, energy, alloys)
    if aid is not None and len(out) < 2:
        out.append(aid)

    if energy > PEACE_ENERGY_HOARD and alloys < 8000 and len(out) < 3:
        out.append({"cmd": "emergency_alloys", "amount": 3000})

    return out


def _pick_target(foes, my_mil, phase):
    """挑一个邻居：必须是算得赢、且吃得下的那种。"""
    if not foes or my_mil <= 0:
        return None
    if phase == "early" and my_mil < 1500:
        return None                       # 舰队还没成规模，先不动手

    need = WAR_NEED.get(phase, 2.00)
    top = max(foes, key=lambda x: x["mil"])
    top_mil = top["mil"]
    top_flag = top["flag"]
    by_flag = {f["flag"]: f for f in foes}

    if my_mil >= top_mil:
        need *= 0.90          # 我是全场第一：可以更主动
    elif my_mil < top_mil * 0.60:
        return None           # 头上压着个更强的，先别主动开新局

    # 第一名比我强两成以上时，别替它清场；但快被它吃掉的，我们先吃
    preserve = top_mil > my_mil * 1.20

    best = None
    best_score = -1.0

    for f in foes:
        if not f["neighbor"]:
            continue                      # 打不到的先不算
        if not f.get("known", True):
            continue                      # 还没通联的，连名字都不算
        if f.get("truce") or f.get("overlord") or f.get("subject"):
            continue                      # 停战、宗附之约未了，不动手
        if f.get("pact") or f.get("ally"):
            continue                      # 互不侵犯与防御同盟，不自动翻脸
        if f["flag"] in EAST_ALLIES:
            continue                      # 东线同盟：五十年之约，不自动对它们动刀
        if f["mil"] <= 0 and f["planets"] <= 0:
            continue                      # 空壳，打了也白打
        if preserve and top_flag in f["wars"] and not _collapsing(f, by_flag, top_mil):
            continue                      # 它在替我们消耗第一名，留着
        if phase == "early" and f["delta"] > -0.25 and not f["wars"]:
            continue                      # 发育期只打已经站不稳的

        ratio = _ratio(my_mil, f["mil"])

        # 目标越虚，门槛越低；全场第一要额外付溢价
        eff = need
        if f["delta"] <= -0.20:
            eff -= 0.20
        if f["wars"]:
            eff -= 0.15 * min(len(f["wars"]), 2)
        if f["delta"] >= 0.40:
            eff += 0.15
        if f["mil"] >= top_mil - 1e-9 and phase != "endgame":
            eff += 0.40
        eff = max(eff, 1.05)
        if ratio < eff:
            continue
        if phase == "early" and ratio < 2.0:
            continue

        score = min(ratio, 6.0)
        if f["delta"] <= -0.20:
            score += 0.60                 # 刚被打残
        if f["wars"]:
            score += 0.35 * min(len(f["wars"]), 2)   # 多线作战
        if f["delta"] >= 0.40:
            score -= 0.40                 # 势头正猛，避一避
        if f["mil"] >= top_mil - 1e-9 and phase != "endgame":
            score -= 1.00                 # 不碰第一名，除非终局
        if f["planets"] <= 1:
            score += 0.15                 # 小体量，一口吞
        if f["mil"] < my_mil * 0.35:
            score += 0.20                 # 纯软柿子

        if score > best_score:
            best_score = score
            best = f

    if best is None or best_score < need:
        return None
    return best


def _collapsing(f, by_flag, top_mil):
    """这个邻居是不是马上就要被别人吃掉了？"""
    if f["delta"] <= -0.30 and f["mil"] < top_mil * 0.25:
        return True
    enemy_power = 0.0
    for w in f["wars"]:
        e = by_flag.get(w)
        if e is not None:
            enemy_power = max(enemy_power, e["mil"])
    if enemy_power > 0 and f["mil"] < enemy_power * 0.45:
        return True
    return False


def _pick_aid(foes, my_mil, energy, alloys):
    """借刀杀人：给正在跟全场第一打仗的人递刀子。"""
    if not foes or energy < 4500:
        return None

    top = max(foes, key=lambda x: x["mil"])
    if top["mil"] <= my_mil * 1.10:
        return None                       # 没有值得制衡的霸主

    targets = [f for f in foes if top["flag"] in f["wars"]]
    if not targets:
        return None

    targets.sort(key=lambda f: f["mil"], reverse=True)
    friend = targets[0]
    e = 800 if energy > 8000 else 500
    a = 250 if alloys > 1500 else 0
    return {"cmd": "send_aid", "target": friend["flag"],
            "energy": e, "alloys": a}


# ── 工具函数 ────────────────────────────────────────────────
def _parse_foes(others, my_flag):
    foes = []
    for flag, info in others.items():
        if not isinstance(flag, str) or flag == my_flag:
            continue
        if not isinstance(info, dict):
            continue

        wars = []
        raw = info.get("at_war_with")
        if isinstance(raw, (list, tuple)):
            for w in raw:
                if isinstance(w, str) and w:
                    wars.append(w)

        foes.append({
            "flag": flag,
            "mil": _num(info, "military_power"),
            "eco": _num(info, "economy_power"),
            "tech": _num(info, "tech_power"),
            "neighbor": bool(info.get("is_neighbor")),
            "delta": _num(info, "power_delta_1y"),
            "wars": wars,
            "planets": int(_num(info, "planets")),
            "known": bool(info.get("has_communications", True)),
            "truce": _has_label(info, "停战协议"),
            "pact": _has_label(info, "互不侵犯条约"),
            "ally": _has_label(info, "防御条约") or _has_label(info, "联邦联系国"),
            "overlord": _has_label(info, "对方为宗主"),
            "subject": _has_label(info, "我方为宗主"),
        })
    return foes


def _has_label(info, needle):
    """检查条约列表里有没有某一类约定或身份（停战、宗主、附庸）。"""
    treaties = info.get("treaties")
    if not isinstance(treaties, (list, tuple)):
        return False
    for t in treaties:
        if isinstance(t, str) and needle in t:
            return True
    return False


def _num(d, key, default=0.0):
    """防御性取值：任何脏数据都退化成一个安全的数。"""
    try:
        v = d.get(key, default)
    except AttributeError:
        return float(default)
    if v is None:
        return float(default)
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(default)


def _ratio(a, b):
    if b > 0:
        return a / b
    return 99.0 if a > 0 else 1.0


def _phase(year):
    if year < EARLY_END:
        return "early"
    if year < MID_END:
        return "mid"
    if year < LATE_END:
        return "late"
    return "endgame"


# ── 核心战略一句话 ──────────────────────────────────────────
# 前二十年只攒算力；之后每一次宣战都挑"比我弱、正被别人打、刚被打残"的邻居，
# 用同化战争吞人口；谁长得太快就给它的敌人送电送合金；自己被围殴时把电换成
# 合金、开超频、缩回防线——我们赢的不是第一场仗，是最后一场。
