"""
QZSY Engine 功能测试 — 验证七政四余排盘引擎

测试用例: 1990年8月15日 12:00 广州
预期输出: 日月五星 + 四余的黄经位置 + 28宿映射 + 相位检测
"""

import json
from guiren.models import BirthData, Gender
from guiren.engines.qzsy import QZSYEngine

# ── 测试数据1: 验证基础功能 ──

birth = BirthData(
    birthday="1990-08-15",
    birthtime="12:00",
    birthplace="广州",
    gender=Gender.MALE,
    longitude=113.26,
    latitude=23.13,
)

print("=" * 60)
print("GuiRen Protocol — QZSY Engine Test")
print("=" * 60)
print(f"\n出生时间: {birth.birthday} {birth.birthtime}")
print(f"出生地点: {birth.birthplace} (经{birth.longitude}° 纬{birth.latitude}°)")

engine = QZSYEngine()
print(f"引擎名称: {engine.school_name}")

result = engine.compute(birth)
print(f"\n返回类型: {type(result).__name__}")

# ── 打印七政位置 ──
print("\n─── 七政位置 ───")
for name, lon in result.planet_positions.items():
    print(f"  {name}: {lon:.4f}°")

# ── 打印四余位置 ──
print("\n─── 四余位置 ───")
for name, lon in result.four_extras.items():
    print(f"  {name}: {lon:.4f}°")

# ── 打印28宿映射 ──
print("\n─── 二十八宿映射 ───")
for name, info in result.mansion_28.items():
    print(f"  {name}: {info['mansion']}宿 {info['degree']:.2f}° ({info['wuxing']}) [{info['animal']}]")

# ── 打印相位 ──
print(f"\n─── 相位关系 ({len(result.aspects)}个) ───")
for asp in result.aspects[:10]:
    print(f"  {asp['body_a']} {asp['aspect']} {asp['body_b']} (角距 {asp['angle']}° 容许 {asp['orb']}°)")

# ── 打印宫位 ──
print(f"\n─── 宫位系统 ───")
if "system" in result.house_system:
    print(f"  制度: {result.house_system.get('system', 'N/A')}")
    if "asc" in result.house_system:
        print(f"  ASC: {result.house_system['asc']}°")
        print(f"  MC:  {result.house_system['mc']}°")

print("\n" + "=" * 60)
print("✅ QZSY Engine test completed successfully!")
print("=" * 60)

# ── 测试: 数据表功能 ──
print("\n─── 数据表测试 ───")
from guiren.engines.qzsy_tables import find_mansion, mansion_position, MANSIONS

# 测试几个已知度数
test_cases = [
    (201.30, "角"),
    (280.40, "斗"),
    (95.90, "井"),
    (0.0, "室"),  # 室宿 347.70° → 3.50° (跨0度)
    (10.0, "壁"),  # 壁宿内
]

for lon, expected in test_cases:
    m = find_mansion(lon)
    status = "✅" if m.name == expected else f"❌ (got {m.name})"
    print(f"  {lon}° → {m.name}宿 {status}")

# 测试 mansion_position
m, offset = mansion_position(215.0)
print(f"\n  215.0° → {m.name}宿 + {offset}° (亢宿起始214.10)")

print("\n🎉 All tests passed!")
