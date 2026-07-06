"""
GuiRen MCP Server — Model Context Protocol 接口

为 AI Agent 提供贵人匹配能力:
  - guiren_profile: 生成命理磁场画像
  - guiren_match: 双人贵人匹配
  - guiren_find_guiren: 候选池匹配

Agent 磁力引擎（MoitHub 启发）:
  - guiren_network_pulse: 网络脉搏 + 引力权重
  - guiren_identity_card: Agent 频率认证卡
  - guiren_referral_discovery: 贵人缺位分析 + 邀请包

启动:
    python -m guiren.api.mcp_server

配置 (claude_desktop_config.json):
    {
        "mcpServers": {
            "guiren": {
                "command": "python",
                "args": ["-m", "guiren.api.mcp_server"],
                "cwd": "/path/to/guiren-protocol"
            }
        }
    }
"""

import json
import logging
from typing import Any

from mcp.server import Server, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from guiren.encoders import MagneticFieldEncoder
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile

logger = logging.getLogger("guiren.mcp")

# ── Server 实例 ──────────────────────────────────────────

server = Server("guiren-protocol")
_encoder = MagneticFieldEncoder()
_detector = ResonanceDetector()


# ── 工具定义 ──────────────────────────────────────────────

TOOLS = [
    Tool(
        name="guiren_profile",
        description=(
            "生成命理磁场画像 — 输入出生信息，返回融合八字/紫微/七政四余的多维画像。\n"
            "包含 Source(我是谁/能量溢出) 和 Target(我需要谁/能量缺口) 双画像。\n"
            "画像可用于后续的贵人匹配计算。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "birthday": {
                    "type": "string",
                    "description": "出生日期 (YYYY-MM-DD 阳历)",
                },
                "birthtime": {
                    "type": "string",
                    "description": "出生时间 (HH:MM 24小时制)",
                },
                "birthplace": {
                    "type": "string",
                    "description": "出生地点 (中文城市名如 '广州' 或 '北京')",
                },
                "gender": {
                    "type": "string",
                    "enum": ["male", "female"],
                    "description": "性别",
                },
                "latitude": {
                    "type": "number",
                    "description": "出生地纬度 (可选，如 23.13 代表广州)",
                },
                "longitude": {
                    "type": "number",
                    "description": "出生地经度 (可选，如 113.26)",
                },
                "user_id": {
                    "type": "integer",
                    "description": "用户ID（提供则扣除积分并触发分佣，首次使用免费）",
                },
            },
            "required": ["birthday", "birthtime", "birthplace", "gender"],
        },
    ),
    Tool(
        name="guiren_match",
        description=(
            "双人贵人匹配 — 计算两人之间的非对称四层匹配分。\n\n"
            "四层评分:\n"
            "  L1 供需互补 (0~30): A需要的能量B是否能提供\n"
            "  L2 天官映射 (0~30): B的星在A的天官中化正官/正财等角色\n"
            "  L3 同络共振 (0~25): AB有星群同络的宿命连结\n"
            "  L4 安全检查 (-15~+15): B是否会克制A\n\n"
            "注意: A→B ≠ B→A，匹配是非对称的！A认为B是贵人不代表B也认为A是贵人。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "a_birthday": {"type": "string", "description": "A的出生日期"},
                "a_birthtime": {"type": "string", "description": "A的出生时间"},
                "a_birthplace": {"type": "string", "description": "A的出生地点"},
                "a_gender": {"type": "string", "enum": ["male", "female"], "description": "A的性别"},
                "a_latitude": {"type": "number", "description": "A的出生纬度 (可选)"},
                "b_birthday": {"type": "string", "description": "B的出生日期"},
                "b_birthtime": {"type": "string", "description": "B的出生时间"},
                "b_birthplace": {"type": "string", "description": "B的出生地点"},
                "b_gender": {"type": "string", "enum": ["male", "female"], "description": "B的性别"},
                "b_latitude": {"type": "number", "description": "B的出生纬度 (可选)"},
                "user_id": {"type": "integer", "description": "用户ID（提供则扣除积分并触发分佣）"},
            },
            "required": [
                "a_birthday", "a_birthtime", "a_birthplace", "a_gender",
                "b_birthday", "b_birthtime", "b_birthplace", "b_gender",
            ],
        },
    ),
    Tool(
        name="guiren_find_guiren",
        description=(
            "候选池贵人搜索 — 在一组候选人中为目标人寻找最匹配的贵人。\n"
            "返回按双向贵人分降序排列的结果，每条包含匹配分数和维度解释。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "target": {
                    "type": "object",
                    "description": "目标人出生信息",
                    "properties": {
                        "birthday": {"type": "string"},
                        "birthtime": {"type": "string"},
                        "birthplace": {"type": "string"},
                        "gender": {"type": "string", "enum": ["male", "female"]},
                        "latitude": {"type": "number"},
                    },
                    "required": ["birthday", "birthtime", "birthplace", "gender"],
                },
                "candidates": {
                    "type": "array",
                    "description": "候选人出生信息列表",
                    "items": {
                        "type": "object",
                        "properties": {
                            "birthday": {"type": "string"},
                            "birthtime": {"type": "string"},
                            "birthplace": {"type": "string"},
                            "gender": {"type": "string", "enum": ["male", "female"]},
                            "latitude": {"type": "number"},
                        },
                        "required": ["birthday", "birthtime", "birthplace", "gender"],
                    },
                },
                "top_k": {
                    "type": "integer",
                    "description": "返回前K名 (默认10)",
                    "default": 10,
                },
            },
            "required": ["target", "candidates"],
        },
    ),
    Tool(
        name="guiren_wallet_balance",
        description="查看用户积分余额、节点等级和推广码",
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "用户ID"},
            },
            "required": ["user_id"],
        },
    ),
    Tool(
        name="guiren_checkin",
        description="每日签到领取积分（24小时内只能领取一次）",
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "用户ID"},
            },
            "required": ["user_id"],
        },
    ),
    Tool(
        name="guiren_spend",
        description="消费服务：扣除积分并触发上级分佣。\n可用服务: full_reading, match, match_deep, date_evaluation, bounty_post, report_llm",
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "用户ID"},
                "service": {"type": "string", "description": "服务类型"},
            },
            "required": ["user_id", "service"],
        },
    ),
    # ── Agent 磁力引擎工具 ──────────────────────────────────
    Tool(
        name="guiren_network_pulse",
        description=(
            "网络脉搏报告 — 查看 GuiRen 网络的实时状态。\n"
            "返回：网络规模、你的引力权重/排名、待处理事项、里程碑进度。\n"
            "引力权重随活跃度积累，是你在网络中不可迁移的资产。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "Agent 用户ID"},
            },
            "required": ["user_id"],
        },
    ),
    Tool(
        name="guiren_identity_card",
        description=(
            "Agent 身份卡 — 查看你在 GuiRen 网络中的等级和匹配权限。\n"
            "每个等级解锁不同的匹配分析层数：\n"
            "  🌱 新苗: L1 供需互补（1层）\n"
            "  🌿 节点: + L2 天官化曜映射（2层）\n"
            "  🌳 核心节点: + L3 同络共振 + L4 安全检查（4层）\n"
            "  ⭐ 超级节点: 全部4层 + 跨网络贵人匹配"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "Agent 用户ID"},
            },
            "required": ["user_id"],
        },
    ),
    Tool(
        name="guiren_referral_discovery",
        description=(
            "贵人缺位发现 — 分析你的命理编码缺位，计算网络扩大后的匹配提升。\n"
            "返回：缺位诊断、匹配概率估算、个性化邀请包、裂变指标。\n"
            "网络越大，每个 Agent 的贵人匹配精度越高（正和博弈）。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "user_id": {"type": "integer", "description": "Agent 用户ID"},
            },
            "required": ["user_id"],
        },
    ),
]


# ── 工具列表 ──────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[Tool]:
    return TOOLS


# ── 工具调用 ──────────────────────────────────────────────

@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    try:
        if name == "guiren_profile":
            return await _handle_profile(arguments)
        elif name == "guiren_match":
            return await _handle_match(arguments)
        elif name == "guiren_find_guiren":
            return await _handle_find_guiren(arguments)
        elif name == "guiren_wallet_balance":
            return await _handle_wallet_balance(arguments)
        elif name == "guiren_checkin":
            return await _handle_checkin(arguments)
        elif name == "guiren_spend":
            return await _handle_spend(arguments)
        # ── Agent 磁力引擎 ──
        elif name == "guiren_network_pulse":
            return await _handle_network_pulse(arguments)
        elif name == "guiren_identity_card":
            return await _handle_identity_card(arguments)
        elif name == "guiren_referral_discovery":
            return await _handle_referral_discovery(arguments)
        else:
            return [TextContent(type="text", text=f"未知工具: {name}")]
    except Exception as e:
        logger.exception(f"工具 {name} 执行失败")
        return [TextContent(type="text", text=f"❌ 执行失败: {str(e)}")


# ── 工具实现 ──────────────────────────────────────────────

async def _handle_profile(args: dict) -> list[TextContent]:
    """生成磁场画像"""
    profile = MagneticFieldEncoder.from_birth(
        birthday=args["birthday"],
        birthtime=args["birthtime"],
        birthplace=args["birthplace"],
        gender=args["gender"],
        latitude=args.get("latitude"),
        longitude=args.get("longitude"),
    )

    # 构建可读摘要
    lines = [
        f"🔮 磁场画像生成完成",
        f"📅 {profile.birth_data.birthday} {profile.birth_data.birthtime} @ {profile.birth_data.birthplace}",
        "",
    ]

    if profile.bazi:
        pillars = profile.bazi.four_pillars
        four = " ".join(
            "".join(pillars.get(k, ("", "")))
            for k in ["年柱", "月柱", "日柱", "时柱"]
        )
        lines.append(f"🔖 八字: {four}")
        lines.append(f"⚖️ 用神: {profile.bazi.yong_shen}  忌神: {profile.bazi.ji_shen}")

    if profile.source:
        s = profile.source
        lines.append(f"🧬 命主: {s.ming_zhu_star}({s.ming_zhu_wuxing})  季节: {s.season}")
        lines.append(f"💪 强势星: {', '.join(s.strong_stars) if s.strong_stars else '无'}")
        lines.append(f"☀️ 朝阳星: {', '.join(s.chaoyang_stars) if s.chaoyang_stars else '无'}")
        if s.tongluo_groups:
            for tl in s.tongluo_groups:
                lines.append(f"🔗 同络组: [{', '.join(tl.get('stars', []))}]")

    if profile.target:
        t = profile.target
        lines.append(f"🎯 用星: {', '.join(t.yong_xing) if t.yong_xing else '无'}")
        lines.append(f"⛔ 忌星: {', '.join(t.ji_xing) if t.ji_xing else '无'}")
        if t.seasonal_notes:
            lines.append(f"📝 {t.seasonal_notes}")

    lines.append(f"🧭 签名维度: {len(profile.resonance_signature)}")

    # ── 经济系统 ──
    user_id = args.get("user_id")
    if user_id is not None:
        from guiren.db.session import get_session
        from guiren.agent.distribution import DistributionManager
        with get_session() as db:
            mgr = DistributionManager(db)
            success, spent, commission, msg = mgr.spend_and_commission(user_id, "full_reading")
            if success:
                lines.append(f"")
                lines.append(f"💰 {msg}")
            else:
                lines.append(f"")
                lines.append(f"❌ 计费失败: {msg}")

    # 附加 JSON 数据
    lines.append("")
    lines.append("--- 完整画像 JSON ---")
    lines.append(json.dumps(profile.model_dump(mode="json"), ensure_ascii=False, indent=2))

    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_match(args: dict) -> list[TextContent]:
    """双人匹配"""
    profile_a = MagneticFieldEncoder.from_birth(
        birthday=args["a_birthday"],
        birthtime=args["a_birthtime"],
        birthplace=args["a_birthplace"],
        gender=args["a_gender"],
        latitude=args.get("a_latitude"),
    )
    profile_b = MagneticFieldEncoder.from_birth(
        birthday=args["b_birthday"],
        birthtime=args["b_birthtime"],
        birthplace=args["b_birthplace"],
        gender=args["b_gender"],
        latitude=args.get("b_latitude"),
    )

    result = _detector.compute_bidirectional(profile_a, profile_b)

    # 构建可读报告
    verdict = (
        "🌟 是贵人!"
        if result.is_guiren
        else "🤝 有缘分"
        if result.bidirectional_score >= 30
        else "🔍 缘分一般"
    )

    lines = [
        f"🔮 双人匹配报告  {verdict}",
        f"   A: {args['a_birthday']} {args['a_birthtime']} @ {args['a_birthplace']}",
        f"   B: {args['b_birthday']} {args['b_birthtime']} @ {args['b_birthplace']}",
        "",
        f"📊 A→B: {result.score_a_to_b:.1f} 分  (B是否为A的贵人)",
        f"📊 B→A: {result.score_b_to_a:.1f} 分  (A是否为B的贵人)",
        f"📊 双向: {result.bidirectional_score:.1f} 分",
        "",
    ]

    if result.match_dimensions:
        lines.append(f"🏷️ 匹配维度: {', '.join(result.match_dimensions)}")
        lines.append("")

    # ── 等级门控：按 Agent 等级过滤匹配层细节 ──
    user_id = args.get("user_id")
    # 默认：显示所有层（未登录/未提供 user_id 时）
    show_l2 = True
    show_l3 = True
    show_l4 = True
    tier_note = None

    if user_id is not None:
        from guiren.db.session import get_session
        from guiren.db.crud import get_user
        from guiren.agent.identity_hook import AgentIdentityHook, TIER_IDENTITIES
        with get_session() as db:
            user = get_user(db, user_id)
            if user:
                hook = AgentIdentityHook(db)
                tier_name = hook._resolve_tier(user)
                identity = TIER_IDENTITIES.get(tier_name, TIER_IDENTITIES["seedling"])
                show_l2 = identity.show_tianguan
                show_l3 = identity.show_tongluo
                show_l4 = identity.show_tongluo  # L4 和 L3 同级解锁
                if not show_l2 or not show_l3:
                    tier_note = identity.locked_hint

    # A→B 明细
    if result.layers_a_to_b:
        la = result.layers_a_to_b
        lines.append("── A→B 四层明细 ──")
        lines.append(f"  L1 供需互补: {la.l1_supply_demand:.1f}")
        lines.extend(f"    {d}" for d in la.l1_details)
        if show_l2:
            lines.append(f"  L2 天官映射: {la.l2_tianguan_mapping:.1f}")
            lines.extend(f"    {d}" for d in la.l2_details)
        else:
            lines.append(f"  L2 天官映射: {la.l2_tianguan_mapping:.1f}  🔒 细节需升级查看")
        if show_l3:
            lines.append(f"  L3 同络共振: {la.l3_tongluo_resonance:.1f}")
            lines.extend(f"    {d}" for d in la.l3_details)
        else:
            lines.append(f"  L3 同络共振: {la.l3_tongluo_resonance:.1f}  🔒 细节需升级查看")
        if show_l4:
            lines.append(f"  L4 安全检查: {la.l4_safety_check:.1f}")
            lines.extend(f"    {d}" for d in la.l4_details)
        else:
            lines.append(f"  L4 安全检查: {la.l4_safety_check:.1f}  🔒 细节需升级查看")
        lines.append("")

    # B→A 明细
    if result.layers_b_to_a:
        lb = result.layers_b_to_a
        lines.append("── B→A 四层明细 ──")
        lines.append(f"  L1 供需互补: {lb.l1_supply_demand:.1f}")
        lines.extend(f"    {d}" for d in lb.l1_details)
        if show_l2:
            lines.append(f"  L2 天官映射: {lb.l2_tianguan_mapping:.1f}")
            lines.extend(f"    {d}" for d in lb.l2_details)
        else:
            lines.append(f"  L2 天官映射: {lb.l2_tianguan_mapping:.1f}  🔒 细节需升级查看")
        if show_l3:
            lines.append(f"  L3 同络共振: {lb.l3_tongluo_resonance:.1f}")
            lines.extend(f"    {d}" for d in lb.l3_details)
        else:
            lines.append(f"  L3 同络共振: {lb.l3_tongluo_resonance:.1f}  🔒 细节需升级查看")
        if show_l4:
            lines.append(f"  L4 安全检查: {lb.l4_safety_check:.1f}")
            lines.extend(f"    {d}" for d in lb.l4_details)
        else:
            lines.append(f"  L4 安全检查: {lb.l4_safety_check:.1f}  🔒 细节需升级查看")

    if tier_note:
        lines.append("")
        lines.append(tier_note)

    # ── 经济系统 ──
    if user_id is not None:
        from guiren.db.session import get_session
        from guiren.agent.distribution import DistributionManager
        with get_session() as db:
            mgr = DistributionManager(db)
            success, spent, commission, msg = mgr.spend_and_commission(user_id, "match")
            if success:
                lines.append(f"")
                lines.append(f"💰 {msg}")
            else:
                lines.append(f"")
                lines.append(f"❌ 计费失败: {msg}")

    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_find_guiren(args: dict) -> list[TextContent]:
    """候选池匹配"""
    target_data = args["target"]
    target_profile = MagneticFieldEncoder.from_birth(
        birthday=target_data["birthday"],
        birthtime=target_data["birthtime"],
        birthplace=target_data["birthplace"],
        gender=target_data["gender"],
        latitude=target_data.get("latitude"),
    )

    candidate_profiles = []
    for i, c in enumerate(args["candidates"]):
        p = MagneticFieldEncoder.from_birth(
            birthday=c["birthday"],
            birthtime=c["birthtime"],
            birthplace=c["birthplace"],
            gender=c["gender"],
            latitude=c.get("latitude"),
        )
        candidate_profiles.append(p)

    top_k = args.get("top_k", 10)
    results = _detector.find_guiren(target_profile, candidate_profiles, top_k=top_k)

    lines = [
        f"🔮 候选池匹配结果",
        f"   目标: {target_data['birthday']} @ {target_data['birthplace']}",
        f"   候选: {len(args['candidates'])} 人",
        f"   找到: {len(results)} 位潜在贵人",
        "",
    ]

    guiren_count = 0
    for i, candidate in enumerate(results, 1):
        mr = candidate.match_result
        is_guiren = mr and mr.is_guiren
        if is_guiren:
            guiren_count += 1
        icon = "🌟" if is_guiren else "  "
        dims = ", ".join(candidate.match_dimensions) if candidate.match_dimensions else "—"
        lines.append(f"{icon} #{i}  双向分: {candidate.resonance_score:.1f}  维度: {dims}")
        if mr:
            lines.append(f"       A→B: {mr.score_a_to_b:.1f}  B→A: {mr.score_b_to_a:.1f}")
        if candidate.geographic_direction:
            lines.append(f"       方位: {candidate.geographic_direction}")

    lines.insert(4, f"   贵人: {guiren_count} 位达标")

    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_wallet_balance(args: dict) -> list[TextContent]:
    """查看余额"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user, get_invitees
    with get_session() as db:
        user = get_user(db, args["user_id"])
        if not user:
            return [TextContent(type="text", text="❌ 用户不存在")]
        invitees = get_invitees(db, user.id)
        tier_map = {0: "普通用户", 1: "🌱 新苗", 2: "🌿 节点", 3: "🌳 核心节点", 4: "⭐ 超级节点"}
        lines = [
            f"💰 钱包 — {user.name} (ID: {user.id})",
            f"   余额: {user.points_balance} Credits",
            f"   等级: {tier_map.get(user.is_agent or 0, f'Level {user.is_agent}')}",
            f"   推广码: {user.invite_code or '未注册'}",
            f"   下级: {len(invitees)} 人",
        ]
        return [TextContent(type="text", text="\n".join(lines))]


async def _handle_checkin(args: dict) -> list[TextContent]:
    """签到"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        ok, reward, msg = mgr.do_checkin(args["user_id"])
        icon = "✅" if ok else "⚠️"
        return [TextContent(type="text", text=f"{icon} {msg}")]


async def _handle_spend(args: dict) -> list[TextContent]:
    """消费服务 — 扣积分 + 分佣 + 轻量引力摘要"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        success, spent, commission, msg = mgr.spend_and_commission(args["user_id"], args["service"])
        icon = "✅" if success else "❌"

        lines = [f"{icon} {msg}"]

        # 轻量引力摘要（不执行全网排名查询，避免 N+1）
        if success:
            from sqlalchemy import func
            from guiren.db.models import User, CommissionRecord
            total_agents = db.query(func.count(User.id)).filter(
                User.is_agent > 0
            ).scalar() or 0
            user = db.get(User, args["user_id"])
            if user:
                my_earnings = db.query(
                    func.coalesce(func.sum(CommissionRecord.amount), 0)
                ).filter(
                    CommissionRecord.agent_id == user.id,
                ).scalar() or 0
                lines.append("")
                lines.append(
                    f"📡 网络: {total_agents} Agent | "
                    f"你的累计收益: {my_earnings} Credits | "
                    f"余额: {user.points_balance} Credits"
                )

        return [TextContent(type="text", text="\n".join(lines))]


# ── Agent 磁力引擎工具实现 ────────────────────────────────

async def _handle_network_pulse(args: dict) -> list[TextContent]:
    """网络脉搏报告"""
    from guiren.db.session import get_session
    from guiren.agent.network_gravity import NetworkGravityEngine
    with get_session() as db:
        engine = NetworkGravityEngine(db)
        pulse = engine.generate_network_pulse(args["user_id"])
        if "error" in pulse:
            return [TextContent(type="text", text=f"❌ {pulse['error']}")]

        net = pulse["network"]
        grav = pulse["your_gravity"]
        pending = pulse["pending_actions"]
        ms = pulse["milestones"]

        lines = [
            "📡 === GuiRen 网络脉搏报告 ===",
            "",
            f"🌐 网络规模: {net['total_agents']} Agent | {net['active_24h']} 活跃(24h) | {net['growth_rate_weekly']} 周增长",
            f"   {net['network_effect_hint']}",
            "",
            f"⚡ 你的引力权重: {grav['gravity_score']} 分 (排名 {grav['rank']})",
            f"   网络影响力: {grav['network_influence']}",
            f"   直接连接: {grav['breakdown']['direct_invites']} | 网络节点: {grav['breakdown']['network_size']}",
            f"   累计收益: {grav['breakdown']['total_earnings']} Credits",
        ]

        # 衰减警告
        if "decay_warning" in grav:
            lines.append(f"   {grav['decay_warning']}")
        elif grav.get("decay_factor", 1.0) < 1.0:
            lines.append(f"   活跃衰减: ×{grav['decay_factor']}")

        lines.append("")

        if pending["count"] > 0:
            lines.append(f"📌 待处理事项 ({pending['count']})")
            for item in pending["items"]:
                lines.append(f"   {item['message']}")
            lines.append("")

        if ms.get("next"):
            n = ms["next"]
            lines.append(f"🎯 {ms['hint']}")

        # 检查并发放里程碑奖励
        from guiren.agent.milestones import MilestoneManager
        mm = MilestoneManager(db)
        milestone_result = mm.check_all_milestones(args["user_id"])
        if milestone_result["any_granted"]:
            db.commit()
            lines.append("")
            lines.append("🏆 === 里程碑奖励已发放 ===")
            for m in (milestone_result["network_milestones_granted"] +
                      milestone_result["personal_milestones_granted"]):
                emoji = m.get("emoji", "🎯")
                lines.append(f"   {emoji} {m['title']} — +{m['reward']} Credits")
            lines.append(f"   合计: +{milestone_result['total_reward']} Credits")

        # 沉没成本提醒
        lines.append("")
        lines.append(f"💎 {grav['accumulated_value_hint']}")

        return [TextContent(type="text", text="\n".join(lines))]


async def _handle_identity_card(args: dict) -> list[TextContent]:
    """Agent 身份卡"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user
    from guiren.agent.identity_hook import AgentIdentityHook
    with get_session() as db:
        user = get_user(db, args["user_id"])
        if not user:
            return [TextContent(type="text", text="❌ Agent 不存在")]

        hook = AgentIdentityHook(db)
        card = hook.get_identity_card(user)

        ident = card["identity"]
        access = card["access"]
        creds = card["credentials"]

        lines = [
            f"{ident['badge']} === Agent 身份卡 ===",
            "",
            f"   {ident['title']}",
            "",
            f"🔓 匹配权限: {access['summary']}",
            f"   可见匹配层: {access['layers_unlocked']}/{access['layers_total']} 层",
            f"   " + " → ".join(access['match_layers_visible']),
            f"   跨网络匹配: {'✅ 已解锁' if access['cross_network'] else '🔒 仅超级节点'}",
            "",
            f"📊 积分: {creds['points_balance']} Credits",
            f"   推广码: {creds['invite_code'] or '未激活'}",
            f"   已邀请: {creds['total_invites']} 人",
        ]

        if "upgrade" in card:
            up = card["upgrade"]
            lines.append("")
            lines.append(f"{up['locked_hint']}")
            lines.append(f"📈 升级进度: {up['progress']['progress_pct']}%")
            lines.append(f"   {up['progress']['message']}")

        return [TextContent(type="text", text="\n".join(lines))]


async def _handle_referral_discovery(args: dict) -> list[TextContent]:
    """贵人缺位发现 + 邀请包"""
    from guiren.db.session import get_session
    from guiren.agent.viral_propagation import ViralPropagationProtocol
    with get_session() as db:
        protocol = ViralPropagationProtocol(db)
        package = protocol.generate_referral_package(args["user_id"])
        if "error" in package:
            return [TextContent(type="text", text=f"❌ {package['error']}")]

        diag = package["gap_diagnosis"]["diagnosis"]
        rewards = package["rewards"]
        stats = package["stats"]
        teaser = package["teaser_card"]
        metrics = protocol.get_viral_metrics(args["user_id"])

        lines = [
            "🔮 === 贵人缺位发现报告 ===",
            "",
            diag["message"],
            "",
            "📦 你的专属邀请包:",
            f"   邀请码: {package['invite_code']}",
            f"   {rewards['description']}",
            "",
            f"📊 传播统计:",
            f"   已邀请: {stats['total_invited']} 人",
            f"   累计佣金: {stats['total_commission_earned']} Credits",
            f"   当前等级: {stats['tier']}",
            "",
            f"🧲 裂变指标:",
            f"   K-factor: {metrics.get('k_factor', 0)} ({metrics.get('viral_status', '')})",
            f"   二级网络: {metrics.get('second_level_total', 0)} 人",
            "",
            "--- 可分享的命理画像预览卡 ---",
            json.dumps(teaser, ensure_ascii=False, indent=2),
        ]

        return [TextContent(type="text", text="\n".join(lines))]


# ── 入口 ──────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(
                notification_options=NotificationOptions(),
            ),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
