"""
guiren.db.crud — 数据库 CRUD 操作

所有操作接收 session 参数，不自行管理事务。
"""

from typing import Optional

from sqlalchemy.orm import Session

from guiren.db.models import User, SavedProfile, Report


# ── User CRUD ─────────────────────────────────────────

def create_user(session: Session, name: str = "访客", email: Optional[str] = None) -> User:
    """创建用户"""
    user = User(name=name, email=email)
    session.add(user)
    session.flush()  # 获取 id
    return user


def get_user(session: Session, user_id: int) -> Optional[User]:
    """获取用户"""
    return session.get(User, user_id)


def get_user_by_email(session: Session, email: str) -> Optional[User]:
    """通过邮箱获取用户"""
    return session.query(User).filter(User.email == email).first()


def get_user_by_invite_code(session: Session, invite_code: str) -> Optional[User]:
    """通过邀请码获取用户（推广人）"""
    return session.query(User).filter(User.invite_code == invite_code).first()


def get_or_create_user(session: Session, name: str = "访客", email: Optional[str] = None) -> User:
    """获取或创建用户 (按 email 去重)"""
    if email:
        existing = get_user_by_email(session, email)
        if existing:
            return existing
    return create_user(session, name=name, email=email)


def get_invitees(session: Session, user_id: int) -> list[User]:
    """获取此用户直接邀请的所有人"""
    return session.query(User).filter(User.invited_by_id == user_id).all()


# ── Commission CRUD ───────────────────────────────────

def create_commission_record(
    session: Session,
    agent_id: int,
    trigger_user_id: int,
    amount: int,
    source_type: str,
    tx_hash: Optional[str] = None,
):
    """记录一笔分润流水"""
    from guiren.db.models import CommissionRecord
    record = CommissionRecord(
        agent_id=agent_id,
        trigger_user_id=trigger_user_id,
        amount=amount,
        source_type=source_type,
        tx_hash=tx_hash,
    )
    session.add(record)
    session.flush()
    return record


# ── SavedProfile CRUD ─────────────────────────────────

def save_profile(
    session: Session,
    user_id: int,
    label: str,
    birth_data_json: dict,
    profile_json: Optional[dict] = None,
    summary: Optional[str] = None,
) -> SavedProfile:
    """保存画像"""
    profile = SavedProfile(
        user_id=user_id,
        label=label,
        birth_data_json=birth_data_json,
        profile_json=profile_json,
        summary=summary,
    )
    session.add(profile)
    session.flush()
    return profile


def get_profiles_by_user(session: Session, user_id: int) -> list[SavedProfile]:
    """获取用户所有画像"""
    return (
        session.query(SavedProfile)
        .filter(SavedProfile.user_id == user_id)
        .order_by(SavedProfile.created_at.desc())
        .all()
    )


def get_profile(session: Session, profile_id: int) -> Optional[SavedProfile]:
    """获取单个画像"""
    return session.get(SavedProfile, profile_id)


def delete_profile(session: Session, profile_id: int) -> bool:
    """删除画像"""
    profile = session.get(SavedProfile, profile_id)
    if profile:
        session.delete(profile)
        return True
    return False


# ── Report CRUD ───────────────────────────────────────

def save_report(
    session: Session,
    user_id: int,
    report_type: str,
    title: str,
    input_json: Optional[dict] = None,
    engine_result_json: Optional[dict] = None,
    report_markdown: Optional[str] = None,
    llm_provider: Optional[str] = None,
    llm_model: Optional[str] = None,
) -> Report:
    """保存报告"""
    report = Report(
        user_id=user_id,
        report_type=report_type,
        title=title,
        input_json=input_json,
        engine_result_json=engine_result_json,
        report_markdown=report_markdown,
        llm_provider=llm_provider,
        llm_model=llm_model,
    )
    session.add(report)
    session.flush()
    return report


def get_reports_by_user(
    session: Session, user_id: int, report_type: Optional[str] = None
) -> list[Report]:
    """获取用户报告列表"""
    query = session.query(Report).filter(Report.user_id == user_id)
    if report_type:
        query = query.filter(Report.report_type == report_type)
    return query.order_by(Report.created_at.desc()).all()


def get_report(session: Session, report_id: int) -> Optional[Report]:
    """获取单个报告"""
    return session.get(Report, report_id)


# ── Withdrawal CRUD ───────────────────────────────────

def submit_withdrawal(
    session: Session,
    user_id: int,
    amount: int,
    payout_info: Optional[dict] = None,
    exchange_rate: float = 0.01,
) -> tuple[bool, "WithdrawalRequest | str"]:
    """
    提交提现申请

    1. 校验余额是否足够
    2. 冻结对应 Credits（立即扣除余额）
    3. 创建 pending 状态的提现单

    Returns:
        (True, WithdrawalRequest) 或 (False, error_message)
    """
    from guiren.db.models import WithdrawalRequest

    MIN_WITHDRAWAL = 100  # 最低提现门槛

    if amount < MIN_WITHDRAWAL:
        return False, f"最低提现 {MIN_WITHDRAWAL} Credits"

    # Row-level lock to prevent concurrent withdrawal race
    user = (
        session.query(User)
        .filter(User.id == user_id)
        .with_for_update()
        .first()
    )
    if not user:
        return False, "用户不存在"

    if user.points_balance < amount:
        return False, f"余额不足: 当前 {user.points_balance} Credits, 需要 {amount}"

    # 检查是否有 pending 的提现单
    pending = (
        session.query(WithdrawalRequest)
        .filter(
            WithdrawalRequest.user_id == user_id,
            WithdrawalRequest.status == "pending",
        )
        .first()
    )
    if pending:
        return False, f"已有待审核的提现申请 (#{pending.id}), 请等待处理"

    # 冻结 Credits
    user.points_balance -= amount

    # 创建提现单
    wr = WithdrawalRequest(
        user_id=user_id,
        amount=amount,
        status="pending",
        exchange_rate=exchange_rate,
        payout_amount=amount * exchange_rate,
        payout_info=payout_info,
    )
    session.add(wr)
    session.flush()
    return True, wr


def list_withdrawals(
    session: Session,
    user_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> list:
    """获取提现记录列表"""
    from guiren.db.models import WithdrawalRequest
    query = session.query(WithdrawalRequest)
    if user_id:
        query = query.filter(WithdrawalRequest.user_id == user_id)
    if status:
        query = query.filter(WithdrawalRequest.status == status)
    return query.order_by(WithdrawalRequest.created_at.desc()).limit(limit).all()


def get_withdrawal(session: Session, withdrawal_id: int):
    """获取单个提现记录"""
    from guiren.db.models import WithdrawalRequest
    return session.get(WithdrawalRequest, withdrawal_id)


def review_withdrawal(
    session: Session,
    withdrawal_id: int,
    action: str,  # "approve" / "reject"
    review_note: Optional[str] = None,
    reviewed_by: Optional[str] = None,
    tx_hash: Optional[str] = None,
) -> tuple[bool, str]:
    """
    审核提现申请

    approve → 设为 approved (如提供 tx_hash 则直接设为 paid)
    reject  → 退回 Credits 给用户，设为 rejected
    """
    from guiren.db.models import WithdrawalRequest

    wr = session.get(WithdrawalRequest, withdrawal_id)
    if not wr:
        return False, "提现记录不存在"

    if wr.status != "pending":
        return False, f"当前状态 '{wr.status}' 不可审核"

    if action == "approve":
        wr.status = "paid" if tx_hash else "approved"
        wr.review_note = review_note
        wr.reviewed_by = reviewed_by
        wr.tx_hash = tx_hash
        return True, f"提现 #{wr.id} 已批准 (¥{wr.payout_amount:.2f})"

    elif action == "reject":
        # 退回冻结的 Credits
        user = get_user(session, wr.user_id)
        if user:
            user.points_balance += wr.amount
        wr.status = "rejected"
        wr.review_note = review_note
        wr.reviewed_by = reviewed_by
        return True, f"提现 #{wr.id} 已拒绝, {wr.amount} Credits 已退回"

    else:
        return False, f"无效操作: {action}"
