"""
风水空间引擎 — 结合本元磁场与空间能量的评估

核心逻辑:
- 将特定方位、住宅视为一个"SourceProfile"（五行能量发射源）。
- 结合八宅明镜（东四命/西四命）匹配得分。
- 结合三元九运（当前九运紫白飞星）打分。
- 使用 ResonanceDetector 检查空间能量对特定人的供需匹配。
"""

from copy import deepcopy
from guiren.knowledge.fengshui_classical import DONGXI_SANZHAI, XUANKONG_THEORY
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile, SpaceMatchResult, BirthData, TargetProfile, SourceProfile, Gender

class FengShuiEngine:
    """风水空间匹配引擎"""

    def __init__(self, resonance_detector: ResonanceDetector):
        self.detector = resonance_detector
        
        # 简单方位映射表 (地理方位 -> 五行/八卦)
        # 北=坎(水), 南=离(火), 东=震(木), 东南=巽(木)
        # 西=兑(金), 西北=乾(金), 东北=艮(土), 西南=坤(土)
        self.direction_wuxing = {
            "北": "水", "南": "火", "东": "木", "东南": "木",
            "西": "金", "西北": "金", "东北": "土", "西南": "土"
        }
        self.direction_group = {
            "北": "东四", "南": "东四", "东": "东四", "东南": "东四",
            "西": "西四", "西北": "西四", "东北": "西四", "西南": "西四"
        }

    def evaluate_space(
        self, target_profile: MultiDimProfile, location_or_facing: str
    ) -> SpaceMatchResult:
        """评估空间/方位"""
        direction = self._extract_direction(location_or_facing)
        
        # 1. 空间共振能量构造
        # 空间作为一个源头，主要提供由其方位决定的五行能量
        space_wuxing = self.direction_wuxing.get(direction, "土")
        
        space_source = SourceProfile(
            ming_zhu_wuxing=space_wuxing,
            ming_zhu_star="",  # 空间没有具体星体，只有五行气场
        )
        
        # 对于空间的 profile, birth_data 可以为空，但为了不出错，给一个伪造的
        from guiren.models import BirthData, Gender
        space_birth = BirthData(birthday="2024-01-01", birthtime="00:00", birthplace=location_or_facing, gender=Gender.MALE)
        
        space_profile = MultiDimProfile(
            birth_data=space_birth,
            my_source=space_source,
            target=target_profile.target
        )
        
        # 2. 共振检测
        match_res = self.detector.compute_bidirectional(
            target_profile, space_profile, enrich_with_knowledge=False
        )
        # 空间共能，看空间提供给人的力量 (b_to_a)
        astrological_score = match_res.score_b_to_a
        
        # 3. 八宅明镜匹配 (东四命 vs 西四命)
        bazhai_score = self._calculate_bazhai_score(target_profile.birth_data, direction)
        
        # 4. 三元九运 (当前是九紫离火运, 南方/火相关的方位得吉)
        sanyuan_score = 0.0
        if direction == "南":
            sanyuan_score += 15.0  # 九运正神位
        elif direction == "北":
            sanyuan_score += 5.0   # 零神水也可用
            
        # 综合评分 (满分100)
        # 将各部分组合。假设八宅占40，三元占20，共振占40
        total_score = bazhai_score + sanyuan_score + (astrological_score * 0.4)
        total_score = max(0.0, min(100.0, total_score))
        
        # RAG 古籍注解
        knowledge = {
            "八宅明镜": DONGXI_SANZHAI.get("原则", ""),
            "三元九运": XUANKONG_THEORY["三元九运"]["当前"]
        }
        
        return SpaceMatchResult(
            location_or_facing=location_or_facing,
            total_score=total_score,
            bazhai_score=bazhai_score,
            sanyuan_score=sanyuan_score,
            spatial_resonance=match_res,
            knowledge_enrichment=knowledge
        )

    def _extract_direction(self, text: str) -> str:
        """从描述中提取主要方位 (简单实现)"""
        import re
        
        # 匹配 "向X" 或 "朝X"
        match = re.search(r'[向朝]([东西南北]+)', text)
        if match:
            return match.group(1)
            
        for d in ["西北", "西南", "东北", "东南", "北", "南", "东", "西"]:
            if d in text:
                return d
        return "北"

    def _calculate_bazhai_score(self, target_birth: BirthData, direction: str) -> float:
        """计算八宅明镜得分: 满分 40.0"""
        if not target_birth:
            return 20.0
            
        if target_birth.solar_datetime:
            year = target_birth.solar_datetime.year
        else:
            try:
                year = int(target_birth.birthday.split("-")[0])
            except (ValueError, IndexError):
                return 20.0
                
        gender = target_birth.gender
        
        # 计算命卦 (简单算法)
        # 1. 求出年份数字之和直到单数
        def sum_digits(n):
            while n > 9:
                n = sum(int(x) for x in str(n))
            return n
        
        s = sum_digits(year)
        
        # 2. 男女不同公式
        if gender == Gender.MALE:
            gua = 11 - s
            if gua > 9: gua -= 9
            if gua == 5: gua = 2 # 坤
        else:
            gua = 4 + s
            if gua > 9: gua -= 9
            if gua == 5: gua = 8 # 艮

        # 东四命: 坎1, 震3, 巽4, 离9
        is_dongsi = gua in [1, 3, 4, 9]
        
        house_group = self.direction_group.get(direction, "东四")
        
        if (is_dongsi and house_group == "东四") or (not is_dongsi and house_group == "西四"):
            return 40.0  # 命卦相合
        else:
            return 0.0   # 命卦不合
