"""
test_geo_climate.py — 地理气候修正模块测试
"""

import pytest
from guiren.engines.geo_climate import GeoClimateModifier, RegionType, get_geo_modifier


class TestGeoClimateModifier:
    """地理气候修正器测试"""

    def setup_method(self):
        self.geo = GeoClimateModifier()

    # ── 区域判定 ──

    def test_region_tropical(self):
        assert self.geo.get_region(22.0) == RegionType.TROPICAL

    def test_region_subtropical(self):
        assert self.geo.get_region(25.0) == RegionType.SUBTROPICAL

    def test_region_temperate(self):
        assert self.geo.get_region(35.0) == RegionType.TEMPERATE

    def test_region_cold(self):
        assert self.geo.get_region(50.0) == RegionType.COLD

    def test_region_southern(self):
        assert self.geo.get_region(-30.0) == RegionType.SOUTHERN_HEMISPHERE

    # ── 能量修正 ──

    def test_modifier_no_latitude(self):
        result = self.geo.apply_modifier("冬")
        assert result.cold_modifier == 0.0
        assert result.heat_modifier == 0.0

    def test_modifier_cold_winter(self):
        """北方冬天: 寒性加重"""
        result = self.geo.apply_modifier("冬", latitude=45.0)
        assert result.cold_modifier > 0, "北方冬天寒性应加重"
        assert result.region == RegionType.TEMPERATE

    def test_modifier_tropical_summer(self):
        """南方夏天: 火性加重"""
        result = self.geo.apply_modifier("夏", latitude=22.0)
        assert result.heat_modifier > 0, "南方夏天火性应加重"
        assert "水" in result.notes or "燥" in result.notes

    def test_modifier_tropical_winter(self):
        """南方冬天: 寒减轻"""
        result = self.geo.apply_modifier("冬", latitude=22.0)
        assert result.cold_modifier < 0, "南方冬天寒性应减轻"

    # ── 季节修正叠加 ──

    def test_adjust_seasonal_modifier_north_winter(self):
        """北方冬天: base_modifier 应该降低"""
        base = 0.5
        adjusted, notes = self.geo.adjust_seasonal_modifier(base, "冬", latitude=45.0)
        assert adjusted < base, "北方冬天季节修正应降低"

    def test_adjust_seasonal_modifier_south_summer(self):
        """南方夏天: 有修正"""
        base = 0.6
        adjusted, notes = self.geo.adjust_seasonal_modifier(base, "夏", latitude=22.0)
        assert isinstance(adjusted, float)
        assert notes != ""

    # ── 用星调整 ──

    def test_yong_xing_north_winter(self):
        """北方冬天: 应建议增加火暖"""
        adj = self.geo.get_yong_xing_adjustments("冬", latitude=40.0)
        assert "火星" in adj["add"] or "罗睺" in adj["add"] or "太阳" in adj["add"]

    def test_yong_xing_south_summer(self):
        """南方夏天: 应建议增加水润"""
        adj = self.geo.get_yong_xing_adjustments("夏", latitude=22.0)
        assert "水星" in adj["add"] or "月孛" in adj["add"]

    # ── 单例 ──

    def test_singleton(self):
        g1 = get_geo_modifier()
        g2 = get_geo_modifier()
        assert g1 is g2


class TestTianGuanGeoIntegration:
    """测试 tianguan.compute_seasonal_energy 使用 geo_climate 后的正确性"""

    def test_seasonal_energy_with_latitude(self):
        from guiren.engines.tianguan import compute_seasonal_energy

        # 北方冬天
        result = compute_seasonal_energy("水", "子", latitude=40.0)
        assert result.season == "冬"
        assert "火星" in result.yong_xing or "罗睺" in result.yong_xing

    def test_seasonal_energy_no_latitude(self):
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("木", "寅")
        assert result.season == "春"
        assert result.strength_modifier > 0  # 木得令

    def test_seasonal_energy_south_summer(self):
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("火", "午", latitude=22.0)
        assert result.season == "夏"
        assert "南方" in result.notes or "水" in str(result.yong_xing)
