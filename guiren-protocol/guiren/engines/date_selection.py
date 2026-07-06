"""
择日引擎 — 结合本元磁场与日期能量的评估

核心逻辑:
- 将日期本身也视为一个"SourceProfile"（能量发射源）。
- 使用 ResonanceDetector 检查日期能量对特定人的供需匹配。
- 结合《协纪辨方书》与《象吉通书》的经典判定法则产生加权。
"""

from datetime import datetime, timedelta
from copy import deepcopy

from guiren.engines.bazi import BaZiEngine, DI_ZHI
from guiren.knowledge.date_classical import (
    DATE_CLASSICS,
    HUANGDAO_TWELVE,
    JIANSHEN_TWELVE,
    ZERI_EVENTS,
    ZERI_SHENSHA,
)
from guiren.matcher import ResonanceDetector
from guiren.models import BirthData, DateMatchResult, Gender, MultiDimProfile


class DateSelectionEngine:
    """择日引擎"""

    def __init__(self, resonance_detector: ResonanceDetector):
        self.detector = resonance_detector
        self.bazi_engine = BaZiEngine()
        
        # 建除十二神顺序 (以建始)
        self.jian_chu_seq = ["建", "除", "满", "平", "定", "执", "破", "危", "成", "收", "开", "闭"]
        
        # 黄道十二神映射规则 (以月支起算青龙) -> 此处简化实现，实际规则依《象吉通书》
        # 寅申月起子, 卯酉月起寅, 辰戌月起辰...
        self.huangdao_starts = {
            "寅": "子", "申": "子",
            "卯": "寅", "酉": "寅",
            "辰": "辰", "戌": "辰",
            "巳": "午", "亥": "午",
            "午": "申", "子": "申",
            "未": "戌", "丑": "戌"
        }
        self.huangdao_seq = [
            "青龙", "明堂", "天刑", "朱雀", "金匮", "天德",
            "白虎", "玉堂", "天牢", "玄武", "司命", "勾陈"
        ]

    def evaluate_date(
        self, target_profile: MultiDimProfile, date_str: str, event_type: str = ""
    ) -> DateMatchResult:
        """评估特定日期"""
        # 1. 构造该日期的伪 BirthData (默认中午 12:00，因通常为活动时间)
        parts = date_str.split("-")
        dt = datetime(int(parts[0]), int(parts[1]), int(parts[2]), 12, 0)
        
        date_birth_data = BirthData(
            birthday=date_str,
            birthtime="12:00",
            birthplace="Default",  # 择日可以附加地区修正，暂时统一
            gender=Gender.MALE,    # 日期本身的性别无关紧要
            solar_datetime=dt
        )
        
        # 2. 提取日期的八字向量 (作为环境能量)
        # 注意: 这部分只是使用 bazi 的能力，不一定生成完整的 MultiDimProfile，
        # 但为了复用 ResonanceDetector，我们将 Date 包装成 MultiDimProfile 结构。
        from guiren.models import SourceProfile
        date_bazi = self.bazi_engine.compute(date_birth_data)
        
        strongest_wx = max(date_bazi.five_elements, key=date_bazi.five_elements.get)
        
        date_month_zhi = date_bazi.four_pillars["月柱"][1]
        date_day_zhi = date_bazi.four_pillars["日柱"][1]

        # 伪造一个 source profile，日主为日干
        date_source = SourceProfile(
            ming_zhu_wuxing=strongest_wx,  # 用八字五行最强赋值方便检测
            ming_zhu_star=date_bazi.day_master,
            year_gan=date_bazi.four_pillars["年柱"][0],
            year_zhi=date_bazi.four_pillars["年柱"][1],
            # 将日支伪装为命宫地支以在玉贵等算法中获得匹配
            life_house_zhi=date_day_zhi,
        )
        
        # 为了兼容 matcher 的 profile，伪造完整 Profile
        date_profile = MultiDimProfile(
            birth_data=date_birth_data,
            my_source=date_source, 
            target=target_profile.target
        )
        
        # 3. 计算星体共振 (环境作为 source, 人作为 target)
        match_res = self.detector.compute_bidirectional(
            target_profile, date_profile, enrich_with_knowledge=False
        )
        # 人(A) 对 日期(B) 来说，B是供能方，取 b_to_a_score
        astrological_score = match_res.score_b_to_a

        # 4. 计算经典修正 (建除/黄道)
        month_zhi = date_month_zhi
        day_zhi = date_day_zhi
        
        jian_chu = self._calculate_jian_chu(month_zhi, day_zhi)
        huangdao = self._calculate_huangdao(month_zhi, day_zhi)
        
        modifiers = {
            "建除十二神": jian_chu,
            "黄道十二神": huangdao,
        }
        
        classical_score = 0
        if "吉" in JIANSHEN_TWELVE[jian_chu]["吉凶"]:
            if "大凶" in JIANSHEN_TWELVE[jian_chu]["吉凶"]:
                classical_score -= 10
            elif "大吉" in JIANSHEN_TWELVE[jian_chu]["吉凶"]:
                classical_score += 10
            else:
                classical_score += 5
        else:
             classical_score -= 5
             
        if "黄道" in HUANGDAO_TWELVE[huangdao]["吉凶"]:
             classical_score += 10
        else:
             classical_score -= 5
             
        # 5. 事件判定
        event_suitability = ""
        if event_type and event_type in ZERI_EVENTS:
            ev = ZERI_EVENTS[event_type]
            if month_zhi in ev.get("忌月", []):
                classical_score -= 20
                event_suitability += f"{date_str} 落入忌月[{month_zhi}]，大不利于{event_type}。 "
            if jian_chu in ev.get("忌日", []):
                classical_score -= 10
                event_suitability += f"{jian_chu}日不利于{event_type}。 "
            if jian_chu in ev.get("宜日", []):
                classical_score += 10
                event_suitability += f"{jian_chu}日非常利于{event_type}。 "
        
        # 综合分
        total_score = max(0.0, min(100.0, astrological_score + classical_score))
        
        return DateMatchResult(
            date_str=date_str,
            total_score=total_score,
            astrological_resonance=match_res,
            classical_modifiers=modifiers,
            event_suitability=event_suitability,
            knowledge_enrichment={
                "建除": JIANSHEN_TWELVE[jian_chu],
                "黄道": HUANGDAO_TWELVE[huangdao],
            }
        )
        
    def _calculate_jian_chu(self, month_zhi: str, day_zhi: str) -> str:
        """计算建除十二神"""
        if month_zhi not in DI_ZHI or day_zhi not in DI_ZHI:
            return "建" # Fallback
        m_idx = DI_ZHI.index(month_zhi)
        d_idx = DI_ZHI.index(day_zhi)
        offset = (d_idx - m_idx) % 12
        return self.jian_chu_seq[offset]
        
    def _calculate_huangdao(self, month_zhi: str, day_zhi: str) -> str:
        """计算黄道十二神"""
        if month_zhi not in DI_ZHI or day_zhi not in DI_ZHI:
            return "青龙"
        start_zhi = self.huangdao_starts.get(month_zhi, "子")
        start_idx = DI_ZHI.index(start_zhi)
        d_idx = DI_ZHI.index(day_zhi)
        offset = (d_idx - start_idx) % 12
        return self.huangdao_seq[offset]

    def find_best_dates(
        self, target_profile: MultiDimProfile, start_date: str, end_date: str, event_type: str = "", top_k: int = 5
    ) -> list[DateMatchResult]:
        """在日期范围内寻找最佳吉日"""
        results = []
        d_start = datetime.strptime(start_date, "%Y-%m-%d")
        d_end = datetime.strptime(end_date, "%Y-%m-%d")
        
        current = d_start
        while current <= d_end:
            date_str = current.strftime("%Y-%m-%d")
            try:
                res = self.evaluate_date(target_profile, date_str, event_type)
                results.append(res)
            except Exception:
                pass
            current += timedelta(days=1)
            
        results.sort(key=lambda x: x.total_score, reverse=True)
        return results[:top_k]
