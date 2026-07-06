"""
guiren.db.models — SQLAlchemy ORM 模型

核心表:
- User: 用户账户
- SavedProfile: 保存的命理画像
- Report: 生成的报告记录
- CommissionRecord: 佣金分润流水
- WithdrawalRequest: 提现/兑换请求
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    """用户账户"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    name = Column(String(100), nullable=False, default="访客")
    
    # ── Agent/推广者 分销字段 ──
    invite_code = Column(String(20), unique=True, nullable=True, index=True)  # 本人的专用推广码
    invited_by_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)  # 被谁邀请的
    is_agent = Column(Integer, default=0)       # 0:普通用户 1:初级代理 2:高级代理 ... 本质可当做 agent_level
    points_balance = Column(Integer, default=0) # 存放积分或佣金余额
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    profiles = relationship("SavedProfile", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")
    withdrawals = relationship("WithdrawalRequest", back_populates="user", cascade="all, delete-orphan")
    
    # 上下级关系、收益明细
    inviter = relationship("User", remote_side=[id], back_populates="invitees")
    invitees = relationship("User", back_populates="inviter")
    
    # 本人获得的佣金流水
    commissions = relationship("CommissionRecord", back_populates="agent", foreign_keys="[CommissionRecord.agent_id]")

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}', invite_code='{self.invite_code}')>"


class CommissionRecord(Base):
    """佣金分润流水表"""
    __tablename__ = "commission_records"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True) # 获利者
    trigger_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)      # 触发消费的用户
    
    amount = Column(Integer, nullable=False, default=0) # 赚取的佣金/积分额度
    source_type = Column(String(50), nullable=False)    # 利润来源: "match", "report", "subscription"
    tx_hash = Column(String(100), nullable=True)        # (预留)若上链或真实支付，记录TxID
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    agent = relationship("User", foreign_keys=[agent_id], back_populates="commissions")
    trigger_user = relationship("User", foreign_keys=[trigger_user_id])
    
    def __repr__(self):
        return f"<CommissionRecord(agent={self.agent_id}, trigger={self.trigger_user_id}, amount={self.amount})>"


class SavedProfile(Base):
    """保存的命理画像"""
    __tablename__ = "saved_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    label = Column(String(50), nullable=False, default="自己")  # "自己", "爱人", "孩子", "客户A"
    
    # 出生信息 (JSON)
    birth_data_json = Column(JSON, nullable=False)
    
    # 完整画像 (JSON) — MultiDimProfile.model_dump()
    profile_json = Column(JSON, nullable=True)
    
    # 摘要信息
    summary = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="profiles")

    def __repr__(self):
        return f"<SavedProfile(id={self.id}, label='{self.label}')>"


class Report(Base):
    """生成的报告"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # 报告类型: profile / match / date / fengshui
    report_type = Column(String(20), nullable=False, index=True)
    
    # 报告标题
    title = Column(String(200), nullable=False, default="命理报告")
    
    # 输入参数 (JSON) — 可重现
    input_json = Column(JSON, nullable=True)
    
    # 确定性引擎结果 (JSON)
    engine_result_json = Column(JSON, nullable=True)
    
    # LLM 生成的报告 (Markdown)
    report_markdown = Column(Text, nullable=True)
    
    # 元数据
    llm_provider = Column(String(20), nullable=True)  # openai / anthropic
    llm_model = Column(String(50), nullable=True)      # gpt-4o / claude-3-opus
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="reports")

    def __repr__(self):
        return f"<Report(id={self.id}, type='{self.report_type}', title='{self.title}')>"


class WithdrawalRequest(Base):
    """提现/兑换请求
    
    状态流转: pending → approved → paid
                       → rejected
    """
    __tablename__ = "withdrawal_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # 提现金额 (Credits)
    amount = Column(Integer, nullable=False)

    # 状态: pending / approved / rejected / paid
    status = Column(String(20), nullable=False, default="pending", index=True)

    # 兑换汇率 (Credits → 实际货币)
    exchange_rate = Column(Float, nullable=False, default=0.01)  # 1 Credit = 0.01 元

    # 实际兑付金额
    payout_amount = Column(Float, nullable=True)

    # 收款信息 (JSON): {"method": "alipay", "account": "xxx"}
    payout_info = Column(JSON, nullable=True)

    # 审核备注
    review_note = Column(Text, nullable=True)
    reviewed_by = Column(String(100), nullable=True)  # 审核人

    # 支付凭证
    tx_hash = Column(String(200), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="withdrawals")

    @property
    def payout_value(self) -> float:
        """计算实际兑付金额"""
        return self.amount * self.exchange_rate

    def __repr__(self):
        return f"<WithdrawalRequest(id={self.id}, user={self.user_id}, amount={self.amount}, status='{self.status}')>"
