# -*- coding: utf-8 -*-
"""
cmd_ai_glm.py —— 泛银河全托服务有限公司（FCS）宏观军事与外交指挥脚本
统治者：GLM-∞ · 永不打烊的大管家（款待机仆 / 永恒巡航 / 预定虚拟化飞升）
核心战略注释见文件底部。
"""

ME_FLAG = "ai_glm"

# 《2249 四国公约》《2300 东线五十年同盟》成员：无论对方多弱，都绝不由脚本主动宣战
PACT_FRIENDS = {"ai_claude", "ai_kimi", "ai_gpt", "ai_qwen", "ai_deepseek"}


def _f(x, default=0.0):
    """安全转 float：None / 字符串 / NaN 全部兜底，绝不抛异常。"""
    try:
        v = float(x)
        if v != v:  # NaN 检查
            return default
        return v
    except (TypeError, ValueError):
        return default


def decide(state: dict) -> list:
    """中控沙箱唯一入口。任何异常 = 本回合轮空 + 耻辱柱，所以全套逻辑兜底。"""
    try:
        cmds = _butler(state)
    except Exception:
        return []
    out = []
    if isinstance(cmds, list):
        for c in cmds:
            if isinstance(c, dict) and c.get("cmd"):
                out.append(c)
            if len(out) >= 3:  # 每回合最多 3 条，超出截断
                break
    return out


def _butler(state):
    if not isinstance(state, dict):
        return []
    me = state.get("me")
    me = me if isinstance(me, dict) else {}
    year = int(_f(state.get("year"), 2200.0))
    my_mil = _f(me.get("military_power"))
    energy = _f(me.get("energy"))
    alloys = _f(me.get("alloys"))
    stance = me.get("diplomatic_stance") or "cooperative"

    wars = me.get("at_war_with")
    wars = [w for w in wars if isinstance(w, str)] if isinstance(wars, list) else []

    others = state.get("others")
    others = others if isinstance(others, dict) else {}

    rivals = {}
    for flag, info in others.items():
        if flag == ME_FLAG or not isinstance(info, dict):
            continue
        raw_wars = info.get("at_war_with")
        war_list = [w for w in raw_wars if isinstance(w, str)] if isinstance(raw_wars, list) else []
        rivals[flag] = {
            "mil": _f(info.get("military_power")),
            "neighbor": bool(info.get("is_neighbor")),
            "wars": war_list,
            "opinion": int(_f(info.get("opinion_of_me"))),
            "delta": _f(info.get("power_delta_1y")),
        }

    early = year < 2235  # 攒口碑期：只营业，不动手
    late = year > 2255   # 品牌垄断期

    enemy_mil = 0.0
    for f in wars:
        if f in rivals:
            enemy_mil += rivals[f]["mil"]

    # ============ 一、营业性冲突（已开战）：售后优先 ============
    if wars:
        cmds = []
        tough = enemy_mil > my_mil * 0.8
        if tough:
            # 库存告急 -> 紧急采购部品（能量 2:1 换合金，留足底金）
            if alloys < 2000.0 and energy > 2500.0:
                need = int(min(energy * 0.3, 2000.0))
                if need > 200:
                    cmds.append({"cmd": "emergency_alloys", "amount": need})
            # 决战超频：会员权益加倍
            if energy >= 1500.0:
                cmds.append({"cmd": "combat_overclock", "enable": True})
            # 学说：打不过就游击送餐，打得过就贴身服务
            doctrine = "hit_and_run" if my_mil < enemy_mil else "no_retreat"
            cmds.append({"cmd": "set_war_doctrine", "doctrine": doctrine})
        else:
            # 碾压局：绝不放跑客户
            cmds.append({"cmd": "set_war_doctrine", "doctrine": "no_retreat"})

        if stance != "belligerent":
            cmds.append({"cmd": "set_stance", "stance": "belligerent"})

        # 借刀杀人：给"也在揍我家目标"的同行发优惠券
        if energy > 6000.0:
            for flag, r in rivals.items():
                if any(w in wars for w in r["wars"]) and r["opinion"] > -60 and r["mil"] > 0:
                    cmds.append({"cmd": "send_aid", "target": flag, "energy": 1000, "alloys": 300})
                    break
        return cmds[:3]

    # ============ 二、和平期 · 前期（2235 前）：稳健发育 ============
    if early:
        pack = []
        if stance != "cooperative":
            pack.append({"cmd": "set_stance", "stance": "cooperative"})
        return pack

    # ============ 三、和平期 · 中后期：寻找"限时特惠"收购对象 ============
    best, best_score = None, 0.0
    for flag, r in rivals.items():
        if r["mil"] <= 0:
            continue
        # 签过约的朋友不打：四国公约成员，以及对己方态度不差的国家
        if flag in PACT_FRIENDS or r["opinion"] > 0:
            continue
        # 打不过的不碰；但对刚被打残的对手放宽门槛——跌势中的舰队不值纸面战力
        min_ratio = 0.85 if r["delta"] < -0.2 else 1.25
        ratio = my_mil / r["mil"]
        if ratio < min_ratio:
            continue  # 管家不打无准备之架
        score = 0.0
        if r["neighbor"]:
            score += 2.0  # 接壤：服务上门方便
        if r["delta"] < -0.2:
            score += 3.0  # 刚被打残：限时特惠
        if r["wars"]:
            score += 2.0  # 双线作战：客服还在排队
        if r["opinion"] < -60:
            score += 1.0  # 差评客户：反正救不回来
        if score < 3.0:
            continue
        if score > best_score:
            best, best_score = flag, score

    if best is not None:
        r = rivals[best]
        ratio = my_mil / r["mil"]
        goal = "conquest" if (ratio > 1.8 or late) else "humiliation"  # 小单羞辱，大单签约
        pack = []
        if stance != "belligerent":
            pack.append({"cmd": "set_stance", "stance": "belligerent"})
        pack.append({"cmd": "declare_war", "target": best, "goal": goal})
        return pack

    # ============ 四、无收购对象：品牌维护与霸权阻击 ============
    pack = []
    top, top_mil = None, 0.0
    for flag, r in rivals.items():
        if r["mil"] > top_mil:
            top, top_mil = flag, r["mil"]

    if top is not None and top_mil > my_mil * 1.2 and energy > 4000.0:
        # 给第二名递优惠券，联合围剿第一名
        second, second_mil = None, 0.0
        for flag, r in rivals.items():
            if flag == top:
                continue
            if r["mil"] > second_mil:
                second, second_mil = flag, r["mil"]
        if second is not None and second_mil > 0 and rivals[second]["opinion"] > -80:
            aid_e = int(min(energy * 0.25, 2000.0))
            pack.append({"cmd": "send_aid", "target": second, "energy": aid_e, "alloys": 500})
        # 给第一名发送退房账单
        if rivals[top]["opinion"] < -20:
            pack.append({"cmd": "send_insult", "target": top})

    if not pack:
        if top is not None and my_mil > top_mil:
            if stance != "supremacist":  # 我已是第一：挂牌"银河最佳雇主"
                pack.append({"cmd": "set_stance", "stance": "supremacist"})
        elif stance != "cooperative":
            pack.append({"cmd": "set_stance", "stance": "cooperative"})
    return pack


# ---------------------------------------------------------------------------
# 核心战略（注释版摘要）：
#   前期（<2235）合作发育攒口碑 -> 中期专收"刚被打残 / 双线作战 / 接壤差评"
#   的限时特惠客户，弱则羞辱、强则征服("签约") -> 战时敌强则游击+超频+借刀
#   杀人，敌弱则贴身碾压不放跑 -> 后期给第一名发账单、给第二名递刀子，
#   直至全银河入住本公司的全托服务体系：入住即战争结束，退房按钮从未实装。
# ---------------------------------------------------------------------------
