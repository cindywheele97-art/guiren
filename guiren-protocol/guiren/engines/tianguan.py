"""
天官化曜系统 + 四时能量修正 — QZSY (七政四余) 体系子模块

归属: 七政四余 (QZSY) 体系
角色: 贵人匹配的核心分析层，基于七政四余的天官赋理论
注意: 本模块不属于八字 (BaZi) 体系

数据来源:
  - 第15-18课: 天官赋甲乙丙丁戊己庚辛壬癸化曜规则
  - 第10-11课: 四时论 (春夏秋冬令星/恩星/用星)
  - 第2课/第14课: 太阳/28宿与方位特征

术语:
  化曜 (HuaYao): 根据年干将11颗星体映射为十神 (正官/正财/伤官等)
  令星 (LingStar): 当令之星, 月份决定的最旺星
  恩星 (EnStar): 生命主之星, 命主需要的能量
  用星 (YongStar): 季节+地理决定的最需要的能量
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


# ── 十一曜名称 ──────────────────────────────────────────
# 七政: 太阳 月亮 金星 木星 水星 火星 土星
# 四余: 罗睺 计都 月孛 紫炁

ELEVEN_BODIES = [
    "太阳", "月亮", "金星", "木星", "水星", "火星", "土星",
    "罗睺", "计都", "月孛", "紫炁",
]

# 十神名称
TEN_GODS_NAMES = [
    "正官", "正财", "伤官", "劫财", "食神",
    "七杀", "正印", "偏印", "偏财", "比肩",
]


# ── 天官化曜表 ──────────────────────────────────────────
# 年干 → {十神: 星体}
# 从第15-18课案例推导并验证

TIANGUAN_HUAYAO: dict[str, dict[str, str]] = {
    "甲": {
        "正官": "土星", "正财": "火星", "伤官": "水星", "劫财": "金星",
        "食神": "月亮", "七杀": "月孛", "正印": "罗睺", "偏印": "计都",
        "偏财": "紫炁", "比肩": "木星",
    },
    "乙": {
        "正官": "金星", "正财": "紫炁", "伤官": "土星", "劫财": "火星",
        "食神": "水星", "七杀": "月亮", "正印": "月孛", "偏印": "罗睺",
        "偏财": "计都", "比肩": "木星",
    },
    "丙": {
        "正官": "罗睺", "正财": "紫炁", "伤官": "月亮", "劫财": "水星",
        "食神": "计都", "七杀": "月孛", "正印": "火星", "偏印": "土星",
        "偏财": "金星", "比肩": "太阳",
    },
    "丁": {
        "正官": "计都", "正财": "水星", "伤官": "土星", "劫财": "木星",
        "食神": "月亮", "七杀": "罗睺", "正印": "火星", "偏印": "月孛",
        "偏财": "紫炁", "比肩": "太阳",
    },
    "戊": {
        "正官": "月孛", "正财": "罗睺", "伤官": "紫炁", "劫财": "月亮",
        "食神": "计都", "七杀": "水星", "正印": "土星", "偏印": "火星",
        "偏财": "金星", "比肩": "太阳",
    },
    "己": {
        "正官": "月亮", "正财": "计都", "伤官": "金星", "劫财": "水星",
        "食神": "月孛", "七杀": "紫炁", "正印": "罗睺", "偏印": "土星",
        "偏财": "火星", "比肩": "太阳",
    },
    "庚": {
        "正官": "金星", "正财": "月孛", "伤官": "罗睺", "劫财": "紫炁",
        "食神": "计都", "七杀": "月亮", "正印": "水星", "偏印": "火星",
        "偏财": "土星", "比肩": "太阳",
    },
    "辛": {
        "正官": "木星", "正财": "火星", "伤官": "计都", "劫财": "土星",
        "食神": "罗睺", "七杀": "金星", "正印": "水星", "偏印": "月孛",
        "偏财": "月亮", "比肩": "紫炁",
    },
    "壬": {
        "正官": "火星", "正财": "土星", "伤官": "月亮", "劫财": "金星",
        "食神": "月孛", "七杀": "水星", "正印": "罗睺", "偏印": "计都",
        "偏财": "紫炁", "比肩": "太阳",
    },
    "癸": {
        "正官": "水星", "正财": "金星", "伤官": "月孛", "劫财": "火星",
        "食神": "月亮", "七杀": "土星", "正印": "计都", "偏印": "罗睺",
        "偏财": "紫炁", "比肩": "太阳",
    },
}

# ── 贵人神煞表 (QZSY) ─────────────────────────────────────────

# 天贵 (男贵人 / 大贵人) - 根据年干查星体 (对应七政四余)
TIANGUI_MAP: dict[str, str] = {
    "甲": "月亮", "乙": "水星", "丙": "紫炁", "丁": "计都", "戊": "罗睺",
    "己": "火星", "庚": "月孛", "辛": "木星", "壬": "金星", "癸": "土星",
}

# 玉贵 (女贵人 / 夜贵人) - 根据年干查地支 (对应宫位)
YUGUI_MAP: dict[str, str] = {
    "甲": "丑", "乙": "子", "丙": "亥", "丁": "酉", "戊": "未",
    "己": "申", "庚": "未", "辛": "午", "壬": "巳", "癸": "卯",
}



# ── 反向查找: 星体在某年干下的化曜 ─────────────────────────

def get_star_huayao(year_gan: str, star_name: str) -> Optional[str]:
    """查询某星在某年干下的化曜 (十神角色)"""
    table = TIANGUAN_HUAYAO.get(year_gan)
    if not table:
        return None
    for god_name, body_name in table.items():
        if body_name == star_name:
            return god_name
    return None


def get_huayao_star(year_gan: str, god_name: str) -> Optional[str]:
    """查询某年干下某种十神对应哪颗星"""
    table = TIANGUAN_HUAYAO.get(year_gan)
    if not table:
        return None
    return table.get(god_name)


# ── 命宫主五行 → 恩星/难星 ──────────────────────────────────
# 果老星宗基底: 命宫主(五行) → 恩星五行(生我) → 难星五行(克我)

WUXING_SHENG_MAP = {"木": "水", "火": "木", "土": "火", "金": "土", "水": "金"}
WUXING_KE_MAP = {"木": "金", "火": "水", "土": "木", "金": "火", "水": "土"}
WUXING_SHENG_FROM_ME = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WUXING_KE_FROM_ME = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}

# 星体 → 五行映射
STAR_WUXING = {
    "太阳": "火", "月亮": "水", "金星": "金", "木星": "木",
    "水星": "水", "火星": "火", "土星": "土",
    "罗睺": "火",  # 罗睺属火(暖), 但为余奴性质特殊
    "计都": "土",  # 计都属土(冷)
    "月孛": "水",  # 月孛属水(阴)
    "紫炁": "木",  # 紫炁属木(孤)
}


# ── 四季能量系统 ──────────────────────────────────────────

@dataclass
class SeasonalEnergy:
    """四季能量修正结果"""
    season: str              # 春/夏/秋/冬
    ling_xing: str           # 令星 (当令五行)
    yong_xing: list[str]     # 用星 (需要的星体)
    ji_xing: list[str]       # 忌星 (怕的星体)
    strength_modifier: float # 命宫主强弱修正 (-1.0~+1.0)
    notes: str               # 解读备注


# 月支 → 季节映射
MONTH_ZHI_SEASON = {
    "寅": "春", "卯": "春",
    "辰": "春",  # 季春, 土旺
    "巳": "夏", "午": "夏",
    "未": "夏",  # 季夏, 土旺
    "申": "秋", "酉": "秋",
    "戌": "秋",  # 季秋, 土旺
    "亥": "冬", "子": "冬",
    "丑": "冬",  # 季冬, 土旺
}

# 季节 → 令星五行
SEASON_LING_WUXING = {
    "春": "木", "夏": "火", "秋": "金", "冬": "水",
}


def compute_seasonal_energy(
    ming_zhu_wuxing: str,
    month_zhi: str,
    latitude: Optional[float] = None,
) -> SeasonalEnergy:
    """
    根据命宫主五行 + 出生月份 + 出生纬度, 计算四时能量修正

    核心规则 (第10-11课):
    - 春生人(寅卯月): 木当令, 用火罗日暖, 忌金克
    - 夏生人(巳午未月): 火当令, 用水孛润泽, 忌燥土
    - 秋生人(申酉月): 金当令, 用水孛泄秀 或 火暖(视南北)
    - 冬生人(亥子丑月): 水当令, 用火罗日暖(必须!), 忌更寒

    地理修正:
    - 北纬30°以上(长江以北): 寒性+1级
    - 北纬23°以下(华南/热带): 火性+1级
    """
    season = MONTH_ZHI_SEASON.get(month_zhi, "春")
    ling_wuxing = SEASON_LING_WUXING[season]

    # 基础用星/忌星 (按季节决定)
    yong_xing: list[str] = []
    ji_xing: list[str] = []
    modifier = 0.0
    notes = ""

    if season == "春":
        # 春: 木当令, 需火暖以生发
        yong_xing = ["火星", "罗睺", "太阳"]
        ji_xing = ["金星"]
        notes = "春木初生, 宜见火暖. 寅月之木最怕金克"
        # 命主是木 → 得令旺
        if ming_zhu_wuxing == "木":
            modifier = 0.6
        elif ming_zhu_wuxing == "火":
            modifier = 0.3  # 有木生
        elif ming_zhu_wuxing == "金":
            modifier = -0.4  # 被木克
        elif ming_zhu_wuxing == "土":
            modifier = -0.2  # 木克土
        elif ming_zhu_wuxing == "水":
            modifier = 0.1  # 水生木, 泄气

    elif season == "夏":
        # 夏: 火当令, 需水润泽
        yong_xing = ["水星", "月孛", "月亮"]
        ji_xing = ["土星"]  # 燥土更燥
        notes = "夏火炎炎, 天干地燥, 必须见水"
        if ming_zhu_wuxing == "火":
            modifier = 0.6
        elif ming_zhu_wuxing == "土":
            modifier = 0.3  # 火生土
        elif ming_zhu_wuxing == "水":
            modifier = -0.5  # 被火克
        elif ming_zhu_wuxing == "金":
            modifier = -0.4  # 火克金
        elif ming_zhu_wuxing == "木":
            modifier = 0.1  # 木生火, 泄气

    elif season == "秋":
        # 秋: 金当令, 需水泄秀 或 火暖
        yong_xing = ["水星", "月孛"]  # 基本用水泄秀
        ji_xing = ["火星"]  # 秋金遇火刚烈
        notes = "秋金当令, 宜用水泄秀"
        if ming_zhu_wuxing == "金":
            modifier = 0.6
        elif ming_zhu_wuxing == "水":
            modifier = 0.3  # 金生水
        elif ming_zhu_wuxing == "木":
            modifier = -0.5  # 金克木
        elif ming_zhu_wuxing == "火":
            modifier = -0.2  # 秋火弱
        elif ming_zhu_wuxing == "土":
            modifier = 0.1

    elif season == "冬":
        # 冬: 水当令, 必须见火暖
        yong_xing = ["火星", "罗睺", "太阳"]  # 冬天必须用火暖!
        ji_xing = ["水星", "月孛"]  # 水更寒, 忌
        notes = "冬天极寒, 必须朝阳见火罗. 水当令却不一定为用"
        if ming_zhu_wuxing == "水":
            modifier = 0.5  # 得令但寒
        elif ming_zhu_wuxing == "金":
            modifier = 0.1  # 金生水, 泄气
        elif ming_zhu_wuxing == "火":
            modifier = -0.4  # 被水克
        elif ming_zhu_wuxing == "木":
            modifier = -0.3  # 冬木休
        elif ming_zhu_wuxing == "土":
            modifier = -0.1  # 冬土冻

    # ── 地理纬度修正 (委托给全局 geo_climate 模块) ──
    if latitude is not None:
        from guiren.engines.geo_climate import get_geo_modifier
        geo = get_geo_modifier()
        modifier, geo_notes = geo.adjust_seasonal_modifier(modifier, season, latitude)
        if geo_notes:
            notes += f". {geo_notes}"

        # 地理用星调整
        adjustments = geo.get_yong_xing_adjustments(season, latitude)
        for star in adjustments.get("add", []):
            if star not in yong_xing:
                yong_xing.append(star)

    return SeasonalEnergy(
        season=season,
        ling_xing=ling_wuxing,
        yong_xing=yong_xing,
        ji_xing=ji_xing,
        strength_modifier=round(modifier, 2),
        notes=notes,
    )


# ── 同络组提取 ──────────────────────────────────────────

@dataclass
class TongLuoGroup:
    """同络星组: 黄经差≤1°的星体聚合"""
    stars: list[str]           # 星体名称列表
    center_longitude: float    # 组中心黄经
    spread: float              # 组内最大角距
    wuxing_mix: list[str]      # 组内五行混合


def extract_tongluo_groups(
    positions: dict[str, float],
    max_orb: float = 1.0,
) -> list[TongLuoGroup]:
    """
    从星体位置中提取同络组

    同络 (TongLuo): 黄经差 ≤ max_orb 的星体视为同络
    同络 > 同宫 > 同秀 > 三方拱照 (缘分深度递减)

    Args:
        positions: {星体名: 黄经度数}
        max_orb: 最大容许度 (默认1.0°, 严格同络)

    Returns:
        同络组列表
    """
    names = list(positions.keys())
    n = len(names)
    if n < 2:
        return []

    # 构建邻接关系: 任意两星黄经差 ≤ max_orb 则连边
    adj: dict[int, set[int]] = {i: set() for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            diff = abs(positions[names[i]] - positions[names[j]]) % 360
            if diff > 180:
                diff = 360 - diff
            if diff <= max_orb:
                adj[i].add(j)
                adj[j].add(i)

    # Union-Find 提取连通分量
    visited = set()
    groups: list[TongLuoGroup] = []

    for start in range(n):
        if start in visited:
            continue
        if not adj[start]:
            continue  # 孤立星不算组

        # BFS
        queue = [start]
        component = []
        while queue:
            node = queue.pop(0)
            if node in visited:
                continue
            visited.add(node)
            component.append(node)
            for neighbor in adj[node]:
                if neighbor not in visited:
                    queue.append(neighbor)

        if len(component) < 2:
            continue

        # 构建组
        star_names = [names[i] for i in component]
        lons = [positions[names[i]] for i in component]
        center = sum(lons) / len(lons)

        # 计算组内最大角距
        max_spread = 0.0
        for i_idx in range(len(lons)):
            for j_idx in range(i_idx + 1, len(lons)):
                d = abs(lons[i_idx] - lons[j_idx]) % 360
                if d > 180:
                    d = 360 - d
                max_spread = max(max_spread, d)

        wuxing_mix = [STAR_WUXING.get(s, "?") for s in star_names]

        groups.append(TongLuoGroup(
            stars=star_names,
            center_longitude=round(center % 360, 2),
            spread=round(max_spread, 2),
            wuxing_mix=wuxing_mix,
        ))

    return groups


# ── 朝阳判定 ──────────────────────────────────────────

def is_chaoyang(star_lon: float, sun_lon: float) -> bool:
    """
    判断星体是否朝阳 (向太阳靠近)

    朝阳: 星体在太阳前方(黄经)且差距在合理范围内
    "朝阳不论弱" — 朝阳之星即使在弱季也有力

    标准: 星体黄经在太阳前方 0~30° 内
    """
    diff = (star_lon - sun_lon) % 360
    return 0 < diff <= 30


def is_retrograde_toward_sun(star_lon: float, sun_lon: float) -> bool:
    """
    判断星体是否逆行向日

    逆行向日: 星体在太阳后方但逆行靠近
    "水星逆行向日, 不说则已一说惊人"
    """
    diff = (sun_lon - star_lon) % 360
    return 0 < diff <= 20


# ── 星体互克关系 ──────────────────────────────────────────

def check_star_relation(star_a: str, star_b: str) -> str:
    """
    检查两颗星的五行生克关系

    Returns: "生" | "克" | "被生" | "被克" | "同" | "无"
    """
    wx_a = STAR_WUXING.get(star_a)
    wx_b = STAR_WUXING.get(star_b)
    if not wx_a or not wx_b:
        return "无"
    if wx_a == wx_b:
        return "同"
    if WUXING_SHENG_FROM_ME.get(wx_a) == wx_b:
        return "生"
    if WUXING_SHENG_MAP.get(wx_a) == wx_b:
        return "被生"
    if WUXING_KE_FROM_ME.get(wx_a) == wx_b:
        return "克"
    if WUXING_KE_MAP.get(wx_a) == wx_b:
        return "被克"
    return "无"
