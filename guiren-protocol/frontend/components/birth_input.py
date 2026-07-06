"""
贵人阁前端 — 出生信息输入组件

统一的出生信息收集 UI，可在所有 Tab 中复用。
"""

import streamlit as st
from datetime import date, time


def birth_input_form(key_prefix: str = "main", show_title: bool = True) -> dict:
    """
    渲染出生信息表单，返回 dict

    Returns:
        {
            "birthday": "1990-03-15",
            "birthtime": "14:30",
            "birthplace": "广州",
            "gender": "male",
            "calendar": "auto",
            "latitude": 23.13,
            "longitude": 113.26,
        }
    """
    if show_title:
        st.markdown("#### 📋 出生信息")

    col1, col2 = st.columns(2)
    with col1:
        birthday = st.date_input(
            "出生日期",
            value=date(1990, 1, 1),
            min_value=date(1900, 1, 1),
            max_value=date(2025, 12, 31),
            key=f"{key_prefix}_birthday",
        )
    with col2:
        birthtime = st.time_input(
            "出生时间",
            value=time(12, 0),
            key=f"{key_prefix}_birthtime",
        )

    col3, col4 = st.columns(2)
    with col3:
        birthplace = st.text_input(
            "出生地点",
            value="北京",
            key=f"{key_prefix}_birthplace",
            placeholder="如: 广州、上海、New York",
        )
    with col4:
        gender = st.selectbox(
            "性别",
            options=["male", "female"],
            format_func=lambda x: "男 ♂" if x == "male" else "女 ♀",
            key=f"{key_prefix}_gender",
        )

    # 高级选项 (折叠)
    with st.expander("⚙️ 高级选项", expanded=False):
        calendar = st.selectbox(
            "历法",
            options=["auto", "solar", "lunar"],
            format_func=lambda x: {"auto": "自动检测", "solar": "公历", "lunar": "农历"}[x],
            key=f"{key_prefix}_calendar",
        )
        col5, col6 = st.columns(2)
        with col5:
            latitude = st.number_input(
                "纬度",
                value=39.9,
                min_value=-90.0,
                max_value=90.0,
                step=0.1,
                key=f"{key_prefix}_lat",
            )
        with col6:
            longitude = st.number_input(
                "经度",
                value=116.4,
                min_value=-180.0,
                max_value=180.0,
                step=0.1,
                key=f"{key_prefix}_lon",
            )

    return {
        "birthday": birthday.strftime("%Y-%m-%d"),
        "birthtime": birthtime.strftime("%H:%M"),
        "birthplace": birthplace,
        "gender": gender,
        "calendar": calendar,
        "latitude": latitude if latitude != 39.9 else None,
        "longitude": longitude if longitude != 116.4 else None,
    }
