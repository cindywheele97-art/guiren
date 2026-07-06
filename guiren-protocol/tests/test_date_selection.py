import pytest
from guiren.engines.date_selection import DateSelectionEngine
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile, SourceProfile, TargetProfile, BirthData, Gender

def test_date_selection_engine():
    detector = ResonanceDetector()
    engine = DateSelectionEngine(detector)
    
    # Fake Profile
    target_profile = MultiDimProfile(
        birth_data=BirthData(birthday="1990-01-01", birthtime="12:00", birthplace="Beijing", gender=Gender.MALE),
        my_source=SourceProfile(ming_zhu_wuxing="火", ming_zhu_star="太阳"),
        target=TargetProfile(need_wuxing=["木", "火"], need_stars=["木星", "太阳", "紫气"], avoid_wuxing=["水"])
    )
    
    # 2026-05-10
    result = engine.evaluate_date(target_profile, "2026-05-10", event_type="婚嫁")
    
    assert result.date_str == "2026-05-10"
    assert result.total_score >= 0
    assert "建除十二神" in result.classical_modifiers
    assert "黄道十二神" in result.classical_modifiers
