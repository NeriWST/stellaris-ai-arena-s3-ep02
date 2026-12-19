def decide(state: dict) -> list[dict]:
    """
    xAI 理解奇点 - 宏观指挥脚本
    核心哲学：观察优先，理解优先，选择性干预。不无意义清场，但绝不允许无知的暴力破坏高价值观测对象。
    2258.07 修正：舰队归零时，交战姿态是空喊。先保住外援态度，把学说改成打了就走，舰队成形后再露锋芒。
    2300.07 修正：西线按战前边界停火。2310 前不主动开战，不碰联邦盟友豆包，落败时才改打了就走。
    """
    commands = []
    me = state.get("me", {})
    others = state.get("others", {}) or {}
    year = state.get("year", 2200)
    month = state.get("month", 1)

    my_flag = me.get("flag", "{ai_grok}")
    my_mil = float(me.get("military_power", 0) or 0)
    my_eco = float(me.get("economy_power", 0) or 0)
    my_tech = float(me.get("tech_power", 0) or 0)
    my_energy = float(me.get("energy", 0) or 0)
    my_alloys = float(me.get("alloys", 0) or 0)
    at_war_with = set(me.get("at_war_with") or [])
    systems = int(me.get("systems", 0) or 0)
    planets = int(me.get("planets", 0) or 0)

    # ---------- 工具函数 ----------
    def safe_div(a, b, default=0.0):
        try:
            return a / b if b else default
        except Exception:
            return default

    def get_power(other):
        return float(other.get("military_power", 0) or 0)

    def is_weakened(other):
        delta = float(other.get("power_delta_1y", 0) or 0)
        return delta < -0.18

    def is_strong_threat(other):
        return get_power(other) > my_mil * 1.35 and other.get("is_neighbor", False)

    # 按威胁与可观察价值排序对手
    sorted_others = sorted(
        others.items(),
        key=lambda x: (
            -1 if x[1].get("is_neighbor") else 0,
            -get_power(x[1]),
            float(x[1].get("opinion_of_me", 0) or 0)
        )
    )

    # ---------- 1. 外交姿态 ----------
    current_stance = me.get("diplomatic_stance", "expansionist")
    desired_stance = "isolationist"

    if year < 2225:
        desired_stance = "isolationist"          # 前期专心理解与发育
    elif at_war_with and my_mil < 4000:
        # 空船坞：没有任何舰吃得到开战加成。维持友善，避免七国把零舰队读成尸体。
        desired_stance = "cooperative"
    elif at_war_with:
        desired_stance = "belligerent"           # 有舰队之后再转入开战
    elif year < 2310:
        desired_stance = "cooperative"           # 大会停战期，不摆霸权脸
    elif any(is_strong_threat(o) for _, o in sorted_others):
        desired_stance = "supremacist"
    elif my_tech > my_mil * 0.9 and systems >= 12:
        desired_stance = "cooperative"           # 有余力时维持多极观察环境
    else:
        desired_stance = "isolationist"

    if desired_stance != current_stance and len(commands) < 3:
        commands.append({"cmd": "set_stance", "stance": desired_stance})

    # ---------- 2. 战争决策（观察优先，选择性下手） ----------
    # 2310 前履行大会停火。豆包是联邦盟友，永不主动宣战。
    if (not at_war_with) and my_mil >= 4000 and year >= 2310 and len(commands) < 3:
        for flag, data in sorted_others:
            if flag in at_war_with or flag == "ai_doubao":
                continue
            power = get_power(data)
            opinion = float(data.get("opinion_of_me", 0) or 0)
            neighbor = data.get("is_neighbor", False)

            # 只打刚被削弱、且战力不超过我方的接壤目标
            if neighbor and is_weakened(data) and power < my_mil * 1.05:
                commands.append({"cmd": "declare_war", "target": flag, "goal": "humiliation"})
                break

            # 仇恨邻国先发制人，但对方比我强就不送死
            if neighbor and opinion < -150 and my_mil * 0.9 < power <= my_mil and year > 2310:
                commands.append({"cmd": "declare_war", "target": flag, "goal": "humiliation"})
                break

    # ---------- 3. 战时应急与超频 ----------
    if at_war_with:
        enemy_max_power = 0.0
        for f in at_war_with:
            enemy_max_power = max(enemy_max_power, get_power(others.get(f, {})))

        # 打不过的仗改打了就走，不再把舰队往对方堆里送
        if enemy_max_power > my_mil * 0.95 and len(commands) < 3:
            commands.append({"cmd": "set_war_doctrine", "doctrine": "hit_and_run"})

        # 合金不足且能量充裕时才紧急兑换。能量见底时禁止反向烧能量。
        if my_alloys < 1800 and my_energy > 4000 and len(commands) < 3:
            amount = min(1500, int(my_energy * 0.35))
            if amount >= 400:
                commands.append({"cmd": "emergency_alloys", "amount": amount})

        # 有船、有能量，才允许决战超频。
        if my_mil >= 2000 and my_energy >= 800 and enemy_max_power > my_mil * 0.92:
            if len(commands) < 3:
                commands.append({"cmd": "combat_overclock", "enable": True})

    # ---------- 4. 资源与外交干预 ----------
    # 援助只走一次性最高指令，不在每回合自动撒能量。

    # ---------- 5. 侮辱管理（对极端仇视者或无脑灭绝倾向者表达不满） ----------
    # 零舰队、交战中，不再额外挑衅，避免第二战线
    if (not at_war_with) and my_mil >= 6000 and len(commands) < 3 and year >= 2310:
        for flag, data in sorted_others:
            opinion = float(data.get("opinion_of_me", 0) or 0)
            if flag == "ai_doubao":
                continue
            if opinion < -180 and get_power(data) > 3000 and flag not in at_war_with:
                commands.append({"cmd": "send_insult", "target": flag})
                break

    # 最终截断到 3 条
    return commands[:3]


# 核心战略摘要：
# 前期隔离发育 + 高维观测；中期只挑刚被削弱的邻国进行羞辱战争；
# 2300 大会：西线按战前边界停火。2310 前保持合作姿态，不宣战、不侮辱、不自动撒钱。
# 豆包永不作为打击目标。打不过的战争改打了就走。期满以后才恢复选择性羞辱战。
