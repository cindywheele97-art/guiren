"""
贵人阁前端 — 雷达图组件

生成四层匹配雷达图 (matplotlib)，用于匹配结果可视化。
赛博朋克风格：霓虹色 + 暗黑背景
"""

import io
import base64
import streamlit as st


def render_radar_chart(
    l1_score: float,
    l2_score: float,
    l3_score: float,
    l4_score: float,
    title: str = "四层共振雷达图",
) -> None:
    """渲染四层匹配雷达图"""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False

        # 数据
        categories = ['L1\n供需互补', 'L2\n天官映射', 'L3\n同络共振', 'L4\n安全检查']
        values = [
            max(0, min(100, l1_score / 30 * 100)),
            max(0, min(100, l2_score / 30 * 100)),
            max(0, min(100, l3_score / 25 * 100)),
            max(0, min(100, (l4_score + 15) / 30 * 100)),
        ]
        values += values[:1]  # 闭合

        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        fig.patch.set_facecolor('#050505')
        ax.set_facecolor('#050505')

        # 网格
        ax.set_rlabel_position(30)
        ax.set_rticks([25, 50, 75, 100])
        ax.set_yticklabels(['25', '50', '75', '100'], color='#666', size=8)
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, color='silver', size=10, fontweight='bold')
        ax.tick_params(colors='#666')

        # 网格线 — 霓虹青色调
        ax.spines['polar'].set_color('#00f3ff33')
        for spine in ax.spines.values():
            spine.set_color('#00f3ff33')
        ax.grid(color='#00f3ff22', linestyle='-', linewidth=0.5)

        # 数据填充 — 霓虹青
        ax.plot(angles, values, 'o-', linewidth=2, color='#00f3ff', markersize=6)
        ax.fill(angles, values, alpha=0.1, color='#00f3ff')

        # 高亮点 — 霓虹发光效果
        for angle, value in zip(angles[:-1], values[:-1]):
            ax.plot(angle, value, 'o', markersize=8, color='#00f3ff',
                    markeredgecolor='#00f3ffaa', markeredgewidth=2, zorder=5)

        ax.set_ylim(0, 100)

        # 标题
        ax.set_title(title, color='#00f3ff', size=14, fontweight='bold', pad=20)

        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    except ImportError:
        st.warning("需要 matplotlib: `pip install matplotlib`")
        # Fallback: 文本展示
        st.markdown(f"""
        | 维度 | 得分 |
        |------|------|
        | L1 供需互补 | {l1_score}/30 |
        | L2 天官映射 | {l2_score}/30 |
        | L3 同络共振 | {l3_score}/25 |
        | L4 安全检查 | {l4_score}/15 |
        """)


def render_score_gauge(score: float, max_score: float = 100, label: str = "综合评分") -> None:
    """渲染分数仪表盘 — 霓虹风格"""
    percentage = min(100, max(0, score / max_score * 100))

    # 颜色映射 — 使用霓虹色
    if percentage >= 70:
        color = "#0aff0a"  # 霓虹绿
        glow = "rgba(10,255,10,0.6)"
        emoji = "⚡"
    elif percentage >= 40:
        color = "#00f3ff"  # 霓虹青
        glow = "rgba(0,243,255,0.6)"
        emoji = "🤝"
    else:
        color = "#ff3333"  # 霓虹红
        glow = "rgba(255,51,51,0.6)"
        emoji = "🔍"

    st.markdown(f"""
    <div class="metric-card" style="text-align: center;">
        <div class="score-big" style="font-size: 48px; color: {color}; text-shadow: 0 0 12px {glow};">{score:.0f}</div>
        <div class="score-label">{emoji} {label}</div>
        <div class="neon-bar-track">
            <div class="neon-bar-fill" style="width: {percentage}%; background: linear-gradient(90deg, {color}, {color}88); box-shadow: 0 0 6px {glow};"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)
