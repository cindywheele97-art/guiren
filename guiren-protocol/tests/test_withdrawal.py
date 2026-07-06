"""
test_withdrawal.py — 提现系统测试

覆盖:
1. 正常提现流程 (submit → approve)
2. 余额不足拒绝
3. 低于最低门槛拒绝
4. 重复提现拒绝
5. 审核拒绝退回 Credits
6. 提现列表查询
"""

import pytest
from guiren.db.models import Base, User, WithdrawalRequest
from guiren.db.crud import (
    create_user,
    get_user,
    submit_withdrawal,
    list_withdrawals,
    review_withdrawal,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _make_user(db, name="tester", balance=500) -> User:
    user = create_user(db, name=name, email=f"{name}@test.local")
    user.points_balance = balance
    db.flush()
    return user


class TestSubmitWithdrawal:
    """提现申请测试"""

    def test_submit_ok(self, db):
        """正常提现"""
        user = _make_user(db, balance=500)
        ok, result = submit_withdrawal(db, user.id, amount=200)
        assert ok
        assert result.amount == 200
        assert result.status == "pending"
        assert result.payout_amount == 200 * 0.01  # ¥2.00
        # Credits 已冻结
        assert user.points_balance == 300

    def test_insufficient_balance(self, db):
        """余额不足"""
        user = _make_user(db, balance=50)
        ok, msg = submit_withdrawal(db, user.id, amount=200)
        assert not ok
        assert "余额不足" in msg

    def test_below_minimum(self, db):
        """低于最低门槛"""
        user = _make_user(db, balance=500)
        ok, msg = submit_withdrawal(db, user.id, amount=50)
        assert not ok
        assert "最低提现" in msg

    def test_duplicate_pending(self, db):
        """重复提交（已有 pending）"""
        user = _make_user(db, balance=500)
        ok1, _ = submit_withdrawal(db, user.id, amount=100)
        assert ok1
        ok2, msg = submit_withdrawal(db, user.id, amount=100)
        assert not ok2
        assert "待审核" in msg

    def test_with_payout_info(self, db):
        """带收款信息的提现"""
        user = _make_user(db, balance=500)
        ok, result = submit_withdrawal(
            db, user.id, amount=200,
            payout_info={"method": "alipay", "account": "13800000000"},
        )
        assert ok
        assert result.payout_info["method"] == "alipay"


class TestReviewWithdrawal:
    """审核提现测试"""

    def test_approve(self, db):
        """批准提现"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)
        assert ok

        ok2, msg = review_withdrawal(
            db, wr.id, action="approve", reviewed_by="admin"
        )
        assert ok2
        assert "已批准" in msg
        assert wr.status == "approved"

    def test_approve_with_txhash(self, db):
        """批准并标记已打款"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)

        ok2, msg = review_withdrawal(
            db, wr.id, action="approve", tx_hash="TX-12345"
        )
        assert ok2
        assert wr.status == "paid"
        assert wr.tx_hash == "TX-12345"

    def test_reject_refund(self, db):
        """拒绝并退回 Credits"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)
        assert user.points_balance == 300  # 冻结后

        ok2, msg = review_withdrawal(
            db, wr.id, action="reject", review_note="信息有误"
        )
        assert ok2
        assert "已拒绝" in msg
        assert "退回" in msg
        assert wr.status == "rejected"
        assert user.points_balance == 500  # 退回

    def test_cannot_review_twice(self, db):
        """已审核不能再审核"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)
        review_withdrawal(db, wr.id, action="approve")

        ok2, msg = review_withdrawal(db, wr.id, action="reject")
        assert not ok2
        assert "不可审核" in msg

    def test_review_nonexistent(self, db):
        """审核不存在的提现记录"""
        ok, msg = review_withdrawal(db, 99999, action="approve")
        assert not ok
        assert "不存在" in msg


class TestListWithdrawals:
    """提现列表查询"""

    def test_list_by_user(self, db):
        """按用户查询"""
        user = _make_user(db, "u1", balance=500)
        submit_withdrawal(db, user.id, amount=200)
        records = list_withdrawals(db, user_id=user.id)
        assert len(records) == 1

    def test_list_by_status(self, db):
        """按状态查询"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)
        review_withdrawal(db, wr.id, action="approve")

        pending = list_withdrawals(db, user_id=user.id, status="pending")
        assert len(pending) == 0
        approved = list_withdrawals(db, user_id=user.id, status="approved")
        assert len(approved) == 1

    def test_list_all_pending(self, db):
        """管理员查所有 pending"""
        u1 = _make_user(db, "u1", balance=500)
        u2 = _make_user(db, "u2", balance=500)
        submit_withdrawal(db, u1.id, amount=100)
        submit_withdrawal(db, u2.id, amount=200)
        records = list_withdrawals(db, status="pending")
        assert len(records) == 2


class TestWithdrawalAfterReject:
    """拒绝后可以重新申请"""

    def test_resubmit_after_reject(self, db):
        """拒绝后可以重新提交"""
        user = _make_user(db, balance=500)
        ok, wr = submit_withdrawal(db, user.id, amount=200)
        review_withdrawal(db, wr.id, action="reject")

        # 应该可以重新提交
        ok2, wr2 = submit_withdrawal(db, user.id, amount=150)
        assert ok2
        assert wr2.amount == 150
