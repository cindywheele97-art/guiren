"""
贵人阁 — GuiRen Protocol 商业前端

四大功能 Tab:
1. 🌟 命盘解读 — 个人磁场画像 + LLM 报告
2. 🤝 贵人匹配 — 双人能量共振 + 雷达图
3. 📅 择日选时 — 单日评估 / 范围搜索
4. 🏠 风水方位 — 空间能量评估

启动:
    cd frontend && streamlit run app.py
"""

import sys
import os

# 确保能 import guiren 包
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
from datetime import date, timedelta

# 主题
from styles.theme import apply_theme
from components.birth_input import birth_input_form
from components.radar_chart import render_radar_chart, render_score_gauge
from components.report_display import render_report, render_report_simple, render_engine_result


# ── 页面配置 ──────────────────────────────────────────

st.set_page_config(
    page_title="贵人阁 — GuiRen Protocol",
    page_icon="🌟",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_theme()


# ── 页头 ──────────────────────────────────────────────

st.markdown("""
<div style="text-align: center; padding: 30px 0 10px 0;">
    <h1 style="font-size: 42px; margin-bottom: 0;">⚡ 贵人阁 ⚡</h1>
    <p style="color: var(--text-dim); font-size: 14px; letter-spacing: 4px; margin-top: 8px; font-family: 'Space Mono', monospace; text-transform: uppercase;">
        GuiRen Protocol — 磁场编码 · 能量共振 · 贵人匹配
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# ── Tab 导航 ──────────────────────────────────────────

tab_profile, tab_match, tab_date, tab_fengshui = st.tabs([
    "🌟 命盘解读",
    "🤝 贵人匹配",
    "📅 择日选时",
    "🏠 风水方位",
])


# ── Tab 1: 命盘解读 ──────────────────────────────────

with tab_profile:
    st.markdown("## 🌟 个人命盘磁场画像")
    st.markdown("*输入出生信息，生成您专属的磁场画像与深度解读报告*")
    st.markdown("")

    col_input, col_result = st.columns([1, 1.5])

    with col_input:
        birth_data = birth_input_form(key_prefix="profile")
        st.markdown("")
        generate_profile = st.button("🔮 生成命盘画像", key="btn_profile", use_container_width=True)

    with col_result:
        if generate_profile:
            with st.spinner("正在编码磁场画像..."):
                try:
                    from guiren.encoders import MagneticFieldEncoder
                    profile = MagneticFieldEncoder.from_birth(**{
                        k: v for k, v in birth_data.items() if v is not None
                    })

                    # 展示核心数据
                    st.markdown("### 📊 画像数据")

                    m1, m2, m3 = st.columns(3)
                    with m1:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="score-label">命主五行</div>
                            <div class="score-big" style="font-size: 36px;">{profile.source.ming_zhu_wuxing if profile.source else '—'}</div>
                            <div class="score-label">{profile.source.ming_zhu_star if profile.source else ''}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with m2:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="score-label">出生季节</div>
                            <div class="score-big" style="font-size: 36px;">{profile.source.season if profile.source else '—'}</div>
                            <div class="score-label">令星: {profile.source.ling_wuxing if profile.source else ''}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with m3:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="score-label">用神</div>
                            <div class="score-big" style="font-size: 36px;">{profile.target.yong_shen if profile.target else '—'}</div>
                            <div class="score-label">忌神: {profile.target.ji_shen if profile.target else ''}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    # 五行分布
                    if profile.bazi and profile.bazi.five_elements:
                        st.markdown("#### 五行力量分布")
                        wx_data = profile.bazi.five_elements
                        wx_cols = st.columns(5)
                        wx_names = ["木", "火", "土", "金", "水"]
                        wx_emojis = ["🌳", "🔥", "🏔", "⚔️", "💧"]
                        for i, (name, emoji) in enumerate(zip(wx_names, wx_emojis)):
                            with wx_cols[i]:
                                val = wx_data.get(name, 0)
                                st.metric(f"{emoji} {name}", f"{val:.1%}")

                    # LLM 报告
                    st.markdown("---")
                    st.markdown("### 📝 深度解读报告")
                    with st.spinner("正在生成 AI 解读报告... (首次可能需要 10-30 秒)"):
                        from guiren.report.generator import get_report_generator
                        gen = get_report_generator()
                        report_md = gen.generate_profile_report(profile)
                        render_report_simple(report_md)

                    # 引擎原始数据
                    render_engine_result({
                        "日主": profile.bazi.day_master if profile.bazi else None,
                        "四柱": profile.bazi.four_pillars if profile.bazi else None,
                        "强势星": profile.source.strong_stars if profile.source else [],
                        "朝阳星": profile.source.chaoyang_stars if profile.source else [],
                        "用星": profile.target.yong_xing if profile.target else [],
                        "忌星": profile.target.ji_xing if profile.target else [],
                        "签名维度": len(profile.resonance_signature),
                    }, title="命盘引擎数据")

                except Exception as e:
                    st.error(f"❌ 计算出错: {e}")
        else:
            st.markdown("""
            <div class="metric-card" style="text-align: center; padding: 60px 20px;">
                <div style="font-size: 48px; margin-bottom: 16px;">🌌</div>
                <div style="color: var(--text-dim); font-size: 14px; font-family: 'Space Mono', monospace;">
                    输入出生信息，点击「生成命盘画像」<br/>
                    即刻揭开您的磁场密码
                </div>
            </div>
            """, unsafe_allow_html=True)


# ── Tab 2: 贵人匹配 ──────────────────────────────────

with tab_match:
    st.markdown("## 🤝 贵人匹配分析")
    st.markdown("*双人能量共振检测 — 寻找命中的贵人*")
    st.markdown("")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### 👤 A — 求测者")
        data_a = birth_input_form(key_prefix="match_a", show_title=False)
    with col_b:
        st.markdown("#### 👥 B — 对比人")
        data_b = birth_input_form(key_prefix="match_b", show_title=False)

    st.markdown("")
    match_btn = st.button("⚡ 开始匹配", key="btn_match", use_container_width=True)

    if match_btn:
        with st.spinner("正在计算双向共振..."):
            try:
                from guiren.encoders import MagneticFieldEncoder
                from guiren.matcher import ResonanceDetector

                profile_a = MagneticFieldEncoder.from_birth(**{
                    k: v for k, v in data_a.items() if v is not None
                })
                profile_b = MagneticFieldEncoder.from_birth(**{
                    k: v for k, v in data_b.items() if v is not None
                })

                detector = ResonanceDetector()
                result = detector.compute_bidirectional(profile_a, profile_b)

                # 分数展示
                st.markdown("---")
                sc1, sc2, sc3 = st.columns(3)
                with sc1:
                    render_score_gauge(result.score_a_to_b, 100, "A→B 贵人分")
                with sc2:
                    render_score_gauge(result.bidirectional_score, 100, "双向贵人分")
                with sc3:
                    render_score_gauge(result.score_b_to_a, 100, "B→A 贵人分")

                # 贵人判定
                if result.is_guiren:
                    st.success("🌟 恭喜！B 是 A 的贵人！双方有深度能量共振。")
                elif result.bidirectional_score >= 30:
                    st.info("🤝 有缘分！双方有一定的能量互补。")
                else:
                    st.warning("🔍 缘分一般，双方能量互补性较弱。")

                # 雷达图
                if result.layers_a_to_b:
                    st.markdown("### 四层共振分析")
                    r_col1, r_col2 = st.columns(2)
                    with r_col1:
                        render_radar_chart(
                            l1_score=result.layers_a_to_b.l1_supply_demand,
                            l2_score=result.layers_a_to_b.l2_tianguan_mapping,
                            l3_score=result.layers_a_to_b.l3_tongluo_resonance,
                            l4_score=result.layers_a_to_b.l4_safety_check,
                            title="A → B 共振雷达",
                        )
                    with r_col2:
                        if result.layers_b_to_a:
                            render_radar_chart(
                                l1_score=result.layers_b_to_a.l1_supply_demand,
                                l2_score=result.layers_b_to_a.l2_tianguan_mapping,
                                l3_score=result.layers_b_to_a.l3_tongluo_resonance,
                                l4_score=result.layers_b_to_a.l4_safety_check,
                                title="B → A 共振雷达",
                            )

                # LLM 报告
                st.markdown("---")
                st.markdown("### 📝 深度匹配报告")
                with st.spinner("正在生成 AI 匹配分析..."):
                    from guiren.report.generator import get_report_generator
                    gen = get_report_generator()
                    report_md = gen.generate_match_report(result, profile_a, profile_b)
                    render_report_simple(report_md)

            except Exception as e:
                st.error(f"❌ 匹配出错: {e}")


# ── Tab 3: 择日选时 ──────────────────────────────────

with tab_date:
    st.markdown("## 📅 择日选时")
    st.markdown("*基于建除十二神 + 黄道十二神 + 个人磁场共振的智能择日*")
    st.markdown("")

    mode = st.radio(
        "选择模式",
        options=["单日评估", "范围搜索"],
        horizontal=True,
        key="date_mode",
    )

    col_birth, col_date = st.columns([1, 1])

    with col_birth:
        date_birth = birth_input_form(key_prefix="date_person")

    with col_date:
        st.markdown("#### 📅 日期设置")

        if mode == "单日评估":
            eval_date = st.date_input(
                "评估日期",
                value=date.today(),
                key="eval_date",
            )
        else:
            d_col1, d_col2 = st.columns(2)
            with d_col1:
                start_date = st.date_input(
                    "开始日期",
                    value=date.today(),
                    key="start_date",
                )
            with d_col2:
                end_date = st.date_input(
                    "结束日期",
                    value=date.today() + timedelta(days=30),
                    key="end_date",
                )
            top_k = st.slider("返回吉日数量", 3, 20, 5, key="date_topk")

        event_type = st.selectbox(
            "事件类型",
            options=[None, "嫁娶", "开业", "搬家", "出行", "签约", "动土"],
            format_func=lambda x: "通用" if x is None else x,
            key="event_type",
        )

    st.markdown("")
    date_btn = st.button("🔍 开始择日", key="btn_date", use_container_width=True)

    if date_btn:
        with st.spinner("正在检索吉日..."):
            try:
                from guiren.encoders import MagneticFieldEncoder
                from guiren.engines.date_selection import DateSelectionEngine

                profile = MagneticFieldEncoder.from_birth(**{
                    k: v for k, v in date_birth.items() if v is not None
                })
                engine = DateSelectionEngine()

                if mode == "单日评估":
                    result = engine.evaluate_date(
                        target_profile=profile,
                        target_date=eval_date.strftime("%Y-%m-%d"),
                        event_type=event_type,
                    )

                    st.markdown("---")
                    render_score_gauge(result.total_score, 100, f"{eval_date} 综合评分")

                    mc1, mc2 = st.columns(2)
                    with mc1:
                        st.metric("建除十二神", result.classical_modifiers.get("建除十二神", "—"))
                    with mc2:
                        st.metric("黄道十二神", result.classical_modifiers.get("黄道十二神", "—"))

                    # LLM 报告
                    st.markdown("---")
                    with st.spinner("生成择日报告..."):
                        from guiren.report.generator import get_report_generator
                        gen = get_report_generator()
                        report_md = gen.generate_date_report(result, profile)
                        render_report_simple(report_md)

                else:
                    results = engine.find_best_dates(
                        target_profile=profile,
                        start_date=start_date.strftime("%Y-%m-%d"),
                        end_date=end_date.strftime("%Y-%m-%d"),
                        event_type=event_type,
                        top_k=top_k,
                    )

                    st.markdown("---")
                    st.markdown(f"### 🏆 Top {len(results)} 吉日")
                    for i, res in enumerate(results):
                        with st.container():
                            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                            with c1:
                                emoji = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else "📅"
                                st.markdown(f"**{emoji} {res.date_str}**")
                            with c2:
                                st.metric("综合分", f"{res.total_score:.0f}")
                            with c3:
                                st.write(res.classical_modifiers.get("建除十二神", "—"))
                            with c4:
                                st.write(res.classical_modifiers.get("黄道十二神", "—"))

            except Exception as e:
                st.error(f"❌ 择日出错: {e}")


# ── Tab 4: 风水方位 ──────────────────────────────────

with tab_fengshui:
    st.markdown("## 🏠 风水方位评估")
    st.markdown("*基于八宅明镜 + 三元九运 + 个人磁场共振的空间能量评估*")
    st.markdown("")

    col_fs_birth, col_fs_input = st.columns([1, 1])

    with col_fs_birth:
        fs_birth = birth_input_form(key_prefix="fs_person")

    with col_fs_input:
        st.markdown("#### 🧭 空间信息")
        facing = st.selectbox(
            "房屋朝向 / 方位",
            options=[
                "坐北朝南", "坐南朝北", "坐东朝西", "坐西朝东",
                "坐东北朝西南", "坐西南朝东北",
                "坐东南朝西北", "坐西北朝东南",
            ],
            key="fs_facing",
        )

    st.markdown("")
    fs_btn = st.button("🏗️ 评估风水", key="btn_fengshui", use_container_width=True)

    if fs_btn:
        with st.spinner("正在评估空间能量..."):
            try:
                from guiren.encoders import MagneticFieldEncoder
                from guiren.engines.fengshui import FengShuiEngine

                profile = MagneticFieldEncoder.from_birth(**{
                    k: v for k, v in fs_birth.items() if v is not None
                })
                engine = FengShuiEngine()
                result = engine.evaluate_space(
                    target_profile=profile,
                    location_or_facing=facing,
                )

                st.markdown("---")

                # 分数展示
                fs1, fs2, fs3 = st.columns(3)
                with fs1:
                    render_score_gauge(result.total_score, 100, "综合风水分")
                with fs2:
                    render_score_gauge(result.bazhai_score, 40, "八宅匹配")
                with fs3:
                    render_score_gauge(result.sanyuan_score, 20, "三元九运")

                # LLM 报告
                st.markdown("---")
                st.markdown("### 📝 风水评估报告")
                with st.spinner("生成风水报告..."):
                    from guiren.report.generator import get_report_generator
                    gen = get_report_generator()
                    report_md = gen.generate_fengshui_report(result, profile)
                    render_report_simple(report_md)

            except Exception as e:
                st.error(f"❌ 风水评估出错: {e}")


# ── 页脚 ──────────────────────────────────────────────

st.markdown("---")
st.markdown("""
<div style="text-align: center; color: var(--text-dim); font-size: 11px; padding: 20px 0; font-family: 'Space Mono', monospace; letter-spacing: 1px;">
    <p style="color: var(--neon-cyan); text-shadow: 0 0 5px rgba(0,243,255,0.3);">贵人阁 — GuiRen Protocol v0.2.0</p>
    <p>磁场编码 · 七政四余 · 紫微斗数 · 八字命理 · 确定性计算 + AI 深度解读</p>
    <p style="margin-top: 8px; color: var(--neon-green);">⚡ Powered by Deterministic Resonance Engine + LLM</p>
</div>
""", unsafe_allow_html=True)
