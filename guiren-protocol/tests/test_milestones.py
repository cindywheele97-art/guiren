"""
测试里程碑奖励发放与防重领机制
"""
import pytest
from guiren.db.models import Base, User, CommissionRecord
from guiren.agent.milestones import MilestoneManager
from guiren.agent.distribution import DistributionManager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _create_agent(db, name, level=1, balance=1000):
    """创建一个 Agent 用户"""
    from datetime import datetime
    user = User(name=name, is_agent=level, points_balance=balance, created_at=datetime.utcnow())
    db.add(user)
    db.flush()
    return user


def _create_many_agents(db, count, inviter=None):
    """批量创建 Agent 并绑定到 inviter"""
    agents = []
    for i in range(count):
        a = _create_agent(db, f"agent_{i}")
        if inviter:
            a.invited_by_id = inviter.id
        agents.append(a)
    db.flush()
    return agents


class TestNetworkMilestones:
    """全网里程碑测试"""

    def test_no_milestone_when_not_enough_agents(self, db):
        """Agent 数量不够时不发放"""
        agent = _create_agent(db, "leader")
        _create_many_agents(db, 5)  # 只有 6 个 Agent，不到 100

        mm = MilestoneManager(db)
        result = mm.check_and_grant_network_milestones(agent.id)
        assert result == []
        assert agent.points_balance == 1000  # 余额不变

    def test_milestone_granted_at_threshold(self, db):
        """达到 100 人阈值时发放"""
        agent = _create_agent(db, "leader")
        _create_many_agents(db, 99)  # 总共 100 个 Agent

        mm = MilestoneManager(db)
        result = mm.check_and_grant_network_milestones(agent.id)

        assert len(result) == 1
        assert result[0]["threshold"] == 100
        assert result[0]["reward"] == 20
        assert result[0]["title"] == "百人共振"
        assert agent.points_balance == 1020  # +20

    def test_anti_duplicate_claim(self, db):
        """防重领：同一里程碑不会发放两次"""
        agent = _create_agent(db, "leader")
        _create_many_agents(db, 99)

        mm = MilestoneManager(db)

        # 第一次领取
        result1 = mm.check_and_grant_network_milestones(agent.id)
        assert len(result1) == 1
        assert agent.points_balance == 1020

        # 第二次调用 — 不应重复发放
        result2 = mm.check_and_grant_network_milestones(agent.id)
        assert len(result2) == 0
        assert agent.points_balance == 1020  # 没变

    def test_multiple_milestones_at_once(self, db):
        """同时达成多个里程碑"""
        agent = _create_agent(db, "leader")
        _create_many_agents(db, 499)  # 总共 500 个 Agent

        mm = MilestoneManager(db)
        result = mm.check_and_grant_network_milestones(agent.id)

        # 应该同时领到 100 人 (+20) 和 500 人 (+50)
        assert len(result) == 2
        thresholds = [m["threshold"] for m in result]
        assert 100 in thresholds
        assert 500 in thresholds
        assert agent.points_balance == 1070  # +20 +50


class TestPersonalMilestones:
    """个人网络里程碑测试"""

    def test_personal_milestone_granted(self, db):
        """直推 10 人达到 '十人小队' 里程碑"""
        leader = _create_agent(db, "leader")
        _create_many_agents(db, 10, inviter=leader)

        mm = MilestoneManager(db)
        result = mm.check_and_grant_personal_milestones(leader.id)

        assert len(result) == 1
        assert result[0]["threshold"] == 10
        assert result[0]["reward"] == 20
        assert leader.points_balance == 1020

    def test_personal_anti_duplicate(self, db):
        """个人里程碑防重领"""
        leader = _create_agent(db, "leader")
        _create_many_agents(db, 10, inviter=leader)

        mm = MilestoneManager(db)
        mm.check_and_grant_personal_milestones(leader.id)
        assert leader.points_balance == 1020

        # 再次调用不重复
        result2 = mm.check_and_grant_personal_milestones(leader.id)
        assert len(result2) == 0
        assert leader.points_balance == 1020


class TestCheckAllMilestones:
    """综合里程碑检查"""

    def test_check_all_returns_both_types(self, db):
        """check_all_milestones 同时检查全网和个人"""
        leader = _create_agent(db, "leader")
        invitees = _create_many_agents(db, 99, inviter=leader)  # 100 Agent 总 + leader 直推 99

        mm = MilestoneManager(db)
        result = mm.check_all_milestones(leader.id)

        assert result["any_granted"] is True
        # 全网 100 人达标
        assert len(result["network_milestones_granted"]) == 1
        # 个人 10 人 + 50 人达标（leader 有 99 个直推）
        assert len(result["personal_milestones_granted"]) == 2
        assert result["total_reward"] > 0

    def test_get_claimed_milestones(self, db):
        """查询已领取的里程碑记录"""
        leader = _create_agent(db, "leader")
        _create_many_agents(db, 99, inviter=leader)

        mm = MilestoneManager(db)
        mm.check_all_milestones(leader.id)
        db.commit()

        claimed = mm.get_claimed_milestones(leader.id)
        assert len(claimed["network"]) == 1
        assert claimed["network"][0]["threshold"] == 100
        assert len(claimed["personal"]) >= 1


class TestMilestoneInBindInviter:
    """测试里程碑与 bind_inviter 的集成"""

    def test_milestone_triggered_on_bind(self, db):
        """绑定第 10 个下级时触发个人里程碑"""
        mgr = DistributionManager(db)

        # 创建邀请人
        leader = _create_agent(db, "leader")
        leader.invite_code = "LEADER"
        db.flush()

        # 绑定 9 个下级（不触发里程碑）
        for i in range(9):
            invitee = _create_agent(db, f"inv_{i}", balance=0)
            mgr.bind_inviter(invitee.id, "LEADER")

        initial_balance = leader.points_balance

        # 绑定第 10 个 — 应触发 "十人小队" 里程碑
        tenth = _create_agent(db, "tenth", balance=0)
        ok, msg = mgr.bind_inviter(tenth.id, "LEADER")

        assert ok is True
        # 消息中应该提到里程碑
        assert "里程碑" in msg or leader.points_balance > initial_balance + 50
