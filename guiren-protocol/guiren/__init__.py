"""
GuiRen Protocol — 基于命理磁场编码的 Agent 匹配协议

核心架构:
    Layer 1 (核心协议): engines/ → encoders/ → matcher/
    Layer 2 (接口层):   api/ (MCP + REST) + cli/
    Layer 3 (链上层):   chain/

使用方式:
    from guiren import MagneticFieldEncoder, ResonanceDetector
    profile = MagneticFieldEncoder.from_birth("1990-03-15", "14:30", "广州")
    matches = ResonanceDetector.find_guiren(profile)
"""

__version__ = "0.1.0"
