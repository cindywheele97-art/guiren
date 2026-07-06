"""
A2A 共振星系 (Network Graph) — 真实 DB 数据驱动

从 users 表读取真实的推广链拓扑关系，用 ECharts 力导图渲染。
"""
import streamlit as st
from streamlit_echarts import st_echarts
from guiren.db.session import get_session
from guiren.db.crud import get_user, get_invitees
from guiren.db.models import User


def _build_tree(db, user_id: int, depth: int = 0, max_depth: int = 3):
    """递归构建推广树数据"""
    user = get_user(db, user_id)
    if not user or depth > max_depth:
        return [], []

    nodes = []
    links = []

    tier_colors = {
        0: "#4a5568", 1: "#48bb78", 2: "#4299e1",
        3: "#ed8936", 4: "#e53e50"
    }
    tier_names = {0: "用户", 1: "新苗", 2: "节点", 3: "核心", 4: "超级"}
    level = user.is_agent or 0
    size = max(50 - depth * 12, 12)

    node = {
        "id": str(user.id),
        "name": f"{user.name}",
        "symbolSize": size,
        "category": min(depth, 3),
        "itemStyle": {"color": tier_colors.get(level, "#4a5568")},
        "label": {"show": depth < 2},  # 只显示前两层的标签
    }
    if depth == 0:
        node["itemStyle"]["shadowBlur"] = 25
        node["itemStyle"]["shadowColor"] = "#00f3ff"
        node["fixed"] = True
        node["x"] = 400
        node["y"] = 300

    nodes.append(node)

    invitees = get_invitees(db, user_id)
    for inv in invitees:
        link = {
            "source": str(user.id),
            "target": str(inv.id),
            "lineStyle": {
                "width": max(3 - depth, 1),
                "curveness": 0.2,
                "opacity": max(0.8 - depth * 0.2, 0.3),
            }
        }
        links.append(link)

        child_nodes, child_links = _build_tree(db, inv.id, depth + 1, max_depth)
        nodes.extend(child_nodes)
        links.extend(child_links)

    return nodes, links


def render_node_network(user_id: int):
    """渲染 A2A 共振星图 — 真实推广链拓扑"""

    st.markdown("### 🌐 A2A 共振星系 (Network Topology)")
    st.markdown("<p style='color:var(--text-dim); font-size:14px; margin-bottom:20px;'>每个节点代表一个独立的灵魂 Context。连线代表邀请羁绊或高维共振匹配。</p>", unsafe_allow_html=True)

    # ── 从 DB 构建真实拓扑 ──
    with get_session() as db:
        # 找到当前用户的根节点（最上级）
        root_id = user_id
        user = get_user(db, user_id)

        # 向上溯源到根
        visited = set()
        while user and user.invited_by_id and user.invited_by_id not in visited:
            visited.add(user.id)
            root_id = user.invited_by_id
            user = get_user(db, root_id)

        # 从根节点向下构建完整树
        nodes, links = _build_tree(db, root_id, depth=0, max_depth=4)

        # 统计
        total_nodes = len(nodes)
        total_links = len(links)

        # 标记当前用户节点
        for n in nodes:
            if n["id"] == str(user_id):
                n["itemStyle"]["color"] = "#00f3ff"
                n["itemStyle"]["shadowBlur"] = 30
                n["itemStyle"]["shadowColor"] = "#00f3ff"
                n["symbol"] = "diamond"
                n["name"] = f"⟐ {n['name']} (YOU)"

    # ── 指标栏 ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("网络节点数", total_nodes)
    with col2:
        st.metric("连接数", total_links)
    with col3:
        with get_session() as db:
            direct = get_invitees(db, user_id)
        st.metric("你的直推", len(direct))

    # ── ECharts 力导图 ──
    if not nodes:
        st.info("🌌 网络中暂无其他节点。分享你的推广码来构建星系！")
        return

    categories = [
        {"name": "Root", "itemStyle": {"color": "#ed8936"}},
        {"name": "L1 直推", "itemStyle": {"color": "#48bb78"}},
        {"name": "L2 间推", "itemStyle": {"color": "#4299e1"}},
        {"name": "L3+", "itemStyle": {"color": "#4a5568"}},
    ]

    options = {
        "backgroundColor": "transparent",
        "tooltip": {"formatter": "{b}"},
        "legend": [{"data": [c["name"] for c in categories], "textStyle": {"color": "#a0aec0"}, "bottom": 10}],
        "animationDurationUpdate": 1500,
        "animationEasingUpdate": "quinticInOut",
        "series": [
            {
                "type": "graph",
                "layout": "force",
                "force": {
                    "repulsion": 250 + total_nodes * 15,
                    "edgeLength": [40, 120],
                    "gravity": 0.1,
                },
                "roam": True,
                "draggable": True,
                "categories": categories,
                "label": {
                    "show": True,
                    "position": "right",
                    "formatter": "{b}",
                    "color": "#a0aec0",
                    "fontSize": 11,
                },
                "data": nodes,
                "links": links,
                "lineStyle": {
                    "color": "source",
                    "curveness": 0.3,
                },
                "emphasis": {
                    "focus": "adjacency",
                    "lineStyle": {"width": 5},
                    "label": {"show": True, "fontSize": 14},
                },
            }
        ],
    }

    st_echarts(options=options, height="550px")

    st.info("💡 **拓扑说明**：菱形 ◆ = 你的节点。颜色越亮 = 等级越高。拖拽可重排布局。")
