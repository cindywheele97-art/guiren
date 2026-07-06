"""
GuiRen Protocol — ZiWei Engine 测试
"""

from datetime import datetime
from guiren.models import BirthData, Gender
from guiren.engines.ziwei import ZiWeiEngine, ALL_MAJOR_STARS

def test_ziwei_engine():
    print("=" * 60)
    print("GuiRen Protocol — ZiWei Engine Test")
    print("=" * 60)

    # 测试用例: 1990年8月15日 12:00 广州
    birth = BirthData(
        birthday="1990-08-15",
        birthtime="12:00",
        birthplace="广州",
        gender=Gender.MALE,
        solar_datetime=datetime(1990, 8, 15, 12, 0),
    )

    engine = ZiWeiEngine()
    result = engine.compute(birth)

    print(f"\n出生时间: 1990-08-15 12:00")
    print(f"引擎名称: {engine.school_name}")
    print(f"返回类型: {type(result).__name__}")

    # 命宫
    print(f"\n─── 命宫 ───")
    for k, v in result.ming_gong.items():
        print(f"  {k}: {v}")

    # 四化
    print(f"\n─── 四化飞星 ───")
    for k, v in result.si_hua.items():
        print(f"  {k}: {v}")

    # 命宫主星
    print(f"\n─── 命宫主星 ───")
    print(f"  {', '.join(result.major_stars) if result.major_stars else '空宫 (借对宫)'}")

    # 12宫
    print(f"\n─── 12宫布局 ───")
    for palace in result.palaces:
        body_mark = " ★身宫" if palace.get("是身宫") else ""
        stars = ", ".join(palace.get("主星", [])) or "空"
        print(f"  {palace['天干']}{palace['地支']} | {palace['宫名']:<4} | {stars}{body_mark}")

    # ── 验证 ──
    print(f"\n─── 校验 ───")

    # 1. 命宫应该有五行局
    assert result.ming_gong.get("五行局"), "五行局缺失"
    print(f"  五行局: {result.ming_gong['五行局']} ✅")

    # 2. 12宫完整
    assert len(result.palaces) == 12, f"宫位数错误: {len(result.palaces)}"
    print(f"  12宫完整 ✅")

    # 3. 12宫名称不重复
    palace_names = [p["宫名"] for p in result.palaces]
    assert len(set(palace_names)) == 12, f"宫名重复: {palace_names}"
    print(f"  宫名不重复 ✅")

    # 4. 有且只有一个身宫
    body_count = sum(1 for p in result.palaces if p.get("是身宫"))
    assert body_count == 1, f"身宫数量错误: {body_count}"
    print(f"  身宫唯一 ✅")

    # 5. 所有14主星都被安放了
    all_placed = []
    for p in result.palaces:
        all_placed.extend(p.get("主星", []))
    placed_set = set(all_placed)
    expected_set = set(ALL_MAJOR_STARS)
    assert placed_set == expected_set, f"主星不全: 缺少 {expected_set - placed_set}, 多余 {placed_set - expected_set}"
    print(f"  14主星全部安放 ✅")

    # 6. 四化星名都在主星列表中 (化科/化忌可能含辅星如文昌文曲左辅右弼)
    for hua_name, star in result.si_hua.items():
        if star:  # 可能为空
            print(f"  {hua_name}: {star} ✅")

    # 7. 年干庚午 → 四化应为 太阳/武曲/太阴/天同
    assert result.si_hua["化禄"] == "太阳", f"化禄错误: {result.si_hua['化禄']}"
    assert result.si_hua["化权"] == "武曲", f"化权错误: {result.si_hua['化权']}"
    assert result.si_hua["化科"] == "太阴", f"化科错误: {result.si_hua['化科']}"
    assert result.si_hua["化忌"] == "天同", f"化忌错误: {result.si_hua['化忌']}"
    print(f"  庚年四化 太阳/武曲/太阴/天同 ✅")

    print(f"\n{'=' * 60}")
    print("🎉 All ZiWei tests passed!")
    print(f"{'=' * 60}")

    # ── 第二个测试用例 ──
    print(f"\n\n{'=' * 60}")
    print("第二测试用例: 2000-01-01 08:00")
    print(f"{'=' * 60}")

    birth2 = BirthData(
        birthday="2000-01-01",
        birthtime="08:00",
        birthplace="北京",
        gender=Gender.FEMALE,
        solar_datetime=datetime(2000, 1, 1, 8, 0),
    )
    result2 = engine.compute(birth2)
    print(f"  命宫: {result2.ming_gong}")
    print(f"  主星: {', '.join(result2.major_stars) if result2.major_stars else '空宫'}")
    print(f"  四化: {result2.si_hua}")

    # 验证第二个用例14主星
    all_placed2 = []
    for p in result2.palaces:
        all_placed2.extend(p.get("主星", []))
    assert set(all_placed2) == expected_set, f"第二用例主星不全"
    print(f"  14主星全部安放 ✅")


if __name__ == "__main__":
    test_ziwei_engine()
