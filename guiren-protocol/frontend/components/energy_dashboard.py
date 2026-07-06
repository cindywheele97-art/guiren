"""
能量引擎 (Energy Dashboard) — 真实 DB 数据驱动

显示：
1. 当前余额、节点等级、网络分佣总额（来自 commission_records 表）
2. 可执行的任务列表（签到直接写入 DB）
3. 服务定价表（来自 config.py）
"""
import streamlit as st
from guiren.db.session import get_session
from guiren.db.crud import get_user
from guiren.db.models import CommissionRecord
from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg


def render_energy_dashboard(user_id: int = None):
    """渲染能量引擎（积分与任务体系）面板 — 真实数据版"""
    st.markdown("### 🔋 能量引擎 (Energy Dashboard)")
    st.markdown("<p style='color:var(--text-dim); font-size:14px; margin-bottom:20px;'>在这个低熵网络中，Credits 是运转大模型的「能量」。通过完成任务、引入高质节点来获取它，消耗它让 Agent 代你在黑盒中推演未来的可能性。</p>", unsafe_allow_html=True)

    if user_id is None:
        st.warning("请先登录。")
        return

    # ── 从 DB 读取实时数据 ──
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            st.error("用户不存在。")
            return

        credits = user.points_balance
        level = user.is_agent or 0
        tier_map = {0: "普通用户", 1: "🌱 新苗 (L1:10%)", 2: "🌿 节点 (L1:12%)", 3: "🌳 核心节点 (L1:15%)", 4: "⭐ 超级节点 (L1:18%)"}
        tier_label = tier_map.get(level, f"Level {level}")

        # 计算网络分佣总额
        from sqlalchemy import func
        commission_sum = db.query(func.sum(CommissionRecord.amount)).filter(
            CommissionRecord.agent_id == user_id
        ).scalar() or 0
        commission_count = db.query(CommissionRecord).filter(
            CommissionRecord.agent_id == user_id
        ).count()

        # 下级节点数
        from guiren.db.crud import get_invitees
        invitees = get_invitees(db, user_id)
        invitee_count = len(invitees)

    # ── 三栏指标 ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="当前可用总能量", value=f"{credits} Credits")
    with col2:
        next_tier = {0: "注册成为 Agent", 1: "邀请 5 活跃 Agent 升级", 2: "邀请 20 活跃 Agent 升级", 3: "邀请 100 活跃 Agent 升级", 4: "已达最高等级"}
        st.metric(label="当前节点等级", value=tier_label, delta=next_tier.get(level, ""))
    with col3:
        st.metric(label="网络衍生能量 (分佣)", value=f"{commission_sum} Credits", delta=f"来自 {invitee_count} 个下级 · {commission_count} 笔")

    st.markdown("---")

    # ── 任务列表 ──
    st.markdown("#### ⚡ 获取能量 (任务)")

    col_task, col_price = st.columns([3, 2])

    with col_task:
        tasks = [
            {"name": "每日签到校准设备", "reward": cfg.earn_rewards.get("checkin", 2), "icon": "🗓️", "key": "checkin"},
            {"name": "完成深度对话 (交出 Context)", "reward": cfg.earn_rewards.get("task_verify_match", 5), "icon": "💬", "key": "context"},
            {"name": "反馈推荐结果的准确度", "reward": cfg.earn_rewards.get("task_label_knowledge", 3), "icon": "✅", "key": "feedback"},
            {"name": "引入一个新的活跃高维节点", "reward": cfg.earn_rewards.get("referral_success", 50), "icon": "🤝", "key": "referral"},
        ]

        for t in tasks:
            st.markdown(f"""
            <div style="background: var(--glass-bg); padding: 15px; border-radius: 8px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; border: 1px solid var(--glass-border-color);">
                <div>
                    <span style="font-size: 20px; margin-right: 10px;">{t['icon']}</span>
                    <span style="font-size: 16px; color: var(--text-main);">{t['name']}</span>
                    <br/>
                    <span style="font-size: 12px; color: #48bb78; margin-left: 36px;">奖励 +{t['reward']} Credits</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # 签到按钮
        if st.button("🗓️ 执行签到", key="energy_checkin_btn", use_container_width=True):
            from guiren.agent.distribution import DistributionManager
            with get_session() as db:
                mgr = DistributionManager(db)
                ok, reward, msg = mgr.do_checkin(user_id)
                if ok:
                    st.toast(msg, icon="✅")
                else:
                    st.toast(msg, icon="⚠️")
            st.rerun()

    # ── 服务定价表 ──
    with col_price:
        st.markdown("#### 💎 服务消耗表")
        pricing_data = []
        for key, p in cfg.service_pricing.items():
            if key == "cli_test":
                continue
            pricing_data.append({
                "服务": p.label,
                "费用": f"{p.cost_credits} C",
                "首免": "✅" if p.first_free else "",
            })

        st.dataframe(pricing_data, hide_index=True, use_container_width=True)

    # ── 提现功能 ──
    st.markdown("---")
    st.markdown("#### 💸 Credits 提现")

    col_wd_form, col_wd_history = st.columns([1, 1])

    with col_wd_form:
        st.markdown("""
        <div style="
            background: rgba(255,184,0,0.05);
            border: 1px solid rgba(255,184,0,0.2);
            border-radius: 8px;
            padding: 12px;
            margin-bottom: 15px;
        ">
            <p style="font-size: 13px; color: var(--text-dim); margin: 0;">
                📌 最低提现 <strong>100 Credits</strong> · 汇率 1 Credit = ¥0.01<br/>
                提交后 Credits 立即冻结 → 审核通过后打款
            </p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("withdrawal_form"):
            wd_amount = st.number_input(
                "提现金额 (Credits)", min_value=100, step=50, value=100, key="wd_amount"
            )
            wd_method = st.selectbox(
                "收款方式", ["alipay", "wechat", "bank"], key="wd_method",
                format_func=lambda x: {"alipay": "支付宝", "wechat": "微信支付", "bank": "银行卡"}.get(x, x),
            )
            wd_account = st.text_input("收款账号", placeholder="手机号/账号", key="wd_account")

            wd_submitted = st.form_submit_button("💸 提交提现申请", type="primary")

            if wd_submitted:
                if not wd_account:
                    st.error("请填写收款账号")
                else:
                    from guiren.db import crud
                    with get_session() as db:
                        ok, result = crud.submit_withdrawal(
                            session=db,
                            user_id=user_id,
                            amount=wd_amount,
                            payout_info={"method": wd_method, "account": wd_account},
                        )
                        if ok:
                            st.success(f"✅ 提现申请已提交 (#{result.id}), 预计打款 ¥{result.payout_amount:.2f}")
                        else:
                            st.error(f"❌ {result}")

    with col_wd_history:
        st.markdown("##### 📋 提现记录")
        from guiren.db import crud as wd_crud
        with get_session() as db:
            records = wd_crud.list_withdrawals(db, user_id=user_id, limit=10)
            if not records:
                st.info("暂无提现记录")
            else:
                status_icons = {
                    "pending": "⏳ 待审核",
                    "approved": "✅ 已批准",
                    "paid": "💰 已打款",
                    "rejected": "❌ 已拒绝",
                }
                for r in records:
                    created = r.created_at.strftime("%m-%d %H:%M") if r.created_at else ""
                    status_label = status_icons.get(r.status, r.status)
                    st.markdown(f"""
                    <div style="
                        background: var(--glass-bg);
                        padding: 10px 14px;
                        border-radius: 8px;
                        margin-bottom: 8px;
                        border: 1px solid var(--glass-border-color);
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                    ">
                        <div>
                            <span style="font-size: 14px; color: var(--text-main);">
                                {r.amount} Credits → ¥{r.payout_amount:.2f}
                            </span>
                            <br/>
                            <span style="font-size: 12px; color: var(--text-dim);">{created}</span>
                        </div>
                        <span style="font-size: 13px;">{status_label}</span>
                    </div>
                    """, unsafe_allow_html=True)
