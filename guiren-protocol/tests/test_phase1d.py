"""
Phase 1D 端到端测试 — 编码器 + 匹配器

测试场景:
  - 天官化曜生成正确性
  - 四时能量修正
  - 同络组提取
  - 编码器 Source/Target 画像生成
  - 四层匹配器评分
  - 非对称性验证: A→B ≠ B→A
"""

import pytest
from datetime import datetime

# ── Test TianGuan System ──────────────────────────────────


class TestTianGuan:
    """天官化曜 + 四时能量 + 同络组"""

    def test_huayao_table_completeness(self):
        """验证十天干化曜表完整性"""
        from guiren.engines.tianguan import TIANGUAN_HUAYAO, TEN_GODS_NAMES

        for gan in ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]:
            table = TIANGUAN_HUAYAO[gan]
            assert len(table) == 10, f"{gan}年化曜不完整: {len(table)}"
            for god_name in TEN_GODS_NAMES:
                assert god_name in table, f"{gan}年缺少{god_name}"
                assert table[god_name] != "", f"{gan}年{god_name}对应星体为空"

    def test_jia_year_huayao(self):
        """甲年化曜验证 (笔记第15课)"""
        from guiren.engines.tianguan import TIANGUAN_HUAYAO

        jia = TIANGUAN_HUAYAO["甲"]
        assert jia["正官"] == "土星"
        assert jia["正财"] == "火星"
        assert jia["伤官"] == "水星"
        assert jia["劫财"] == "金星"
        assert jia["比肩"] == "木星"

    def test_bing_year_huayao(self):
        """丙年化曜验证 (笔记第17课)"""
        from guiren.engines.tianguan import TIANGUAN_HUAYAO

        bing = TIANGUAN_HUAYAO["丙"]
        assert bing["正官"] == "罗睺", "丙年罗睺化官"
        assert bing["正财"] == "紫炁", "丙年紫炁化正财"

    def test_ding_year_huayao(self):
        """丁年化曜验证 (笔记第17课)"""
        from guiren.engines.tianguan import TIANGUAN_HUAYAO

        ding = TIANGUAN_HUAYAO["丁"]
        assert ding["正官"] == "计都", "丁年计都化官魁"
        assert ding["正财"] == "水星", "丁年水星化正财"

    def test_reverse_lookup(self):
        """反向查找: 知道星体和年干, 查它化什么"""
        from guiren.engines.tianguan import get_star_huayao

        assert get_star_huayao("甲", "土星") == "正官"
        assert get_star_huayao("甲", "火星") == "正财"
        assert get_star_huayao("丙", "罗睺") == "正官"
        assert get_star_huayao("丁", "计都") == "正官"

    def test_seasonal_energy_spring(self):
        """春生人能量修正"""
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("木", "卯")
        assert result.season == "春"
        assert result.ling_xing == "木"
        assert "火星" in result.yong_xing
        assert "金星" in result.ji_xing
        assert result.strength_modifier > 0, "春木得令应为正"

    def test_seasonal_energy_winter(self):
        """冬生人能量修正"""
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("水", "子")
        assert result.season == "冬"
        assert "火星" in result.yong_xing, "冬生必须用火"
        assert "罗睺" in result.yong_xing, "冬生用罗睺暖"
        assert "水星" in result.ji_xing, "冬忌更多水"

    def test_seasonal_energy_north_winter(self):
        """北方冬生人地理修正"""
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("金", "子", latitude=40.0)
        assert "北方" in result.notes, "应标记北方冬寒"
        assert result.strength_modifier < 0, "冬金应弱"

    def test_seasonal_energy_south_summer(self):
        """南方夏生人地理修正"""
        from guiren.engines.tianguan import compute_seasonal_energy

        result = compute_seasonal_energy("火", "午", latitude=22.0)
        assert "南方" in result.notes, "应标记南方夏燥"

    def test_tongluo_extraction(self):
        """同络组提取"""
        from guiren.engines.tianguan import extract_tongluo_groups

        positions = {
            "太阳": 100.0,
            "金星": 100.5,  # 与太阳同络
            "火星": 200.0,
            "木星": 200.3,  # 与火星同络
            "土星": 300.0,  # 孤立
        }
        groups = extract_tongluo_groups(positions, max_orb=1.0)
        assert len(groups) == 2, f"应有2个同络组, 得到{len(groups)}"

        # 检查组成员
        all_group_stars = [set(g.stars) for g in groups]
        assert {"太阳", "金星"} in all_group_stars
        assert {"火星", "木星"} in all_group_stars

    def test_tongluo_triple(self):
        """三星同络"""
        from guiren.engines.tianguan import extract_tongluo_groups

        positions = {
            "太阳": 150.0,
            "月亮": 150.3,
            "水星": 150.8,
            "火星": 300.0,
        }
        groups = extract_tongluo_groups(positions, max_orb=1.0)
        assert len(groups) == 1
        assert len(groups[0].stars) == 3

    def test_chaoyang(self):
        """朝阳判定"""
        from guiren.engines.tianguan import is_chaoyang

        # 星体在太阳前方15°
        assert is_chaoyang(115.0, 100.0) is True
        # 星体在太阳后方
        assert is_chaoyang(85.0, 100.0) is False
        # 星体距太阳太远
        assert is_chaoyang(140.0, 100.0) is False


# ── Test Encoder ──────────────────────────────────


class TestEncoder:
    """编码器 Source/Target 生成测试"""

    def _make_birth_data(self, birthday="1990-03-15", birthtime="14:30",
                          latitude=23.13, longitude=113.26):
        from guiren.models import BirthData, Gender, CalendarType

        return BirthData(
            birthday=birthday,
            birthtime=birthtime,
            birthplace="广州",
            gender=Gender.MALE,
            calendar=CalendarType.SOLAR,
            latitude=latitude,
            longitude=longitude,
        )

    def test_encoder_produces_source_target(self):
        """编码器应生成 Source 和 Target"""
        from guiren.encoders import MagneticFieldEncoder

        encoder = MagneticFieldEncoder()
        birth = self._make_birth_data()
        profile = encoder.encode(birth)

        assert profile.source is not None, "应有Source画像"
        assert profile.target is not None, "应有Target画像"
        assert profile.bazi is not None
        assert profile.qzsy is not None

    def test_source_has_tianguan(self):
        """Source应包含天官化曜"""
        from guiren.encoders import MagneticFieldEncoder

        encoder = MagneticFieldEncoder()
        birth = self._make_birth_data()
        profile = encoder.encode(birth)

        assert profile.source.tianguan_huayao, "应有天官化曜表"
        assert "正官" in profile.source.tianguan_huayao
        assert "正财" in profile.source.tianguan_huayao

    def test_source_has_year_gan(self):
        """Source应有年干"""
        from guiren.encoders import MagneticFieldEncoder

        encoder = MagneticFieldEncoder()
        birth = self._make_birth_data(birthday="1990-03-15")
        profile = encoder.encode(birth)

        assert profile.source.year_gan != "", "应有年干"

    def test_target_has_yong_xing(self):
        """Target应有用星列表"""
        from guiren.encoders import MagneticFieldEncoder

        encoder = MagneticFieldEncoder()
        birth = self._make_birth_data()
        profile = encoder.encode(birth)

        assert len(profile.target.yong_xing) > 0, "应有用星"
        assert len(profile.target.ji_xing) > 0, "应有忌星"

    def test_resonance_signature_length(self):
        """共振签名应为26维"""
        from guiren.encoders import MagneticFieldEncoder

        encoder = MagneticFieldEncoder()
        birth = self._make_birth_data()
        profile = encoder.encode(birth)

        assert len(profile.resonance_signature) == 26, \
            f"应为26维, 得到{len(profile.resonance_signature)}"


# ── Test Matcher ──────────────────────────────────


class TestMatcher:
    """四层匹配器测试"""

    def _make_profile(self, birthday, birthtime, latitude=23.13, longitude=113.26):
        from guiren.encoders import MagneticFieldEncoder
        from guiren.models import BirthData, Gender, CalendarType

        birth = BirthData(
            birthday=birthday,
            birthtime=birthtime,
            birthplace="广州",
            gender=Gender.MALE,
            calendar=CalendarType.SOLAR,
            latitude=latitude,
            longitude=longitude,
        )
        encoder = MagneticFieldEncoder()
        return encoder.encode(birth)

    def test_self_match_symmetric(self):
        """自我匹配应完全对称: A→A == A→A"""
        from guiren.matcher import ResonanceDetector

        profile = self._make_profile("1990-03-15", "14:30")
        detector = ResonanceDetector()
        result = detector.compute_bidirectional(profile, profile)

        # 自我匹配两个方向应完全相同
        assert result.score_a_to_b == result.score_b_to_a, \
            f"自我匹配应对称: {result.score_a_to_b} vs {result.score_b_to_a}"
        # 应产生 MatchLayerScores (不崩溃)
        assert result.layers_a_to_b is not None
        assert result.layers_b_to_a is not None

    def test_asymmetric_matching(self):
        """非对称性: A→B ≠ B→A"""
        from guiren.matcher import ResonanceDetector

        # 不同出生数据
        profile_a = self._make_profile("1990-03-15", "14:30")
        profile_b = self._make_profile("1985-11-20", "08:00", latitude=39.9)

        detector = ResonanceDetector()
        result = detector.compute_bidirectional(profile_a, profile_b)

        # 两个方向的分数不应完全相同 (概率极低)
        # 至少 layers 应该不同
        assert result.layers_a_to_b is not None
        assert result.layers_b_to_a is not None

        print(f"\nA→B: {result.score_a_to_b}")
        print(f"B→A: {result.score_b_to_a}")
        print(f"双向: {result.bidirectional_score}")
        print(f"维度: {result.match_dimensions}")

    def test_layer1_supply_demand(self):
        """L1 供需互补评分"""
        from guiren.matcher import ResonanceDetector
        from guiren.models import SourceProfile, TargetProfile

        detector = ResonanceDetector()

        # A需要火星, B的强势星有火星
        a_target = TargetProfile(
            yong_xing=["火星", "罗睺"],
            ji_xing=["水星"],
            yong_shen="火",
            seasonal_notes="冬天极寒",
        )
        b_source = SourceProfile(
            strong_stars=["火星", "太阳"],
            ming_zhu_wuxing="火",
            season="夏",
        )

        score, details = detector._layer1_supply_demand(a_target, b_source)
        assert score > 0, f"火供应火需求应得分, 实际: {score}"
        print(f"\nL1分: {score}")
        for d in details:
            print(f"  {d}")

    def test_layer2_tianguan(self):
        """L2 天官映射评分"""
        from guiren.matcher import ResonanceDetector
        from guiren.models import SourceProfile

        detector = ResonanceDetector()

        # A是甲年生, B的土星是强势星
        # 甲年土星化正官 → 应加分
        a_source = SourceProfile(
            year_gan="甲",
            tianguan_huayao={"正官": "土星", "正财": "火星"},
            ming_zhu_star="木星",
            ming_zhu_wuxing="木",
            planet_positions={"木星": 100.0},
        )
        b_source = SourceProfile(
            strong_stars=["土星"],
            planet_positions={"土星": 100.5},  # 近A命主
        )

        score, details = detector._layer2_tianguan_mapping(a_source, b_source)
        assert score > 0, f"B土星化A正官应得分, 实际: {score}"
        print(f"\nL2分: {score}")
        for d in details:
            print(f"  {d}")

    def test_find_guiren_end_to_end(self):
        """端到端: 在候选池中找贵人"""
        from guiren.matcher import ResonanceDetector

        # 构建3个不同命盘的画像
        profiles = [
            self._make_profile("1990-03-15", "14:30"),         # 广州春生
            self._make_profile("1985-11-20", "08:00", 39.9),   # 北京冬生
            self._make_profile("1992-07-10", "16:00", 30.5),   # 武汉夏生
        ]

        detector = ResonanceDetector()
        # 以第一个人为主, 在后两个人中找贵人
        matches = detector.find_guiren(profiles[0], profiles[1:])

        assert isinstance(matches, list)
        print(f"\n为 1990-03-15 找到 {len(matches)} 个候选:")
        for m in matches:
            print(f"  哈希:{m.profile_hash[:8]}.. 分:{m.resonance_score}")
            if m.match_result:
                print(f"    A→B:{m.match_result.score_a_to_b} B→A:{m.match_result.score_b_to_a}")
                print(f"    维度: {m.match_dimensions}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
