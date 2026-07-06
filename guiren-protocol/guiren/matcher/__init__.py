"""
磁场共振检测器 — 四层非对称匹配引擎

设计依据 (70课笔记):
  - L1 供需互补: 第10-11课四时论 — A的用星是否是B的强势星
  - L2 天官映射: 第15-18课天官赋 — B的星在A的天官中化什么角色
  - L3 同络共振: 第36-37课合盘 — AB是否有星群同络
  - L4 安全检查: 果老星宗生克 — B是否会克制A的命宫主

核心原则:
  匹配是非对称的! A→B ≠ B→A
  "贵人不是和你一样的人, 而是你命中缺什么他恰好有什么"
"""

from __future__ import annotations

import hashlib
from typing import Optional

from guiren.engines.tianguan import (
    STAR_WUXING,
    TIANGUAN_HUAYAO,
    WUXING_KE_MAP,
    WUXING_SHENG_FROM_ME,
    check_star_relation,
    extract_tongluo_groups,
    get_star_huayao,
)
from guiren.models import (
    GuiRenCandidate,
    MatchLayerScores,
    MatchResult,
    MultiDimProfile,
    SourceProfile,
    TargetProfile,
)


class ResonanceDetector:
    """
    磁场共振检测器 — 四层非对称匹配

    使用方式:
        detector = ResonanceDetector()
        matches = detector.find_guiren(my_profile, candidate_pool)
    """

    # 贵人阈值 (满分100,60分为贵人)
    GUIREN_THRESHOLD = 55.0

    def find_guiren(
        self,
        profile: MultiDimProfile,
        candidates: list[MultiDimProfile],
        top_k: int = 10,
        enrich_with_knowledge: bool = False,
    ) -> list[GuiRenCandidate]:
        """
        在候选池中寻找磁场共振的贵人

        四层匹配算法:
        L1 供需互补 (0~30) + L2 天官映射 (0~30)
        + L3 同络共振 (0~25) + L4 安全检查 (-15~+15)
        = 总分 (理论范围 -15~100)

        Args:
            enrich_with_knowledge: 如果 True, 用古籍 RAG 知识增强匹配结果
        """
        results: list[GuiRenCandidate] = []

        for candidate in candidates:
            match_result = self.compute_bidirectional(
                profile, candidate,
                enrich_with_knowledge=enrich_with_knowledge,
            )
            if match_result.score_a_to_b > 0 or match_result.score_b_to_a > 0:
                results.append(
                    GuiRenCandidate(
                        profile_hash=self._hash_profile(candidate),
                        resonance_score=match_result.bidirectional_score,
                        match_result=match_result,
                        match_dimensions=match_result.match_dimensions,
                        geographic_direction=self._suggest_geographic_direction(
                            profile, candidate
                        ),
                        social_direction=self._suggest_social_direction(
                            profile, candidate
                        ),
                    )
                )

        results.sort(key=lambda x: x.resonance_score, reverse=True)
        return results[:top_k]

    def compute_bidirectional(
        self,
        a: MultiDimProfile,
        b: MultiDimProfile,
        enrich_with_knowledge: bool = False,
    ) -> MatchResult:
        """
        双向匹配: 同时计算 A→B 和 B→A

        双向贵人分 = (A→B + B→A) / 2 × 对称性加权

        Args:
            enrich_with_knowledge: 如果 True, 用古籍 RAG 增强结果
        """
        layers_a2b = self.compute_match_score(a, b)
        layers_b2a = self.compute_match_score(b, a)

        score_a2b = max(0.0, layers_a2b.total)
        score_b2a = max(0.0, layers_b2a.total)

        # 双向分: 均值 × 对称性加权
        avg = (score_a2b + score_b2a) / 2
        if avg > 0:
            # 对称性: 双方分数越接近, 权重越高
            symmetry = 1 - abs(score_a2b - score_b2a) / (score_a2b + score_b2a)
            bidirectional = avg * (0.7 + 0.3 * symmetry)
        else:
            bidirectional = 0.0

        # 匹配维度描述
        dimensions = self._describe_dimensions(layers_a2b, layers_b2a)

        result = MatchResult(
            score_a_to_b=round(score_a2b, 2),
            score_b_to_a=round(score_b2a, 2),
            bidirectional_score=round(bidirectional, 2),
            layers_a_to_b=layers_a2b,
            layers_b_to_a=layers_b2a,
            match_dimensions=dimensions,
            is_guiren=bidirectional >= self.GUIREN_THRESHOLD,
        )

        # AI-native: 古籍知识增强
        if enrich_with_knowledge:
            try:
                from guiren.knowledge.match_context import enrich_match_with_knowledge
                enrichment = enrich_match_with_knowledge(
                    result,
                    a_source=a.source,
                    b_source=b.source,
                )
                result.classical_context = enrichment.get("classical_context", [])
                result.interpretation_prompt = enrichment.get("interpretation_prompt", "")
            except ImportError:
                pass  # knowledge 依赖未安装, 静默跳过

        return result

    def compute_match_score(
        self, a: MultiDimProfile, b: MultiDimProfile
    ) -> MatchLayerScores:
        """
        计算单向匹配分: B是否是A的贵人?

        四层叠加:
        L1 供需互补 (0~30) — A需要X, B恰好有X
        L2 天官映射 (0~30) — B的星在A的天官中化正官/正财
        L3 同络共振 (0~25) — AB有星群同络
        L4 安全检查 (-15~+15) — B不会克制A
        """
        a_source = a.source
        a_target = a.target
        b_source = b.source

        if not a_source or not a_target or not b_source:
            return MatchLayerScores()

        l1 = self._layer1_supply_demand(a_target, b_source)
        l2 = self._layer2_tianguan_mapping(a_source, b_source)
        l3 = self._layer3_tongluo_resonance(a_source, b_source)
        l4 = self._layer4_safety_check(a_source, a_target, b_source)

        return MatchLayerScores(
            l1_supply_demand=l1[0],
            l2_tianguan_mapping=l2[0],
            l3_tongluo_resonance=l3[0],
            l4_safety_check=l4[0],
            l1_details=l1[1],
            l2_details=l2[1],
            l3_details=l3[1],
            l4_details=l4[1],
        )

    # ── L1: 供需互补 ──────────────────────────────────

    def _layer1_supply_demand(
        self, a_target: TargetProfile, b_source: SourceProfile
    ) -> tuple[float, list[str]]:
        """
        L1 供需互补分 (0~30)

        A的用星列表中, B有几颗是强势星?
        B的强势星的五行是否匹配A的八字用神?
        """
        score = 0.0
        details: list[str] = []

        # 1. 用星匹配 (最多15分)
        yong_hit = 0
        for star in a_target.yong_xing:
            if star in b_source.strong_stars:
                yong_hit += 1
                details.append(f"✓ A用星{star}是B的强势星")
            elif star in b_source.chaoyang_stars:
                yong_hit += 0.5
                details.append(f"○ A用星{star}是B的朝阳星")

        if yong_hit >= 2:
            score += 15.0
        elif yong_hit >= 1:
            score += 10.0
        elif yong_hit >= 0.5:
            score += 5.0

        # 2. 八字用神五行匹配 (最多10分)
        if a_target.yong_shen:
            # B的强势星中有与A用神同五行的
            for star in b_source.strong_stars:
                star_wx = STAR_WUXING.get(star, "")
                if star_wx == a_target.yong_shen:
                    score += 10.0
                    details.append(
                        f"✓ B强势星{star}({star_wx})匹配A的八字用神{a_target.yong_shen}"
                    )
                    break

        # 3. 忌星检查: B的强势星不应该是A的忌星 (-5 per hit)
        for star in a_target.ji_xing:
            if star in b_source.strong_stars:
                score -= 5.0
                details.append(f"✗ B强势星{star}是A的忌星")

        # 4. 季节互补 (最多5分)
        # 如果AB出生在对立季节, 天然互补
        season_pairs = {("春", "秋"), ("秋", "春"), ("夏", "冬"), ("冬", "夏")}
        a_season = ""
        if a_target.seasonal_notes:
            # 简单推导
            for s in ["春", "夏", "秋", "冬"]:
                if s in a_target.seasonal_notes:
                    a_season = s
                    break
        if a_season and b_source.season:
            if (a_season, b_source.season) in season_pairs:
                score += 5.0
                details.append(f"✓ 季节互补: A={a_season}生 B={b_source.season}生")

        return round(min(30.0, max(0.0, score)), 1), details

    # ── L2: 天官映射 ──────────────────────────────────

    def _layer2_tianguan_mapping(
        self, a_source: SourceProfile, b_source: SourceProfile
    ) -> tuple[float, list[str]]:
        from guiren.engines.tianguan import TIANGUI_MAP, YUGUI_MAP
        """
        L2 天官映射分 (0~30)

        核心: "B的土为正官与A命主金同络则B大概率是A的贵人"

        检查B的每颗星在A的天官体系中化什么:
        - 化正官且同络A命主 → +10
        - 化正财 → +8
        - 化正印 → +6
        - 化七杀/伤官入A命 → -10
        """
        score = 0.0
        details: list[str] = []

        a_year_gan = a_source.year_gan
        if not a_year_gan:
            return 0.0, ["无法获取A的年干"]

        a_tianguan = TIANGUAN_HUAYAO.get(a_year_gan, {})
        if not a_tianguan:
            return 0.0, [f"年干{a_year_gan}无天官化曜数据"]

        # 获取A命主的黄经位置
        a_ming_lon = a_source.planet_positions.get(a_source.ming_zhu_star, -1)

        # ====== QZSY 天贵/玉贵 (神煞) 检查 ======
        # 天贵: 大贵人 (看星体)
        a_tiangui_star = TIANGUI_MAP.get(a_year_gan)
        if a_tiangui_star and a_tiangui_star in b_source.strong_stars:
            score += 15.0
            details.append(f"★ QZSY神煞: B的强势星({a_tiangui_star})是A的【天贵】(大贵人)! +15")

        # 玉贵: 女贵人/夜贵 (看宫位地支)
        a_yugui_zhi = YUGUI_MAP.get(a_year_gan)
        if a_yugui_zhi:
            if getattr(b_source, "life_house_zhi", "") == a_yugui_zhi:
                score += 10.0
                details.append(f"★ QZSY神煞: B的命宫({b_source.life_house_zhi})是A的【玉贵】! +10")
            elif getattr(b_source, "year_zhi", "") == a_yugui_zhi:
                score += 5.0
                details.append(f"☆ QZSY神煞: B的年支({b_source.year_zhi})是A的【玉贵】! +5")

        # ====== 天官映射 (看化曜) ======
        # 遍历B的强势星, 检查在A天官中的映射
        for b_star in b_source.strong_stars:
            god_role = get_star_huayao(a_year_gan, b_star)
            if not god_role:
                continue

            b_star_lon = b_source.planet_positions.get(b_star, -1)

            # 是否与A命主同络 (黄经差≤3°)
            is_tongluo_with_ming = False
            if a_ming_lon >= 0 and b_star_lon >= 0:
                diff = abs(a_ming_lon - b_star_lon) % 360
                if diff > 180:
                    diff = 360 - diff
                if diff <= 3.0:
                    is_tongluo_with_ming = True

            if god_role == "正官":
                base = 10.0 if is_tongluo_with_ming else 6.0
                score += base
                suffix = "(同络命主!)" if is_tongluo_with_ming else ""
                details.append(f"✓ B的{b_star}化A的正官{suffix} +{base}")

            elif god_role == "正财":
                score += 8.0
                details.append(f"✓ B的{b_star}化A的正财 +8")

            elif god_role == "正印":
                score += 6.0
                details.append(f"✓ B的{b_star}化A的正印 +6")

            elif god_role == "食神":
                score += 4.0
                details.append(f"○ B的{b_star}化A的食神 +4")

            elif god_role == "偏财":
                score += 3.0
                details.append(f"○ B的{b_star}化A的偏财 +3")

            elif god_role in ("七杀", "伤官"):
                # 如果B的七杀/伤官入A的命宫附近 → 警告
                if is_tongluo_with_ming:
                    score -= 8.0
                    details.append(f"✗ B的{b_star}化A的{god_role}且近A命主 -8")
                else:
                    # 不在命宫附近就只是中性
                    details.append(f"- B的{b_star}化A的{god_role}(非近命)")

        return round(min(30.0, max(0.0, score)), 1), details

    # ── L3: 同络共振 ──────────────────────────────────

    def _layer3_tongluo_resonance(
        self, a_source: SourceProfile, b_source: SourceProfile
    ) -> tuple[float, list[str]]:
        """
        L3 同络共振分 (0~25)

        检查A和B两盘的同络组是否有交集:
        - 共享2颗同络星 → 15分
        - 共享3颗以上 → 25分
        - 日月互缠加成 → +5分
        """
        score = 0.0
        details: list[str] = []

        a_groups = a_source.tongluo_groups
        b_groups = b_source.tongluo_groups

        if not a_groups or not b_groups:
            return 0.0, ["A或B无同络组"]

        # 比对同络组的星体交集
        max_shared = 0
        best_shared_stars: list[str] = []

        for ag in a_groups:
            a_stars = set(ag.get("stars", []))
            for bg in b_groups:
                b_stars = set(bg.get("stars", []))
                shared = a_stars & b_stars
                if len(shared) > max_shared:
                    max_shared = len(shared)
                    best_shared_stars = sorted(shared)

        if max_shared >= 3:
            score += 25.0
            details.append(f"✓ 深度同络: {best_shared_stars} ({max_shared}颗共享)")
        elif max_shared == 2:
            score += 15.0
            details.append(f"✓ 基础同络: {best_shared_stars} (2颗共享)")
        elif max_shared == 1:
            score += 5.0
            details.append(f"○ 弱同络: {best_shared_stars} (1颗共享)")

        # 日月互缠检查
        a_sun = a_source.planet_positions.get("太阳", -999)
        a_moon = a_source.planet_positions.get("月亮", -999)
        b_sun = b_source.planet_positions.get("太阳", -999)
        b_moon = b_source.planet_positions.get("月亮", -999)

        # A的太阳近B的月亮 或 B的太阳近A的月亮
        for pair_name, lon1, lon2 in [
            ("A日-B月", a_sun, b_moon),
            ("B日-A月", b_sun, a_moon),
            ("A日-B日", a_sun, b_sun),
            ("A月-B月", a_moon, b_moon),
        ]:
            if lon1 < 0 or lon2 < 0:
                continue
            diff = abs(lon1 - lon2) % 360
            if diff > 180:
                diff = 360 - diff
            if diff <= 3.0:
                score += 5.0
                details.append(f"✓ {pair_name}互缠(差{diff:.1f}°) +5")
                break  # 只算最强的一组

        return round(min(25.0, max(0.0, score)), 1), details

    # ── L4: 安全检查 ──────────────────────────────────

    def _layer4_safety_check(
        self,
        a_source: SourceProfile,
        a_target: TargetProfile,
        b_source: SourceProfile,
    ) -> tuple[float, list[str]]:
        """
        L4 安全检查分 (-15~+15)

        检查B的强势能量是否会克制A:
        - B令星克A命主 → -15
        - B罗睺伤A太阳(夏生) → -8
        - B罗睺暖A太阳(冬生) → +5
        - B正财朝阳生A官星 → +15
        """
        score = 0.0
        details: list[str] = []

        a_vulnerable_wx = a_target.vulnerable_wuxing
        a_ming_wx = a_source.ming_zhu_wuxing

        # 1. B的令星五行是否克A的命主
        b_ling_wx = b_source.ling_wuxing
        if b_ling_wx and a_ming_wx:
            from guiren.engines.tianguan import WUXING_KE_FROM_ME
            if WUXING_KE_FROM_ME.get(b_ling_wx) == a_ming_wx:
                score -= 15.0
                details.append(
                    f"✗ B令星{b_ling_wx}克A命主{a_ming_wx} -15"
                )

        # 2. B的罗睺与A的太阳关系 (季节敏感)
        b_rahu_lon = b_source.planet_positions.get("罗睺", -1)
        a_sun_lon = a_source.planet_positions.get("太阳", -1)
        if b_rahu_lon >= 0 and a_sun_lon >= 0:
            diff = abs(b_rahu_lon - a_sun_lon) % 360
            if diff > 180:
                diff = 360 - diff
            if diff <= 5.0:
                if a_source.season == "冬":
                    # 冬生人罗睺暖日 → 加分
                    score += 5.0
                    details.append("✓ B罗睺暖A冬日(近太阳) +5")
                elif a_source.season == "夏":
                    # 夏生人罗睺燥日 → 减分
                    score -= 8.0
                    details.append("✗ B罗睺燥A夏日 -8")

        # 3. B的月孛入A命宫区域 → 警告
        b_bozhi_lon = b_source.planet_positions.get("月孛", -1)
        a_ming_lon = a_source.planet_positions.get(a_source.ming_zhu_star, -1)
        if b_bozhi_lon >= 0 and a_ming_lon >= 0:
            diff = abs(b_bozhi_lon - a_ming_lon) % 360
            if diff > 180:
                diff = 360 - diff
            if diff <= 3.0:
                score -= 5.0
                details.append("✗ B月孛近A命宫主(阴暗能量) -5")

        # 4. 正向检查: B的强势星生A命主
        for star in b_source.strong_stars:
            star_wx = STAR_WUXING.get(star, "")
            if star_wx and WUXING_SHENG_FROM_ME.get(star_wx) == a_ming_wx:
                score += 5.0
                details.append(f"✓ B的{star}({star_wx})生A命主{a_ming_wx} +5")
                break  # 只算一次

        return round(max(-15.0, min(15.0, score)), 1), details

    # ── 辅助方法 ──────────────────────────────────

    def _describe_dimensions(
        self, layers_a2b: MatchLayerScores, layers_b2a: MatchLayerScores
    ) -> list[str]:
        """从四层分数中提取匹配维度描述"""
        dimensions: list[str] = []

        if layers_a2b.l1_supply_demand >= 10:
            dimensions.append("供需互补(A←B)")
        if layers_b2a.l1_supply_demand >= 10:
            dimensions.append("供需互补(B←A)")
        if layers_a2b.l2_tianguan_mapping >= 8:
            dimensions.append("天官映射(A←B)")
        if layers_b2a.l2_tianguan_mapping >= 8:
            dimensions.append("天官映射(B←A)")
        if layers_a2b.l3_tongluo_resonance >= 10:
            dimensions.append("同络共振")
        if layers_a2b.l4_safety_check > 0:
            dimensions.append("安全加分")
        elif layers_a2b.l4_safety_check < -5:
            dimensions.append("⚠️ 克制风险")

        return dimensions

    def _suggest_geographic_direction(
        self, a: MultiDimProfile, b: MultiDimProfile
    ) -> str:
        """建议地理方位"""
        if a.guiren_directions and "geographic" in a.guiren_directions:
            return a.guiren_directions["geographic"].get("yong_shen_direction", "")
        return ""

    def _suggest_social_direction(
        self, a: MultiDimProfile, b: MultiDimProfile
    ) -> str:
        """建议社交方位"""
        # 从B的Source画像推断行业/领域
        if b.source and b.source.ming_zhu_wuxing:
            wx_industry = {
                "木": "教育/培训/咨询/金融",
                "火": "科技/传媒/餐饮/能源",
                "土": "房地产/农业/建筑/物流",
                "金": "金融/法律/医疗/精密制造",
                "水": "贸易/物流/旅游/互联网",
            }
            return wx_industry.get(b.source.ming_zhu_wuxing, "")
        return ""

    def _hash_profile(self, profile: MultiDimProfile) -> str:
        """生成画像哈希（不含隐私数据）"""
        raw = f"{profile.birth_data.birthday}-{profile.birth_data.birthtime}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
