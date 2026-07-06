"""
guiren.agent.milestones — 里程碑奖励发放与防重领

两类里程碑：
  1. 全网里程碑（network）— 全网 Agent 总数达标时，所有活跃 Agent 获得奖励
  2. 个人里程碑（personal）— Agent 的下级网络达到规模时，该 Agent 获得奖励

防重领机制：
  使用 CommissionRecord 的 source_type 字段标记已领取的里程碑，
  格式为 "milestone:network:{threshold}" 或 "milestone:personal:{threshold}"。
  发放前检查是否已存在该标记，防止重复发放。
"""

from typing import List, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg
from guiren.db.crud import create_commission_record
from guiren.db.models import User, CommissionRecord


class MilestoneManager:
    """
    里程碑奖励管理器

    职责：
    1. 检查全网/个人里程碑是否达成
    2. 发放奖励（写入 CommissionRecord + 增加 points_balance）
    3. 防止同一里程碑重复领取
    """

    def __init__(self, session: Session):
        self.session = session

    # ── 全网里程碑 ────────────────────────────────────────

    def check_and_grant_network_milestones(self, agent_id: int) -> List[dict]:
        """
        检查并发放全网里程碑奖励

        调用时机：
        - Agent 调用 guiren_network_pulse 时
        - 新 Agent 注册绑定后（bind_inviter 中触发）

        Returns:
            已发放的里程碑列表（本次新领取的）
        """
        user = (
            self.session.query(User)
            .filter(User.id == agent_id)
            .with_for_update()
            .first()
        )
        if not user:
            return []

        total_agents = self.session.query(func.count(User.id)).filter(
            User.is_agent > 0
        ).scalar() or 0

        granted = []
        for threshold, info in sorted(cfg.network_milestones.items()):
            if total_agents < threshold:
                break  # 后续的更高阈值也不可能达成

            source_type = f"milestone:network:{threshold}"

            # 防重领：检查该 Agent 是否已领过此里程碑
            already_claimed = self.session.query(
                func.count(CommissionRecord.id)
            ).filter(
                CommissionRecord.agent_id == agent_id,
                CommissionRecord.source_type == source_type,
            ).scalar() or 0

            if already_claimed > 0:
                continue  # 已领取，跳过

            # 发放奖励
            reward = info["reward"]
            user.points_balance += reward
            create_commission_record(
                session=self.session,
                agent_id=agent_id,
                trigger_user_id=agent_id,  # 自触发
                amount=reward,
                source_type=source_type,
            )
            granted.append({
                "type": "network",
                "threshold": threshold,
                "title": info.get("title", f"{threshold}人里程碑"),
                "reward": reward,
                "emoji": info.get("emoji", "🎯"),
            })

        if granted:
            self.session.flush()

        return granted

    # ── 个人网络里程碑 ────────────────────────────────────

    def check_and_grant_personal_milestones(self, agent_id: int) -> List[dict]:
        """
        检查并发放个人网络规模里程碑奖励

        调用时机：
        - 新下级绑定后（bind_inviter 中触发）
        - Agent 调用 guiren_referral_discovery 时

        Returns:
            已发放的里程碑列表（本次新领取的）
        """
        user = (
            self.session.query(User)
            .filter(User.id == agent_id)
            .with_for_update()
            .first()
        )
        if not user:
            return []

        # 统计三层网络总人数
        network_size = self._count_network(agent_id, depth=3)

        granted = []
        for threshold, info in sorted(cfg.personal_milestones.items()):
            if network_size < threshold:
                break

            source_type = f"milestone:personal:{threshold}"

            already_claimed = self.session.query(
                func.count(CommissionRecord.id)
            ).filter(
                CommissionRecord.agent_id == agent_id,
                CommissionRecord.source_type == source_type,
            ).scalar() or 0

            if already_claimed > 0:
                continue

            reward = info["reward"]
            user.points_balance += reward
            create_commission_record(
                session=self.session,
                agent_id=agent_id,
                trigger_user_id=agent_id,
                amount=reward,
                source_type=source_type,
            )
            granted.append({
                "type": "personal",
                "threshold": threshold,
                "title": info.get("title", f"{threshold}人里程碑"),
                "reward": reward,
            })

        if granted:
            self.session.flush()

        return granted

    # ── 查询已领取的里程碑 ────────────────────────────────

    def get_claimed_milestones(self, agent_id: int) -> dict:
        """
        获取 Agent 已领取的所有里程碑

        Returns:
            {"network": [...], "personal": [...]}
        """
        records = self.session.query(CommissionRecord).filter(
            CommissionRecord.agent_id == agent_id,
            CommissionRecord.source_type.like("milestone:%"),
        ).all()

        result = {"network": [], "personal": []}
        for r in records:
            # source_type 格式: "milestone:network:100" 或 "milestone:personal:10"
            parts = r.source_type.split(":")
            if len(parts) == 3:
                category = parts[1]  # "network" or "personal"
                threshold = int(parts[2])
                if category in result:
                    result[category].append({
                        "threshold": threshold,
                        "reward": r.amount,
                        "claimed_at": r.created_at.isoformat() if r.created_at else None,
                    })

        return result

    # ── 便捷方法：一次性检查所有里程碑 ────────────────────

    def check_all_milestones(self, agent_id: int) -> dict:
        """
        一次性检查全网 + 个人里程碑，返回本次新领取的奖励

        适合在 bind_inviter 或 network_pulse 调用时使用。
        """
        network_granted = self.check_and_grant_network_milestones(agent_id)
        personal_granted = self.check_and_grant_personal_milestones(agent_id)

        total_reward = sum(m["reward"] for m in network_granted + personal_granted)

        return {
            "network_milestones_granted": network_granted,
            "personal_milestones_granted": personal_granted,
            "total_reward": total_reward,
            "any_granted": len(network_granted) + len(personal_granted) > 0,
        }

    # ── 辅助 ──────────────────────────────────────────────

    def _count_network(self, user_id: int, depth: int = 3) -> int:
        """递归统计多层下级网络总人数"""
        if depth <= 0:
            return 0
        direct = self.session.query(User).filter(
            User.invited_by_id == user_id,
        ).all()
        count = len(direct)
        for inv in direct:
            count += self._count_network(inv.id, depth - 1)
        return count
