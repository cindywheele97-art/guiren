"""
七政四余引擎 — 基于 pyswisseph + Horosa-Web/xuan-qizhengsiyu 融合算法

核心功能:
  1. 七政计算: 使用 pyswisseph 获取日月五星真实黄经位置
  2. 四余计算: 罗睺(TRUE_NODE), 计都(罗睺+180°), 月孛(MEAN_APOG), 紫炁(授时历)
  3. 28宿映射: 使用 xuan-qizhengsiyu 的精确度数 (黄道回归制古宿矫正)
  4. 相位计算: 合/六合/刑/三合/冲

参考实现:
  - Horosa-Web guo74.py: virtualSu28() 斗柄法算法
  - xuan-qizhengsiyu: 精确28宿度数数据
  - qizheng-tool four_remnants.py: 紫炁授时历算法

依赖: pyswisseph (GPL)
输出: QZSYVector
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Optional

from guiren.engines import BaseEngine
from guiren.engines.qzsy_tables import (
    ASPECTS,
    ASPECT_ORBS,
    MANSION_BY_NAME,
    SWE_FOUR_EXTRAS,
    SWE_PLANET_IDS,
    ZIQI_PARAMS,
    MansionInfo,
    find_mansion,
    mansion_position,
)
from guiren.models import BirthData, QZSYVector

try:
    import swisseph as swe
except ImportError:
    swe = None  # Graceful fallback for environments without pyswisseph


class QZSYEngine(BaseEngine):
    """七政四余排盘引擎 — 核心差异化模块"""

    def __init__(self):
        if swe is not None:
            swe.set_ephe_path(None)  # 使用内置星历

    @property
    def school_name(self) -> str:
        return "七政四余"

    def compute(self, birth_data: BirthData) -> QZSYVector:
        """
        完整七政四余计算流程:
        1. 解析出生时间 → Julian Day
        2. 计算七政 (日月金木水火土) 黄经位置
        3. 计算四余 (罗睺/计都/月孛/紫炁) 位置
        4. 映射所有星体到二十八宿
        5. 检测星体间相位关系
        """
        if swe is None:
            return QZSYVector()

        # Step 1: 解析出生时间
        jd = self._birth_to_jd(birth_data)
        if jd is None:
            return QZSYVector()

        # Step 2: 计算七政位置
        planet_positions = self._compute_seven_planets(jd)

        # Step 3: 计算四余位置
        four_extras = self._compute_four_extras(jd)

        # Step 4: 映射到28宿
        mansion_28 = self._map_to_mansions(planet_positions, four_extras)

        # Step 5: 计算相位
        all_positions = {**planet_positions, **four_extras}
        aspects = self._compute_aspects(all_positions)

        # Step 6: 计算宫位 (简化: 基于黄经度数的12宫)
        house_system = self._compute_houses(jd, birth_data)

        return QZSYVector(
            planet_positions=planet_positions,
            four_extras=four_extras,
            mansion_28=mansion_28,
            aspects=aspects,
            house_system=house_system,
        )

    # ── 内部方法 ──────────────────────────────────────────

    def _birth_to_jd(self, birth_data: BirthData) -> Optional[float]:
        """将出生数据转换为 Julian Day Number"""
        try:
            # 解析 YYYY-MM-DD 格式
            parts = birth_data.birthday.split("-")
            year = int(parts[0])
            month = int(parts[1])
            day = int(parts[2])

            # 解析 HH:MM 格式
            time_parts = birth_data.birthtime.split(":")
            hour = int(time_parts[0])
            minute = int(time_parts[1])

            # 时间转小数
            ut_hour = hour + minute / 60.0

            # 计算 Julian Day (UT)
            jd = swe.julday(year, month, day, ut_hour)
            return jd
        except (ValueError, IndexError, AttributeError):
            return None

    def _compute_seven_planets(self, jd: float) -> dict[str, float]:
        """
        计算七政 (日月金木水火土) 真实黄经位置

        使用 swe.calc_ut() 获取每个行星的黄经度数
        """
        positions: dict[str, float] = {}

        for name, planet_id in SWE_PLANET_IDS.items():
            try:
                # flags: SEFLG_SWIEPH (2) = use Swiss Ephemeris
                result = swe.calc_ut(jd, planet_id, 2)
                # result[0] = [longitude, latitude, distance, ...]
                longitude = result[0][0] if isinstance(result[0], (list, tuple)) else result[0]
                positions[name] = round(longitude, 4)
            except Exception:
                positions[name] = 0.0

        return positions

    def _compute_four_extras(self, jd: float) -> dict[str, float]:
        """
        计算四余位置

        罗睺: swe.calc_ut(jd, SE_TRUE_NODE)  — 月球升交点
        计都: 罗睺 + 180°
        月孛: swe.calc_ut(jd, SE_MEAN_APOG)  — 月球远地点
        紫炁: 授时历算法 — 28年周期
        """
        extras: dict[str, float] = {}

        # 罗睺 (Rahu / North Node = TRUE_NODE, id=11)
        try:
            result = swe.calc_ut(jd, 11, 2)
            rahu_lon = result[0][0] if isinstance(result[0], (list, tuple)) else result[0]
            extras["罗睺"] = round(rahu_lon, 4)
        except Exception:
            rahu_lon = 0.0
            extras["罗睺"] = 0.0

        # 计都 (Ketu / South Node = Rahu + 180°)
        extras["计都"] = round((rahu_lon + 180.0) % 360, 4)

        # 月孛 (Lilith / Mean Apogee, id=12)
        try:
            result = swe.calc_ut(jd, 12, 2)
            apog_lon = result[0][0] if isinstance(result[0], (list, tuple)) else result[0]
            extras["月孛"] = round(apog_lon, 4)
        except Exception:
            extras["月孛"] = 0.0

        # 紫炁 (Purple Clouds — 授时历算法)
        extras["紫炁"] = round(self._compute_ziqi(jd), 4)

        return extras

    def _compute_ziqi(self, jd: float) -> float:
        """
        紫炁计算 — 授时历算法

        算法来自 qizheng-tool four_remnants.py:
        紫炁以28年为一周期, 参考历元为元·授时历元年 (1280-12-14)
        每年运行约 12.857° (360/28)

        紫炁不是真实天文天体, 是古典占星虚拟点。

        公式:
            elapsed_years = (jd - ref_epoch_jd) / 365.25
            ancient_deg = elapsed_years * degrees_per_year
            longitude = ancient_deg % 360
        """
        ref_jd = ZIQI_PARAMS["ref_epoch_jd"]
        period = ZIQI_PARAMS["period_years"]

        elapsed_days = jd - ref_jd
        elapsed_years = elapsed_days / 365.25

        # 紫炁每年走 360/28 ≈ 12.857°
        deg_per_year = 360.0 / period
        longitude = (elapsed_years * deg_per_year) % 360

        return longitude

    def _map_to_mansions(
        self,
        planet_positions: dict[str, float],
        four_extras: dict[str, float],
    ) -> dict[str, dict]:
        """
        将所有星体位置映射到二十八宿

        使用 qzsy_tables.mansion_position() 进行精确映射

        返回格式:
        {
            "太阳": {"mansion": "角", "degree": 5.23, "wuxing": "木", "animal": "木蛟"},
            ...
        }
        """
        result: dict[str, dict] = {}

        all_positions = {**planet_positions, **four_extras}

        for name, longitude in all_positions.items():
            mansion_info, offset = mansion_position(longitude)
            result[name] = {
                "mansion": mansion_info.name,
                "degree": offset,
                "wuxing": mansion_info.wuxing.value,
                "animal": mansion_info.animal,
                "longitude": longitude,
            }

        return result

    def _compute_aspects(self, positions: dict[str, float]) -> list[dict]:
        """
        计算星体间的相位关系

        检测的相位: 合(0°)、六合(60°)、刑(90°)、三合(120°)、冲(180°)
        每种相位有对应的容许度 (orb)
        """
        aspects: list[dict] = []
        names = list(positions.keys())

        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                name_a = names[i]
                name_b = names[j]
                lon_a = positions[name_a]
                lon_b = positions[name_b]

                # 计算角距
                diff = abs(lon_a - lon_b) % 360
                if diff > 180:
                    diff = 360 - diff

                # 检测每种相位
                for aspect_name, aspect_angle in ASPECTS.items():
                    orb = ASPECT_ORBS[aspect_name]
                    if abs(diff - aspect_angle) <= orb:
                        aspects.append({
                            "body_a": name_a,
                            "body_b": name_b,
                            "aspect": aspect_name,
                            "angle": round(diff, 2),
                            "orb": round(abs(diff - aspect_angle), 2),
                        })
                        break  # 每对星体只取最近的相位

        return aspects

    def _compute_houses(
        self, jd: float, birth_data: BirthData
    ) -> dict:
        """
        计算宫位系统

        简化实现: 使用等宫制 (Whole Sign)
        以 ASC 所在星座为命宫，顺推12宫
        """
        # 十二地支宫位名称
        gong_names = [
            "命宫", "财帛", "兄弟", "田宅", "男女", "奴仆",
            "夫妻", "疾厄", "迁移", "官禄", "福德", "相貌",
        ]

        # 获取纬度用于 ASC 计算
        lat = birth_data.latitude or 23.13  # 默认广州纬度
        lon = birth_data.longitude or 113.26

        try:
            # 计算 ASC (上升点)
            houses, ascmc = swe.houses(jd, lat, lon, b'W')  # Whole Sign
            asc = ascmc[0]

            # 以 ASC 所在星座为第一宫
            asc_sign = int(asc / 30) % 12

            result = {
                "asc": round(asc, 2),
                "mc": round(ascmc[1], 2),
                "system": "whole_sign",
            }

            # 各宫宫首度数
            for i, name in enumerate(gong_names):
                sign_idx = (asc_sign + i) % 12
                result[name] = {
                    "cusp": sign_idx * 30,
                    "sign_index": sign_idx,
                }

            return result
        except Exception:
            return {"system": "whole_sign", "error": "计算失败"}
