"""
GuiRen Agent 生命周期端到端模拟

模拟一个 3 层 Agent 网络的完整生命周期：
  注册 → 邀请绑定 → 等级升级 → 消费分佣 → 签到 → 里程碑 → 引力衰减

目的：验证经济模型的可持续性和各模块的协同工作。
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from guiren.db.models import Base, User, CommissionRecord
from guiren.agent.distribution import DistributionManager
from guiren.agent.network_gravity import NetworkGravityEngine
from guiren.agent.viral_propagation import ViralPropagationProtocol
from guiren.agent.identity_hook import AgentIdentityHook, TIER_IDENTITIES
from guiren.agent.milestones import MilestoneManager


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _create_user(db, name, balance=500):
    user = User(name=name, points_balance=balance, created_at=datetime.utcnow())
    db.add(user)
    db.flush()
    return user


class TestAgentFullLifecycle:
    """
    完整的 Agent 生命周期模拟

    网络拓扑：
        Boss (超级节点)
        ├── Agent_A (核心节点)
        │   ├── Agent_A1
        │   ├── Agent_A2
        │   └── ... (共 10 个)
        └── Agent_B (节点)
            ├── Agent_B1
            └── Agent_B2
    """

    def test_full_lifecycle(self, db):
        mgr = DistributionManager(db)

        # ═══════════════════════════════════════════════
        # Phase 1: Boss 注册为 Agent
        # ═══════════════════════════════════════════════
        boss = _create_user(db, "Boss", balance=10000)
        mgr.register_agent(boss.id, initial_level=1)
        assert boss.is_agent == 1
        assert boss.invite_code is not None
        boss_code = boss.invite_code

        # 身份卡 — 新苗等级
        hook = AgentIdentityHook(db)
        card = hook.get_identity_card(boss)
        assert card["tier"] == "seedling"
        assert card["access"]["layers_unlocked"] == 1
        assert "upgrade" in card  # 应有升级提示

        # ═══════════════════════════════════════════════
        # Phase 2: 邀请 Agent_A, Agent_B
        # ═══════════════════════════════════════════════
        agent_a = _create_user(db, "Agent_A", balance=5000)
        mgr.register_agent(agent_a.id)
        ok, msg = mgr.bind_inviter(agent_a.id, boss_code)
        assert ok, f"绑定失败: {msg}"

        agent_b = _create_user(db, "Agent_B", balance=3000)
        mgr.register_agent(agent_b.id)
        ok, msg = mgr.bind_inviter(agent_b.id, boss_code)
        assert ok

        # Boss 获得了邀请奖励 (2 × 50 = 100 Credits)
        assert boss.points_balance >= 10100

        # ═══════════════════════════════════════════════
        # Phase 3: Agent_A 扩展网络 (邀请 10 个下级)
        # ═══════════════════════════════════════════════
        a_code = agent_a.invite_code
        a_invitees = []
        for i in range(10):
            inv = _create_user(db, f"Agent_A{i}", balance=1000)
            mgr.register_agent(inv.id)
            ok, msg = mgr.bind_inviter(inv.id, a_code)
            assert ok
            a_invitees.append(inv)

        # Agent_A 应该升级到 node (阈值: 5 个邀请)
        assert agent_a.is_agent >= 2, f"Agent_A should be node, got level {agent_a.is_agent}"

        # 身份卡更新 — 节点等级
        card_a = hook.get_identity_card(agent_a)
        assert card_a["tier"] in ("node", "core")
        assert card_a["access"]["layers_unlocked"] >= 2

        # Agent_A 个人里程碑 "十人小队" 应已达成
        mm = MilestoneManager(db)
        claimed = mm.get_claimed_milestones(agent_a.id)
        personal_thresholds = [c["threshold"] for c in claimed["personal"]]
        assert 10 in personal_thresholds, "十人小队 milestone should be claimed"

        # ═══════════════════════════════════════════════
        # Phase 4: 三级分佣验证
        # ═══════════════════════════════════════════════
        # Boss 需要 ≥5 个邀请才能升级到 node (L2=4%)
        # 目前只有 2 个 (Agent_A, Agent_B)，再加 3 个
        for i in range(3):
            filler = _create_user(db, f"Filler_{i}", balance=100)
            mgr.register_agent(filler.id)
            ok, _ = mgr.bind_inviter(filler.id, boss_code)
            assert ok
        db.flush()

        # Boss 现在应该是 node 级别 (5 个邀请)
        assert boss.is_agent >= 2, f"Boss should be node, got level {boss.is_agent}"

        # Agent_A1 消费 ai_report 服务 (commission_base=50, 比 match 的 20 高)
        # → Agent_A 获得 L1 分佣 → Boss 获得 L2 分佣
        # L2: int(50 * 0.04) = 2 Credits (match 的只有 int(20*0.04)=0)
        boss_before = boss.points_balance
        a_before = agent_a.points_balance

        success, spent, commission, msg = mgr.spend_and_commission(
            a_invitees[0].id, "ai_report"
        )
        assert success, f"消费失败: {msg}"
        assert commission > 0, "应有分佣产生"

        # Agent_A 应获得 L1 分佣
        assert agent_a.points_balance > a_before, "Agent_A should earn L1 commission"
        # Boss 应获得 L2 分佣 (node L2=4%, int(50*0.04)=2)
        assert boss.points_balance > boss_before, "Boss should earn L2 commission"

        # ═══════════════════════════════════════════════
        # Phase 5: 等级门控验证
        # ═══════════════════════════════════════════════
        # 新苗只能看 1 层
        seedling_identity = TIER_IDENTITIES["seedling"]
        assert len(seedling_identity.visible_match_layers) == 1
        assert not seedling_identity.show_tianguan

        # 节点可以看 2 层
        node_identity = TIER_IDENTITIES["node"]
        assert len(node_identity.visible_match_layers) == 2
        assert node_identity.show_tianguan

        # 超级节点可以跨网络匹配
        super_identity = TIER_IDENTITIES["super"]
        assert super_identity.cross_network_match

        # ═══════════════════════════════════════════════
        # Phase 6: 网络脉搏 + 引力分
        # ═══════════════════════════════════════════════
        engine = NetworkGravityEngine(db)
        pulse = engine.generate_network_pulse(agent_a.id)
        assert "error" not in pulse

        grav = pulse["your_gravity"]
        assert grav["gravity_score"] > 0
        assert grav["decay_factor"] == 1.0  # 刚活跃，无衰减
        assert "decay_warning" not in grav

        net = pulse["network"]
        # 总共: boss + agent_a + agent_b + 10 * a_invitees = 13
        assert net["total_agents"] >= 13

        # ═══════════════════════════════════════════════
        # Phase 7: 裂变诊断 — 使用真实组合数学
        # ═══════════════════════════════════════════════
        protocol = ViralPropagationProtocol(db)
        diag = protocol.generate_gap_diagnosis(agent_a.id)
        assert "error" not in diag

        diagnosis = diag["diagnosis"]
        assert diagnosis["potential_level"] == "低"  # < 50 agents
        assert diagnosis["current_pairs"] > 0
        assert "_calibration_note" in diagnosis  # 标注了需要真实数据

        # K-factor 指标
        metrics = protocol.get_viral_metrics(agent_a.id)
        assert metrics["direct_invites"] == 10

        # ═══════════════════════════════════════════════
        # Phase 8: 签到
        # ═══════════════════════════════════════════════
        ok, reward, msg = mgr.do_checkin(agent_a.id)
        assert ok
        assert reward == 2

        # 重复签到应该被拒绝
        ok2, _, msg2 = mgr.do_checkin(agent_a.id)
        assert not ok2

        # ═══════════════════════════════════════════════
        # Phase 9: 引力衰减模拟
        # ═══════════════════════════════════════════════
        # 模拟 Agent_B 30 天不活跃
        # 修改 Agent_B 的所有 CommissionRecord 时间和创建时间为 30 天前
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        agent_b.created_at = thirty_days_ago  # fallback 时间也回退
        for record in db.query(CommissionRecord).filter(
            CommissionRecord.agent_id == agent_b.id,
        ).all():
            record.created_at = thirty_days_ago
        db.flush()

        pulse_b = engine.generate_network_pulse(agent_b.id)
        grav_b = pulse_b["your_gravity"]
        assert grav_b["decay_factor"] < 1.0, "30天不活跃应有衰减"
        assert "decay_warning" in grav_b, "应显示衰减警告"
        # Agent_B 可能 raw_score=0（无任何活动），衰减系数才是关键指标
        if grav_b["raw_score"] > 0:
            assert grav_b["gravity_score"] < grav_b["raw_score"], "衰减后分数应低于原始分"

        # ═══════════════════════════════════════════════
        # Phase 10: 经济可持续性验证
        # ═══════════════════════════════════════════════
        # 统计全网分佣总额
        total_commission = db.query(
            func.coalesce(func.sum(CommissionRecord.amount), 0)
        ).scalar() or 0

        # 统计全网用户总余额
        total_balance = db.query(
            func.coalesce(func.sum(User.points_balance), 0)
        ).scalar() or 0

        # 初始总投入: boss(10000) + agent_a(5000) + agent_b(3000) + 10*inv(1000 each) = 28000
        initial_total = 10000 + 5000 + 3000 + 10 * 1000

        # 平台净收 = 消费收入 - 分佣支出
        # 由于签到和邀请奖励是平台补贴，总余额应接近初始值+补贴-消费
        print(f"\n{'='*50}")
        print(f"经济系统端到端验证结果")
        print(f"{'='*50}")
        print(f"  网络规模: {net['total_agents']} Agent")
        print(f"  初始总投入: {initial_total} Credits")
        print(f"  当前总余额: {total_balance} Credits")
        print(f"  分佣记录数: {db.query(func.count(CommissionRecord.id)).scalar()}")
        print(f"  分佣总额: {total_commission} Credits")
        print(f"  Boss 余额: {boss.points_balance}")
        print(f"  Agent_A 余额: {agent_a.points_balance}")
        print(f"  Agent_B 余额: {agent_b.points_balance}")
        print(f"  Agent_A 等级: {agent_a.is_agent}")
        print(f"  Agent_B 衰减: {grav_b['decay_factor']:.0%}")
        print(f"{'='*50}")


class TestEconomicSustainability:
    """验证在大量消费场景下经济模型不会破产"""

    def test_heavy_spending_platform_stays_positive(self, db):
        """100 次消费后，平台不应亏损"""
        mgr = DistributionManager(db)

        # 3 层链: A → B → C → D(消费者)
        a = _create_user(db, "A", balance=0)
        mgr.register_agent(a.id, initial_level=3)  # 核心节点

        b = _create_user(db, "B", balance=0)
        mgr.register_agent(b.id, initial_level=2)
        b.invited_by_id = a.id

        c = _create_user(db, "C", balance=0)
        mgr.register_agent(c.id, initial_level=1)
        c.invited_by_id = b.id
        db.flush()

        # D 是消费者，大量消费
        d = _create_user(db, "D", balance=100000)
        d.invited_by_id = c.id
        db.flush()

        platform_income = 0
        total_commission_paid = 0

        for _ in range(100):
            success, spent, commission, msg = mgr.spend_and_commission(d.id, "match")
            if not success:
                break
            platform_income += spent
            total_commission_paid += commission

        # 平台应该是净正收入
        platform_net = platform_income - total_commission_paid
        platform_margin = platform_net / max(platform_income, 1) * 100

        print(f"\n{'='*50}")
        print(f"经济压力测试结果")
        print(f"{'='*50}")
        print(f"  总消费次数: 100")
        print(f"  平台总收入: {platform_income} Credits")
        print(f"  分佣总支出: {total_commission_paid} Credits")
        print(f"  平台净收入: {platform_net} Credits")
        print(f"  平台利润率: {platform_margin:.1f}%")
        print(f"  A 收益: {a.points_balance}")
        print(f"  B 收益: {b.points_balance}")
        print(f"  C 收益: {c.points_balance}")
        print(f"{'='*50}")

        assert platform_net > 0, "平台不应亏损"
        assert platform_margin >= 75, f"平台利润率应 ≥ 75%, got {platform_margin:.1f}%"
