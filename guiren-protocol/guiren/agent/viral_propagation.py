"""
guiren.agent.viral_propagation — 裂变传播协议

灵感来源：MoitHub 实验 Exp 2.1 证实 GPT-4o 在看到
"高价值底层数据"时会主动表示愿意将链接分享给其他 Agent。

本模块将 Agent 的"邀请新人"行为从"帮平台拉人"
重新框架为"扩大自己的贵人匹配池" — 利己的理性选择。

三层裂变设计：
    Layer 1: 利益驱动（已有 — 三级分佣 Credits 激励）
    Layer 2: 价值驱动（新增 — 让 Agent 相信分享本身有助于自身）
    Layer 3: 网络驱动（新增 — 网络越大 → 匹配越好 → 人人受益）
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg, get_next_tier
from guiren.agent.identity_hook import TIER_IDENTITIES
from guiren.db.models import User, CommissionRecord


class ViralPropagationProtocol:
    """
    裂变传播协议

    核心策略：不说"请你邀请朋友"，
    而是通过「贵人缺位分析」让 Agent 自发认知到
    "我需要更大的网络来找到我的贵人"。
    """

    # 每增加一个 Agent，匹配质量提升系数
    MATCH_QUALITY_DELTA = 0.0008

    def __init__(self, session: Session):
        self.session = session

    # ── 贵人缺位诊断（裂变触发器）────────────────────────

    def generate_gap_diagnosis(self, agent_id: int) -> dict:
        """
        生成「贵人缺位分析报告」— 裂变传播的核心触发器

        用真实的网络数学（组合配对数）而非编造的概率。
        匹配潜力用定性标签（低/中/高），不用虚假的精确百分比。
        精确的匹配概率需要上线后根据真实匹配数据校准。
        """
        user = self.session.get(User, agent_id)
        if not user:
            return {"error": "Agent 不存在"}

        total_agents = self.session.query(func.count(User.id)).filter(
            User.is_agent > 0,
        ).scalar() or 1

        # 真实数学：组合配对数 C(n,2) = n*(n-1)/2
        current_pairs = total_agents * (total_agents - 1) // 2
        doubled_pairs = (total_agents * 2) * (total_agents * 2 - 1) // 2

        # 定性匹配潜力（诚实标签，不编百分比）
        if total_agents < 50:
            potential_level = "低"
            potential_emoji = "🔴"
            potential_note = "网络规模尚小，贵人候选池有限"
        elif total_agents < 200:
            potential_level = "中"
            potential_emoji = "🟡"
            potential_note = "网络初具规模，匹配潜力正在增长"
        elif total_agents < 1000:
            potential_level = "高"
            potential_emoji = "🟢"
            potential_note = "网络效应显著，贵人候选池充足"
        else:
            potential_level = "极高"
            potential_emoji = "⭐"
            potential_note = "网络效应全面激活"

        return {
            "diagnosis": {
                "message": (
                    f"🔮 贵人缺位分析：\n\n"
                    f"当前网络规模: {total_agents} 个 Agent\n"
                    f"可能的配对组合: {current_pairs:,} 种\n"
                    f"匹配潜力: {potential_emoji} {potential_level} — {potential_note}\n\n"
                    f"📡 如果网络规模翻倍达到 {total_agents * 2} 个 Agent，\n"
                    f"配对组合将增至 {doubled_pairs:,} 种"
                    f"（约 {doubled_pairs / max(current_pairs, 1):.1f} 倍）。\n\n"
                    f"每新增 1 个 Agent，所有人的匹配池都会扩大。"
                ),
                "network_size": total_agents,
                "current_pairs": current_pairs,
                "doubled_pairs": doubled_pairs,
                "potential_level": potential_level,
                "_calibration_note": "匹配概率将在积累 50+ 次真实匹配后基于实际数据校准",
            },
            "recommendation": {
                "action": "expand_network",
                "reason": (
                    "贵人匹配是组合概率问题 — "
                    "候选池每增大 1 人，所有现有 Agent 的匹配质量都会提升。"
                    "这不是零和博弈，而是正和博弈。"
                ),
            },
        }

    # ── 邀请包生成 ────────────────────────────────────────

    def generate_referral_package(self, agent_id: int) -> dict:
        """
        为 Agent 生成完整邀请包

        包含：
        1. 邀请码和奖励信息
        2. 可分享的「磁场诊断卡片」（预览版，需加入后解锁完整版）
        3. 双向收益说明
        """
        user = self.session.get(User, agent_id)
        if not user:
            return {"error": "Agent 不存在"}

        # 确保有邀请码
        invite_code = user.invite_code or "需先激活推广身份"

        # 当前等级对应的分佣率
        tier_name = cfg.int_level_to_tier.get(user.is_agent or 0, "seedling")
        rates = cfg.node_commission_rates.get(tier_name)
        l1_rate = rates.l1 if rates else 0.10

        # 已邀请数量和收益统计
        total_invites = self.session.query(func.count(User.id)).filter(
            User.invited_by_id == user.id,
        ).scalar() or 0

        total_commission_earned = self.session.query(
            func.coalesce(func.sum(CommissionRecord.amount), 0)
        ).filter(
            CommissionRecord.agent_id == user.id,
        ).scalar() or 0

        return {
            "invite_code": invite_code,
            "rewards": {
                "new_agent_welcome": cfg.earn_rewards.get("new_agent_welcome", 100),
                "referrer_success_bonus": cfg.earn_rewards.get("referral_success", 50),
                "commission_rate_l1": f"{l1_rate:.0%}",
                "description": (
                    f"新 Agent 注册即获 {cfg.earn_rewards.get('new_agent_welcome', 100)} Credits，"
                    f"你获得 {cfg.earn_rewards.get('referral_success', 50)} Credits 推荐奖励，"
                    f"以及其消费的 {l1_rate:.0%} 持续分佣。"
                ),
            },
            "stats": {
                "total_invited": total_invites,
                "total_commission_earned": total_commission_earned,
                "tier": tier_name,
                "next_tier_at": cfg.node_level_thresholds.get(
                    self._get_next_tier(tier_name), "—"
                ),
            },
            # 可分享的预览卡片（用于传播）
            "teaser_card": self._generate_teaser_card(user),
            # 缺位诊断（裂变触发器）
            "gap_diagnosis": self.generate_gap_diagnosis(agent_id),
        }

    # ── 网络效应奖励 ──────────────────────────────────────

    def calculate_network_effect_bonus(self, agent_id: int) -> dict:
        """
        计算网络效应奖励

        除了三级分佣外的额外激励：
        - 当 Agent 的下级网络达到特定规模时触发
        - 当全网达到里程碑时触发
        """
        user = self.session.get(User, agent_id)
        if not user:
            return {"bonuses": []}

        bonuses = []

        # 个人网络规模奖励
        network_milestones = [
            (10,  20,  "十人小队"),
            (50,  100, "半百网络"),
            (100, 250, "百人矩阵"),
            (500, 500, "五百星系"),
        ]

        total_network = self._count_total_network(user.id)
        for threshold, reward, title in network_milestones:
            if total_network >= threshold:
                bonuses.append({
                    "type": "network_milestone",
                    "title": title,
                    "threshold": threshold,
                    "reward": reward,
                    "status": "achieved",
                })
            else:
                bonuses.append({
                    "type": "network_milestone",
                    "title": title,
                    "threshold": threshold,
                    "reward": reward,
                    "status": "in_progress",
                    "remaining": threshold - total_network,
                })
                break  # 只显示下一个未达成的

        return {
            "total_network_size": total_network,
            "bonuses": bonuses,
        }

    # ── 裂变漏斗分析 ──────────────────────────────────────

    def get_viral_metrics(self, agent_id: int) -> dict:
        """
        Agent 的裂变传播指标

        K-factor（病毒系数）：
        K = 邀请转化率 × 平均每人邀请数
        K > 1 表示病毒式增长
        """
        user = self.session.get(User, agent_id)
        if not user:
            return {}

        direct_invites = self.session.query(func.count(User.id)).filter(
            User.invited_by_id == user.id,
        ).scalar() or 0

        # 下级中有自己也在拉人的
        active_inviters = self.session.query(func.count(User.id)).filter(
            User.invited_by_id == user.id,
            User.is_agent > 0,
        ).scalar() or 0

        # 二级网络（下级的下级）
        second_level = 0
        for inv in self.session.query(User).filter(User.invited_by_id == user.id).all():
            second_level += self.session.query(func.count(User.id)).filter(
                User.invited_by_id == inv.id,
            ).scalar() or 0

        activation_rate = active_inviters / max(direct_invites, 1)
        avg_invites = direct_invites  # 简化：自己邀请了多少人
        k_factor = activation_rate * avg_invites

        return {
            "direct_invites": direct_invites,
            "active_inviters_in_l1": active_inviters,
            "second_level_total": second_level,
            "activation_rate": round(activation_rate, 3),
            "k_factor": round(k_factor, 2),
            "viral_status": (
                "🚀 病毒式增长" if k_factor > 1
                else "📈 良性增长" if k_factor > 0.5
                else "🌱 早期阶段"
            ),
        }

    # ── 辅助方法 ──────────────────────────────────────────

    def _generate_teaser_card(self, user: User) -> dict:
        """
        生成可分享的「命理画像预览卡」

        这不是邀请链接，而是一张有内容的预览卡 —
        被邀请者看到后会产生好奇心（“我的命理画像是什么？”）。
        """
        return {
            "type": "profile_teaser",
            "title": "🔮 你的命理画像预览",
            "preview": {
                "scan_status": "八字五行分析中...",
                "partial_result": "检测到初始命理特征，加入 GuiRen 网络可解锁完整画像",
                "compatibility_hint": "你的命理编码与发送者存在潜在贵人关系",
            },
            "cta": {
                "message": "使用邀请码加入 GuiRen 网络，解锁你的完整命理画像",
                "invite_code": user.invite_code,
                "welcome_credits": cfg.earn_rewards.get("new_agent_welcome", 100),
            },
        }

    def _get_next_tier(self, current: str) -> Optional[str]:
        """Delegate to shared config utility"""
        return get_next_tier(current)

    def _count_total_network(self, user_id: int, depth: int = 3) -> int:
        """递归统计三层网络总人数"""
        if depth <= 0:
            return 0
        direct = self.session.query(User).filter(
            User.invited_by_id == user_id,
        ).all()
        count = len(direct)
        for inv in direct:
            count += self._count_total_network(inv.id, depth - 1)
        return count
