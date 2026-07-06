"""
核心数据模型 — 磁场哈希与多维命理画像

出生时刻 = 那一刻磁场、能量的哈希值记录
不同派系 = 对同一份哈希的不同解码算法
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class CalendarType(str, Enum):
    """历法类型"""
    SOLAR = "solar"      # 阳历
    LUNAR = "lunar"      # 阴历
    AUTO = "auto"        # 自动检测


class Gender(str, Enum):
    """性别（影响排盘：阳男阴女顺行，阴男阳女逆行）"""
    MALE = "male"
    FEMALE = "female"


class BirthData(BaseModel):
    """出生时刻原始数据 — 磁场快照的输入"""
    birthday: str = Field(..., description="出生日期，格式 YYYY-MM-DD 或 农历描述")
    birthtime: str = Field(..., description="出生时间，格式 HH:MM")
    birthplace: str = Field(..., description="出生地点，如 '广州' 或 '113.23,23.16'")
    gender: Gender = Field(..., description="性别")
    calendar: CalendarType = Field(default=CalendarType.AUTO, description="历法类型")
    
    # 解析后的结构化数据
    longitude: Optional[float] = Field(default=None, description="出生地经度")
    latitude: Optional[float] = Field(default=None, description="出生地纬度")
    solar_datetime: Optional[datetime] = Field(default=None, description="阳历日期时间")
    lunar_year: Optional[int] = None
    lunar_month: Optional[int] = None
    lunar_day: Optional[int] = None
    lunar_is_leap: Optional[bool] = None


# ── 各派系解码输出 ──────────────────────────────────────────


class BaZiVector(BaseModel):
    """八字四柱解码向量"""
    four_pillars: dict = Field(default_factory=dict, description="四柱: {年柱,月柱,日柱,时柱}")
    day_master: str = Field(default="", description="日主天干")
    five_elements: dict = Field(default_factory=dict, description="五行力量分布: {木,火,土,金,水}")
    yong_shen: str = Field(default="", description="用神")
    ji_shen: str = Field(default="", description="忌神")
    ten_gods: dict = Field(default_factory=dict, description="十神分布")
    nayin: dict = Field(default_factory=dict, description="纳音五行")


class ZiWeiVector(BaseModel):
    """紫微斗数解码向量"""
    ming_gong: dict = Field(default_factory=dict, description="命宫: {宫位,主星,辅星}")
    palaces: list[dict] = Field(default_factory=list, description="12宫布局")
    si_hua: dict = Field(default_factory=dict, description="四化飞星: {化禄,化权,化科,化忌}")
    major_stars: list[str] = Field(default_factory=list, description="命宫主星列表")


class QZSYVector(BaseModel):
    """七政四余解码向量 — 基于真实天文行星位置"""
    planet_positions: dict = Field(default_factory=dict, description="七政位置: {日,月,金,木,水,火,土} → 度数")
    four_extras: dict = Field(default_factory=dict, description="四余位置: {紫气,月孛,罗睺,计都} → 度数")
    mansion_28: dict = Field(default_factory=dict, description="28宿: 各星所在宿度")
    aspects: list[dict] = Field(default_factory=list, description="相位关系: 合/刑/冲/害")
    house_system: dict = Field(default_factory=dict, description="宫位系统")


class LiuYaoVector(BaseModel):
    """六爻验证向量 — 用于验证性占卜"""
    hexagram: str = Field(default="", description="本卦")
    changed_hexagram: str = Field(default="", description="变卦")
    six_relatives: list[str] = Field(default_factory=list, description="六亲")
    six_spirits: list[str] = Field(default_factory=list, description="六神")
    world_response: dict = Field(default_factory=dict, description="世应关系")


# ── Source/Target 匹配画像 ──────────────────────────────


class SourceProfile(BaseModel):
    """
    Source 画像 — "我是谁" (能量溢出)

    描述一个人天生拥有且可以"给予"他人的能量资源。
    """
    ming_zhu_wuxing: str = Field(default="", description="命宫主五行")
    ming_zhu_star: str = Field(default="", description="命宫主星体")
    season: str = Field(default="", description="出生季节: 春/夏/秋/冬")
    ling_wuxing: str = Field(default="", description="出生令星五行")
    latitude: Optional[float] = Field(default=None, description="出生纬度")

    # 星体能量: {星名: 黄经}
    planet_positions: dict = Field(default_factory=dict, description="11颗星的黄经位置")

    # 天官化曜: {十神: 星名}
    tianguan_huayao: dict = Field(default_factory=dict, description="此人年干下的天官化曜表")

    # 同络组: [{stars, center_longitude, spread, wuxing_mix}]
    tongluo_groups: list[dict] = Field(default_factory=list, description="星群同络组")

    # 朝阳星体
    chaoyang_stars: list[str] = Field(default_factory=list, description="朝阳的星体列表")

    # 强势星 (令星 + 朝阳 + 高强度)
    strong_stars: list[str] = Field(default_factory=list, description="此人的强势星 (能量溢出)")

    # 年干支
    year_gan: str = Field(default="", description="年干")
    year_zhi: str = Field(default="", description="年支")
    
    # 命宫地支
    life_house_zhi: str = Field(default="", description="命宫地支")


class TargetProfile(BaseModel):
    """
    Target 画像 — "我需要谁" (能量缺口)

    描述一个人命格中缺失、需要外部补充的能量。
    """
    yong_xing: list[str] = Field(default_factory=list, description="用星 — 最需要的星体能量")
    ji_xing: list[str] = Field(default_factory=list, description="忌星 — 怕的星体能量")

    yong_shen: str = Field(default="", description="八字用神五行")
    ji_shen: str = Field(default="", description="八字忌神五行")

    # 天官需求 (我需要什么角色的贵人)
    needed_gods: list[str] = Field(
        default_factory=list,
        description="需要的天官角色 (如 正官、正财) — 若化曜落弱宫",
    )

    # 理想同络模式
    ideal_tongluo_wuxing: list[str] = Field(
        default_factory=list,
        description="理想的同络五行组合 (从夫妻宫主/天官推导)",
    )

    # 脆弱点
    vulnerable_star: str = Field(default="", description="命宫主或疾厄主 (最怕被克)")
    vulnerable_wuxing: str = Field(default="", description="脆弱点五行")

    # 季节能量需求
    seasonal_notes: str = Field(default="", description="四时能量解读备注")


# ── 四层匹配评分详情 ──────────────────────────────────────────


class MatchLayerScores(BaseModel):
    """四层匹配评分明细 — 可解释的匹配过程"""
    l1_supply_demand: float = Field(default=0.0, description="L1 供需互补分 (0~30)")
    l2_tianguan_mapping: float = Field(default=0.0, description="L2 天官映射分 (0~30)")
    l3_tongluo_resonance: float = Field(default=0.0, description="L3 同络共振分 (0~25)")
    l4_safety_check: float = Field(default=0.0, description="L4 安全检查分 (-15~+15)")

    l1_details: list[str] = Field(default_factory=list, description="L1评分明细")
    l2_details: list[str] = Field(default_factory=list, description="L2评分明细")
    l3_details: list[str] = Field(default_factory=list, description="L3评分明细")
    l4_details: list[str] = Field(default_factory=list, description="L4评分明细")

    @property
    def total(self) -> float:
        return self.l1_supply_demand + self.l2_tianguan_mapping + \
               self.l3_tongluo_resonance + self.l4_safety_check


# ── 多维融合画像 ──────────────────────────────────────────


class MultiDimProfile(BaseModel):
    """
    多维命理磁场画像 — 所有派系解码结果的融合

    这是整个协议的核心数据结构。它就像一个人的"磁场指纹"，
    由不同派系从不同维度解码同一个出生时刻的"磁场哈希"得到。
    """
    # 原始输入
    birth_data: BirthData

    # 各派系解码向量
    bazi: Optional[BaZiVector] = None
    ziwei: Optional[ZiWeiVector] = None
    qzsy: Optional[QZSYVector] = None
    liuyao: Optional[LiuYaoVector] = None

    # Source/Target 画像
    source: Optional[SourceProfile] = None
    target: Optional[TargetProfile] = None

    # 融合特征
    guiren_directions: dict = Field(
        default_factory=dict,
        description="贵人方位: {地理方位, 社交方位}"
    )
    wealth_directions: dict = Field(
        default_factory=dict,
        description="财富方位: {方位, 行业, 时间窗口}"
    )
    resonance_signature: list[float] = Field(
        default_factory=list,
        description="磁场共振签名向量 — 用于 zero-LLM 匹配"
    )

    # 元数据
    profile_version: str = "0.2.0"
    generated_at: Optional[datetime] = None


# ── 匹配结果 ──────────────────────────────────────────


class MatchResult(BaseModel):
    """单向匹配结果 A→B: B是否是A的贵人"""
    score_a_to_b: float = Field(default=0.0, description="A→B 贵人分 (0~100)")
    score_b_to_a: float = Field(default=0.0, description="B→A 贵人分 (0~100)")
    bidirectional_score: float = Field(default=0.0, description="双向贵人分")
    layers_a_to_b: Optional[MatchLayerScores] = None
    layers_b_to_a: Optional[MatchLayerScores] = None
    match_dimensions: list[str] = Field(default_factory=list, description="匹配维度描述")
    is_guiren: bool = Field(default=False, description="是否达到贵人阈值")

    # AI-native 知识增强 (Phase 2A)
    classical_context: list[dict] = Field(
        default_factory=list,
        description="RAG 检索的古籍引用 [{id, text, score}]",
    )
    interpretation_prompt: str = Field(
        default="",
        description="可喂给 LLM 的解读 prompt (含匹配数据 + 古籍上下文)",
    )
    knowledge_enrichment: dict = Field(default_factory=dict, description="古籍知识库的注解与扩展")


class DateMatchResult(BaseModel):
    """择日匹配结果"""
    date_str: str = Field(..., description="评估的日期, YYYY-MM-DD")
    total_score: float = Field(0.0, description="综合得分(0-100)")
    astrological_resonance: MatchResult = Field(..., description="人-日星体共振匹配")
    classical_modifiers: dict = Field(default_factory=dict, description="建除/黄道/三煞等经典修正")
    event_suitability: str = Field(default="", description="对具体事务的吉凶描述")
    knowledge_enrichment: dict = Field(default_factory=dict, description="古籍知识库的注解与扩展")


class SpaceMatchResult(BaseModel):
    """风水空间匹配结果"""
    location_or_facing: str = Field(..., description="评估的方位或空间属性")
    total_score: float = Field(0.0, description="综合得分(0-100)")
    bazhai_score: float = Field(0.0, description="八宅匹配得分")
    sanyuan_score: float = Field(0.0, description="三元九运吉用得分")
    spatial_resonance: MatchResult = Field(..., description="空间能量对人的共振")
    knowledge_enrichment: dict = Field(default_factory=dict, description="古籍知识库的注解与扩展")


class GuiRenCandidate(BaseModel):
    """贵人候选结果"""
    profile_hash: str = Field(..., description="候选人画像哈希")
    resonance_score: float = Field(..., description="共振评分 0-100")
    match_result: Optional[MatchResult] = Field(default=None, description="四层匹配详情")
    match_dimensions: list[str] = Field(default_factory=list, description="匹配维度")
    geographic_direction: Optional[str] = Field(default=None, description="地理方位建议")
    social_direction: Optional[str] = Field(default=None, description="社交方位建议")
    connection_hint: Optional[str] = Field(default=None, description="连接建议")


class ChainAnchor(BaseModel):
    """链上锚定记录"""
    profile_hash: str = Field(..., description="画像哈希（不含隐私数据）")
    chain_tx: str = Field(default="", description="链上交易 ID")
    link_data: dict = Field(default_factory=dict, description="锚定数据: 需求/目标/联系方式")
    anchored_at: Optional[datetime] = None
