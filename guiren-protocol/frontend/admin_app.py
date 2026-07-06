"""
贵人阁 — GuiRen Admin Dashboard (管理后台)

运营管理中心，5 大板块:
1. 📊 总览 - KPI 仪表盘
2. 👥 用户 - 用户管理 & Agent 网络
3. 💸 提现 - 审核队列
4. 💎 分佣 - 佣金流水 & 分析
5. 📋 报告 - 生成记录统计

启动:
    cd guiren-protocol && uv run streamlit run frontend/admin_app.py --server.port 8503
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
from styles.theme import apply_theme
from guiren.db.session import get_session, init_db
from guiren.db.models import User, CommissionRecord, Report, WithdrawalRequest
from sqlalchemy import func

# ── 页面配置 ──────────────────────────────────────────

st.set_page_config(
    page_title="GuiRen Admin Dashboard",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_db()


# ── 页头 ──────────────────────────────────────────────

st.markdown("""
<div style="text-align: center; padding: 20px 0 10px 0;">
    <h1 style="font-size: 32px; margin-bottom: 0;">⚙️ GuiRen Admin Dashboard</h1>
    <p style="color: var(--text-dim); font-size: 13px; letter-spacing: 2px; margin-top: 8px; font-family: 'Space Mono', monospace; text-transform: uppercase;">
        Operations Control Center · 运营管理中心
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# ── Tab 导航 ──────────────────────────────────────────

tab_overview, tab_users, tab_withdraw, tab_commission, tab_reports = st.tabs([
    "📊 总览 (Dashboard)",
    "👥 用户 (Users)",
    "💸 提现 (Withdrawals)",
    "💎 分佣 (Commissions)",
    "📋 报告 (Reports)",
])


# ══════════════════════════════════════════════════════
# 📊 Tab 1: 总览
# ══════════════════════════════════════════════════════

with tab_overview:
    st.markdown("### 📊 关键指标总览")

    with get_session() as db:
        # KPI 计算
        total_users = db.query(func.count(User.id)).scalar() or 0
        total_agents = db.query(func.count(User.id)).filter(User.is_agent > 0).scalar() or 0
        total_credits = db.query(func.sum(User.points_balance)).scalar() or 0
        total_commissions = db.query(func.sum(CommissionRecord.amount)).scalar() or 0
        total_commission_count = db.query(func.count(CommissionRecord.id)).scalar() or 0
        total_reports = db.query(func.count(Report.id)).scalar() or 0
        pending_withdrawals = db.query(func.count(WithdrawalRequest.id)).filter(
            WithdrawalRequest.status == "pending"
        ).scalar() or 0
        total_withdrawn = db.query(func.sum(WithdrawalRequest.amount)).filter(
            WithdrawalRequest.status.in_(["approved", "paid"])
        ).scalar() or 0

    # 第一行: 核心指标
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("👥 总用户", total_users, delta=f"{total_agents} Agents")
    with col2:
        st.metric("💰 流通 Credits", f"{total_credits:,}")
    with col3:
        st.metric("💎 总分佣", f"{total_commissions:,} C", delta=f"{total_commission_count} 笔")
    with col4:
        st.metric("📋 总报告", total_reports)

    # 第二行: 运营指标
    col5, col6, col7, col8 = st.columns(4)
    with col5:
        st.metric("⏳ 待审提现", pending_withdrawals,
                   delta="需处理" if pending_withdrawals > 0 else "无")
    with col6:
        st.metric("💸 已提现", f"{total_withdrawn or 0:,} C")
    with col7:
        agent_rate = f"{total_agents/total_users*100:.1f}%" if total_users > 0 else "0%"
        st.metric("📈 Agent 转化率", agent_rate)
    with col8:
        avg_balance = total_credits // total_users if total_users > 0 else 0
        st.metric("📊 人均余额", f"{avg_balance} C")

    st.markdown("---")

    # Agent 等级分布
    st.markdown("#### 🏗️ Agent 等级分布")
    with get_session() as db:
        tier_names = {0: "普通用户", 1: "🌱 新苗", 2: "🌿 节点", 3: "🌳 核心", 4: "⭐ 超级"}
        tier_data = []
        for lvl in range(5):
            count = db.query(func.count(User.id)).filter(User.is_agent == lvl).scalar() or 0
            tier_data.append({"等级": tier_names.get(lvl, f"L{lvl}"), "人数": count})
        st.dataframe(tier_data, hide_index=True, use_container_width=True)


# ══════════════════════════════════════════════════════
# 👥 Tab 2: 用户管理
# ══════════════════════════════════════════════════════

with tab_users:
    st.markdown("### 👥 用户管理")

    col_search, col_actions = st.columns([3, 1])

    with col_search:
        search_query = st.text_input("🔍 搜索用户 (ID / 名称 / 邮箱)", key="user_search")

    with col_actions:
        st.markdown("<br/>", unsafe_allow_html=True)
        show_agents_only = st.checkbox("仅显示 Agent", key="agents_only")

    with get_session() as db:
        query = db.query(User)
        if show_agents_only:
            query = query.filter(User.is_agent > 0)
        if search_query:
            if search_query.isdigit():
                query = query.filter(User.id == int(search_query))
            else:
                query = query.filter(
                    (User.name.contains(search_query)) |
                    (User.email.contains(search_query))
                )
        users = query.order_by(User.created_at.desc()).limit(50).all()

        if not users:
            st.info("未找到用户")
        else:
            tier_map = {0: "普通", 1: "🌱L1", 2: "🌿L2", 3: "🌳L3", 4: "⭐L4"}
            user_data = []
            for u in users:
                invitee_count = db.query(func.count(User.id)).filter(
                    User.invited_by_id == u.id
                ).scalar() or 0
                user_data.append({
                    "ID": u.id,
                    "名称": u.name,
                    "邮箱": u.email or "-",
                    "等级": tier_map.get(u.is_agent or 0, "?"),
                    "余额": u.points_balance,
                    "邀请码": u.invite_code or "-",
                    "下级数": invitee_count,
                    "注册时间": u.created_at.strftime("%m-%d %H:%M") if u.created_at else "-",
                })
            st.dataframe(user_data, hide_index=True, use_container_width=True)

    # 运营操作
    st.markdown("---")
    st.markdown("#### 🔧 运营操作")

    col_op1, col_op2 = st.columns(2)

    with col_op1:
        st.markdown("##### 充值 Credits")
        with st.form("admin_topup_form"):
            topup_uid = st.number_input("用户 ID", min_value=1, step=1, key="topup_uid")
            topup_amount = st.number_input("充值金额", min_value=1, step=100, value=100, key="topup_amt")
            topup_reason = st.text_input("备注", placeholder="运营充值", key="topup_reason")
            if st.form_submit_button("💰 确认充值", type="primary"):
                from guiren.db.crud import get_user
                with get_session() as db:
                    user = get_user(db, topup_uid)
                    if user:
                        user.points_balance += topup_amount
                        st.success(f"✅ 已充值 {topup_amount} Credits 给 {user.name} (余额: {user.points_balance})")
                    else:
                        st.error("用户不存在")

    with col_op2:
        st.markdown("##### 调整 Agent 等级")
        with st.form("admin_level_form"):
            level_uid = st.number_input("用户 ID", min_value=1, step=1, key="level_uid")
            new_level = st.selectbox("目标等级", [0, 1, 2, 3, 4],
                                     format_func=lambda x: {0: "普通用户", 1: "🌱 新苗", 2: "🌿 节点", 3: "🌳 核心节点", 4: "⭐ 超级节点"}.get(x),
                                     key="new_level")
            if st.form_submit_button("📐 调整等级", type="primary"):
                from guiren.db.crud import get_user
                with get_session() as db:
                    user = get_user(db, level_uid)
                    if user:
                        old = user.is_agent
                        user.is_agent = new_level
                        st.success(f"✅ {user.name} 等级 L{old} → L{new_level}")
                    else:
                        st.error("用户不存在")


# ══════════════════════════════════════════════════════
# 💸 Tab 3: 提现审核
# ══════════════════════════════════════════════════════

with tab_withdraw:
    st.markdown("### 💸 提现审核队列")

    wd_status_filter = st.selectbox(
        "状态筛选", ["pending", "approved", "paid", "rejected", "all"],
        format_func=lambda x: {
            "pending": "⏳ 待审核",
            "approved": "✅ 已批准",
            "paid": "💰 已打款",
            "rejected": "❌ 已拒绝",
            "all": "全部",
        }.get(x, x),
        key="wd_status_filter",
    )

    with get_session() as db:
        from guiren.db.crud import list_withdrawals
        status_arg = None if wd_status_filter == "all" else wd_status_filter
        records = list_withdrawals(db, status=status_arg, limit=50)

        if not records:
            st.info("暂无提现记录")
        else:
            status_icons = {
                "pending": "⏳", "approved": "✅", "paid": "💰", "rejected": "❌",
            }
            for r in records:
                icon = status_icons.get(r.status, "❓")
                created = r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else ""
                user = db.query(User).get(r.user_id) if r.user_id else None
                user_name = user.name if user else f"UID#{r.user_id}"
                payout_info_str = ""
                if r.payout_info:
                    method = r.payout_info.get("method", "?")
                    account = r.payout_info.get("account", "?")
                    payout_info_str = f" · {method}: {account}"

                with st.expander(
                    f"{icon} #{r.id} | {user_name} | {r.amount} Credits → ¥{r.payout_amount:.2f}{payout_info_str} | {created}"
                ):
                    col_info, col_action = st.columns([2, 1])
                    with col_info:
                        st.markdown(f"""
                        - **用户**: {user_name} (ID: {r.user_id})
                        - **金额**: {r.amount} Credits → ¥{r.payout_amount:.2f}
                        - **汇率**: 1 Credit = ¥{r.exchange_rate}
                        - **收款信息**: {r.payout_info or '未填写'}
                        - **状态**: {r.status}
                        - **审核备注**: {r.review_note or '-'}
                        - **审核人**: {r.reviewed_by or '-'}
                        - **TX Hash**: {r.tx_hash or '-'}
                        """)

                    with col_action:
                        if r.status == "pending":
                            st.markdown("##### 审核操作")
                            note = st.text_input("审核备注", key=f"wd_note_{r.id}")
                            tx = st.text_input("TX Hash (可选)", key=f"wd_tx_{r.id}")

                            col_a, col_r = st.columns(2)
                            with col_a:
                                if st.button("✅ 批准", key=f"wd_approve_{r.id}"):
                                    from guiren.db.crud import review_withdrawal
                                    with get_session() as db2:
                                        ok, msg = review_withdrawal(
                                            db2, r.id, action="approve",
                                            review_note=note, reviewed_by="admin",
                                            tx_hash=tx if tx else None,
                                        )
                                        if ok:
                                            st.success(msg)
                                        else:
                                            st.error(msg)
                                    st.rerun()
                            with col_r:
                                if st.button("❌ 拒绝", key=f"wd_reject_{r.id}"):
                                    from guiren.db.crud import review_withdrawal
                                    with get_session() as db2:
                                        ok, msg = review_withdrawal(
                                            db2, r.id, action="reject",
                                            review_note=note, reviewed_by="admin",
                                        )
                                        if ok:
                                            st.success(msg)
                                        else:
                                            st.error(msg)
                                    st.rerun()
                        else:
                            st.info(f"当前状态: {r.status}")


# ══════════════════════════════════════════════════════
# 💎 Tab 4: 分佣流水
# ══════════════════════════════════════════════════════

with tab_commission:
    st.markdown("### 💎 分佣流水分析")

    with get_session() as db:
        # 分佣汇总
        total = db.query(func.sum(CommissionRecord.amount)).scalar() or 0
        count = db.query(func.count(CommissionRecord.id)).scalar() or 0
        unique_agents = db.query(func.count(func.distinct(CommissionRecord.agent_id))).scalar() or 0

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("总分佣", f"{total:,} Credits")
        with col2:
            st.metric("总笔数", count)
        with col3:
            st.metric("受益 Agent 数", unique_agents)

        st.markdown("---")

        # Top 10 Agent 分佣排行
        st.markdown("#### 🏆 Top 10 Agent 分佣排行")
        top_agents = (
            db.query(
                CommissionRecord.agent_id,
                func.sum(CommissionRecord.amount).label("total"),
                func.count(CommissionRecord.id).label("count"),
            )
            .group_by(CommissionRecord.agent_id)
            .order_by(func.sum(CommissionRecord.amount).desc())
            .limit(10)
            .all()
        )

        if top_agents:
            ranking = []
            for rank, (agent_id, total_amt, cnt) in enumerate(top_agents, 1):
                agent = db.query(User).get(agent_id)
                agent_name = agent.name if agent else f"UID#{agent_id}"
                ranking.append({
                    "排名": f"#{rank}",
                    "Agent": agent_name,
                    "ID": agent_id,
                    "总分佣": f"{total_amt:,} C",
                    "笔数": cnt,
                })
            st.dataframe(ranking, hide_index=True, use_container_width=True)
        else:
            st.info("暂无分佣记录")

        # 分佣来源分布
        st.markdown("#### 📊 分佣来源分布")
        source_dist = (
            db.query(
                CommissionRecord.source_type,
                func.sum(CommissionRecord.amount).label("total"),
                func.count(CommissionRecord.id).label("count"),
            )
            .group_by(CommissionRecord.source_type)
            .all()
        )

        if source_dist:
            dist_data = []
            for src, total_amt, cnt in source_dist:
                dist_data.append({
                    "来源": src,
                    "总金额": f"{total_amt:,} C",
                    "笔数": cnt,
                })
            st.dataframe(dist_data, hide_index=True, use_container_width=True)

        # 最近流水
        st.markdown("#### 📜 最近 20 笔分佣")
        recent = (
            db.query(CommissionRecord)
            .order_by(CommissionRecord.created_at.desc())
            .limit(20)
            .all()
        )

        if recent:
            flow_data = []
            for r in recent:
                agent = db.query(User).get(r.agent_id)
                trigger = db.query(User).get(r.trigger_user_id)
                flow_data.append({
                    "ID": r.id,
                    "受益人": agent.name if agent else f"#{r.agent_id}",
                    "触发者": trigger.name if trigger else f"#{r.trigger_user_id}",
                    "金额": f"+{r.amount} C",
                    "来源": r.source_type,
                    "时间": r.created_at.strftime("%m-%d %H:%M") if r.created_at else "-",
                })
            st.dataframe(flow_data, hide_index=True, use_container_width=True)
        else:
            st.info("暂无流水记录")


# ══════════════════════════════════════════════════════
# 📋 Tab 5: 报告统计
# ══════════════════════════════════════════════════════

with tab_reports:
    st.markdown("### 📋 报告生成统计")

    with get_session() as db:
        total = db.query(func.count(Report.id)).scalar() or 0

        # 按类型分布
        type_dist = (
            db.query(
                Report.report_type,
                func.count(Report.id).label("count"),
            )
            .group_by(Report.report_type)
            .all()
        )

        type_icons = {"profile": "📜 命盘", "match": "🤝 匹配", "date": "📅 择日", "fengshui": "🏠 风水"}
        col1, col2 = st.columns([1, 2])

        with col1:
            st.metric("总报告数", total)
            if type_dist:
                for rt, cnt in type_dist:
                    label = type_icons.get(rt, rt)
                    st.markdown(f"- **{label}**: {cnt} 份")

        with col2:
            # 按 LLM Provider 分布
            st.markdown("#### 🤖 LLM Provider 分布")
            provider_dist = (
                db.query(
                    Report.llm_provider,
                    func.count(Report.id).label("count"),
                )
                .group_by(Report.llm_provider)
                .all()
            )
            if provider_dist:
                prov_data = []
                for prov, cnt in provider_dist:
                    prov_data.append({
                        "Provider": prov or "offline",
                        "报告数": cnt,
                    })
                st.dataframe(prov_data, hide_index=True, use_container_width=True)

        st.markdown("---")

        # 最近生成的报告
        st.markdown("#### 📜 最近 20 份报告")
        recent_reports = (
            db.query(Report)
            .order_by(Report.created_at.desc())
            .limit(20)
            .all()
        )

        if recent_reports:
            report_data = []
            for r in recent_reports:
                user = db.query(User).get(r.user_id)
                report_data.append({
                    "ID": r.id,
                    "用户": user.name if user else f"#{r.user_id}",
                    "类型": type_icons.get(r.report_type, r.report_type),
                    "标题": r.title[:30],
                    "Provider": r.llm_provider or "offline",
                    "时间": r.created_at.strftime("%m-%d %H:%M") if r.created_at else "-",
                })
            st.dataframe(report_data, hide_index=True, use_container_width=True)
        else:
            st.info("暂无报告记录")


# ── 侧边栏 ──────────────────────────────────────────

with st.sidebar:
    st.markdown("### ⚙️ 管理面板")
    st.markdown("🔴 **Admin Console**")
    st.markdown("---")

    st.markdown("""
    <div style="font-size: 12px; color: var(--text-dim);">
        <p>📡 启动端口</p>
        <ul>
            <li>Admin: <code>8503</code></li>
            <li>Agent Terminal: <code>8502</code></li>
            <li>Legacy Frontend: <code>8501</code></li>
            <li>REST API: <code>8000</code></li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<p style='font-size:12px; color:#a0aec0;'>GuiRen Protocol v0.3-alpha<br/>Admin Dashboard v1.0</p>", unsafe_allow_html=True)
