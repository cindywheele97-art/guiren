"""
frontend/components/report_panel.py — 📊 AI 命理报告面板

Agent Terminal 的第五个 Tab：
- 选择报告类型（命盘/匹配/择日/风水）
- 从已保存的 Profile 中选取目标
- 一键生成 LLM 增强报告
- 查看历史报告
"""

import streamlit as st
from datetime import datetime


def render_report_panel(user_id: int):
    """渲染 AI 报告生成面板"""

    st.markdown("""
    <div style="
        text-align: center; padding: 10px 0;
        border: 1px solid rgba(0,255,136,0.15);
        border-radius: 12px;
        background: rgba(0,255,136,0.03);
        margin-bottom: 20px;
    ">
        <span style="font-size: 28px;">📊</span>
        <span style="font-size: 18px; color: var(--text-primary); font-weight: 600; margin-left: 8px;">
            AI 命理深度报告
        </span>
        <p style="color: var(--text-dim); font-size: 12px; margin-top: 4px;">
            LLM 增强 · 古籍 RAG · 多维分析 · 50 Credits/次
        </p>
    </div>
    """, unsafe_allow_html=True)

    report_tab, history_tab = st.tabs(["✨ 生成报告", "📜 历史报告"])

    with report_tab:
        _render_generate_section(user_id)

    with history_tab:
        _render_history_section(user_id)


def _render_generate_section(user_id: int):
    """报告生成区域"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user

    # 获取用户余额
    with get_session() as db:
        user = get_user(db, user_id)
        balance = user.points_balance if user else 0

    # 余额提示
    if balance < 50:
        st.warning(f"⚠️ 当前余额 {balance} Credits，AI 报告需要 50 Credits。请先签到或充值。")

    report_type = st.selectbox(
        "报告类型",
        options=["profile", "match"],
        format_func=lambda x: {
            "profile": "📜 个人命盘解读 (ai_report: 50 Credits)",
            "match": "🤝 贵人匹配分析 (ai_report: 50 Credits)",
        }.get(x, x),
        key="report_type_select",
    )

    if report_type == "profile":
        _render_profile_report_form(user_id)
    elif report_type == "match":
        _render_match_report_form(user_id)


def _render_profile_report_form(user_id: int):
    """个人报告表单"""

    # 从 DB 加载已保存的 profiles
    saved_profiles = _load_saved_profiles(user_id)

    if saved_profiles:
        st.markdown("##### 从已存画像生成")
        selected = st.selectbox(
            "选择画像",
            options=saved_profiles,
            format_func=lambda p: f"{p['label']} ({p['birthday']})",
            key="profile_report_select",
        )

        if st.button("🚀 生成 AI 报告", key="gen_profile_report", type="primary"):
            _generate_profile_report_from_saved(user_id, selected)
            return

    # 手动输入
    st.markdown("##### 或手动输入")
    with st.form("profile_report_form"):
        col1, col2 = st.columns(2)
        with col1:
            birthday = st.text_input("出生日期", placeholder="1990-01-15")
            birthtime = st.text_input("出生时间", placeholder="14:30")
        with col2:
            birthplace = st.text_input("出生地", placeholder="北京")
            gender = st.selectbox("性别", ["male", "female"])

        submitted = st.form_submit_button("🚀 生成 AI 报告", type="primary")

        if submitted and birthday and birthtime and birthplace:
            _generate_profile_report_manual(
                user_id, birthday, birthtime, birthplace, gender
            )


def _render_match_report_form(user_id: int):
    """匹配报告表单"""
    st.markdown("##### 输入两人信息")
    with st.form("match_report_form"):
        st.markdown("**Person A**")
        col_a1, col_a2 = st.columns(2)
        with col_a1:
            a_birthday = st.text_input("A 出生日期", placeholder="1990-01-15", key="a_bd")
            a_birthtime = st.text_input("A 出生时间", placeholder="14:30", key="a_bt")
        with col_a2:
            a_birthplace = st.text_input("A 出生地", placeholder="北京", key="a_bp")
            a_gender = st.selectbox("A 性别", ["male", "female"], key="a_g")

        st.markdown("---")
        st.markdown("**Person B**")
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            b_birthday = st.text_input("B 出生日期", placeholder="1992-06-20", key="b_bd")
            b_birthtime = st.text_input("B 出生时间", placeholder="08:15", key="b_bt")
        with col_b2:
            b_birthplace = st.text_input("B 出生地", placeholder="上海", key="b_bp")
            b_gender = st.selectbox("B 性别", ["male", "female"], key="b_g")

        submitted = st.form_submit_button("🚀 生成匹配报告", type="primary")

        if submitted and a_birthday and b_birthday:
            _generate_match_report(
                user_id,
                dict(birthday=a_birthday, birthtime=a_birthtime, birthplace=a_birthplace, gender=a_gender),
                dict(birthday=b_birthday, birthtime=b_birthtime, birthplace=b_birthplace, gender=b_gender),
            )


def _generate_profile_report_from_saved(user_id: int, saved_profile: dict):
    """从已保存画像生成报告"""
    import json
    with st.spinner("🔮 AI 正在深度分析命理数据..."):
        try:
            from guiren.encoder import MagneticFieldEncoder
            from guiren.report.generator import get_report_generator
            from guiren.agent.distribution import DistributionManager
            from guiren.db.session import get_session

            # 1. 计费
            with get_session() as db:
                mgr = DistributionManager(db)
                success, spent, commission, msg = mgr.spend_and_commission(user_id, "ai_report")
                if not success:
                    st.error(f"❌ {msg}")
                    return

            # 2. 生成画像
            profile = MagneticFieldEncoder.from_birth(
                birthday=saved_profile["birthday"],
                birthtime=saved_profile.get("birthtime", "12:00"),
                birthplace=saved_profile.get("birthplace", "北京"),
                gender=saved_profile.get("gender", "male"),
            )

            # 3. 生成报告
            gen = get_report_generator()
            report_md = gen.generate_profile_report(profile)

            # 4. 显示
            if spent > 0:
                st.success(f"💰 已扣除 {spent} Credits")
            else:
                st.info("🎁 首次免费体验")
            st.markdown("---")
            st.markdown(report_md)

        except Exception as e:
            st.error(f"报告生成失败: {e}")


def _generate_profile_report_manual(user_id, birthday, birthtime, birthplace, gender):
    """手动输入生成报告"""
    with st.spinner("🔮 AI 正在深度分析命理数据..."):
        try:
            from guiren.encoder import MagneticFieldEncoder
            from guiren.report.generator import get_report_generator
            from guiren.agent.distribution import DistributionManager
            from guiren.db.session import get_session

            # 计费
            with get_session() as db:
                mgr = DistributionManager(db)
                success, spent, commission, msg = mgr.spend_and_commission(user_id, "ai_report")
                if not success:
                    st.error(f"❌ {msg}")
                    return

            profile = MagneticFieldEncoder.from_birth(
                birthday=birthday,
                birthtime=birthtime,
                birthplace=birthplace,
                gender=gender,
            )

            gen = get_report_generator()
            report_md = gen.generate_profile_report(profile)

            if spent > 0:
                st.success(f"💰 已扣除 {spent} Credits")
            else:
                st.info("🎁 首次免费体验")
            st.markdown("---")
            st.markdown(report_md)

        except Exception as e:
            st.error(f"报告生成失败: {e}")


def _generate_match_report(user_id, person_a: dict, person_b: dict):
    """生成匹配报告"""
    with st.spinner("🔮 AI 正在深度分析双人贵人关系..."):
        try:
            from guiren.encoder import MagneticFieldEncoder
            from guiren.matcher import GuirenDetector
            from guiren.report.generator import get_report_generator
            from guiren.agent.distribution import DistributionManager
            from guiren.db.session import get_session

            # 计费
            with get_session() as db:
                mgr = DistributionManager(db)
                success, spent, commission, msg = mgr.spend_and_commission(user_id, "ai_report")
                if not success:
                    st.error(f"❌ {msg}")
                    return

            profile_a = MagneticFieldEncoder.from_birth(**person_a)
            profile_b = MagneticFieldEncoder.from_birth(**person_b)

            detector = GuirenDetector()
            result = detector.compute_bidirectional(profile_a, profile_b)

            gen = get_report_generator()
            report_md = gen.generate_match_report(result, profile_a, profile_b)

            if spent > 0:
                st.success(f"💰 已扣除 {spent} Credits")
            else:
                st.info("🎁 首次免费体验")
            st.markdown("---")
            st.markdown(report_md)

        except Exception as e:
            st.error(f"报告生成失败: {e}")


def _load_saved_profiles(user_id: int) -> list:
    """从 DB 加载用户已保存的画像"""
    try:
        from guiren.db.session import get_session
        from guiren.db.models import SavedProfile
        import json

        with get_session() as db:
            profiles = (
                db.query(SavedProfile)
                .filter(SavedProfile.user_id == user_id)
                .order_by(SavedProfile.created_at.desc())
                .limit(10)
                .all()
            )
            result = []
            for p in profiles:
                data = json.loads(p.profile_json) if isinstance(p.profile_json, str) else p.profile_json
                birth = data.get("birth_data", {})
                result.append({
                    "id": p.id,
                    "label": p.label or f"画像 #{p.id}",
                    "birthday": birth.get("birthday", "未知"),
                    "birthtime": birth.get("birthtime", "12:00"),
                    "birthplace": birth.get("birthplace", "未知"),
                    "gender": birth.get("gender", "male"),
                })
            return result
    except Exception:
        return []


def _render_history_section(user_id: int):
    """渲染历史报告列表"""
    try:
        from guiren.db.session import get_session
        from guiren.db.models import Report

        with get_session() as db:
            reports = (
                db.query(Report)
                .filter(Report.user_id == user_id)
                .order_by(Report.created_at.desc())
                .limit(20)
                .all()
            )

            if not reports:
                st.info("📭 暂无历史报告，生成您的第一份 AI 命理报告吧！")
                return

            for r in reports:
                type_icons = {
                    "profile": "📜",
                    "match": "🤝",
                    "date": "📅",
                    "fengshui": "🏠",
                }
                icon = type_icons.get(r.report_type, "📊")
                created = r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "未知"
                with st.expander(f"{icon} {r.title} — {created}"):
                    st.markdown(r.report_markdown or "（报告内容为空）")

    except Exception as e:
        st.info(f"📭 历史报告功能需要数据库支持: {e}")

