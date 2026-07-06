"""
紫微斗数引擎 — 基于 cnlunar + iztro 算法的 Python 实现

功能:
  - 命宫/身宫定位
  - 五行局计算
  - 14主星安星 (紫微系 + 天府系)
  - 12宫布局
  - 四化飞星

算法参考: iztro (MIT) TypeScript 实现
农历数据: cnlunar (MIT)

输出: ZiWeiVector
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import cnlunar

from guiren.engines import BaseEngine
from guiren.models import BirthData, ZiWeiVector, Gender


# ── 常量 ──────────────────────────────────────────

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 12 宫名 (从命宫开始逆时针排列)
PALACE_NAMES = [
    "命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄",
    "迁移", "交友", "事业", "田宅", "福德", "父母",
]

# 五虎遁: 年干 → 寅月天干
TIGER_RULE = {
    "甲": "丙", "己": "丙",
    "乙": "戊", "庚": "戊",
    "丙": "庚", "辛": "庚",
    "丁": "壬", "壬": "壬",
    "戊": "甲", "癸": "甲",
}

# 五行局 (天干取数 + 地支取数 → 五行局)
# 天干取数: 甲乙=1, 丙丁=2, 戊己=3, 庚辛=4, 壬癸=5
# 地支取数: 子午丑未=1, 寅申卯酉=2, 辰戌巳亥=3
# 干支数之和 mod 5 (若>5则减5直到<=5): 1=木三局, 2=金四局, 3=水二局, 4=火六局, 5=土五局
FIVE_ELEMENTS_CLASS_MAP = {1: ("木三局", 3), 2: ("金四局", 4), 3: ("水二局", 2), 4: ("火六局", 6), 5: ("土五局", 5)}

GAN_NUMBER = {"甲": 1, "乙": 1, "丙": 2, "丁": 2, "戊": 3, "己": 3, "庚": 4, "辛": 4, "壬": 5, "癸": 5}
ZHI_NUMBER = {"子": 1, "丑": 1, "寅": 2, "卯": 2, "辰": 3, "巳": 3, "午": 1, "未": 1, "申": 2, "酉": 2, "戌": 3, "亥": 3}

# 紫微系列星 (紫微逆行安星)
ZIWEI_STARS = ["紫微", "天机", "", "太阳", "武曲", "天同", "", "", "廉贞"]
# 天府系列星 (天府顺行安星)
TIANFU_STARS = ["天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "", "", "", "破军"]

# 14 主星全集
ALL_MAJOR_STARS = ["紫微", "天机", "太阳", "武曲", "天同", "廉贞",
                   "天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军"]

# 四化表 (按年干)
# 格式: {年干: [化禄星, 化权星, 化科星, 化忌星]}
SIHUA_TABLE = {
    "甲": ["廉贞", "破军", "武曲", "太阳"],
    "乙": ["天机", "天梁", "紫微", "太阴"],
    "丙": ["天同", "天机", "文昌", "廉贞"],
    "丁": ["太阴", "天同", "天机", "巨门"],
    "戊": ["贪狼", "太阴", "右弼", "天机"],
    "己": ["武曲", "贪狼", "天梁", "文曲"],
    "庚": ["太阳", "武曲", "太阴", "天同"],
    "辛": ["巨门", "太阳", "文曲", "文昌"],
    "壬": ["天梁", "紫微", "左辅", "武曲"],
    "癸": ["破军", "巨门", "太阴", "贪狼"],
}

# 命主星 (按命宫地支)
SOUL_STAR = {
    "子": "贪狼", "丑": "巨门", "寅": "禄存", "卯": "文曲",
    "辰": "廉贞", "巳": "武曲", "午": "破军", "未": "武曲",
    "申": "廉贞", "酉": "文曲", "戌": "禄存", "亥": "巨门",
}

# 身主星 (按年支)
BODY_STAR = {
    "子": "火星", "丑": "天相", "寅": "天梁", "卯": "天同",
    "辰": "文昌", "巳": "天机", "午": "火星", "未": "天相",
    "申": "天梁", "酉": "天同", "戌": "文昌", "亥": "天机",
}


# ── 工具函数 ──────────────────────────────────────────


def _fix_index(idx: int, length: int = 12) -> int:
    """确保索引在 [0, length) 范围内循环"""
    return ((idx % length) + length) % length


def _get_time_index(hour: int) -> int:
    """将小时转换为时辰索引 (0~12)"""
    if hour == 23:
        return 12  # 晚子时
    return ((hour + 1) // 2) % 12


def _get_five_elements_class(gan: str, zhi: str) -> tuple[str, int]:
    """计算五行局"""
    total = GAN_NUMBER[gan] + ZHI_NUMBER[zhi]
    while total > 5:
        total -= 5
    return FIVE_ELEMENTS_CLASS_MAP[total]


def _get_soul_body_index(lunar_month: int, time_index: int) -> tuple[int, int]:
    """
    计算命宫和身宫的索引 (以寅宫为0)

    命宫: 寅起正月, 顺数至生月, 逆数生时
    身宫: 寅起正月, 顺数至生月, 顺数生时
    """
    # 月份索引 (正月=0, 从寅宫开始)
    month_idx = lunar_month - 1

    # 时辰地支索引
    time_zhi_idx = _fix_index(time_index)

    # 命宫索引 = 月份 - 时辰 (逆数时辰)
    soul_index = _fix_index(month_idx - time_zhi_idx)
    # 身宫索引 = 月份 + 时辰 (顺数时辰)
    body_index = _fix_index(month_idx + time_zhi_idx)

    return soul_index, body_index


def _get_ziwei_index(lunar_day: int, five_elements_value: int) -> int:
    """
    起紫微星诀:
    用五行局数除农历日数, 商数从寅宫前走,
    余数不为0则循环加偏移量直到整除,
    偏移量奇逆偶顺。
    """
    offset = 0
    while True:
        divisor = lunar_day + offset
        quotient = divisor // five_elements_value
        remainder = divisor % five_elements_value
        if remainder == 0:
            break
        offset += 1

    quotient = quotient % 12
    ziwei_idx = quotient - 1

    if offset % 2 == 0:
        ziwei_idx += offset
    else:
        ziwei_idx -= offset

    return _fix_index(ziwei_idx)


def _place_major_stars(ziwei_idx: int) -> dict[int, list[str]]:
    """安14主星到12宫"""
    stars: dict[int, list[str]] = {i: [] for i in range(12)}

    # 紫微系列: 紫微逆行安星
    for i, star_name in enumerate(ZIWEI_STARS):
        if star_name:
            idx = _fix_index(ziwei_idx - i)
            stars[idx].append(star_name)

    # 天府系列: 天府与紫微对称, 天府顺行安星
    tianfu_idx = _fix_index(12 - ziwei_idx)
    for i, star_name in enumerate(TIANFU_STARS):
        if star_name:
            idx = _fix_index(tianfu_idx + i)
            stars[idx].append(star_name)

    return stars


# ── 引擎主类 ──────────────────────────────────────────


class ZiWeiEngine(BaseEngine):
    """紫微斗数排盘引擎"""

    @property
    def school_name(self) -> str:
        return "紫微斗数"

    def compute(self, birth_data: BirthData) -> ZiWeiVector:
        """计算紫微斗数星盘"""
        # 解析日期时间
        if birth_data.solar_datetime:
            dt = birth_data.solar_datetime
        else:
            parts = birth_data.birthday.split("-")
            time_parts = birth_data.birthtime.split(":")
            dt = datetime(
                int(parts[0]), int(parts[1]), int(parts[2]),
                int(time_parts[0]), int(time_parts[1])
            )

        # 使用 cnlunar 获取农历数据
        lunar = cnlunar.Lunar(dt, godType="8char")
        lunar_month = lunar.lunarMonth
        lunar_day = lunar.lunarDay
        year_gan = lunar.year8Char[0]
        year_zhi = lunar.year8Char[1]

        # 时辰索引
        time_index = _get_time_index(dt.hour)

        # 1. 定命宫身宫
        soul_index, body_index = _get_soul_body_index(lunar_month, time_index)

        # 命宫地支 (soul_index=0 → 寅, 1 → 卯, ...)
        soul_zhi = DI_ZHI[_fix_index(soul_index + 2, 12)]  # 寅=2

        # 命宫天干 (五虎遁)
        tiger_start = TIGER_RULE[year_gan]
        tiger_start_idx = TIAN_GAN.index(tiger_start)
        soul_gan = TIAN_GAN[_fix_index(tiger_start_idx + soul_index, 10)]

        # 2. 定五行局
        fec_name, fec_value = _get_five_elements_class(soul_gan, soul_zhi)

        # 3. 定紫微星位置
        ziwei_idx = _get_ziwei_index(lunar_day, fec_value)

        # 4. 安14主星
        star_map = _place_major_stars(ziwei_idx)

        # 5. 排12宫
        palaces = []
        ming_gong_data = {}
        major_stars_list = []

        for i in range(12):
            palace_name = PALACE_NAMES[_fix_index(i - soul_index)]
            palace_zhi = DI_ZHI[_fix_index(i + 2, 12)]
            palace_gan_idx = _fix_index(tiger_start_idx + i, 10)
            palace_gan = TIAN_GAN[palace_gan_idx]

            stars_in_palace = star_map.get(i, [])
            is_body = (i == body_index)

            palace_data = {
                "宫名": palace_name,
                "天干": palace_gan,
                "地支": palace_zhi,
                "主星": stars_in_palace,
                "是身宫": is_body,
            }
            palaces.append(palace_data)

            # 命宫特殊处理
            if _fix_index(i - soul_index) == 0:
                ming_gong_data = {
                    "宫位": f"{palace_gan}{palace_zhi}",
                    "主星": stars_in_palace,
                    "五行局": fec_name,
                    "命主": SOUL_STAR.get(soul_zhi, ""),
                    "身主": BODY_STAR.get(year_zhi, ""),
                }
                major_stars_list = stars_in_palace.copy()

        # 6. 四化飞星
        sihua_stars = SIHUA_TABLE.get(year_gan, ["", "", "", ""])
        si_hua = {
            "化禄": sihua_stars[0],
            "化权": sihua_stars[1],
            "化科": sihua_stars[2],
            "化忌": sihua_stars[3],
        }

        # 如果命宫无主星, 借对宫
        if not major_stars_list:
            opposite_idx = _fix_index(soul_index + 6)
            major_stars_list = star_map.get(opposite_idx, [])

        return ZiWeiVector(
            ming_gong=ming_gong_data,
            palaces=palaces,
            si_hua=si_hua,
            major_stars=major_stars_list,
        )
