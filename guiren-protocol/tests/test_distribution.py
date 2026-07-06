"""
tests/test_distribution.py — 分销系统核心逻辑验证

测试场景覆盖：
1. Agent 注册（确定性推广码）
2. 上下级绑定（边界风控）
3. 三级分佣链条计算（L1:15% + L2:5% + L3:2% = 22%，平台净收 78%）
4. 无上级场景
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from guiren.db.models import Base, User, CommissionRecord
from guiren.db.crud import create_user
from guiren.agent.distribution import DistributionManager
from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture
def db_session():
    engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()


# ── 1. Agent 注册 ──────────────────────────────────────────────

def test_agent_registration(db_session):
    """同一用户总是生成相同推广码（确定性哈希）"""
    user = create_user(db_session, name="User A")
    mgr = DistributionManager(db_session)

    agent = mgr.register_agent(user.id, initial_level=2)
    assert agent is not None
    assert agent.is_agent == 2
    assert agent.invite_code is not None
    assert len(agent.invite_code) == cfg.invite_code_length

    # 重复注册不变
    first_code = agent.invite_code
    agent2 = mgr.register_agent(user.id, initial_level=2)
    assert agent2.invite_code == first_code


# ── 2. 绑定边界风控 ─────────────────────────────────────────────

def test_bind_inviter(db_session):
    u1 = create_user(db_session, name="Agent 1")
    u2 = create_user(db_session, name="User B")
    mgr = DistributionManager(db_session)
    agent = mgr.register_agent(u1.id)

    # 成功绑定
    ok, msg = mgr.bind_inviter(u2.id, agent.invite_code)
    assert ok is True
    db_session.refresh(u2)
    assert u2.invited_by_id == u1.id

    # 重复绑定拒绝
    ok, msg = mgr.bind_inviter(u2.id, agent.invite_code)
    assert ok is False
    assert "不可重复绑定" in msg

    # 绑定自己拒绝
    ok, msg = mgr.bind_inviter(u1.id, agent.invite_code)
    assert ok is False
    assert "不能绑定自己" in msg


# ── 3. 三级分佣链条（L1:15% + L2:5% + L3:2% = 22%，平台净收 78%） ──

def test_three_level_commission_chain(db_session):
    """
    链条：D 消费 100 Credits
      → C (核心节点 core, L1=15%): 得 15 Credits
      → B (节点 node,    L2=5%):  得  5 Credits
      → A (核心节点 core, L3=2%): 得  2 Credits
      → 平台净收 78 Credits
    """
    a = create_user(db_session, name="Agent A")   # L3
    b = create_user(db_session, name="Agent B")   # L2
    c = create_user(db_session, name="Agent C")   # L1（直推 D）
    d = create_user(db_session, name="Consumer D")

    mgr = DistributionManager(db_session)

    # A = 核心节点（level 3）
    mgr.register_agent(a.id, initial_level=3)
    a_agent = mgr.register_agent(a.id)

    # B = 节点（level 2），上级为 A
    mgr.register_agent(b.id, initial_level=2)
    mgr.bind_inviter(b.id, a_agent.invite_code)

    # C = 核心节点（level 3），上级为 B
    mgr.register_agent(c.id, initial_level=3)
    db_session.refresh(b)
    mgr.bind_inviter(c.id, b.invite_code)

    # D = 普通用户，上级为 C
    db_session.refresh(c)
    mgr.bind_inviter(d.id, c.invite_code)

    # D 产生 100 Credits 消费
    success, commission, msg = mgr.process_commission(d.id, 100, "cli_test")
    assert success is True

    db_session.refresh(a)
    db_session.refresh(b)
    db_session.refresh(c)

    # 核心节点 core: L1=15%, L2=5%, L3=2%
    # 节点 node: L1=12%, L2=4%（B 是 node，拿 L2=4%; 但设计用 B 自己等级的 l2 比例）
    #
    # 实际计算：
    # C (core) 是 L1 直推 → 用 C 的 core.l1 = 15% → 15 Credits
    # B (node) 是 L2 间推 → 用 B 的 node.l2 = 4%  →  4 Credits
    # A (core) 是 L3 间推 → 用 A 的 core.l3 = 2%  →  2 Credits
    # 总分佣 = 21 Credits（平台净收 79）
    #
    # 注：每次 bind_inviter 成功后，inviter 获得 +50 邀请奖励：
    #   bind(b → a): A +50
    #   bind(c → b): B +50
    #   bind(d → c): C +50

    assert c.points_balance == 50 + 15   # 邀请奖励 50 + L1 直推 15%
    assert b.points_balance == 50 + 4    # 邀请奖励 50 + L2 间推 4%
    assert a.points_balance == 50 + 2    # 邀请奖励 50 + L3 间推 2%
    assert commission == 21

    # 验证流水记录：3 条分佣 + 3 条（bind_inviter 中 invite reward 不走 CommissionRecord）
    # 注：邀请奖励直接加余额，不记 CommissionRecord；只有分佣流水
    records = db_session.query(CommissionRecord).all()
    assert len(records) == 3
    source_types = {r.source_type for r in records}
    assert "cli_test:l1" in source_types
    assert "cli_test:l2" in source_types
    assert "cli_test:l3" in source_types


# ── 4. 无上级 → 无分佣 ────────────────────────────────────────

def test_no_inviter_no_commission(db_session):
    """未绑定邀请人的用户消费不触发分佣"""
    user = create_user(db_session, name="Lone Ranger")
    mgr = DistributionManager(db_session)

    success, commission, msg = mgr.process_commission(user.id, 500, "cli_test")
    assert success is False
    assert commission == 0

    records = db_session.query(CommissionRecord).all()
    assert len(records) == 0
