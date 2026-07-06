"""
磁场编码器 — 将多派系解码结果融合为 MultiDimProfile

核心职责:
1. 接收 BirthData
2. 调用各派系引擎解码
3. 生成 Source/Target 画像
4. 融合为统一的磁场画像

设计依据 (70课笔记):
- Source: 命宫主+令星+朝阳星+同络组 = 此人的能量溢出
- Target: 用星+忌星+天官缺口+脆弱点 = 此人的能量需求
"""

from datetime import datetime
from typing import Optional

from guiren.engines.bazi import BaZiEngine, GAN_WUXING, ZHI_WUXING
from guiren.engines.ziwei import ZiWeiEngine
from guiren.engines.qzsy import QZSYEngine
from guiren.engines.tianguan import (
    STAR_WUXING,
    TIANGUAN_HUAYAO,
    WUXING_KE_MAP,
    compute_seasonal_energy,
    extract_tongluo_groups,
    is_chaoyang,
)
from guiren.models import (
    BirthData,
    MultiDimProfile,
    SourceProfile,
    TargetProfile,
)


class MagneticFieldEncoder:
    """
    磁场编码器 — 将出生时刻编码为多维命理磁场画像

    使用方式:
        encoder = MagneticFieldEncoder()
        profile = encoder.encode(birth_data)
    """

    def __init__(self):
        self.bazi_engine = BaZiEngine()
        self.ziwei_engine = ZiWeiEngine()
        self.qzsy_engine = QZSYEngine()

    def encode(self, birth_data: BirthData) -> MultiDimProfile:
        """
        执行完整的磁场编码流程:
        BirthData → 多派系并行解码 → Source/Target → MultiDimProfile
        """
        # Step 1: 各派系并行解码
        bazi = self.bazi_engine.compute(birth_data)
        ziwei = self.ziwei_engine.compute(birth_data)
        qzsy = self.qzsy_engine.compute(birth_data)

        # Step 2: 生成 Source/Target 画像
        source = self._build_source(bazi, qzsy, birth_data)
        target = self._build_target(bazi, qzsy, source, birth_data)

        # Step 3: 生成共振签名向量 (用于快速筛选)
        signature = self._compute_resonance_signature(bazi, ziwei, qzsy)

        # Step 4: 计算贵人方位
        guiren_dirs = self._compute_guiren_directions(bazi, ziwei, qzsy)
        wealth_dirs = self._compute_wealth_directions(bazi, ziwei, qzsy)

        # Step 5: 组装完整画像
        return MultiDimProfile(
            birth_data=birth_data,
            bazi=bazi,
            ziwei=ziwei,
            qzsy=qzsy,
            source=source,
            target=target,
            guiren_directions=guiren_dirs,
            wealth_directions=wealth_dirs,
            resonance_signature=signature,
            generated_at=datetime.now(),
        )

    # ── Source 画像构建 ──────────────────────────────────

    def _build_source(
        self, bazi, qzsy, birth_data: BirthData
    ) -> SourceProfile:
        """
        构建 Source 画像 — "我是谁"

        基于:
        - 命宫主: 从QZSY house_system 或 BaZi日主推导
        - 星体位置: QZSY 的 11 颗星黄经
        - 同络组: 邻近星群聚合
        - 朝阳判定: 是否面向太阳
        - 天官化曜: 年干决定
        """
        # 年干支 (从八字取)
        year_gan = ""
        year_zhi = ""
        if bazi and bazi.four_pillars:
            pillar = bazi.four_pillars.get("年柱", ("", ""))
            if len(pillar) >= 2:
                year_gan, year_zhi = pillar[0], pillar[1]

        # 月支 (决定季节)
        month_zhi = ""
        if bazi and bazi.four_pillars:
            month_zhi = bazi.four_pillars.get("月柱", ("", ""))[1]

        # 命宫主五行 — 使用日主五行 (BaZi) 作为核心
        ming_zhu_wuxing = ""
        ming_zhu_star = ""
        if bazi and bazi.day_master:
            ming_zhu_wuxing = GAN_WUXING.get(bazi.day_master, "")
            # 找到与日主五行对应的星体
            for star, wx in STAR_WUXING.items():
                if wx == ming_zhu_wuxing and star not in ["罗睺", "计都", "月孛", "紫炁"]:
                    ming_zhu_star = star
                    break

        # 命宫地支 (从七政四余取)
        life_house_zhi = ""
        if qzsy:
            if hasattr(qzsy, "basic_info") and hasattr(qzsy.basic_info, "life_house_zhi"):
                life_house_zhi = qzsy.basic_info.life_house_zhi
            elif hasattr(qzsy, "house_system") and isinstance(qzsy.house_system, dict):
                # 如果以 {"命宫": {"地支": "子"}, ...} 形式存储
                ming_gong = qzsy.house_system.get("命宫", {})
                if isinstance(ming_gong, dict):
                    life_house_zhi = ming_gong.get("地支", "")

        # 令星五行
        from guiren.engines.tianguan import SEASON_LING_WUXING, MONTH_ZHI_SEASON
        season = MONTH_ZHI_SEASON.get(month_zhi, "春")
        ling_wuxing = SEASON_LING_WUXING.get(season, "木")

        # 合并11颗星的位置
        all_positions = {}
        if qzsy and qzsy.planet_positions:
            all_positions.update(qzsy.planet_positions)
        if qzsy and qzsy.four_extras:
            all_positions.update(qzsy.four_extras)

        # 天官化曜
        tianguan = TIANGUAN_HUAYAO.get(year_gan, {})

        # 同络组提取
        tongluo_raw = extract_tongluo_groups(all_positions, max_orb=1.0)
        tongluo_dicts = [
            {
                "stars": g.stars,
                "center_longitude": g.center_longitude,
                "spread": g.spread,
                "wuxing_mix": g.wuxing_mix,
            }
            for g in tongluo_raw
        ]

        # 朝阳判定
        sun_lon = all_positions.get("太阳", 0.0)
        chaoyang_stars = []
        for star_name, lon in all_positions.items():
            if star_name == "太阳":
                continue
            if is_chaoyang(lon, sun_lon):
                chaoyang_stars.append(star_name)

        # 强势星: 令星五行 + 朝阳星
        strong_stars = list(chaoyang_stars)  # copy
        for star_name in all_positions:
            star_wx = STAR_WUXING.get(star_name, "")
            if star_wx == ling_wuxing and star_name not in strong_stars:
                strong_stars.append(star_name)

        return SourceProfile(
            ming_zhu_wuxing=ming_zhu_wuxing,
            ming_zhu_star=ming_zhu_star,
            season=season,
            ling_wuxing=ling_wuxing,
            latitude=birth_data.latitude,
            planet_positions=all_positions,
            tianguan_huayao=tianguan,
            tongluo_groups=tongluo_dicts,
            chaoyang_stars=chaoyang_stars,
            strong_stars=strong_stars,
            year_gan=year_gan,
            year_zhi=year_zhi,
            life_house_zhi=life_house_zhi,
        )

    # ── Target 画像构建 ──────────────────────────────────

    def _build_target(
        self, bazi, qzsy, source: SourceProfile, birth_data: BirthData
    ) -> TargetProfile:
        """
        构建 Target 画像 — "我需要谁"

        基于:
        - 四时能量修正: 季节+地理 → 用星/忌星
        - 八字用神: 身强身弱法的用神
        - 天官缺口: 化曜中被克破的角色
        - 脆弱点: 命宫主/疾厄主的被克五行
        """
        # 月支
        month_zhi = ""
        if bazi and bazi.four_pillars:
            month_zhi = bazi.four_pillars.get("月柱", ("", ""))[1]

        # 四时能量修正
        seasonal = compute_seasonal_energy(
            ming_zhu_wuxing=source.ming_zhu_wuxing,
            month_zhi=month_zhi,
            latitude=birth_data.latitude,
        )

        # 八字用神/忌神
        yong_shen = bazi.yong_shen if bazi else ""
        ji_shen = bazi.ji_shen if bazi else ""

        # 脆弱点: 命宫主的被克五行
        vulnerable_wuxing = WUXING_KE_MAP.get(source.ming_zhu_wuxing, "")
        vulnerable_star = ""
        for star, wx in STAR_WUXING.items():
            if wx == vulnerable_wuxing and star not in ["罗睺", "计都", "月孛", "紫炁"]:
                vulnerable_star = star
                break

        # 天官缺口分析: 如果正官/正财的化曜星体不在强势星中, 则为缺口
        needed_gods = []
        important_gods = ["正官", "正财", "正印"]
        for god in important_gods:
            mapped_star = source.tianguan_huayao.get(god, "")
            if mapped_star and mapped_star not in source.strong_stars:
                needed_gods.append(god)

        # 理想的同络五行
        ideal_wuxing = []
        # 用星五行 = 需要的同络五行
        for star in seasonal.yong_xing:
            wx = STAR_WUXING.get(star, "")
            if wx and wx not in ideal_wuxing:
                ideal_wuxing.append(wx)

        return TargetProfile(
            yong_xing=seasonal.yong_xing,
            ji_xing=seasonal.ji_xing,
            yong_shen=yong_shen,
            ji_shen=ji_shen,
            needed_gods=needed_gods,
            ideal_tongluo_wuxing=ideal_wuxing,
            vulnerable_star=vulnerable_star,
            vulnerable_wuxing=vulnerable_wuxing,
            seasonal_notes=seasonal.notes,
        )

    # ── 共振签名向量 ──────────────────────────────────

    def _compute_resonance_signature(self, bazi, ziwei, qzsy) -> list[float]:
        """
        生成共振签名向量 — 用于快速初筛

        26维:
        - BaZi 五行力量 (5维)
        - BaZi 身强/身弱指标 (1维)
        - QZSY 七政黄经标准化 (7维)
        - QZSY 四余黄经标准化 (4维)
        - ZiWei 12宫主星分布 (placeholder 9维 padding)
        """
        sig: list[float] = []

        # BaZi 五行 (5维)
        if bazi and bazi.five_elements:
            for wx in ["木", "火", "土", "金", "水"]:
                sig.append(bazi.five_elements.get(wx, 0.0))
        else:
            sig.extend([0.0] * 5)

        # BaZi 身强弱 (1维): 正数=身强 负数=身弱
        if bazi and bazi.day_master and bazi.five_elements:
            me_wx = GAN_WUXING.get(bazi.day_master, "木")
            from guiren.engines.bazi import WUXING_SHENG as BAZI_WUXING_SHENG
            sheng_me = [k for k, v in BAZI_WUXING_SHENG.items() if v == me_wx]
            sheng_wx = sheng_me[0] if sheng_me else ""
            my_side = bazi.five_elements.get(me_wx, 0) + bazi.five_elements.get(sheng_wx, 0)
            sig.append(round(my_side - 0.5, 4))  # 正=身强, 负=身弱
        else:
            sig.append(0.0)

        # QZSY 七政标准化 (7维): 黄经/360
        if qzsy and qzsy.planet_positions:
            for name in ["太阳", "月亮", "水星", "金星", "火星", "木星", "土星"]:
                lon = qzsy.planet_positions.get(name, 0.0)
                sig.append(round(lon / 360.0, 4))
        else:
            sig.extend([0.0] * 7)

        # QZSY 四余标准化 (4维)
        if qzsy and qzsy.four_extras:
            for name in ["罗睺", "计都", "月孛", "紫炁"]:
                lon = qzsy.four_extras.get(name, 0.0)
                sig.append(round(lon / 360.0, 4))
        else:
            sig.extend([0.0] * 4)

        # ZiWei padding (9维)
        # TODO Phase 2: 用紫微14主星的宫位编码替换
        sig.extend([0.0] * 9)

        return sig

    # ── 贵人方位 ──────────────────────────────────

    def _compute_guiren_directions(self, bazi, ziwei, qzsy) -> dict:
        """
        计算贵人方位（地理 + 社交双维度）

        基于七政四余的精确天文方位 + 八字天乙贵人
        """
        result = {"geographic": {}, "social": {}}

        # 八字用神 → 五行方位
        if bazi and bazi.yong_shen:
            wuxing_direction = {
                "木": "东方", "火": "南方", "土": "中央",
                "金": "西方", "水": "北方",
            }
            result["geographic"]["yong_shen_direction"] = wuxing_direction.get(
                bazi.yong_shen, ""
            )

        # QZSY 精确方位: 正官星所在的28宿方位
        if qzsy and qzsy.mansion_28 and bazi and bazi.four_pillars:
            year_gan = bazi.four_pillars.get("年柱", ("", ""))[0]
            tianguan = TIANGUAN_HUAYAO.get(year_gan, {})
            official_star = tianguan.get("正官", "")
            if official_star and official_star in qzsy.mansion_28:
                mansion_info = qzsy.mansion_28[official_star]
                result["geographic"]["guanxing_mansion"] = mansion_info.get("mansion", "")
                result["geographic"]["guanxing_longitude"] = mansion_info.get("longitude", 0)

        return result

    def _compute_wealth_directions(self, bazi, ziwei, qzsy) -> dict:
        """
        计算财富方位

        基于天官正财星的位置 + 八字财星方位
        """
        result = {"direction": {}, "industry": {}, "time_window": {}}

        if qzsy and qzsy.mansion_28 and bazi and bazi.four_pillars:
            year_gan = bazi.four_pillars.get("年柱", ("", ""))[0]
            tianguan = TIANGUAN_HUAYAO.get(year_gan, {})
            wealth_star = tianguan.get("正财", "")
            if wealth_star and wealth_star in qzsy.mansion_28:
                mansion_info = qzsy.mansion_28[wealth_star]
                result["direction"]["wealth_mansion"] = mansion_info.get("mansion", "")
                result["direction"]["wealth_longitude"] = mansion_info.get("longitude", 0)

        return result

    @classmethod
    def from_birth(
        cls,
        birthday: str,
        birthtime: str,
        birthplace: str,
        gender: str = "male",
        calendar: str = "auto",
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
    ) -> MultiDimProfile:
        """
        快捷方式: 直接从出生信息生成画像

        用法:
            profile = MagneticFieldEncoder.from_birth(
                "1990-03-15", "14:30", "广州", "male",
                latitude=23.13, longitude=113.26,
            )
        """
        from guiren.models import CalendarType, Gender

        birth_data = BirthData(
            birthday=birthday,
            birthtime=birthtime,
            birthplace=birthplace,
            gender=Gender(gender),
            calendar=CalendarType(calendar),
            latitude=latitude,
            longitude=longitude,
        )
        encoder = cls()
        return encoder.encode(birth_data)
