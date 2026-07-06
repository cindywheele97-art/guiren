"""
贵人阁前端 — 报告展示组件

渲染 LLM 生成的 Markdown 报告，配以精致的排版和样式。
"""

import streamlit as st


def render_report(report_markdown: str, title: str = "分析报告") -> None:
    """渲染 LLM 报告"""
    if not report_markdown:
        st.info("📝 报告尚未生成，请点击上方按钮开始。")
        return

    st.markdown(f"""
    <div class="report-container">
        {_md_to_styled_html(report_markdown)}
    </div>
    """, unsafe_allow_html=True)

    # 下载按钮
    st.download_button(
        label="📥 下载报告 (Markdown)",
        data=report_markdown,
        file_name=f"guiren_report_{title}.md",
        mime="text/markdown",
    )


def _md_to_styled_html(md_text: str) -> str:
    """简单的 MD 转 HTML (Streamlit 本身就支持 Markdown，这里做增强)"""
    # 直接用 Streamlit 渲染，但包在容器里
    return md_text


def render_report_simple(report_markdown: str) -> None:
    """简单模式渲染报告"""
    if not report_markdown:
        st.info("📝 等待报告生成...")
        return

    st.markdown("---")
    st.markdown(report_markdown)
    st.markdown("---")


def render_engine_result(result: dict, title: str = "引擎数据") -> None:
    """以卡片形式展示引擎原始结果"""
    with st.expander(f"📊 {title} (引擎原始数据)", expanded=False):
        for key, value in result.items():
            if isinstance(value, (list, dict)):
                st.json({key: value})
            else:
                st.markdown(f"**{key}**: `{value}`")
