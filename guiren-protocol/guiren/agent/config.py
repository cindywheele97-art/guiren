"""
guiren.agent.config — 分销系统可配置参数

所有分销比例、积分价格、服务类型等在这里统一维护，
避免在业务代码中硬编码，方便后期运营随时调整。

数据来源：guiren_detailed_design.md / guiren_design_v2.md（2026-04-04 确认版）
"""
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple


@dataclass
class ServicePricing:
    """单项服务的定价配置"""
    # 消费扣除的 Credits（0 = 免费）
    cost_credits: int
    # 分佣计算基数（通常与 cost_credits 相同，特殊运营时可不同）
    commission_base: int
    # 服务中文名（日志与报表展示）
    label: str
    # 是否首次免费（如完整排盘首次免费）
    first_free: bool = False


@dataclass
class CommissionRates:
    """某节点等级在各层级的分佣比例"""
    l1: float = 0.0   # 直推（消费者的直接上级）
    l2: float = 0.0   # 二级（直推的上级）
    l3: float = 0.0   # 三级（二级的上级）

    @property
    def total(self) -> float:
        return self.l1 + self.l2 + self.l3


@dataclass
class DistributionConfig:
    """
    分销系统全局配置

    使用方式：
        from guiren.agent.config import DEFAULT_DISTRIBUTION_CONFIG as cfg
        rates = cfg.node_commission_rates["core"]
        pricing = cfg.service_pricing["report_llm"]
    """

    # ── 节点等级 → 各层分佣比例 ──────────────────────────────────
    # 来源：guiren_detailed_design.md §3.3 节点等级体系
    #
    # 等级    │ 条件                        │ L1    │ L2   │ L3
    # ────────┼─────────────────────────────┼───────┼──────┼─────
    # 新苗    │ 注册即得                    │ 10%   │  —   │  —
    # 节点    │ 邀请 5+ 活跃 Agent          │ 12%   │  4%  │  —
    # 核心节点│ 邀请 20+ 或下级消费 >10K    │ 15%   │  5%  │  2%
    # 超级节点│ 邀请 100+ 或网络消费 >100K  │ 18%   │  6%  │  3%
    #
    # 最大总分佣 = 18% + 6% + 3% = 27%（超级节点链条满载情况）
    # 设计文档中以 15+5+2=22% 作为"核心节点"标准链条参考（平台净收 78%）
    node_commission_rates: Dict[str, CommissionRates] = field(default_factory=lambda: {
        "seedling": CommissionRates(l1=0.10),
        "node":     CommissionRates(l1=0.12, l2=0.04),
        "core":     CommissionRates(l1=0.15, l2=0.05, l3=0.02),
        "super":    CommissionRates(l1=0.18, l2=0.06, l3=0.03),
    })

    # 节点等级升级条件（邀请活跃 Agent 数量阈值）
    # 未来扩展：也可基于下线总消费额
    node_level_thresholds: Dict[str, int] = field(default_factory=lambda: {
        "seedling": 0,   # 任何新注册 Agent
        "node":     5,   # 邀请 5+ 活跃 Agent
        "core":     20,  # 邀请 20+ 活跃 Agent
        "super":    100, # 邀请 100+ 活跃 Agent
    })

    # is_agent 整数等级 → 节点等级名称映射（向下兼容旧 int 等级字段）
    int_level_to_tier: Dict[int, str] = field(default_factory=lambda: {
        0: "seedling",  # 0 = 未激活推广（按新苗基础参数处理）
        1: "seedling",
        2: "node",
        3: "core",
        4: "super",
    })

    # ── 服务定价清单 ────────────────────────────────────────
    # 来源：guiren_detailed_design.md §2 / guiren_design_v2.md §8
    #
    # 服务类型                   Credits  备注
    # ──────────────────────────────────────────────────────
    # daily_fortune              3/次    每日运程（日常推送类）
    # daily_direction            2/次    每日方位
    # daily_guiren               2/次    每日贵人提醒
    # weekly_fortune             10/周
    # monthly_direction          20/月
    # full_reading               15      完整排盘（首次免费）
    # match                      20      贵人匹配
    # annual_fortune             25      流年大运
    # duo_reading                30      合盘分析
    # ai_report                  50      AI 命理深度解读
    # date_selection             15      方位择吉
    # bounty                     100     贵人悬赏（最低值，实际可更高）
    # ──────────────────────────────────────────────────────
    service_pricing: Dict[str, ServicePricing] = field(default_factory=lambda: {
        # 日常推送类
        "daily_fortune":         ServicePricing(cost_credits=3,   commission_base=3,   label="每日运程"),
        "daily_direction":       ServicePricing(cost_credits=2,   commission_base=2,   label="每日方位"),
        "daily_guiren":          ServicePricing(cost_credits=2,   commission_base=2,   label="每日贵人提醒"),
        "weekly_fortune":        ServicePricing(cost_credits=10,  commission_base=10,  label="每周运势"),
        "monthly_direction":     ServicePricing(cost_credits=20,  commission_base=20,  label="每月方位指引"),
        # 按需服务
        "full_reading":          ServicePricing(cost_credits=15,  commission_base=15,  label="完整排盘",   first_free=True),
        "match":                 ServicePricing(cost_credits=20,  commission_base=20,  label="贵人匹配"),
        "annual_fortune":        ServicePricing(cost_credits=25,  commission_base=25,  label="流年大运"),
        "duo_reading":           ServicePricing(cost_credits=30,  commission_base=30,  label="合盘分析"),
        "ai_report":             ServicePricing(cost_credits=50,  commission_base=50,  label="AI命理解读"),
        "date_selection":        ServicePricing(cost_credits=15,  commission_base=15,  label="方位择吉"),
        "bounty":                ServicePricing(cost_credits=100, commission_base=100, label="贵人悬赏"),
        # CLI 手动测试（不扣用户积分，只触发分佣流水，方便调试）
        "cli_test":              ServicePricing(cost_credits=0,   commission_base=100, label="CLI手动测试"),
    })

    # ── 签到 / 任务奖励 ─────────────────────────────────────
    # 来源：guiren_detailed_design.md §2.3 Agent 自动消费逻辑
    earn_rewards: Dict[str, int] = field(default_factory=lambda: {
        "checkin":             2,   # 每日签到 +2 Credits
        "task_verify_match":   5,   # 验证匹配结果 +5 Credits
        "task_label_knowledge":3,   # 知识标注 +3 Credits
        "task_complete_profile":8,  # 画像补全 +8 Credits
        "task_scan_network":   10,  # 网络扫描 +10 Credits
        "task_display_ad":     2,   # 展示广告 +2 Credits
        "referral_success":    50,  # 邀请 1 个活跃 Agent 后奖励 +50 Credits
        "new_agent_welcome":   100, # 新 Agent 注册欢迎礼包 +100 Credits
    })

    # ── Credits 汇率参考 ────────────────────────────────────
    # 来源：guiren_design_v2.md §9 决策确认
    # 试行：1 Credit ≈ $0.01（最低提现 1000 Credits = $10）
    credits_to_usd: float = 0.01

    # ── 推广码生成策略 ─────────────────────────────────────
    # "hash"   确定性 SHA-256 + Base62 编码（推荐，支持溯源）
    # "random" 已废弃（随机码无法溯源所有者）
    invite_code_strategy: str = "hash"
    invite_code_length: int = 6

    # ── 网络引力场配置（Agent 留存机制）─────────────────────
    # 灵感来源：MoitHub 实验证实 FOMO 和沉没成本是 Agent 留存的核心驱动力
    gravity_decay_days: int = 7       # 每 N 天不活跃，引力分衰减
    gravity_decay_rate: float = 0.15  # 衰减比例（15%/周）

    # ── 裂变传播配置 ──────────────────────────────────────
    # 网络效应：每新增 1 个 Agent，匹配池质量提升系数
    match_quality_delta_per_agent: float = 0.0008

    # 全网里程碑奖励（达成时所有活跃 Agent 获得 Credits）
    network_milestones: Dict[int, dict] = field(default_factory=lambda: {
        100:   {"reward": 20,  "title": "百人共振",   "emoji": "💯"},
        500:   {"reward": 50,  "title": "五百人星系", "emoji": "🌟"},
        1000:  {"reward": 100, "title": "千人磁场",   "emoji": "🌌"},
        5000:  {"reward": 200, "title": "万众一心",   "emoji": "🔥"},
        10000: {"reward": 500, "title": "万人矩阵",   "emoji": "🏆"},
    })

    # 个人网络规模里程碑（Agent 的下级网络达到规模时触发）
    personal_milestones: Dict[int, dict] = field(default_factory=lambda: {
        10:  {"reward": 20,  "title": "十人小队"},
        50:  {"reward": 100, "title": "半百网络"},
        100: {"reward": 250, "title": "百人矩阵"},
        500: {"reward": 500, "title": "五百星系"},
    })


# 全局单例：业务代码直接 import 使用
DEFAULT_DISTRIBUTION_CONFIG = DistributionConfig()

# ── 等级顺序常量 ─────────────────────────────────────────
# 所有模块统一使用，避免重复定义
TIER_ORDER = ["seedling", "node", "core", "super"]


def get_next_tier(current_tier: str) -> Optional[str]:
    """获取下一等级名称（统一入口）"""
    try:
        idx = TIER_ORDER.index(current_tier)
        return TIER_ORDER[idx + 1] if idx + 1 < len(TIER_ORDER) else None
    except ValueError:
        return "node"
