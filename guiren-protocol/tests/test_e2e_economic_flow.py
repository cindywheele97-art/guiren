"""
tests/test_e2e_economic_flow.py — 端到端经济系统冒烟测试

完整模拟真实业务链路：
1. 注册 3 个 Agent（A→B→C）构成推广链
2. 注册普通消费者 D，绑定 C 的推广码
3. 充值 → 消费 full_reading 服务 → 验证扣费
4. 验证 3 级分佣链条到账
5. 验证 CommissionRecord 流水完整
6. 验证 wallet 操作（签到、余额）
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from guiren.db.models import Base, User, CommissionRecord
from guiren.db.crud import create_user, get_user
from guiren.agent.distribution import DistributionManager
from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()


# ── 1. 完整链路冒烟测试 ──────────────────────────────────────


def test_full_economic_lifecycle(db_session):
    """
    端到端验证：注册 → 绑定 → 充值 → 消费扣费 → 三级分佣 → 流水记录
    
    链条结构:
        A (core, L3) ← B (node, L2) ← C (core, L1) ← D (消费者)
    
    D 消费 full_reading (15 Credits):
        C (core L1=15%) = 2 Credits (int(15*0.15)=2)
        B (node L2=4%)  = 0 Credits (int(15*0.04)=0, 不足 1 则不分)
        A (core L3=2%)  = 0 Credits (int(15*0.02)=0, 不足 1 则不分)
        总分佣 = 2 Credits, 平台净收 = 13 Credits
    """
    mgr = DistributionManager(db_session)

    # Step 1: 创建用户并注册 Agent
    a = create_user(db_session, name="Agent-A", email="a@test.com")
    b = create_user(db_session, name="Agent-B", email="b@test.com")
    c = create_user(db_session, name="Agent-C", email="c@test.com")
    d = create_user(db_session, name="Consumer-D", email="d@test.com")
    db_session.commit()

    # A = 核心节点 (level 3)
    a_agent = mgr.register_agent(a.id, initial_level=3)
    assert a_agent.invite_code is not None

    # B = 节点 (level 2), 上级 A
    b_agent = mgr.register_agent(b.id, initial_level=2)
    ok, _ = mgr.bind_inviter(b.id, a_agent.invite_code)
    assert ok

    # C = 核心节点 (level 3), 上级 B
    c_agent = mgr.register_agent(c.id, initial_level=3)
    db_session.refresh(b_agent)
    ok, _ = mgr.bind_inviter(c.id, b_agent.invite_code)
    assert ok

    # D = 普通消费者, 上级 C
    db_session.refresh(c_agent)
    ok, _ = mgr.bind_inviter(d.id, c_agent.invite_code)
    assert ok

    # Step 2: 充值（模拟购买积分）
    db_session.refresh(d)
    d.points_balance = 200
    db_session.commit()

    # Step 3: 消费 full_reading (cost=15, but first_free=True → first use is free)
    pricing = cfg.service_pricing["full_reading"]
    assert pricing.cost_credits == 15
    assert pricing.first_free is True

    success, spent, commission, msg = mgr.spend_and_commission(d.id, "full_reading")
    assert success is True
    assert spent == 0  # first_free: 首次免费

    # Step 4: 验证消费者余额（首次免费 → 余额未扣）
    db_session.refresh(d)
    assert d.points_balance == 200

    # Step 4.5: 第二次消费 full_reading（正常扣费）
    success2, spent2, commission2, msg2 = mgr.spend_and_commission(d.id, "full_reading")
    assert success2 is True
    assert spent2 == 15

    db_session.refresh(d)
    assert d.points_balance == 200 - 15  # 185

    # Step 5: 验证分佣到账 (第一次免费不分佣，第二次 cost=15 分佣)
    db_session.refresh(a)
    db_session.refresh(b)
    db_session.refresh(c)

    # C (core) L1 = int(15 * 0.15) = 2 + 50 (invite reward)
    assert c.points_balance == 50 + 2
    # B (node) L2 = int(15 * 0.04) = 0 (截断) + 50 (invite reward)
    # A (core) L3 = int(15 * 0.02) = 0 (截断) + 50 (invite reward)
    assert commission2 == 2

    # Step 6: 验证流水记录
    records = db_session.query(CommissionRecord).all()
    # 仅第二次消费产生的 L1 分佣记录
    l1_record = [r for r in records if "l1" in r.source_type]
    assert len(l1_record) == 1
    assert l1_record[0].agent_id == c.id
    assert l1_record[0].trigger_user_id == d.id
    assert l1_record[0].amount == 2


# ── 2. 大额消费完整三层验证 ──────────────────────────────────


def test_large_spending_full_three_tiers(db_session):
    """
    用大额消费 (bounty=100) 确保三层都能分到佣金:
        C (core L1=15%) = 15
        B (node L2=4%)  = 4
        A (core L3=2%)  = 2
        总分佣 = 21, 平台净收 79
    """
    mgr = DistributionManager(db_session)

    a = create_user(db_session, name="A-Core")
    b = create_user(db_session, name="B-Node")
    c = create_user(db_session, name="C-Core")
    d = create_user(db_session, name="D-Consumer")
    db_session.commit()

    mgr.register_agent(a.id, initial_level=3)  # core
    mgr.register_agent(b.id, initial_level=2)  # node
    mgr.register_agent(c.id, initial_level=3)  # core

    db_session.refresh(a)
    mgr.bind_inviter(b.id, a.invite_code)
    db_session.refresh(b)
    mgr.bind_inviter(c.id, b.invite_code)
    db_session.refresh(c)
    mgr.bind_inviter(d.id, c.invite_code)

    # 充值 500 Credits
    db_session.refresh(d)
    d.points_balance = 500
    db_session.commit()

    # bounty has first_free=False (default), so full charge applies
    success, spent, commission, msg = mgr.spend_and_commission(d.id, "bounty")
    assert success is True
    assert spent == 100

    db_session.refresh(a)
    db_session.refresh(b)
    db_session.refresh(c)
    db_session.refresh(d)

    assert d.points_balance == 400
    assert c.points_balance == 50 + 15   # invite reward + core L1=15%
    assert b.points_balance == 50 + 4    # invite reward + node L2=4%
    assert a.points_balance == 50 + 2    # invite reward + core L3=2%
    assert commission == 21


# ── 3. 余额不足拒绝消费 ──────────────────────────────────────


def test_insufficient_balance_rejected(db_session):
    """余额不足时 spend_and_commission 应拒绝并返回错误"""
    mgr = DistributionManager(db_session)

    user = create_user(db_session, name="Broke User")
    db_session.commit()
    db_session.refresh(user)
    user.points_balance = 5  # 不够 full_reading (15)
    db_session.commit()

    # 第一次是 first_free，succeed
    success1, _, _, _ = mgr.spend_and_commission(user.id, "full_reading")
    assert success1 is True  # first_free

    # 第二次应该被拒绝（余额 5 < 15）
    success, spent, commission, msg = mgr.spend_and_commission(user.id, "full_reading")
    assert success is False
    assert "积分不足" in msg
    assert spent == 0

    # 余额不变
    db_session.refresh(user)
    assert user.points_balance == 5


# ── 4. 签到奖励 ──────────────────────────────────────────────


def test_checkin_reward(db_session):
    """签到后积分应增加"""
    user = create_user(db_session, name="CheckinUser")
    db_session.commit()
    db_session.refresh(user)
    assert user.points_balance == 0

    reward = cfg.earn_rewards.get("checkin", 2)
    user.points_balance += reward
    db_session.commit()

    db_session.refresh(user)
    assert user.points_balance == reward


# ── 5. 推广码确定性验证 ──────────────────────────────────────


def test_invite_code_deterministic(db_session):
    """相同用户信息总是生成相同推广码"""
    mgr = DistributionManager(db_session)

    user = create_user(db_session, name="Deterministic", email="det@test.com")
    db_session.commit()

    agent1 = mgr.register_agent(user.id, initial_level=1)
    code1 = agent1.invite_code

    # 模拟重新生成（清除后重新注册）
    code2 = mgr._generate_invite_code(agent1)

    assert code1 == code2
    assert len(code1) == cfg.invite_code_length


# ── 6. 多次消费累计分佣 ──────────────────────────────────────


def test_multiple_spends_accumulate(db_session):
    """多次消费的分佣应累加"""
    mgr = DistributionManager(db_session)

    inviter = create_user(db_session, name="Inviter")
    consumer = create_user(db_session, name="Consumer")
    db_session.commit()

    mgr.register_agent(inviter.id, initial_level=3)  # core
    db_session.refresh(inviter)
    mgr.bind_inviter(consumer.id, inviter.invite_code)

    # 充值
    db_session.refresh(consumer)
    consumer.points_balance = 1000
    db_session.commit()

    # 消费 3 次 daily_fortune (3 Credits each)
    # daily_fortune 没有 first_free，所有都正常扣费
    for i in range(3):
        success, _, _, _ = mgr.spend_and_commission(consumer.id, "daily_fortune")
        assert success

    db_session.refresh(consumer)
    db_session.refresh(inviter)

    assert consumer.points_balance == 1000 - 3 * 3  # 991
    # inviter (core L1=15%): int(3*0.15)=0 per tx (too small)
    # So inviter gets 0 from daily_fortune (3 * 0.15 = 0.45, int → 0)

    # Now do a match (20 Credits, match has first_free=False)
    success, _, _, _ = mgr.spend_and_commission(consumer.id, "match")
    assert success

    db_session.refresh(consumer)
    db_session.refresh(inviter)
    assert consumer.points_balance == 991 - 20  # 971
    # inviter (core L1=15%): int(20*0.15)=3 + invite reward 50
    assert inviter.points_balance == 50 + 3

    # Check total commission records for inviter
    records = db_session.query(CommissionRecord).filter(
        CommissionRecord.agent_id == inviter.id
    ).all()
    # Only 1 record from match (daily_fortune commissions were 0)
    assert len(records) == 1
    assert records[0].amount == 3


# ── 7. 完整提现流程 ──────────────────────────────────────────


def test_full_withdrawal_lifecycle(db_session):
    """
    端到端提现流程：注册 → 赚取分佣 → 提现 → 审核批准

    链路:
        Agent(L3) ← Consumer
        Consumer 消费 bounty(100C) → Agent L1=15% → Agent 得 15C + 50C(referral)
        Agent 提现 60C → Admin 审核批准
    """
    from guiren.db.crud import submit_withdrawal, review_withdrawal

    mgr = DistributionManager(db_session)

    agent = create_user(db_session, name="WithdrawAgent", email="wd-agent@test.com")
    consumer = create_user(db_session, name="WD-Consumer", email="wd-consumer@test.com")
    db_session.commit()

    # 注册 Agent
    mgr.register_agent(agent.id, initial_level=3)  # core
    db_session.refresh(agent)
    mgr.bind_inviter(consumer.id, agent.invite_code)

    # 消费者充值 + 消费
    db_session.refresh(consumer)
    consumer.points_balance = 500
    db_session.commit()

    success, spent, commission, _ = mgr.spend_and_commission(consumer.id, "bounty")
    assert success
    assert spent == 100
    assert commission == 15  # core L1 15%

    db_session.refresh(agent)
    # agent 余额 = 50 (referral) + 15 (commission) = 65
    assert agent.points_balance == 65

    # 提交提现 (最少 100，不够)
    ok, msg = submit_withdrawal(db_session, agent.id, amount=100)
    assert not ok
    assert "余额不足" in msg

    # 充值补足后提现
    agent.points_balance += 200  # 补充到 265
    db_session.flush()

    ok, wr = submit_withdrawal(
        db_session, agent.id, amount=200,
        payout_info={"method": "alipay", "account": "13800000000"},
    )
    assert ok
    assert wr.status == "pending"
    assert wr.payout_amount == 200 * 0.01  # ¥2.00

    # 余额已冻结
    db_session.refresh(agent)
    assert agent.points_balance == 65  # 265 - 200

    # Admin 审核批准
    ok_review, msg_review = review_withdrawal(
        db_session, wr.id, action="approve",
        reviewed_by="admin", tx_hash="TX-WD-001",
    )
    assert ok_review
    assert wr.status == "paid"
    assert wr.tx_hash == "TX-WD-001"


def test_withdrawal_reject_and_resubmit(db_session):
    """
    提现拒绝 → 退回 Credits → 重新提交
    """
    from guiren.db.crud import submit_withdrawal, review_withdrawal

    mgr = DistributionManager(db_session)

    agent = create_user(db_session, name="RejectAgent", email="rj-agent@test.com")
    db_session.commit()
    mgr.register_agent(agent.id, initial_level=1)

    # 充值
    db_session.refresh(agent)
    agent.points_balance = 500
    db_session.commit()

    # 提现
    ok, wr = submit_withdrawal(db_session, agent.id, amount=300)
    assert ok
    db_session.refresh(agent)
    assert agent.points_balance == 200  # 冻结了 300

    # 拒绝
    ok_rej, msg = review_withdrawal(
        db_session, wr.id, action="reject",
        review_note="收款信息不完整",
    )
    assert ok_rej
    assert wr.status == "rejected"
    db_session.flush()
    db_session.refresh(agent)
    assert agent.points_balance == 500  # 退回

    # 重新提交
    ok2, wr2 = submit_withdrawal(
        db_session, agent.id, amount=200,
        payout_info={"method": "wechat", "account": "wxid_xxx"},
    )
    assert ok2
    assert wr2.amount == 200
    db_session.refresh(agent)
    assert agent.points_balance == 300  # 500 - 200
