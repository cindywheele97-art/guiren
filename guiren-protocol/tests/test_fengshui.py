import pytest
from guiren.engines.fengshui import FengShuiEngine
from guiren.matcher import ResonanceDetector
from guiren.models import MultiDimProfile, SourceProfile, TargetProfile, BirthData, Gender

def test_fengshui_engine_dongsi():
    detector = ResonanceDetector()
    engine = FengShuiEngine(detector)
    
    # 1990 Male -> Sum = 19 -> 10 -> 1. 11 - 1 = 10 -> 1 (Kan, Dong Si)
    target_profile = MultiDimProfile(
        birth_data=BirthData(birthday="1990-01-01", birthtime="12:00", birthplace="Beijing", gender=Gender.MALE),
        my_source=SourceProfile(),
        target=TargetProfile(need_wuxing=["木", "火"])
    )
    
    # East (Wood, Dong Si)
    res_east = engine.evaluate_space(target_profile, "坐西向东")
    assert res_east.bazhai_score == 40.0
    
    # West (Metal, Xi Si)
    res_west = engine.evaluate_space(target_profile, "坐东向西")
    assert res_west.bazhai_score == 0.0

def test_fengshui_engine_sanyuan():
    detector = ResonanceDetector()
    engine = FengShuiEngine(detector)
    
    target_profile = MultiDimProfile(
        birth_data=BirthData(birthday="1990-01-01", birthtime="12:00", birthplace="Beijing", gender=Gender.MALE),
        my_source=SourceProfile(),
        target=TargetProfile()
    )
    
    res_south = engine.evaluate_space(target_profile, "向南")
    assert res_south.sanyuan_score >= 15.0  # Nine period modifier
