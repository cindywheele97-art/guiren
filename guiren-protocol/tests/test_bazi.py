"""
GuiRen Protocol — BaZi Engine 测试
"""

from datetime import datetime
from guiren.models import BirthData, Gender
from guiren.engines.bazi import BaZiEngine, GAN_WUXING, NAYIN_TABLE

def test_bazi_engine():
    print("=" * 60)
    print("GuiRen Protocol — BaZi Engine Test")
    print("=" * 60)

    # 测试用例: 1990年8月15日 12:00 广州
    birth = BirthData(
        birthday="1990-08-15",
        birthtime="12:00",
        birthplace="广州",
        gender=Gender.MALE,
        solar_datetime=datetime(1990, 8, 15, 12, 0),
    )

    engine = BaZiEngine()
    result = engine.compute(birth)

    print(f"\n出生时间: 1990-08-15 12:00")
    print(f"引擎名称: {engine.school_name}")
    print(f"返回类型: {type(result).__name__}")

    # 四柱
    print(f"\n─── 四柱 ───")
    for name, gz in result.four_pillars.items():
        print(f"  {name}: {gz}")

    # 日主
    daymaster_wx = GAN_WUXING[result.day_master]
    print(f"\n─── 日主 ───")
    print(f"  日主: {result.day_master} ({daymaster_wx})")

    # 五行
    print(f"\n─── 五行力量分布 ───")
    for wx, score in result.five_elements.items():
        bar = "█" * int(score * 40)
        print(f"  {wx}: {score:.4f} {bar}")

    # 用神忌神
    print(f"\n─── 用神/忌神 ───")
    print(f"  用神: {result.yong_shen}")
    print(f"  忌神: {result.ji_shen}")

    # 十神
    print(f"\n─── 十神关系 ───")
    for name, gods in result.ten_gods.items():
        print(f"  {name}: {', '.join(gods)}")

    # 纳音
    print(f"\n─── 纳音五行 ───")
    for name, ny in result.nayin.items():
        print(f"  {name}: {ny}")

    # ── 验证 ──
    print(f"\n─── 校验 ───")

    # 校验四柱 (1990年庚午年, 农历六月, 壬子日, 丙午时)
    assert result.four_pillars["年柱"] == "庚午", f"年柱错误: {result.four_pillars['年柱']}"
    print("  年柱 庚午 ✅")

    assert result.four_pillars["月柱"] == "甲申", f"月柱错误: {result.four_pillars['月柱']}"
    print("  月柱 甲申 ✅")

    assert result.four_pillars["日柱"] == "壬子", f"日柱错误: {result.four_pillars['日柱']}"
    print("  日柱 壬子 ✅")

    assert result.four_pillars["时柱"] == "丙午", f"时柱错误: {result.four_pillars['时柱']}"
    print("  时柱 丙午 ✅")

    # 校验日主
    assert result.day_master == "壬", f"日主错误: {result.day_master}"
    print("  日主 壬(水) ✅")

    # 校验五行力量合计为1
    total = sum(result.five_elements.values())
    assert abs(total - 1.0) < 0.01, f"五行力量未归一化: {total}"
    print(f"  五行归一化 {total:.4f} ✅")

    # 校验纳音
    assert result.nayin["年柱"] == "路旁土", f"年柱纳音错误: {result.nayin['年柱']}"
    print("  年柱纳音 路旁土 ✅")

    assert result.nayin["日柱"] == "桑柘木", f"日柱纳音错误: {result.nayin['日柱']}"
    print("  日柱纳音 桑柘木 ✅")

    # 校验十神: 年干庚(金)对日主壬(水), 金生水=生我, 庚阳壬阳=同阴阳 → 偏印
    assert "偏印" in result.ten_gods["年柱"], f"年柱十神错误: {result.ten_gods['年柱']}"
    print("  年柱十神含偏印 ✅")

    # 校验十神: 月干甲(木)对日主壬(水), 水生木=我生, 甲阳壬阳=同阴阳 → 食神
    assert "食神" in result.ten_gods["月柱"], f"月柱十神错误: {result.ten_gods['月柱']}"
    print("  月柱十神含食神 ✅")

    # 校验十神: 时干丙(火)对日主壬(水), 水克火=我克, 丙阳壬阳=同阴阳 → 偏财
    assert "偏财" in result.ten_gods["时柱"], f"时柱十神错误: {result.ten_gods['时柱']}"
    print("  时柱十神含偏财 ✅")

    print(f"\n{'=' * 60}")
    print("🎉 All BaZi tests passed!")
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
    print(f"  四柱: {result2.four_pillars['年柱']} {result2.four_pillars['月柱']} {result2.four_pillars['日柱']} {result2.four_pillars['时柱']}")
    print(f"  日主: {result2.day_master} ({GAN_WUXING[result2.day_master]})")
    print(f"  五行: {result2.five_elements}")
    print(f"  用神: {result2.yong_shen} / 忌神: {result2.ji_shen}")
    print(f"  纳音: {result2.nayin}")


if __name__ == "__main__":
    test_bazi_engine()
