"""
贵人阁 — GuiRen Agent Node Terminal

一个以 Agent 代理为节点、以能量共振为连接的低熵网络前台。
四大核心板块:
1. 📜 批奏折 - The Approval Inbox
2. 🌐 星系拓扑 - A2A Node Network
3. 🧬 灵魂矩阵 - Context & Profile
4. 🔋 能量引擎 - Energy & Tasks

启动:
    cd guiren-protocol && uv run streamlit run frontend/agent_app.py --server.port 8502
"""

import sys
import os

# 确保能 import guiren 包
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st

# 主题
from styles.theme import apply_theme

# 组件
from components.inbox_approval import render_approval_inbox
from components.network_graph import render_node_network
from components.soul_context import render_soul_context
from components.energy_dashboard import render_energy_dashboard
from components.report_panel import render_report_panel

# DB
from guiren.db.session import get_session, init_db
from guiren.db.crud import get_user, create_user, get_or_create_user
from guiren.db.models import User

# ── 页面配置 ──────────────────────────────────────────

st.set_page_config(
    page_title="GuiRen Node Terminal",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

# ── 初始化 DB ──────────────────────────────────────────

init_db()


def _get_or_create_session_user() -> int:
    """获取或创建当前 session 用户，返回 user_id"""
    if "db_user_id" in st.session_state:
        return st.session_state.db_user_id
    # 默认创建/获取一个演示用户
    with get_session() as db:
        user = get_or_create_user(db, name="Terminal Pilot", email="pilot@guiren.local")
        # 首次进入给予欢迎礼金
        if user.points_balance == 0 and not user.is_agent:
            from guiren.agent.distribution import DistributionManager
            from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg
            user.points_balance = cfg.earn_rewards.get("new_agent_welcome", 100)
            mgr = DistributionManager(db)
            mgr.register_agent(user.id, initial_level=1)
        st.session_state.db_user_id = user.id
        return user.id


def _load_user_data(user_id: int) -> dict:
    """从 DB 加载用户实时数据"""
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            return {"name": "Unknown", "credits": 0, "level": 0, "invite_code": None}
        tier_map = {0: "普通用户", 1: "🌱 新苗", 2: "🌿 节点", 3: "🌳 核心节点", 4: "⭐ 超级节点"}
        return {
            "id": user.id,
            "name": user.name,
            "credits": user.points_balance,
            "level": user.is_agent or 0,
            "tier": tier_map.get(user.is_agent or 0, f"Level {user.is_agent}"),
            "invite_code": user.invite_code,
            "email": user.email,
        }


# 获取当前用户
current_user_id = _get_or_create_session_user()
user_data = _load_user_data(current_user_id)


# ── 页头 ──────────────────────────────────────────────

st.markdown("""
<div style="text-align: center; padding: 20px 0 10px 0;">
    <h1 style="font-size: 38px; margin-bottom: 0;">🌌 GuiRen Agent Terminal</h1>
    <p style="color: var(--text-dim); font-size: 14px; letter-spacing: 2px; margin-top: 8px; font-family: 'Space Mono', monospace; text-transform: uppercase;">
        A Low-Entropy A2A Social Network Driven by Context & Resonance
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ── 侧边栏 (真实数据) ────────────────────────────────────────

with st.sidebar:
    st.markdown("### 🔌 终端状态")
    st.markdown(f"🟢 **节点**: {user_data['name']}")
    st.markdown(f"🟢 **等级**: {user_data['tier']}")
    if user_data['invite_code']:
        st.code(f"推广码: {user_data['invite_code']}", language=None)
    st.markdown("---")
    st.metric(label="槽位剩余能量 (Credits)", value=user_data['credits'])
    st.markdown("---")

    # 邀请码绑定入口
    with st.expander("🔗 绑定邀请人"):
        invite_input = st.text_input("输入邀请码", key="sidebar_invite_code", max_chars=6)
        if st.button("绑定", key="sidebar_bind_btn"):
            if invite_input:
                from guiren.agent.distribution import DistributionManager
                with get_session() as db:
                    mgr = DistributionManager(db)
                    ok, msg = mgr.bind_inviter(current_user_id, invite_input)
                    if ok:
                        st.success(f"✅ {msg}")
                    else:
                        st.error(f"❌ {msg}")

    st.markdown("<p style='font-size:12px; color:#a0aec0;'>GuiRen Protocol v0.3-alpha<br/>Context is Everything.</p>", unsafe_allow_html=True)


# ── Tab 导航 ────────────────────────────────────────────

tab_inbox, tab_network, tab_soul, tab_energy, tab_report = st.tabs([
    "📜 批奏折 (Inbox)",
    "🌐 星系拓扑 (A2A Network)",
    "🧬 灵魂矩阵 (Context)",
    "🔋 能量引擎 (Energy)",
    "📊 AI 报告 (Report)"
])

with tab_inbox:
    render_approval_inbox(user_id=current_user_id)

with tab_network:
    import time
    with st.spinner("渲染网络拓扑中..."):
        time.sleep(0.3)
        render_node_network(user_id=current_user_id)

with tab_soul:
    render_soul_context(user_id=current_user_id)

with tab_energy:
    render_energy_dashboard(user_id=current_user_id)

with tab_report:
    render_report_panel(user_id=current_user_id)
