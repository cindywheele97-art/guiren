"""
灵魂矩阵 (Soul Context) — 真实 DB 数据驱动

显示：
1. 深层校准对话（Soul Shaping）— 对话奖励写入 DB
2. 已提取的 Context 标签 — 从 saved_profiles 读取
3. 基础命理引擎状态 — 如果有 profile_json 则解析真实数据
"""
import streamlit as st
from guiren.db.session import get_session
from guiren.db.crud import get_user, get_profiles_by_user
from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg


def render_soul_context(user_id: int = None):
    """渲染 '灵魂矩阵' — 真实数据 + Context 交互"""
    st.markdown("### 🧬 灵魂矩阵 (Context & Profile)")
    st.markdown("<p style='color:var(--text-dim); font-size:14px; margin-bottom:20px;'>你的灵魂是你所有 Context 的总和。系统不仅仅计算你的八字与星盘，更在此基础上捕捉你的偏好、信念和特质，为你绘制独一无二的高维画像。</p>", unsafe_allow_html=True)

    if user_id is None:
        st.warning("请先登录。")
        return

    # ── 从 DB 读取用户和 profiles ──
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            st.error("用户不存在。")
            return
        user_name = user.name
        credits = user.points_balance
        profiles = get_profiles_by_user(db, user_id)

        # 提取命理数据（如果有保存的 profile）
        engine_data = None
        if profiles:
            for p in profiles:
                if p.profile_json and "bazi" in p.profile_json:
                    engine_data = p.profile_json
                    break

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("#### 💬 深层校准 (Soul Shaping)")
        st.info(f"通过对话交出你的 Context，获取 {cfg.earn_rewards.get('task_verify_match', 5)} Credits 的能量。")

        # 聊天界面
        if "soul_chat" not in st.session_state:
            st.session_state.soul_chat = [
                {"role": "agent", "content": f"你好，{user_name}。我注意到你刚进入这个低熵网络。能聊聊是什么驱动你来到这里的吗？"}
            ]

        chat_container = st.container(height=300)
        with chat_container:
            for msg in st.session_state.soul_chat:
                if msg["role"] == "agent":
                    st.markdown(f"🤖 **GuiRen Agent**: {msg['content']}")
                else:
                    st.markdown(f"👤 **You**: {msg['content']}")

        user_input = st.text_input("回答 (长程对谈)...", key="soul_input_field")
        if st.button("发送并提取 Context", key="soul_send_btn"):
            if user_input:
                st.session_state.soul_chat.append({"role": "user", "content": user_input})

                # 简单关键词提取为 Context 标签
                extracted_tag = user_input[:10] + "..." if len(user_input) > 10 else user_input
                if "user_contexts" not in st.session_state:
                    st.session_state.user_contexts = []
                st.session_state.user_contexts.append(extracted_tag)

                # 奖励积分
                reward = cfg.earn_rewards.get("task_verify_match", 5)
                with get_session() as db:
                    u = get_user(db, user_id)
                    if u:
                        u.points_balance += reward

                st.session_state.soul_chat.append({
                    "role": "agent",
                    "content": f"已将这段感悟编码进你的磁场中。网络拓扑已更新。奖励 +{reward} Credits。"
                })
                st.rerun()

    with col2:
        st.markdown("#### 🧩 已提取的低熵标签 (Context Slots)")

        # 合并 session state 和 DB profiles 中的标签
        context_tags = list(st.session_state.get("user_contexts", []))

        # 从 DB profiles 提取标签
        if engine_data:
            bazi = engine_data.get("bazi", {})
            if bazi:
                day_master = bazi.get("day_master", "")
                yong_shen = bazi.get("yong_shen", "")
                if day_master:
                    context_tags.append(f"日主:{day_master}")
                if yong_shen:
                    context_tags.append(f"喜用:{yong_shen}")

            source = engine_data.get("source", {})
            if source:
                ming_star = source.get("ming_zhu_star", "")
                if ming_star:
                    context_tags.append(f"命主星:{ming_star}")

        if not context_tags:
            context_tags = ["新用户", "等待校准"]

        st.write("这些是目前捕捉到、并用于百万 Token 黑盒碰撞的标签槽位：")

        for ctx in context_tags:
            st.markdown(f"""
            <span style="display:inline-block; background:rgba(43, 108, 176, 0.2);
            border:1px solid #2b6cb0; padding:4px 12px; margin:4px; border-radius:15px; font-size:13px; color:#63b3ed;">
            {ctx}
            </span>
            """, unsafe_allow_html=True)

        st.write("---")
        st.markdown("#### 🔮 基础命理引擎状态")

        if engine_data:
            bazi = engine_data.get("bazi", {})
            source = engine_data.get("source", {})
            pillars = bazi.get("four_pillars", {})
            pillar_str = " ".join(
                "".join(pillars.get(k, ("", "")))
                for k in ["年柱", "月柱", "日柱", "时柱"]
            )
            st.markdown(f"""
            - 🌲 **八字**: {pillar_str}，日主 {bazi.get('day_master', '?')}
            - ⚖️ **用神**: {bazi.get('yong_shen', '?')}
            - 🧬 **命主星**: {source.get('ming_zhu_star', '?')} ({source.get('ming_zhu_wuxing', '?')})
            - 💪 **强势星**: {', '.join(source.get('strong_stars', [])) or '无'}
            """)
        else:
            st.markdown("""
            - 🌲 **八字**: 未生成 — 请在原始面板中运行排盘
            - 🌟 **紫微**: 待接入
            - 🪐 **七政**: 待接入
            """)
            st.caption("💡 运行 `guiren profile --user-id N` 或在原始面板生成排盘后，这里将自动显示你的命理引擎数据。")

        # ── 保存 profiles 列表 ──
        if profiles:
            st.markdown("---")
            st.markdown("#### 📂 已保存的画像")
            for p in profiles:
                label = p.label or "未命名"
                birth = p.birth_data_json or {}
                bday = birth.get("birthday", "?")
                st.markdown(f"- **{label}**: {bday}")
