"""
八字引擎 — 基于 cnlunar 的干支四柱排盘与命理解析

角色: 辅助参考引擎，不参与核心匹配评分
说明: 核心贵人匹配基于七政四余 (QZSY) 体系，八字数据仅作为
      SourceProfile 的辅助字段 (day_master, month_zhi 等)

功能:
  - 干支四柱提取 (年/月/日/时)
  - 五行力量分布计算
  - 十神关系生成
  - 用神/忌神推导 (基于身强身弱法)
  - 纳音五行

依赖: cnlunar (MIT)
输出: BaZiVector
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import cnlunar

from guiren.engines import BaseEngine
from guiren.models import BaZiVector, BirthData


# ── 天干地支常量 ──────────────────────────────────────────

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 天干→五行
GAN_WUXING = {
    "甲": "木", "乙": "木",
    "丙": "火", "丁": "火",
    "戊": "土", "己": "土",
    "庚": "金", "辛": "金",
    "壬": "水", "癸": "水",
}

# 天干阴阳: 0=阳, 1=阴
GAN_YINYANG = {
    "甲": 0, "乙": 1, "丙": 0, "丁": 1, "戊": 0,
    "己": 1, "庚": 0, "辛": 1, "壬": 0, "癸": 1,
}

# 地支→五行
ZHI_WUXING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木",
    "辰": "土", "巳": "火", "午": "火", "未": "土",
    "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 地支藏干 (本气, 中气, 余气) — 权重表
ZHI_CANG_GAN: dict[str, list[tuple[str, float]]] = {
    "子": [("癸", 1.0)],
    "丑": [("己", 0.6), ("辛", 0.1), ("癸", 0.3)],
    "寅": [("甲", 0.6), ("丙", 0.3), ("戊", 0.1)],
    "卯": [("乙", 1.0)],
    "辰": [("戊", 0.6), ("乙", 0.3), ("癸", 0.1)],
    "巳": [("丙", 0.6), ("庚", 0.3), ("戊", 0.1)],
    "午": [("丁", 0.6), ("己", 0.3), ("丙", 0.1)],
    "未": [("己", 0.6), ("丁", 0.3), ("乙", 0.1)],
    "申": [("庚", 0.6), ("壬", 0.3), ("戊", 0.1)],
    "酉": [("辛", 1.0)],
    "戌": [("戊", 0.6), ("辛", 0.3), ("丁", 0.1)],
    "亥": [("壬", 0.6), ("甲", 0.3), ("戊", 0.1)],
}

# 纳音五行 (60甲子)
NAYIN_TABLE = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "炉中火", "丁卯": "炉中火",
    "戊辰": "大林木", "己巳": "大林木", "庚午": "路旁土", "辛未": "路旁土",
    "壬申": "剑锋金", "癸酉": "剑锋金", "甲戌": "山头火", "乙亥": "山头火",
    "丙子": "涧下水", "丁丑": "涧下水", "戊寅": "城头土", "己卯": "城头土",
    "庚辰": "白蜡金", "辛巳": "白蜡金", "壬午": "杨柳木", "癸未": "杨柳木",
    "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹雳火", "己丑": "霹雳火", "庚寅": "松柏木", "辛卯": "松柏木",
    "壬辰": "长流水", "癸巳": "长流水", "甲午": "砂石金", "乙未": "砂石金",
    "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金",
    "甲辰": "覆灯火", "乙巳": "覆灯火", "丙午": "天河水", "丁未": "天河水",
    "戊申": "大驿土", "己酉": "大驿土", "庚戌": "钗钏金", "辛亥": "钗钏金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水",
    "丙辰": "砂中土", "丁巳": "砂中土", "戊午": "天上火", "己未": "天上火",
    "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水",
}

# 五行生克关系
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WUXING_KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}

# 十神关系映射
# (关系, 阴阳同否) → 十神名
TEN_GODS_MAP = {
    ("同", True): "比肩",
    ("同", False): "劫财",
    ("生我", True): "偏印",
    ("生我", False): "正印",
    ("我生", True): "食神",
    ("我生", False): "伤官",
    ("克我", True): "七杀",
    ("克我", False): "正官",
    ("我克", True): "偏财",
    ("我克", False): "正财",
}


# ── 工具函数 ──────────────────────────────────────────


def _get_wuxing_relation(me_wx: str, other_wx: str) -> str:
    """判断五行关系"""
    if me_wx == other_wx:
        return "同"
    if WUXING_SHENG[other_wx] == me_wx:
        return "生我"
    if WUXING_SHENG[me_wx] == other_wx:
        return "我生"
    if WUXING_KE[other_wx] == me_wx:
        return "克我"
    if WUXING_KE[me_wx] == other_wx:
        return "我克"
    return "同"  # fallback


def _get_ten_god(day_master: str, other_gan: str) -> str:
    """计算十神"""
    me_wx = GAN_WUXING[day_master]
    other_wx = GAN_WUXING[other_gan]
    me_yy = GAN_YINYANG[day_master]
    other_yy = GAN_YINYANG[other_gan]
    relation = _get_wuxing_relation(me_wx, other_wx)
    same_yinyang = (me_yy == other_yy)
    return TEN_GODS_MAP.get((relation, same_yinyang), "未知")


def _compute_wuxing_strength(pillars: dict) -> dict[str, float]:
    """
    计算五行力量分布

    规则:
    - 天干本气计1.0分
    - 地支藏干按权重计分 (本气0.6, 中气0.3, 余气0.1)
    - 月令地支的藏干本气权重翻倍 (月令当权)
    - 最后归一化到[0, 1]
    """
    scores = {"木": 0.0, "火": 0.0, "土": 0.0, "金": 0.0, "水": 0.0}

    month_zhi = pillars["月柱"][1]  # 月支 = 月令

    for pillar_name, pillar_val in pillars.items():
        gan = pillar_val[0]
        zhi = pillar_val[1]

        # 天干计分
        scores[GAN_WUXING[gan]] += 1.0

        # 地支藏干计分
        for cang_gan, weight in ZHI_CANG_GAN.get(zhi, []):
            wx = GAN_WUXING[cang_gan]
            # 月令加权: 月柱地支的藏干本气翻倍
            multiplier = 2.0 if (zhi == month_zhi and pillar_name == "月柱") else 1.0
            scores[wx] += weight * multiplier

    # 归一化
    total = sum(scores.values())
    if total > 0:
        scores = {k: round(v / total, 4) for k, v in scores.items()}

    return scores


def _determine_yongshen(day_master: str, wuxing_scores: dict) -> tuple[str, str]:
    """
    推导用神/忌神 (简化版身强身弱法)

    规则:
    - 日主五行 + 生日主的五行 = "日主一方"力量
    - 其余 = "对立方"力量
    - 日主一方 > 0.5 → 身强 → 用克泄(我克/我生)的五行为用神
    - 日主一方 <= 0.5 → 身弱 → 用生扶(生我/同)的五行为用神
    """
    me_wx = GAN_WUXING[day_master]
    # 生我的五行
    sheng_me = [k for k, v in WUXING_SHENG.items() if v == me_wx][0]

    # 日主一方力量 = 同我 + 生我
    my_side = wuxing_scores.get(me_wx, 0) + wuxing_scores.get(sheng_me, 0)

    if my_side > 0.5:
        # 身强 → 喜克泄耗 → 用神为我生/我克中力量较低者
        candidates = {
            WUXING_SHENG[me_wx]: wuxing_scores.get(WUXING_SHENG[me_wx], 0),  # 我生
            WUXING_KE[me_wx]: wuxing_scores.get(WUXING_KE[me_wx], 0),        # 我克
        }
        yong_shen = min(candidates, key=candidates.get)
        ji_shen = sheng_me  # 忌神: 继续生扶日主
    else:
        # 身弱 → 喜生扶 → 用神为生我/同我中力量较低者
        candidates = {
            me_wx: wuxing_scores.get(me_wx, 0),       # 同我
            sheng_me: wuxing_scores.get(sheng_me, 0),  # 生我
        }
        yong_shen = min(candidates, key=candidates.get)
        ji_shen = WUXING_KE[me_wx]  # 忌神: 克我

    return yong_shen, ji_shen


def _compute_ten_gods(day_master: str, pillars: dict) -> dict[str, list[str]]:
    """计算四柱中各干支的十神"""
    result: dict[str, list[str]] = {}

    for pillar_name, pillar_val in pillars.items():
        gan = pillar_val[0]
        zhi = pillar_val[1]
        gods = []

        # 天干十神
        if pillar_name == "日柱":
            gods.append("日主")
        else:
            gods.append(_get_ten_god(day_master, gan))

        # 地支藏干十神 (取本气)
        cang_list = ZHI_CANG_GAN.get(zhi, [])
        if cang_list:
            main_cang = cang_list[0][0]
            gods.append(_get_ten_god(day_master, main_cang))

        result[pillar_name] = gods

    return result


# ── 引擎主类 ──────────────────────────────────────────


class BaZiEngine(BaseEngine):
    """八字四柱排盘引擎"""

    @property
    def school_name(self) -> str:
        return "八字四柱"

    def compute(self, birth_data: BirthData) -> BaZiVector:
        """计算八字四柱并解析命理"""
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

        # 使用 cnlunar 获取四柱
        lunar = cnlunar.Lunar(dt, godType="8char")

        # 提取四柱
        pillars = {
            "年柱": lunar.year8Char,
            "月柱": lunar.month8Char,
            "日柱": lunar.day8Char,
            "时柱": lunar.twohour8Char,
        }

        # 日主
        day_master = pillars["日柱"][0]

        # 五行力量分布
        five_elements = _compute_wuxing_strength(pillars)

        # 十神关系
        ten_gods = _compute_ten_gods(day_master, pillars)

        # 用神/忌神
        yong_shen, ji_shen = _determine_yongshen(day_master, five_elements)

        # 纳音五行
        nayin = {}
        for name, gz in pillars.items():
            nayin[name] = NAYIN_TABLE.get(gz, "未知")

        return BaZiVector(
            four_pillars=pillars,
            day_master=day_master,
            five_elements=five_elements,
            yong_shen=yong_shen,
            ji_shen=ji_shen,
            ten_gods=ten_gods,
            nayin=nayin,
        )
