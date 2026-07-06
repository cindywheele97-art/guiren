"""
地理气候修正器 — 全局共享模块

归属: 全局 (非特定引擎)
角色: 根据出生地纬度和季节, 修正能量强弱
使用: QZSY 引擎、BaZi 引擎均可调用

理论依据:
  "不同节气、不同地理位置、不同经纬度, 它的气候都不一样, 能量强弱也不一样"
  "在中国, 南方火会特别旺, 冬天生人在南方还算可以, 如果生在北方就会特别的寒"
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class RegionType(str, Enum):
    """地理区域类型"""
    TROPICAL = "tropical"          # 热带 (< 23.5°N)
    SUBTROPICAL = "subtropical"    # 亚热带 (23.5°-30°N)
    TEMPERATE = "temperate"        # 温带 (30°-45°N)
    COLD = "cold"                  # 寒带 (> 45°N)
    SOUTHERN_HEMISPHERE = "southern"  # 南半球 (特殊处理)


@dataclass
class EnergyModifier:
    """地理气候能量修正"""
    cold_modifier: float       # 寒性修正 (-1.0 ~ +1.0), >0 = 更寒
    heat_modifier: float       # 火性修正 (-1.0 ~ +1.0), >0 = 更热
    region: RegionType         # 区域类型
    notes: str                 # 修正说明


class GeoClimateModifier:
    """
    地理气候能量修正器

    全局可用: 任何引擎需要考虑纬度对能量的影响时, 调用此模块

    经典理论:
    - 北纬30°以上 (长江以北): 寒性+1级
    - 北纬23.5°以下 (华南/热带): 火性+1级
    - 南方火旺: 冬天生人在南方, 寒气减轻
    - 北方水旺: 寒性加重, 更需火暖
    """

    # ── 纬度区间 ──
    TROPICAL_LIMIT = 23.5     # 北回归线
    SUBTROPICAL_LIMIT = 30.0  # 长江流域
    TEMPERATE_LIMIT = 45.0    # 北方边境

    def get_region(self, latitude: float) -> RegionType:
        """根据纬度判断区域类型"""
        if latitude < 0:
            return RegionType.SOUTHERN_HEMISPHERE
        if latitude <= self.TROPICAL_LIMIT:
            return RegionType.TROPICAL
        elif latitude <= self.SUBTROPICAL_LIMIT:
            return RegionType.SUBTROPICAL
        elif latitude <= self.TEMPERATE_LIMIT:
            return RegionType.TEMPERATE
        else:
            return RegionType.COLD

    def apply_modifier(
        self,
        season: str,
        latitude: Optional[float] = None,
    ) -> EnergyModifier:
        """
        根据季节 + 纬度, 计算能量修正

        Args:
            season: 春/夏/秋/冬
            latitude: 出生地纬度 (北半球为正)

        Returns:
            EnergyModifier 修正结果
        """
        cold_mod = 0.0
        heat_mod = 0.0
        notes = ""

        if latitude is None:
            return EnergyModifier(
                cold_modifier=0.0,
                heat_modifier=0.0,
                region=RegionType.TEMPERATE,
                notes="未提供纬度, 不做地理修正",
            )

        region = self.get_region(latitude)

        if region == RegionType.COLD:
            # 北方高纬度: 寒性显著加重
            cold_mod = 0.3
            if season == "冬":
                cold_mod = 0.5
                notes = "北方冬寒极重, 极需火暖 (罗睺/太阳/火星)"
            elif season == "秋":
                cold_mod = 0.2
                notes = "北方秋早入寒, 需火暖辅助"
            elif season == "春":
                cold_mod = 0.1
                notes = "北方春迟, 寒气未尽"
            else:
                heat_mod = -0.1
                notes = "北方夏短但也有燥热"

        elif region == RegionType.TEMPERATE:
            # 长江以北/温带: 适度寒性
            if season == "冬":
                cold_mod = 0.2
                notes = "北方冬寒加重, 更需火暖"
            elif season == "秋":
                cold_mod = 0.1
                notes = "北方秋早入寒"

        elif region == RegionType.SUBTROPICAL:
            # 亚热带: 中性, 不做大幅修正
            if season == "夏":
                heat_mod = 0.1
                notes = "亚热带夏季湿热"

        elif region == RegionType.TROPICAL:
            # 热带/华南: 火性加重
            heat_mod = 0.2
            if season == "夏":
                heat_mod = 0.4
                notes = "南方夏燥更甚, 极需水润 (月孛/水星/月亮)"
            elif season == "冬":
                cold_mod = -0.2
                heat_mod = 0.1
                notes = "南方冬暖, 寒减轻, 不如北方那么需要火"
            elif season == "春":
                heat_mod = 0.1
                notes = "南方春暖, 木气早发"
            else:
                heat_mod = 0.15
                notes = "南方秋金受火制, 金力减弱"

        elif region == RegionType.SOUTHERN_HEMISPHERE:
            # 南半球: 季节反转
            cold_mod = -0.1 if season in ("春", "夏") else 0.1
            heat_mod = 0.1 if season in ("春", "夏") else -0.1
            notes = "南半球季节反转, 需特殊考量"

        return EnergyModifier(
            cold_modifier=round(cold_mod, 2),
            heat_modifier=round(heat_mod, 2),
            region=region,
            notes=notes,
        )

    def adjust_seasonal_modifier(
        self,
        base_modifier: float,
        season: str,
        latitude: Optional[float] = None,
    ) -> tuple[float, str]:
        """
        便捷方法: 在基础季节修正上叠加地理修正

        Args:
            base_modifier: 基础季节能量修正 (来自 tianguan.compute_seasonal_energy)
            season: 春/夏/秋/冬
            latitude: 出生地纬度

        Returns:
            (修正后的 modifier, 修正说明)
        """
        geo = self.apply_modifier(season, latitude)
        adjusted = base_modifier

        if season in ("冬", "秋"):
            # 寒季: 纬度越高, 越寒 → modifier 降低 (更弱)
            adjusted -= geo.cold_modifier
        elif season in ("夏", "春"):
            # 暖季: 纬度越低, 越热 → modifier 视情况而定
            adjusted += geo.heat_modifier - geo.cold_modifier

        return round(adjusted, 2), geo.notes

    def get_yong_xing_adjustments(
        self,
        season: str,
        latitude: Optional[float] = None,
    ) -> dict:
        """
        获取用星调整建议

        返回需要添加或加强的星体
        """
        adjustments: dict = {"add": [], "strengthen": [], "weaken": []}

        if latitude is None:
            return adjustments

        region = self.get_region(latitude)

        if region in (RegionType.COLD, RegionType.TEMPERATE):
            if season in ("冬", "秋"):
                adjustments["add"].extend(["火星", "罗睺", "太阳"])
                adjustments["strengthen"].append("火暖需求加重")
            if season == "秋":
                adjustments["add"].append("火星")  # 北方秋也需火

        elif region == RegionType.TROPICAL:
            if season in ("夏", "春"):
                adjustments["add"].extend(["水星", "月孛", "月亮"])
                adjustments["strengthen"].append("水润需求加重")
            if season == "冬":
                adjustments["weaken"].append("火暖需求减轻")

        return adjustments


# ── 单例 ──

_geo_modifier: Optional[GeoClimateModifier] = None


def get_geo_modifier() -> GeoClimateModifier:
    """获取全局地理气候修正器实例"""
    global _geo_modifier
    if _geo_modifier is None:
        _geo_modifier = GeoClimateModifier()
    return _geo_modifier
