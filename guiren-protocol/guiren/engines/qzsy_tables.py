"""
二十八宿数据表 — 融合 Horosa-Web + xuan-qizhengsiyu 精确数据

数据来源:
  - Horosa-Web: guo74.py (SuDeg), const.py (Su28WuXing, Su28Animal, LIST_FIXED_SU28)
  - xuan-qizhengsiyu: qi_zheng_si_yu_constant_resources.dart (精确度数)
  - qizheng-tool: mansions.py (简化方案, 仅作参考)

坐标系统:
  默认使用黄道回归制古宿矫正 (ZodiacTropicalCorrectedClassicStarsInnSystemMapper)
  以太阳春分点为坐标零点 (戌宫0度, 黄经0度)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


# ── 二十八宿枚举 ────────────────────────────────────────────


class Mansion(str, Enum):
    """二十八宿"""
    JIAO = "角"   # 角木蛟
    KANG = "亢"   # 亢金龙
    DI   = "氐"   # 氐土貉
    FANG = "房"   # 房日兔
    XIN  = "心"   # 心月狐
    WEI  = "尾"   # 尾火虎
    JI   = "箕"   # 箕水豹
    DOU  = "斗"   # 斗木獬
    NIU  = "牛"   # 牛金牛
    NV   = "女"   # 女土蝠
    XU   = "虚"   # 虚日鼠
    WEI2 = "危"   # 危月燕 (用WEI2避免与尾宿冲突)
    SHI  = "室"   # 室火猪
    BI2  = "壁"   # 壁水獝 (用BI2避免与毕宿冲突)
    KUI  = "奎"   # 奎木狼
    LOU  = "娄"   # 娄金狗
    WEI3 = "胃"   # 胃土雉
    MAO  = "昴"   # 昴日鸡
    BI   = "毕"   # 毕月乌
    ZI   = "觜"   # 觜火猴
    SHEN = "参"   # 参水猿
    JING = "井"   # 井木犴
    GUI  = "鬼"   # 鬼金羊
    LIU  = "柳"   # 柳土獐
    XING = "星"   # 星日马
    ZHANG = "张"  # 张月鹿
    YI   = "翼"   # 翼火蛇
    ZHEN = "轸"   # 轸水蚓


# ── 七曜/四德枚举 ────────────────────────────────────────────


class WuXing(str, Enum):
    """五行"""
    MU  = "木"   # 木
    HUO = "火"   # 火
    TU  = "土"   # 土
    JIN = "金"   # 金
    SHUI = "水"  # 水


# ── 四方/七宿分组 ────────────────────────────────────────────


class Direction(str, Enum):
    """四象方位"""
    EAST  = "东方青龙"   # 角亢氐房心尾箕
    NORTH = "北方玄武"   # 斗牛女虚危室壁
    WEST  = "西方白虎"   # 奎娄胃昴毕觜参
    SOUTH = "南方朱雀"   # 井鬼柳星张翼轸


# ── 二十八宿数据结构 ────────────────────────────────────────────


@dataclass(frozen=True)
class MansionInfo:
    """单个宿的完整信息"""
    name: str                    # 中文名
    mansion: Mansion             # 枚举值
    wuxing: WuXing               # 五行
    animal: str                  # 禽名 (完整,如 "木蛟")
    direction: Direction         # 四象方位
    # 古典度数 (Horosa-Web guo74.py SuDeg, 斗柄法)
    classical_width_deg: float
    # 黄道回归制古宿矫正 精确度数 (xuan-qizhengsiyu)
    corrected_start_deg: float   # 起始黄经度
    corrected_width_deg: float   # 宿宽度
    # Swiss Ephemeris 距星 ID (Horosa-Web flatlib const.py)
    swe_fixed_star: str


# ── 完整二十八宿数据 ────────────────────────────────────────────

# 顺序: 从角宿开始,东方青龙→北方玄武→西方白虎→南方朱雀
# 注: corrected 数据取自 xuan-qizhengsiyu ZodiacTropicalCorrectedClassicStarsInnSystemMapper

MANSIONS: list[MansionInfo] = [
    # ─── 东方青龙 ───
    MansionInfo("角", Mansion.JIAO,  WuXing.MU,   "木蛟", Direction.EAST,
                12.0, 201.30, 12.80, "Spica"),
    MansionInfo("亢", Mansion.KANG,  WuXing.JIN,  "金龙", Direction.EAST,
                9.0,  214.10, 8.90,  ",kaVir"),
    MansionInfo("氐", Mansion.DI,    WuXing.TU,   "土貉", Direction.EAST,
                17.0, 223.00, 16.30, "Zubenelgenubi"),
    MansionInfo("房", Mansion.FANG,  WuXing.HUO,  "日兔", Direction.EAST,
                7.0,  239.30, 5.40,  ",piSco"),
    MansionInfo("心", Mansion.XIN,   WuXing.SHUI, "月狐", Direction.EAST,
                12.0, 244.70, 6.40,  "Alniyat"),
    MansionInfo("尾", Mansion.WEI,   WuXing.HUO,  "火虎", Direction.EAST,
                9.0,  251.10, 18.60, ",epSco"),
    MansionInfo("箕", Mansion.JI,    WuXing.SHUI, "水豹", Direction.EAST,
                10.25, 269.70, 10.70, "Alnasl"),

    # ─── 北方玄武 ───
    MansionInfo("斗", Mansion.DOU,   WuXing.MU,   "木獬", Direction.NORTH,
                22.0, 280.40, 23.80, ",phSgr"),
    MansionInfo("牛", Mansion.NIU,   WuXing.JIN,  "金牛", Direction.NORTH,
                9.0,  304.20, 7.90,  "Dabih"),
    MansionInfo("女", Mansion.NV,    WuXing.TU,   "土蝠", Direction.NORTH,
                10.0, 312.10, 10.90, "Albali"),
    MansionInfo("虚", Mansion.XU,    WuXing.HUO,  "日鼠", Direction.NORTH,
                14.0, 323.00, 9.40,  "Sadalsuud"),
    MansionInfo("危", Mansion.WEI2,  WuXing.SHUI, "月燕", Direction.NORTH,
                9.0,  332.40, 15.30, "Sadalmelik"),
    MansionInfo("室", Mansion.SHI,   WuXing.HUO,  "火猪", Direction.NORTH,
                20.0, 347.70, 15.80, "Markab"),
    MansionInfo("壁", Mansion.BI2,   WuXing.SHUI, "水獝", Direction.NORTH,
                15.0, 3.50,   8.90,  "Alpheratz"),

    # ─── 西方白虎 ───
    MansionInfo("奎", Mansion.KUI,   WuXing.MU,   "木狼", Direction.WEST,
                12.0, 12.40, 17.60,  ",zeAnd"),
    MansionInfo("娄", Mansion.LOU,   WuXing.JIN,  "金狗", Direction.WEST,
                15.0, 30.00, 10.40,  "Sheratan"),
    MansionInfo("胃", Mansion.WEI3,  WuXing.TU,   "土雉", Direction.WEST,
                11.0, 40.40, 14.80,  ",41Ari"),
    MansionInfo("昴", Mansion.MAO,   WuXing.HUO,  "日鸡", Direction.WEST,
                15.0, 55.20, 12.10,  "Electra"),
    MansionInfo("毕", Mansion.BI,    WuXing.SHUI, "月乌", Direction.WEST,
                15.0, 67.30, 15.80,  ",epTau"),
    MansionInfo("觜", Mansion.ZI,    WuXing.HUO,  "火猴", Direction.WEST,
                6.0,  83.10, 1.00,   "Bellatrix"),
    MansionInfo("参", Mansion.SHEN,  WuXing.SHUI, "水猿", Direction.WEST,
                9.0,  84.10, 11.80,  "Mintaka"),

    # ─── 南方朱雀 ───
    MansionInfo("井", Mansion.JING,  WuXing.MU,   "木犴", Direction.SOUTH,
                29.0, 95.90,  30.50, "Tejat"),
    MansionInfo("鬼", Mansion.GUI,   WuXing.JIN,  "金羊", Direction.SOUTH,
                5.0,  126.40, 2.90,  ",etCnc"),
    MansionInfo("柳", Mansion.LIU,   WuXing.TU,   "土獐", Direction.SOUTH,
                18.0, 129.30, 15.30, ",deHya"),
    MansionInfo("星", Mansion.XING,  WuXing.HUO,  "日马", Direction.SOUTH,
                13.0, 144.60, 5.90,  "Alphard"),
    MansionInfo("张", Mansion.ZHANG, WuXing.SHUI, "月鹿", Direction.SOUTH,
                13.0, 150.50, 15.00, ",nuHya"),
    MansionInfo("翼", Mansion.YI,    WuXing.HUO,  "火蛇", Direction.SOUTH,
                13.0, 165.50, 18.70, "Alkes"),
    MansionInfo("轸", Mansion.ZHEN,  WuXing.SHUI, "水蚓", Direction.SOUTH,
                16.0, 184.20, 17.10, ",gaCrv"),
]

# 快速查找字典
MANSION_BY_NAME: dict[str, MansionInfo] = {m.name: m for m in MANSIONS}
MANSION_BY_ENUM: dict[Mansion, MansionInfo] = {m.mansion: m for m in MANSIONS}

# ── 立春参数 (Horosa-Web guo74.py) ────────────────────────────

LICUN_PARAMS = {
    "yaoguang_star": "Alkaid",   # 瑶光 (北斗七星破军星)
    "offset_deg": 38,            # 偏移度数
    "start_sign": "Scorpio",     # 从天蝎座 (房宿) 开始
    # 斗柄法宿序: 从房宿开始
    "su_order": [
        "房", "心", "尾", "箕", "斗", "牛", "女", "虚", "危", "室", "壁", "奎", "娄", "胃",
        "昴", "毕", "觜", "参", "井", "鬼", "柳", "星", "张", "翼", "轸", "角", "亢", "氐",
    ],
}


# ── 五行生克关系 ────────────────────────────────────────────


WUXING_SHENG: dict[WuXing, WuXing] = {
    WuXing.MU:   WuXing.HUO,   # 木生火
    WuXing.HUO:  WuXing.TU,    # 火生土
    WuXing.TU:   WuXing.JIN,   # 土生金
    WuXing.JIN:  WuXing.SHUI,  # 金生水
    WuXing.SHUI: WuXing.MU,    # 水生木
}

WUXING_KE: dict[WuXing, WuXing] = {
    WuXing.MU:   WuXing.TU,    # 木克土
    WuXing.TU:   WuXing.SHUI,  # 土克水
    WuXing.SHUI: WuXing.HUO,   # 水克火
    WuXing.HUO:  WuXing.JIN,   # 火克金
    WuXing.JIN:  WuXing.MU,    # 金克木
}


# ── 七政 (七曜) 映射 ────────────────────────────────────────────

# Swiss Ephemeris 天体 ID
SWE_PLANET_IDS: dict[str, int] = {
    "太阳": 0,   # SE_SUN
    "月亮": 1,   # SE_MOON
    "水星": 2,   # SE_MERCURY
    "金星": 3,   # SE_VENUS
    "火星": 4,   # SE_MARS
    "木星": 5,   # SE_JUPITER
    "土星": 6,   # SE_SATURN
}


# ── 四余计算参数 ────────────────────────────────────────────

# 罗睺 = 月球升交点 (TRUE_NODE in Swiss Ephemeris, ID=11)
# 计都 = 罗睺 + 180°
# 月孛 = 月球远地点 (MEAN_APOG in Swiss Ephemeris, ID=12)
# 紫炁 = 授时历算法, 28年周期
SWE_FOUR_EXTRAS = {
    "罗睺": {"swe_id": 11, "method": "swe_true_node"},
    "计都": {"swe_id": None, "method": "rahu_plus_180"},
    "月孛": {"swe_id": 12, "method": "swe_mean_apog"},
    "紫炁": {"swe_id": None, "method": "shoushi_algorithm"},
}

# 紫炁授时历参数 (来自 qizheng-tool four_remnants.py)
ZIQI_PARAMS = {
    "period_years": 28,
    "ref_epoch_jd": 2190684.0,  # 1280-12-14 (元·授时历历元)
    "ancient_degrees_per_year": 360.0 / 28,  # ~12.857°/年
}


# ── 相位角度定义 ────────────────────────────────────────────

ASPECTS = {
    "合": 0,     # conjunction
    "六合": 60,  # sextile
    "刑": 90,    # square
    "三合": 120, # trine
    "冲": 180,   # opposition
}

ASPECT_ORBS = {
    "合": 8.0,
    "六合": 6.0,
    "刑": 8.0,
    "三合": 8.0,
    "冲": 8.0,
}


def find_mansion(longitude: float) -> MansionInfo:
    """
    根据黄经度数查找所在二十八宿

    使用黄道回归制古宿矫正坐标:
    遍历每个宿的 [corrected_start_deg, corrected_start_deg + corrected_width_deg) 区间

    Args:
        longitude: 黄经度数 (0-360)

    Returns:
        所在宿的 MansionInfo
    """
    longitude = longitude % 360

    for m in MANSIONS:
        start = m.corrected_start_deg
        end = (start + m.corrected_width_deg) % 360

        if start < end:
            # 正常区间
            if start <= longitude < end:
                return m
        else:
            # 跨0度区间 (如壁宿 3.50 → 12.40)
            if longitude >= start or longitude < end:
                return m

    # 不应到达此处, 但作为后备返回角宿
    return MANSION_BY_NAME["角"]


def mansion_position(longitude: float) -> tuple[MansionInfo, float]:
    """
    返回所在宿及宿内度数

    Args:
        longitude: 黄经度数 (0-360)

    Returns:
        (MansionInfo, 宿内度数)
    """
    m = find_mansion(longitude)
    offset = (longitude - m.corrected_start_deg) % 360
    if offset > m.corrected_width_deg:
        offset = 0.0
    return m, round(offset, 2)
