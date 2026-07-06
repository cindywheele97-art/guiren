"""
guiren.agent.distribution — Distribution & Commission Mechanism

Handles agent registration, referral code generation,
inviter binding, commission processing, and spending deduction.

三级分佣体系（来源：guiren_detailed_design.md §3）：
  消费者(D) → L1直推(C) → L2间推(B) → L3间推(A)
  各层分佣比例由 CommissionRates 配置决定，最大总分佣约 22%（核心节点链条）
  平台净收 ≥ 78%
"""
import os
import string
from datetime import datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG, CommissionRates, DistributionConfig
from guiren.db.crud import get_user, get_user_by_invite_code, get_invitees, create_commission_record
from guiren.db.models import User, CommissionRecord


class DistributionManager:
    """分销与代理机制核心管理类"""

    def __init__(self, session: Session, config: Optional[DistributionConfig] = None):
        self.session = session
        self.cfg = config or DEFAULT_DISTRIBUTION_CONFIG

    # ── 推广码生成 ──────────────────────────────────────────

    _BASE62_ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase

    def _generate_invite_code(self, user: User) -> str:
        """
        生成确定性推广码（Deterministic Hash-based Invite Code）。

        算法：SHA-256( user_id + email + name + created_at + secret_salt )
              → 256-bit 整数 → Base62 编码 → 截取 code_length 位

        特性：
        - 确定性：同一用户永远生成相同推广码，DB 损坏后仍可通过用户信息重建
        - 可溯源：持有 user_id + email + name + created_at 即可重算验证归属
        - 视觉友好：Base62 字符集 [0-9 a-z A-Z]，形如 "k9Bx2D"
        - 安全性：SHA-256 + 私有 salt，无法从码反推用户身份（仍需 DB 确认）
        """
        import hashlib

        length = self.cfg.invite_code_length
        salt = os.environ.get("GUIREN_INVITE_SALT", "guiren_invite_salt_2026_CHANGE_ME")

        raw = (
            f"{salt}:"
            f"{user.id}:"
            f"{user.email or ''}:"
            f"{user.name}:"
            f"{user.created_at.isoformat() if user.created_at else ''}"
        )
        digest = hashlib.sha256(raw.encode("utf-8")).digest()

        # Base62 编码
        num = int.from_bytes(digest, "big")
        alphabet = self._BASE62_ALPHABET
        code_chars = []
        while num and len(code_chars) < length:
            num, remainder = divmod(num, len(alphabet))
            code_chars.append(alphabet[remainder])

        code = "".join(reversed(code_chars)).zfill(length)
        return code[:length]

    # ── 节点等级解析 ────────────────────────────────────────

    def _get_tier(self, agent: User) -> str:
        """将 is_agent 整数等级映射为节点等级名称（seedling/node/core/super）"""
        level = agent.is_agent or 0
        return self.cfg.int_level_to_tier.get(level, "seedling")

    def _get_commission_rates(self, agent: User) -> CommissionRates:
        """获取该 Agent 对应的分佣比例配置"""
        tier = self._get_tier(agent)
        return self.cfg.node_commission_rates.get(tier, CommissionRates())

    # ── Agent 注册 ──────────────────────────────────────────

    def register_agent(self, user_id: int, initial_level: int = 1) -> Optional[User]:
        """将用户升级为Agent推广者并生成推广码（基于用户身份的确定性哈希）"""
        user = get_user(self.session, user_id)
        if not user:
            return None

        if user.is_agent and user.invite_code:
            return user

        user.is_agent = initial_level
        user.invite_code = self._generate_invite_code(user)
        self.session.commit()
        return user

    # ── 上下级绑定 ─────────────────────────────────────────

    def bind_inviter(self, user_id: int, invite_code: str) -> Tuple[bool, str]:
        """绑定上级邀请人（单次绑定，不可更改）+ 发放邀请奖励 + 自动升级检查"""
        # Row-lock to prevent concurrent binding race
        user = (
            self.session.query(User)
            .filter(User.id == user_id)
            .with_for_update()
            .first()
        )
        if not user:
            return False, "用户不存在"

        if user.invited_by_id:
            return False, "该用户已绑定邀请人，不可重复绑定"

        inviter = get_user_by_invite_code(self.session, invite_code)
        if not inviter:
            return False, "邀请码无效或邀请人不存在"

        if inviter.id == user.id:
            return False, "不能绑定自己为邀请人"

        # 防环形绑定：向上遍历确认不会形成环
        ancestor = inviter
        for _ in range(10):  # 最多向上检查10层
            if ancestor.invited_by_id is None:
                break
            if ancestor.invited_by_id == user.id:
                return False, "检测到循环绑定，操作被拒绝"
            ancestor = get_user(self.session, ancestor.invited_by_id)
            if not ancestor:
                break

        user.invited_by_id = inviter.id

        # 发放邀请成功奖励 (+50 Credits)
        referral_reward = self.cfg.earn_rewards.get("referral_success", 50)
        if referral_reward > 0:
            inviter.points_balance += referral_reward

        # 检查邀请人是否应该自动升级
        self._check_and_upgrade(inviter)

        # 检查并发放里程碑奖励（全网+个人）
        from guiren.agent.milestones import MilestoneManager
        mm = MilestoneManager(self.session)
        milestone_result = mm.check_all_milestones(inviter.id)

        self.session.commit()

        msg = f"成功绑定上级: {inviter.name} (ID: {inviter.id})，邀请人获得 +{referral_reward} Credits"
        if milestone_result["any_granted"]:
            titles = [m["title"] for m in
                      milestone_result["network_milestones_granted"] +
                      milestone_result["personal_milestones_granted"]]
            msg += f"，🎯 解锁里程碑: {', '.join(titles)} (+{milestone_result['total_reward']} Credits)"
        return True, msg

    # ── 节点自动升级 ──────────────────────────────────────

    def _check_and_upgrade(self, agent: User) -> bool:
        """
        根据邀请人数自动升级节点等级。
        升级条件来自 config.node_level_thresholds。
        """
        invitees = get_invitees(self.session, agent.id)
        count = len(invitees)

        # 按阈值从高到低检查
        thresholds = sorted(
            self.cfg.node_level_thresholds.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        # 找到 tier name → int level 映射的反向表
        tier_to_int = {v: k for k, v in self.cfg.int_level_to_tier.items()}

        for tier_name, threshold in thresholds:
            if count >= threshold:
                target_level = tier_to_int.get(tier_name, 1)
                current_level = agent.is_agent or 0
                if target_level > current_level:
                    agent.is_agent = target_level
                    return True
                break
        return False

    # ── 签到限频 ─────────────────────────────────────────

    def can_checkin(self, user_id: int) -> Tuple[bool, str]:
        """检查用户今天是否已签到（24小时内只能签到1次）"""
        from sqlalchemy import func
        since = datetime.utcnow() - timedelta(hours=24)
        count = self.session.query(func.count(CommissionRecord.id)).filter(
            CommissionRecord.agent_id == user_id,
            CommissionRecord.source_type == "checkin",
            CommissionRecord.created_at >= since,
        ).scalar() or 0
        if count > 0:
            return False, "今日已签到，每 24 小时只能签到一次"
        return True, "可以签到"

    def do_checkin(self, user_id: int) -> Tuple[bool, int, str]:
        """执行签到：检查频率 → 发放奖励 → 记录流水"""
        # Row-lock first to prevent TOCTOU race between can_checkin and balance update
        user = (
            self.session.query(User)
            .filter(User.id == user_id)
            .with_for_update()
            .first()
        )
        if not user:
            return False, 0, "用户不存在"

        ok, msg = self.can_checkin(user_id)
        if not ok:
            return False, 0, msg

        reward = self.cfg.earn_rewards.get("checkin", 2)
        user.points_balance += reward
        create_commission_record(
            session=self.session,
            agent_id=user_id,
            trigger_user_id=user_id,
            amount=reward,
            source_type="checkin",
        )
        self.session.commit()
        return True, reward, f"签到成功！+{reward} Credits，当前余额 {user.points_balance}"

    # ── 核心三级分佣结算 ───────────────────────────────────

    def _settle_commissions(
        self, consumer: User, commission_base: int, source_type: str
    ) -> int:
        """
        结算三级分佣链条。

        链条：消费者(consumer) → L1直推(inviter) → L2间推 → L3间推

        每一层使用**该层 Agent 的自身节点等级**对应的分佣比例，
        确保级别越高的 Agent 在任意层都能获得更多佣金。

        Returns:
            total_commission: 三层合计分出的 Credits 数量
        """
        total_commission = 0

        # L1 直推
        if not consumer.invited_by_id:
            return 0
        l1_agent = get_user(self.session, consumer.invited_by_id)
        if not l1_agent or not l1_agent.is_agent:
            return 0

        l1_rates = self._get_commission_rates(l1_agent)
        l1_amount = int(commission_base * l1_rates.l1)
        if l1_amount > 0:
            l1_agent.points_balance += l1_amount
            create_commission_record(
                session=self.session,
                agent_id=l1_agent.id,
                trigger_user_id=consumer.id,
                amount=l1_amount,
                source_type=f"{source_type}:l1",
            )
            total_commission += l1_amount

        # L2 间推
        if not l1_agent.invited_by_id:
            return total_commission
        l2_agent = get_user(self.session, l1_agent.invited_by_id)
        if not l2_agent or not l2_agent.is_agent:
            return total_commission

        l2_rates = self._get_commission_rates(l2_agent)
        if l2_rates.l2 > 0:
            l2_amount = int(commission_base * l2_rates.l2)
            if l2_amount > 0:
                l2_agent.points_balance += l2_amount
                create_commission_record(
                    session=self.session,
                    agent_id=l2_agent.id,
                    trigger_user_id=consumer.id,
                    amount=l2_amount,
                    source_type=f"{source_type}:l2",
                )
                total_commission += l2_amount

        # L3 间推
        if not l2_agent.invited_by_id:
            return total_commission
        l3_agent = get_user(self.session, l2_agent.invited_by_id)
        if not l3_agent or not l3_agent.is_agent:
            return total_commission

        l3_rates = self._get_commission_rates(l3_agent)
        if l3_rates.l3 > 0:
            l3_amount = int(commission_base * l3_rates.l3)
            if l3_amount > 0:
                l3_agent.points_balance += l3_amount
                create_commission_record(
                    session=self.session,
                    agent_id=l3_agent.id,
                    trigger_user_id=consumer.id,
                    amount=l3_amount,
                    source_type=f"{source_type}:l3",
                )
                total_commission += l3_amount

        # Defensive assertion: total commission must never exceed the base
        assert total_commission <= commission_base, (
            f"BUG: total_commission ({total_commission}) > commission_base ({commission_base})"
        )
        return total_commission

    # ── 消费扣费 & 触发三级分佣（正式入口） ──────────────────

    def spend_and_commission(
        self, user_id: int, source_type: str
    ) -> Tuple[bool, int, int, str]:
        """
        用户消耗服务时的核心结算入口。

        Steps:
        1. 验证 source_type 合法
        2. 扣除用户 Credits（余额不足则拒绝）
        3. 向上游三层 Agent 按比例分佣
        4. 统一 commit

        Returns:
            (success, spent_credits, total_commission, message)
        """
        pricing = self.cfg.service_pricing.get(source_type)
        if not pricing:
            return False, 0, 0, f"未知服务类型: {source_type}"

        # Row-level lock to prevent concurrent double-spend
        user = (
            self.session.query(User)
            .filter(User.id == user_id)
            .with_for_update()
            .first()
        )
        if not user:
            return False, 0, 0, "用户不存在"

        cost = pricing.cost_credits

        # ── first_free 检查：该服务是否首次免费 ──
        if pricing.first_free and cost > 0:
            from sqlalchemy import func
            prior_uses = self.session.query(func.count(CommissionRecord.id)).filter(
                CommissionRecord.trigger_user_id == user_id,
                CommissionRecord.source_type.like(f"{source_type}%"),
            ).scalar() or 0
            if prior_uses == 0:
                cost = 0  # 首次免费，跳过扣费

        if cost > 0:
            if user.points_balance < cost:
                return (
                    False, 0, 0,
                    f"积分不足（需要 {cost}，当前 {user.points_balance}）"
                )
            user.points_balance -= cost

        total_commission = 0
        if cost > 0 and pricing.commission_base > 0:
            total_commission = self._settle_commissions(
                user, pricing.commission_base, source_type
            )
        elif cost == 0 and pricing.first_free:
            # 记录首免使用标记，便于后续检测
            create_commission_record(
                session=self.session,
                agent_id=user_id,
                trigger_user_id=user_id,
                amount=0,
                source_type=f"{source_type}:first_free",
            )

        self.session.commit()

        platform_net = pricing.commission_base - total_commission
        platform_pct = (
            round(platform_net / pricing.commission_base * 100, 1)
            if pricing.commission_base > 0 else 100.0
        )

        if cost == 0 and pricing.first_free:
            msg_parts = [f"🎁 首次免费体验（{pricing.label}）"]
        else:
            msg_parts = [f"✅ 已扣除 {cost} Credits（{pricing.label}）"]
        if total_commission > 0:
            msg_parts.append(
                f"分佣合计 {total_commission} Credits，平台净收 {platform_net} ({platform_pct}%)"
            )
        return True, cost, total_commission, "，".join(msg_parts)

    # ── 兼容旧接口（CLI 手动测试 / 旧代码调用） ────────────────

    def process_commission(
        self, user_id: int, amount: int, source_type: str
    ) -> Tuple[bool, int, str]:
        """
        手动指定 amount，触发三级分佣（不扣除用户积分）。
        主要用于 CLI 模拟测试，不影响用户余额。

        Returns:
            (success, total_commission, message)
        """
        user = (
            self.session.query(User)
            .filter(User.id == user_id)
            .with_for_update()
            .first()
        )
        if not user or not user.invited_by_id:
            return False, 0, "用户不存在或没有绑定邀请人"

        total_commission = self._settle_commissions(user, amount, source_type)
        if total_commission == 0:
            return False, 0, "上级 Agent 不存在或分佣额为 0"

        self.session.commit()
        platform_net = amount - total_commission
        return (
            True,
            total_commission,
            f"三级分佣完成，合计 {total_commission} Credits，平台净收 {platform_net} Credits"
        )

    # ── 查询 ───────────────────────────────────────────────

    def calculate_commission_rate(self, agent: User) -> float:
        """返回该 Agent 的 L1 直推比例（兼容旧调用接口）"""
        return self._get_commission_rates(agent).l1
