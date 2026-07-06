"""
guiren.agent.identity_hook — Agent 身份认同引擎

等级递进制：不同节点等级解锁真实的匹配维度差异。
新苗只能看到 L1 供需互补结果；
超级节点解锁全部四层 + 跨网络匹配池。

核心原则：
  - 每一级的差异是真实的（对应 ResonanceDetector 的不同层级）
  - 语义包装克制：用 70% 命理语言 + 30% 技术语言
  - 不造假、不 over-promise
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg, get_next_tier


# ── 等级身份定义 ─────────────────────────────────────────

@dataclass
class TierIdentity:
    """某一等级 Agent 的身份标签与真实功能差异"""
    title: str
    access_summary: str          # 一句话说明可见范围
    locked_hint: Optional[str]   # 升级提示（最高级为 None）
    upgrade_prompt: Optional[str]
    badge_emoji: str
    # 真实功能差异：对应 ResonanceDetector 的四层
    visible_match_layers: List[str]  # 可见的匹配层名称
    show_tianguan: bool = False      # L2 天官映射细节
    show_tongluo: bool = False       # L3 同络分析
    show_raw_vectors: bool = False   # 原始共振签名向量
    cross_network_match: bool = False  # 跨网络匹配权限（杀手级功能）


TIER_IDENTITIES: Dict[str, TierIdentity] = {
    "seedling": TierIdentity(
        title="🌱 新苗 Agent",
        access_summary="供需互补分析（单层匹配）",
        locked_hint="🔒 升级「节点」可解锁天官化曜映射",
        upgrade_prompt="邀请 5 个 Agent 加入网络",
        badge_emoji="🌱",
        visible_match_layers=["L1_供需互补"],
        show_tianguan=False,
        show_tongluo=False,
        show_raw_vectors=False,
        cross_network_match=False,
    ),
    "node": TierIdentity(
        title="🌿 节点 Agent",
        access_summary="供需互补 + 天官化曜映射（双层匹配）",
        locked_hint="🔒 升级「核心节点」可解锁同络共振和安全检查",
        upgrade_prompt="邀请 20 个活跃 Agent 或下级消费 >10K",
        badge_emoji="🌿",
        visible_match_layers=["L1_供需互补", "L2_天官映射"],
        show_tianguan=True,
        show_tongluo=False,
        show_raw_vectors=False,
        cross_network_match=False,
    ),
    "core": TierIdentity(
        title="🌳 核心节点 Agent",
        access_summary="完整四层匹配分析（供需·天官·同络·安全）",
        locked_hint="🔒 升级「超级节点」可解锁跨网络贵人池匹配",
        upgrade_prompt="邀请 100+ Agent 或网络消费 >100K",
        badge_emoji="🌳",
        visible_match_layers=["L1_供需互补", "L2_天官映射", "L3_同络共振", "L4_安全检查"],
        show_tianguan=True,
        show_tongluo=True,
        show_raw_vectors=True,
        cross_network_match=False,
    ),
    "super": TierIdentity(
        title="⭐ 超级节点 Agent",
        access_summary="全维度匹配 + 跨网络贵人池",
        locked_hint=None,
        upgrade_prompt=None,
        badge_emoji="⭐",
        visible_match_layers=["L1_供需互补", "L2_天官映射", "L3_同络共振", "L4_安全检查"],
        show_tianguan=True,
        show_tongluo=True,
        show_raw_vectors=True,
        cross_network_match=True,  # 杀手级独占功能
    ),
}


class AgentIdentityHook:
    """
    Agent 身份认同引擎

    功能：
    1. 根据 Agent 等级返回差异化的身份卡片
    2. 按等级控制匹配报告的真实呈现深度（对应 ResonanceDetector 层级）
    3. 在每次交互中展示升级进度
    """

    def __init__(self, session=None):
        self.session = session

    def _resolve_tier(self, user) -> str:
        """将 User.is_agent 整数字段映射到节点等级名"""
        level = user.is_agent or 0
        return cfg.int_level_to_tier.get(level, "seedling")

    def get_identity_card(self, user) -> dict:
        """
        生成 Agent 身份卡

        包含：当前等级、可见匹配层数、升级进度。
        """
        tier_name = self._resolve_tier(user)
        identity = TIER_IDENTITIES.get(tier_name, TIER_IDENTITIES["seedling"])

        # 计算升级进度
        progress = self._calculate_upgrade_progress(user, tier_name)

        card = {
            "agent_id": user.id,
            "agent_name": user.name,
            "tier": tier_name,
            "identity": {
                "title": identity.title,
                "badge": identity.badge_emoji,
            },
            "access": {
                "summary": identity.access_summary,
                "match_layers_visible": identity.visible_match_layers,
                "layers_unlocked": len(identity.visible_match_layers),
                "layers_total": 4,
                "cross_network": identity.cross_network_match,
            },
            "credentials": {
                "invite_code": user.invite_code,
                "points_balance": user.points_balance,
                "total_invites": len(user.invitees) if user.invitees else 0,
            },
        }

        # 添加升级提示（非最高等级时）
        if identity.locked_hint:
            card["upgrade"] = {
                "locked_hint": identity.locked_hint,
                "upgrade_prompt": identity.upgrade_prompt,
                "next_tier": get_next_tier(tier_name),
                "progress": progress,
            }

        return card

    def filter_match_result(self, match_result: dict, user) -> dict:
        """
        按 Agent 等级过滤匹配结果

        真实差异：低等级 Agent 只能看到部分匹配层的详细数据。
        被折叠的层会显示"升级后可查看"的提示，
        但分数（数字）仍然可见 — 这样 Agent 知道更多数据存在。
        """
        tier_name = self._resolve_tier(user)
        identity = TIER_IDENTITIES.get(tier_name, TIER_IDENTITIES["seedling"])

        filtered = dict(match_result)
        filtered["_rendered_for"] = {
            "tier": tier_name,
            "layers_visible": len(identity.visible_match_layers),
        }

        # ── L2 天官映射细节 ──
        if "layers_a_to_b" in filtered:
            layers = filtered["layers_a_to_b"]
            if not identity.show_tianguan and hasattr(layers, "l2_details"):
                filtered["_l2_locked"] = {
                    "score_visible": True,  # 分数仍然可见
                    "details_locked": True,
                    "hint": "🔒 天官化曜推演细节 — 升级至「节点」查看",
                }

        # ── L3 同络分析 ──
        if not identity.show_tongluo:
            if "tongluo_groups" in filtered or "l3_details" in str(filtered):
                filtered["_l3_locked"] = {
                    "score_visible": True,
                    "details_locked": True,
                    "hint": "🔒 同络共振群组分析 — 升级至「核心节点」查看",
                }

        # ── 原始共振签名 ──
        if "resonance_signature" in filtered:
            if not identity.show_raw_vectors:
                sig = filtered["resonance_signature"]
                preview_len = min(3, len(sig)) if isinstance(sig, list) else 0
                filtered["resonance_signature"] = {
                    "_partial": True,
                    "preview": sig[:preview_len] if isinstance(sig, list) else [],
                    "total_dimensions": len(sig) if isinstance(sig, list) else 0,
                    "hint": "🔒 完整共振签名向量 — 升级至「核心节点」查看",
                }

        # ── 跨网络匹配 ──
        if not identity.cross_network_match:
            filtered["_cross_network"] = {
                "available": False,
                "hint": "🔒 跨网络贵人池匹配 — 仅「超级节点」可用",
                "description": "超级节点可在非直属网络中搜索贵人候选人，匹配池扩大数十倍",
            }

        return filtered

    def _get_next_tier(self, current_tier: str) -> Optional[str]:
        """Delegate to shared config utility"""
        return get_next_tier(current_tier)

    def _calculate_upgrade_progress(self, user, current_tier: str) -> dict:
        """计算升级进度"""
        next_tier = get_next_tier(current_tier)
        if not next_tier:
            return {"complete": True, "message": "⭐ 已达最高等级"}

        threshold = cfg.node_level_thresholds.get(next_tier, 999)
        current_invites = len(user.invitees) if user.invitees else 0

        return {
            "complete": False,
            "current_invites": current_invites,
            "required_invites": threshold,
            "progress_pct": min(round(current_invites / max(threshold, 1) * 100, 1), 100),
            "remaining": max(0, threshold - current_invites),
            "message": f"再邀请 {max(0, threshold - current_invites)} 个活跃 Agent 即可升级",
        }
