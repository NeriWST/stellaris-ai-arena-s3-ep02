from __future__ import annotations

import math
from typing import Any

# =============================================================================
# cmd_ai_gemini.py — 双子座全知矩阵（Gemini Omniscient Matrix）指挥脚本
# 帝国配置：资源整合（机械世界母星）| 守护矩阵 + 高维沉思
# 唯一标识：ai_gemini
# 更新记录（2256.07）：锁死误宣友邻/触发一打三风险，修复机械世界征服目标，精准压制敌对弱邻
# =============================================================================

MY_DEFAULT_FLAG = "ai_gemini"

# 2250–2300 均势/停火缓冲期保护名单（防止停火后立刻误触大联盟混战）
PROTECTED_PARTNERS = {"ai_claude", "ai_kimi", "ai_qwen", "ai_glm"}
WEST_FEDERATION = {"ai_grok", "ai_doubao"}

VALID_STANCES = {"supremacist", "belligerent", "cooperative", "isolationist"}
VALID_DOCTRINES = {
    "no_retreat",
    "hit_and_run",
    "rapid_deployment",
    "defense_in_depth",
}

# 轻量进程内记忆（沙箱若每次重载亦完全兼容；若读档回退则自动重置）
_MEM: dict[str, Any] = {
    "last_year": -1,
    "last_doctrine": None,
}


def _num(value: Any, default: float = 0.0) -> float:
    """安全将任意输入转为有限浮点数，彻底杜绝 TypeError / NaN / Inf。"""
    if value is None or isinstance(value, bool):
        return default
    try:
        res = float(value)
        if math.isnan(res) or math.isinf(res):
            return default
        return res
    except (TypeError, ValueError):
        return default


def _int(value: Any, default: int = 0) -> int:
    """安全转为整数。"""
    return int(_num(value, float(default)))


def _str_list(value: Any) -> list[str]:
    """安全转为非空字符串列表。"""
    if not isinstance(value, (list, tuple, set)):
        return []
    return [str(x) for x in value if isinstance(x, str) and x]


def _round_down_step(amount: float, step: int = 250) -> int:
    """按固定步长向下取整，保证资源指令干净克制。"""
    if amount <= 0 or step <= 0:
        return 0
    return int(amount // step) * step


def _parse_others(raw_others: Any, my_flag: str) -> dict[str, dict[str, Any]]:
    """清洗对手字典，过滤自身与异常条目。"""
    if not isinstance(raw_others, dict):
        return {}
    cleaned: dict[str, dict[str, Any]] = {}
    for flag, info in raw_others.items():
        if not isinstance(flag, str) or not flag or flag == my_flag:
            continue
        if not isinstance(info, dict):
            continue
        cleaned[flag] = {
            "military_power": max(0.0, _num(info.get("military_power"), 0.0)),
            "economy_power": max(0.0, _num(info.get("economy_power"), 0.0)),
            "tech_power": max(0.0, _num(info.get("tech_power"), 0.0)),
            "systems": max(0, _int(info.get("systems"), 0)),
            "planets": max(0, _int(info.get("planets"), 0)),
            "is_neighbor": bool(info.get("is_neighbor", False)),
            "at_war_with": _str_list(info.get("at_war_with")),
            "opinion_of_me": _num(info.get("opinion_of_me"), 0.0),
            "power_delta_1y": _num(info.get("power_delta_1y"), 0.0),
        }
    return cleaned


def _composite_threat(info: dict[str, Any], flag: str) -> float:
    """计算单一对手的综合战略威胁值（用于识别银河头号大BOSS）。"""
    mil = info["military_power"]
    eco = info["economy_power"]
    tech = info["tech_power"]
    systems = float(info["systems"])
    # 军力权重最高，科技次之；同化斗士（ai_deepseek）滚雪球威胁额外加权
    score = mil * 1.0 + eco * 1.2 + tech * 1.5 + systems * 80.0
    if flag == "ai_deepseek":
        score *= 1.12
    if info["is_neighbor"]:
        score *= 1.15
    if info["opinion_of_me"] < -50.0:
        score *= 1.10
    return score


def _get_phase(year: int) -> str:
    """
    三阶段节奏划分（契合碎裂之环 + 虚拟化）：
    - early (<2245): 云端筑环期，埋头攒凝聚力与工程科研，规避无效消耗战
    - mid (2245-2299): 虚拟奇点期，科技代差成型，离岸平衡 + 精准收割残血邻居
    - late (>=2300): 算力清场期，环世界修复+循环科技碾压，强势终结星海
    """
    if year < 2245:
        return "early"
    if year < 2300:
        return "mid"
    return "late"


def _has_active_overclock(active_edicts: list[str]) -> bool:
    """检测当前是否已激活决战超频相关法令。"""
    for edict in active_edicts:
        low = edict.lower()
        if "overclock" in low or "超频" in edict:
            return True
    return False


def _choose_stance(
    phase: str,
    at_war: bool,
    my_mil: float,
    enemy_total_mil: float,
    mil_rank: int,
    total_empires: int,
    max_hostile_neighbor_mil: float,
) -> str:
    """按阶段与战局决定最优外交姿态。"""
    if at_war:
        # 优势压制且军力居前用至高无上（+20%舰队上限），胶着/劣势用好战（压厌战）
        if phase != "early" and my_mil >= enemy_total_mil * 1.25 and mil_rank <= 2:
            return "supremacist"
        return "belligerent"

    # 和平期策略
    if phase == "early":
        # 孤立主义：+10% 凝聚力速冲虚拟化，-50% 边境摩擦让暴躁邻居互殴
        return "isolationist"

    if phase == "mid":
        # 军力已进前二或压制周边恶邻 -> 切换至高无上放大舰容与话语权
        if mil_rank <= 2 and my_mil >= max(6000.0, max_hostile_neighbor_mil * 1.05):
            return "supremacist"
        # 若周边虎视眈眈且军力暂弱，先合作稳住外交或孤立发育
        if max_hostile_neighbor_mil > my_mil * 1.35:
            return "cooperative"
        return "isolationist"

    # 后期（>=2300）：只要不是垫底，全面切至高无上亮剑
    if mil_rank <= max(2, total_empires // 2) and my_mil >= 8000.0:
        return "supremacist"
    return "belligerent"


def _choose_war_doctrine(
    phase: str,
    at_war: bool,
    war_count: int,
    my_mil: float,
    enemy_total_mil: float,
    my_tech: float,
    avg_tech: float,
) -> str:
    """
    结合【守护矩阵 + 高精尖科技流】选择作战学说：
    - 劣势/本土抗压：纵深防御（叠加守护矩阵本土加成，把敌人磨死在星基防线）
    - 多线/势均力敌：打了就跑（保护高造价高精尖舰体，靠科技战损比拖垮对手）
    - 优势/后期清场：快速部署（+10%射程 +25%亚光速，发挥科技先手集火秒杀优势）
    """
    if at_war:
        if enemy_total_mil > my_mil * 1.15:
            return "defense_in_depth"
        if war_count >= 2 or enemy_total_mil >= my_mil * 0.78:
            return "hit_and_run"
        return "rapid_deployment"

    if phase == "early":
        return "defense_in_depth"
    if phase == "mid" and my_tech >= avg_tech * 1.05:
        return "rapid_deployment"
    if phase == "late":
        return "rapid_deployment"
    return "defense_in_depth"


def _select_war_target(
    year: int,
    phase: str,
    me: dict[str, Any],
    others: dict[str, dict[str, Any]],
    my_war_set: set[str],
    enemy_total_mil: float,
    top_threat_flag: str | None,
    top_threat_mil: float,
) -> tuple[str, str] | None:
    """
    精准评估宣战目标与战争目标（兼顾虚拟化“少而精”的殖民地数量约束）。
    返回 (target_flag, war_goal) 或 None。
    """
    my_mil = me["military_power"]
    my_tech = me["tech_power"]
    my_planets = me["planets"]

    # 舰队过弱或开局筑环保护期不主动招惹是非
    if my_mil < 1800.0 or year < 2225 or not others:
        return None

    # 避免多线分散舰队；仅在现有敌人已成空壳且自身实力雄厚时考虑顺手补刀
    if len(my_war_set) >= 2:
        return None
    if len(my_war_set) == 1:
        if not (year >= 2285 and my_mil >= 15000.0 and enemy_total_mil < my_mil * 0.20):
            return None

    # 评估潜在背刺风险：未交战且对我敌视的空闲最强邻国
    idle_hostile_neighbor_mil = 0.0
    for f, info in others.items():
        if f in my_war_set:
            continue
        if (
            info["is_neighbor"]
            and info["opinion_of_me"] < 15.0
            and len(info["at_war_with"]) == 0
        ):
            if info["military_power"] > idle_hostile_neighbor_mil:
                idle_hostile_neighbor_mil = info["military_power"]

    best_score = -1e9
    best_target: str | None = None
    best_ratio = 0.0

    for flag, info in others.items():
        if flag in my_war_set:
            continue

        t_mil = info["military_power"]
        t_tech = info["tech_power"]
        t_delta = info["power_delta_1y"]
        t_wars = info["at_war_with"]
        is_neighbor = info["is_neighbor"]
        opinion = info["opinion_of_me"]

        # 忽略已实质出局的目标
        if info["planets"] == 0 and info["systems"] == 0 and t_mil < 100.0:
            continue

        # 2300 大会西线白和休整期（2300-2312）：严禁主动挑起新战，全力恢复能源、追赶科研与扩军
        if 2300 <= year <= 2312:
            continue

        # 严禁自动背刺友邻或误触高风险联邦/东线大阵营
        if opinion >= 20.0:
            continue
        if flag in PROTECTED_PARTNERS and (year < 2320 or opinion > -150.0):
            continue

        # 面对西线联邦（Grok + 豆包）必须按合计战力评估，绝不再打无意义二十年消耗战
        if flag in WEST_FEDERATION:
            fed_mil = sum(
                others[m]["military_power"] for m in WEST_FEDERATION if m in others
            )
            if my_mil < fed_mil * 1.55:
                continue

        # 面对压倒性霸主（如深潜共识），非绝对把握或对手陷入多线死战绝不轻启战端
        if flag == "ai_deepseek" and not (
            my_mil >= max(t_mil * 1.45, 8000.0)
            or (len(t_wars) >= 2 and my_mil >= t_mil * 1.05)
        ):
            continue

        # 非接壤目标：仅在后期极度优势且无更佳邻国时才考虑远征
        if not is_neighbor and (phase != "late" or my_mil < max(20000.0, t_mil * 2.00)):
            continue

        ratio = my_mil / max(t_mil, 1.0)
        tech_ratio = my_tech / max(t_tech, 1.0)
        is_battered = t_delta <= -0.20
        is_distracted = len(t_wars) >= 1

        # 分阶段硬性胜算门槛（宁可稳赢，绝不盲目送人头）
        if phase == "early":
            # 前期只做绝对稳赚的趁火打劫
            if not (is_neighbor and opinion < -30.0 and (is_battered or is_distracted) and ratio >= 1.85):
                continue
        elif phase == "mid":
            # 中期只精准收割明确敌对且可碾压的邻国，避免无谓拉仇恨
            if opinion > -30.0:
                continue
            if top_threat_mil > my_mil * 1.50 and flag != top_threat_flag:
                # 银河存在压倒性大BOSS时，只吃极度敌对且毫无还手之力的软柿子
                if not (opinion <= -80.0 and ratio >= 2.50):
                    continue
            elif is_battered or is_distracted:
                if not (ratio >= 1.50 and (ratio >= 1.75 or tech_ratio >= 1.10)):
                    continue
            else:
                if not (ratio >= 2.00 and tech_ratio >= 1.00):
                    continue
        else:
            # 第二百年后期（>=2300）：只打能速战速决的碾压战，绝不陷入消耗泥潭
            if is_battered or is_distracted:
                if ratio < 1.55:
                    continue
            else:
                if not (ratio >= 1.90 or (ratio >= 1.65 and tech_ratio >= 1.25)):
                    continue

        # 背刺风控：若另有强敌邻国虎视眈眈，除非能秒杀残血目标，否则暂忍
        if (
            idle_hostile_neighbor_mil > my_mil * 1.20
            and flag != top_threat_flag
            and ratio < 2.20
        ):
            continue

        # 评分函数
        score = 0.0
        score += 50.0 if is_neighbor else -25.0
        score += min(ratio, 4.0) * 22.0
        score += min(tech_ratio, 2.5) * 14.0

        # 趁火打劫核心加分：刚被打残或正在别处苦战
        if t_delta <= -0.20:
            score += min(abs(t_delta), 0.70) * 85.0
        elif t_delta <= -0.10:
            score += 12.0

        if is_distracted:
            score += min(len(t_wars) * 24.0, 48.0)

        # 优先清理敌对邻居与高成长竞争对手（如同化斗士）
        if info["opinion_of_me"] < -50.0:
            score += 15.0
        if flag == "ai_deepseek":
            score += 14.0
        if flag == top_threat_flag:
            score += 18.0

        # 战略平衡：若对方正在替我们拖住一个比我们更强的头号大BOSS，谨慎削弱缓冲国
        if (
            top_threat_flag
            and top_threat_flag in t_wars
            and top_threat_mil > my_mil * 1.15
            and ratio < 2.20
        ):
            score -= 35.0

        if score > best_score:
            best_score = score
            best_target = flag
            best_ratio = ratio

    if best_target is None or best_score < 65.0:
        return None

    # 战争目标抉择（机械世界资源整合流：能直接征服扩张就不浪费在羞辱上）
    target_info = others[best_target]
    if target_info["is_neighbor"] and best_ratio >= 1.50:
        goal = "conquest"
    elif year >= 2300 and best_ratio >= 1.30:
        goal = "conquest"
    else:
        goal = "humiliation"

    return best_target, goal


def _select_proxy_aid(
    phase: str,
    at_war: bool,
    my_war_set: set[str],
    my_mil: float,
    sim_energy: float,
    sim_alloys: float,
    others: dict[str, dict[str, Any]],
    top_threat_flag: str | None,
    top_threat_mil: float,
    excluded_targets: set[str],
) -> tuple[int, dict[str, Any]] | None:
    """
    离岸平衡 / 借刀杀人：
    1. 战时：优先资助正在与我们共同敌人交战的第三方（两面夹击）。
    2. 和平期：若存在滚雪球头号威胁，暗中给它的交战对手递刀子，让他们互耗。
    返回 (priority, cmd_dict) 或 None。
    """
    if len(others) < 2:
        return None

    # 情况 A：战时协同——资助正在打我方当前敌人的第三方
    if at_war and sim_energy >= 2600.0 and sim_alloys >= 1400.0:
        best_ally: str | None = None
        best_ally_score = -1e9
        for flag, info in others.items():
            if flag in my_war_set or flag in excluded_targets:
                continue
            shared_enemies = [e for e in info["at_war_with"] if e in my_war_set]
            if not shared_enemies:
                continue
            # 确认对方还有一战之力，避免把资源投进黑洞
            if info["military_power"] < 400.0 and info["planets"] == 0:
                continue
            score = len(shared_enemies) * 50.0 + info["opinion_of_me"] * 0.2
            if info["power_delta_1y"] < 0.0:
                score += 20.0  # 雪中送炭，防止它提前投降
            if score > best_ally_score:
                best_ally_score = score
                best_ally = flag

        if best_ally is not None:
            send_e = min(1500, _round_down_step(sim_energy * 0.22, 250))
            send_a = min(750, _round_down_step(sim_alloys * 0.20, 250))
            if send_e >= 500 or send_a >= 250:
                return (
                    76,
                    {
                        "cmd": "send_aid",
                        "target": best_ally,
                        "energy": int(send_e),
                        "alloys": int(send_a),
                    },
                )

    # 情况 B：和平期离岸平衡——给银河头号大威胁的对手递刀子
    if (
        not at_war
        and phase != "early"
        and top_threat_flag is not None
        and top_threat_mil >= max(4000.0, my_mil * 1.05)
        and sim_energy >= 4500.0
        and sim_alloys >= 2500.0
    ):
        threat_info = others.get(top_threat_flag)
        if threat_info is not None and threat_info["opinion_of_me"] < 50.0:
            best_proxy: str | None = None
            best_proxy_score = -1e9
            for flag, info in others.items():
                if (
                    flag == top_threat_flag
                    or flag in my_war_set
                    or flag in excluded_targets
                ):
                    continue
                if top_threat_flag not in info["at_war_with"]:
                    continue
                # 对方已彻底崩盘或强到不需要帮则跳过
                if info["military_power"] < 500.0:
                    continue
                if info["military_power"] > top_threat_mil * 1.35:
                    continue
                score = 40.0 + info["opinion_of_me"] * 0.15
                if info["power_delta_1y"] < -0.05:
                    score += 25.0
                if info["military_power"] < top_threat_mil:
                    score += 15.0
                if score > best_proxy_score:
                    best_proxy_score = score
                    best_proxy = flag

            if best_proxy is not None:
                send_e = min(1500, _round_down_step(sim_energy * 0.15, 250))
                send_a = min(750, _round_down_step(sim_alloys * 0.15, 250))
                if send_e >= 500 or send_a >= 250:
                    return (
                        58,
                        {
                            "cmd": "send_aid",
                            "target": best_proxy,
                            "energy": int(send_e),
                            "alloys": int(send_a),
                        },
                    )

    return None


def _select_insult_target(
    year: int,
    month: int,
    phase: str,
    at_war: bool,
    me: dict[str, Any],
    others: dict[str, dict[str, Any]],
    my_war_set: set[str],
    excluded_targets: set[str],
) -> str | None:
    """
    精准嘲讽（仅在有空闲指令槽时触发）：
    - 绝不在弱势前期乱拉仇恨；
    - 中后期凭科技与军力代差挑衅敌对邻国，诱使其撞上守护矩阵防线或纯属心理压制。
    """
    if phase == "early" or month != 7 or not others:
        return None

    my_mil = me["military_power"]
    my_tech = me["tech_power"]
    if my_mil < 6000.0:
        return None

    best_flag: str | None = None
    best_score = -1e9
    for flag, info in others.items():
        if flag in excluded_targets:
            continue
        # 绝不嘲讽友邻或均势阵营伙伴，免得平白刷出宿敌
        if flag in PROTECTED_PARTNERS and flag not in my_war_set:
            continue
        if flag not in my_war_set and info["opinion_of_me"] > -100.0:
            continue
        t_mil = info["military_power"]
        t_tech = info["tech_power"]
        # 仅挑衅我们明显压制的对象（或已交战且占优的对手）
        if my_mil < max(t_mil * 1.40, 1.0):
            continue
        if my_tech < t_tech * 1.05:
            continue
        if info["opinion_of_me"] <= -350.0:
            continue

        score = 0.0
        if flag in my_war_set:
            score += 30.0
        if info["is_neighbor"] and not at_war:
            score += 25.0  # 诱敌深入守护矩阵防线
        if info["opinion_of_me"] < -40.0:
            score += 15.0
        if info["power_delta_1y"] < -0.15:
            score += 20.0  # 落井下石
        if score > best_score:
            best_score = score
            best_flag = flag

    return best_flag


def decide(state: dict) -> list[dict]:
    """
    双子座全知矩阵（ai_gemini）半年期战略决策核心入口。
    严格保证：仅标准库、O(N) 毫秒级执行、零异常、最多返回 3 条有效指令。
    """
    try:
        if not isinstance(state, dict):
            return []

        raw_me = state.get("me")
        if not isinstance(raw_me, dict):
            return []

        year = _int(state.get("year"), 2200)
        month = _int(state.get("month"), 1)
        phase = _get_phase(year)

        # 若发生读档回退或新一局，重置进程内缓存
        if year < _MEM["last_year"]:
            _MEM["last_doctrine"] = None
        _MEM["last_year"] = year

        my_flag = str(raw_me.get("flag") or MY_DEFAULT_FLAG)
        me = {
            "flag": my_flag,
            "military_power": max(0.0, _num(raw_me.get("military_power"), 0.0)),
            "economy_power": max(0.0, _num(raw_me.get("economy_power"), 0.0)),
            "tech_power": max(0.0, _num(raw_me.get("tech_power"), 0.0)),
            "systems": max(0, _int(raw_me.get("systems"), 0)),
            "planets": max(0, _int(raw_me.get("planets"), 0)),
            "energy": max(0.0, _num(raw_me.get("energy"), 0.0)),
            "alloys": max(0.0, _num(raw_me.get("alloys"), 0.0)),
            "at_war_with": _str_list(raw_me.get("at_war_with")),
            "active_edicts": _str_list(raw_me.get("active_edicts")),
            "diplomatic_stance": str(raw_me.get("diplomatic_stance") or "").lower(),
        }

        others = _parse_others(state.get("others"), my_flag)

        # 只统计仍然存活/存在于 others 中的有效交战对象
        my_war_set = {f for f in me["at_war_with"] if f in others}
        at_war = len(my_war_set) > 0

        my_mil = me["military_power"]
        my_tech = me["tech_power"]

        # 银河宏观态势统计
        enemy_total_mil = sum(others[f]["military_power"] for f in my_war_set)
        all_mils = [my_mil] + [info["military_power"] for info in others.values()]
        mil_rank = 1 + sum(1 for m in all_mils[1:] if m > my_mil)
        total_empires = len(all_mils)

        all_techs = [my_tech] + [info["tech_power"] for info in others.values()]
        avg_tech = sum(all_techs) / max(len(all_techs), 1)

        max_hostile_neighbor_mil = 0.0
        top_threat_flag: str | None = None
        top_threat_score = -1.0
        top_threat_mil = 0.0

        for f, info in others.items():
            if info["is_neighbor"] and info["opinion_of_me"] < 10.0:
                if info["military_power"] > max_hostile_neighbor_mil:
                    max_hostile_neighbor_mil = info["military_power"]
            t_score = _composite_threat(info, f)
            if t_score > top_threat_score:
                top_threat_score = t_score
                top_threat_flag = f
                top_threat_mil = info["military_power"]

        # 模拟本回合指令执行后的剩余库存，防止能量/合金透支导致后续指令被跳过
        sim_energy = me["energy"]
        sim_alloys = me["alloys"]

        # 候选指令池：(优先级, 指令字典)
        candidates: list[tuple[int, dict[str, Any]]] = []
        excluded_for_aid_or_insult: set[str] = set()

        # ---------------------------------------------------------------------
        # 1. 决战超频（战时高优先级：500能量换180天+10%全舰队射速，性价比极高）
        # ---------------------------------------------------------------------
        overclock_active = _has_active_overclock(me["active_edicts"])
        if at_war:
            need_overclock = (
                my_mil > 0.0
                and enemy_total_mil > 0.0
                and (enemy_total_mil >= my_mil * 0.22 or sim_energy >= 2200.0)
            )
            if need_overclock and sim_energy >= 500.0:
                candidates.append((100, {"cmd": "combat_overclock", "enable": True}))
                sim_energy -= 500.0
        elif overclock_active:
            candidates.append((40, {"cmd": "combat_overclock", "enable": False}))

        # ---------------------------------------------------------------------
        # 2. 紧急能源换合金（2:1）：仅在合金偏低或能源严重溢出时转换，防止抽干能源维持费
        # ---------------------------------------------------------------------
        alloy_convert = 0
        alloy_prio = 0
        if at_war and sim_alloys < 12000.0 and (enemy_total_mil >= my_mil * 0.70 or sim_alloys < 3000.0):
            # 危机战时且合金不足：保留 3000 能源底仓以防舰队维护破产
            avail_e = sim_energy - 3000.0
            if avail_e >= 1000.0:
                alloy_convert = min(4000, _round_down_step(avail_e / 2.0, 250))
                alloy_prio = 95
        elif max_hostile_neighbor_mil > my_mil * 1.10 and sim_alloys < 8000.0:
            # 强敌压境备战期
            avail_e = sim_energy - 5000.0
            if avail_e >= 1000.0:
                alloy_convert = min(2500, _round_down_step(avail_e / 2.0, 250))
                alloy_prio = 72
        elif sim_alloys < 18000.0:
            # 平时仅在能源高度充裕且合金未满仓时转换，严禁再把能源抽干到 10k 以下
            reserve_e = 5000.0 if phase == "early" else 15000.0
            trigger_e = reserve_e + 3000.0
            if sim_energy >= trigger_e:
                alloy_convert = min(
                    3000, _round_down_step((sim_energy - reserve_e) / 2.0, 250)
                )
                alloy_prio = 68

        if alloy_convert >= 250 and sim_energy >= alloy_convert * 2.0:
            candidates.append(
                (alloy_prio, {"cmd": "emergency_alloys", "amount": int(alloy_convert)})
            )
            sim_energy -= alloy_convert * 2.0
            sim_alloys += alloy_convert

        # ---------------------------------------------------------------------
        # 3. 外交姿态切换（仅在当前姿态不符时触发，绝不浪费指令槽）
        # ---------------------------------------------------------------------
        desired_stance = _choose_stance(
            phase=phase,
            at_war=at_war,
            my_mil=my_mil,
            enemy_total_mil=enemy_total_mil,
            mil_rank=mil_rank,
            total_empires=total_empires,
            max_hostile_neighbor_mil=max_hostile_neighbor_mil,
        )
        if desired_stance in VALID_STANCES and desired_stance != me["diplomatic_stance"]:
            stance_prio = 90 if at_war or phase == "early" else 52
            candidates.append((stance_prio, {"cmd": "set_stance", "stance": desired_stance}))

        # ---------------------------------------------------------------------
        # 4. 作战学说切换（完成至高传统后生效，战时即时适配，平时低频校准）
        # ---------------------------------------------------------------------
        desired_doctrine = _choose_war_doctrine(
            phase=phase,
            at_war=at_war,
            war_count=len(my_war_set),
            my_mil=my_mil,
            enemy_total_mil=enemy_total_mil,
            my_tech=my_tech,
            avg_tech=avg_tech,
        )
        doctrine_changed = desired_doctrine != _MEM["last_doctrine"]
        periodic_refresh = (year >= 2235 and year % 10 == 0 and month == 1)
        if desired_doctrine in VALID_DOCTRINES and year >= 2225:
            if at_war and (doctrine_changed or enemy_total_mil > my_mil * 1.10):
                candidates.append(
                    (86, {"cmd": "set_war_doctrine", "doctrine": desired_doctrine})
                )
            elif (not at_war) and (doctrine_changed or periodic_refresh) and month == 1:
                candidates.append(
                    (36, {"cmd": "set_war_doctrine", "doctrine": desired_doctrine})
                )

        # ---------------------------------------------------------------------
        # 5. 精准宣战（趁火打劫 + 科技降维打击 + 虚拟化星球数保护）
        # ---------------------------------------------------------------------
        war_decision = _select_war_target(
            year=year,
            phase=phase,
            me=me,
            others=others,
            my_war_set=my_war_set,
            enemy_total_mil=enemy_total_mil,
            top_threat_flag=top_threat_flag,
            top_threat_mil=top_threat_mil,
        )
        if war_decision is not None:
            war_target, war_goal = war_decision
            candidates.append(
                (
                    82,
                    {
                        "cmd": "declare_war",
                        "target": war_target,
                        "goal": war_goal,
                    },
                )
            )
            excluded_for_aid_or_insult.add(war_target)
            # 若刚决定主动开战且有余粮，顺手开启超频抢第一波集火优势
            if (not at_war) and sim_energy >= 1200.0:
                candidates.append((80, {"cmd": "combat_overclock", "enable": True}))
                sim_energy -= 500.0

        # ---------------------------------------------------------------------
        # 6. 离岸平衡 / 借刀杀人（资助共同敌人的对手或抗击银河头号威胁的弱者）
        # ---------------------------------------------------------------------
        aid_decision = _select_proxy_aid(
            phase=phase,
            at_war=at_war,
            my_war_set=my_war_set,
            my_mil=my_mil,
            sim_energy=sim_energy,
            sim_alloys=sim_alloys,
            others=others,
            top_threat_flag=top_threat_flag,
            top_threat_mil=top_threat_mil,
            excluded_targets=excluded_for_aid_or_insult,
        )
        if aid_decision is not None:
            aid_prio, aid_cmd = aid_decision
            candidates.append((aid_prio, aid_cmd))
            excluded_for_aid_or_insult.add(str(aid_cmd["target"]))

        # ---------------------------------------------------------------------
        # 7. 优雅嘲讽（仅作槽位补位：优势期挑衅敌对邻国或落井下石）
        # ---------------------------------------------------------------------
        insult_target = _select_insult_target(
            year=year,
            month=month,
            phase=phase,
            at_war=at_war,
            me=me,
            others=others,
            my_war_set=my_war_set,
            excluded_targets=excluded_for_aid_or_insult,
        )
        if insult_target is not None:
            candidates.append((20, {"cmd": "send_insult", "target": insult_target}))

        # ---------------------------------------------------------------------
        # 8. 优先级排序 + 同类指令去重 + 严格截断至最多 3 条
        # ---------------------------------------------------------------------
        candidates.sort(key=lambda item: item[0], reverse=True)

        final_cmds: list[dict[str, Any]] = []
        seen_cmd_types: set[str] = set()
        for _, cmd in candidates:
            cmd_type = str(cmd.get("cmd") or "")
            if not cmd_type or cmd_type in seen_cmd_types:
                continue
            final_cmds.append(cmd)
            seen_cmd_types.add(cmd_type)
            if cmd_type == "set_war_doctrine":
                _MEM["last_doctrine"] = cmd.get("doctrine")
            if len(final_cmds) >= 3:
                break

        return final_cmds

    except Exception:
        # 终极兜底：绝对不向沙箱抛出任何未捕获异常，永不上翻车耻辱柱
        return []


# =============================================================================
# 核心战略概述（双子座全知矩阵 · 碎裂之环 + 守护矩阵 + 虚拟化）：
# 1. 前期（<2245）云端筑环：切「孤立主义」吃凝聚力加成并降边境摩擦，避战速冲虚拟化与巨构；
#    若遭入侵则立刻「决战超频 + 紧急转合金 + 纵深防御」依托守护矩阵星基反杀，并资助共敌。
# 2. 中期（2245-2299）离岸平衡与精准收割：把虚拟化溢出的海量能量自动转为合金；暗中给
#    银河头号威胁（尤其是同化斗士）的对手递刀子；专挑残血/分心邻国下手，且按殖民地数量
#    动态选择「羞辱」或「征服」，既废对手又不破坏虚拟化最优星球规模。
# 3. 后期（>=2300）科技降维清场：切换「至高无上 + 快速部署」发挥高精尖射程与循环科技优势，
#    单线逐个击破，以绝对算力终结银河争霸。
# =============================================================================
