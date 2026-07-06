"""
guiren.report.generator — LLM 报告生成器

支持 OpenAI 和 Anthropic 双后端，通过环境变量配置:
    GUIREN_LLM_PROVIDER=openai  (默认)
    GUIREN_LLM_API_KEY=sk-xxx
    GUIREN_LLM_MODEL=gpt-4o    (可选，覆盖默认模型)

用法:
    from guiren.report.generator import get_report_generator
    gen = get_report_generator()
    report = gen.generate_profile_report(profile)
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Optional

from guiren.models import (
    DateMatchResult,
    MatchResult,
    MultiDimProfile,
    SpaceMatchResult,
)
from guiren.report.prompts import (
    DATE_REPORT_TEMPLATE,
    FENGSHUI_REPORT_TEMPLATE,
    MATCH_REPORT_TEMPLATE,
    PROFILE_REPORT_TEMPLATE,
    SYSTEM_PROMPT_MASTER,
)


class ReportGenerator(ABC):
    """报告生成器基类"""

    @abstractmethod
    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """调用 LLM API"""
        ...

    def generate_profile_report(self, profile: MultiDimProfile) -> str:
        """生成个人命盘报告"""
        # 收集 RAG 上下文
        classical_context = self._get_classical_context(
            f"{profile.source.ming_zhu_wuxing} {profile.source.ming_zhu_star} "
            f"{profile.source.season} 命宫 贵人"
            if profile.source else "命宫 贵人"
        )

        # 八字信息
        bazi_info = ""
        if profile.bazi and profile.bazi.four_pillars:
            for pillar_name, pillar in profile.bazi.four_pillars.items():
                if isinstance(pillar, (list, tuple)) and len(pillar) >= 2:
                    bazi_info += f"- {pillar_name}: {pillar[0]}{pillar[1]}\n"

        user_prompt = PROFILE_REPORT_TEMPLATE.format(
            birthday=profile.birth_data.birthday,
            birthtime=profile.birth_data.birthtime,
            birthplace=profile.birth_data.birthplace,
            gender=profile.birth_data.gender.value if profile.birth_data.gender else "未知",
            bazi_info=bazi_info or "未计算",
            ming_zhu_wuxing=profile.source.ming_zhu_wuxing if profile.source else "未知",
            ming_zhu_star=profile.source.ming_zhu_star if profile.source else "未知",
            season=profile.source.season if profile.source else "未知",
            ling_wuxing=profile.source.ling_wuxing if profile.source else "未知",
            strong_stars=", ".join(profile.source.strong_stars) if profile.source else "无",
            chaoyang_stars=", ".join(profile.source.chaoyang_stars) if profile.source else "无",
            yong_xing=", ".join(profile.target.yong_xing) if profile.target else "无",
            ji_xing=", ".join(profile.target.ji_xing) if profile.target else "无",
            yong_shen=profile.target.yong_shen if profile.target else "未知",
            ji_shen=profile.target.ji_shen if profile.target else "未知",
            signature_dims=len(profile.resonance_signature),
            classical_context=classical_context,
        )

        return self._call_llm(SYSTEM_PROMPT_MASTER, user_prompt)

    def generate_match_report(
        self, result: MatchResult, a: MultiDimProfile, b: MultiDimProfile
    ) -> str:
        """生成双人匹配报告"""
        classical_context = self._get_classical_context(
            f"贵人 匹配 {result.match_dimensions}"
        )

        layers_a2b = result.layers_a_to_b
        l1_a2b_details = "\n".join(f"  - {d}" for d in (layers_a2b.l1_details if layers_a2b else []))
        l2_a2b_details = "\n".join(f"  - {d}" for d in (layers_a2b.l2_details if layers_a2b else []))
        l3_a2b_details = "\n".join(f"  - {d}" for d in (layers_a2b.l3_details if layers_a2b else []))
        l4_a2b_details = "\n".join(f"  - {d}" for d in (layers_a2b.l4_details if layers_a2b else []))

        user_prompt = MATCH_REPORT_TEMPLATE.format(
            score_a_to_b=result.score_a_to_b,
            score_b_to_a=result.score_b_to_a,
            bidirectional_score=result.bidirectional_score,
            is_guiren="✅ 是贵人" if result.is_guiren else "❌ 暂未达到贵人阈值",
            l1_a2b=layers_a2b.l1_supply_demand if layers_a2b else 0,
            l1_a2b_details=l1_a2b_details or "  - 无详细数据",
            l2_a2b=layers_a2b.l2_tianguan_mapping if layers_a2b else 0,
            l2_a2b_details=l2_a2b_details or "  - 无详细数据",
            l3_a2b=layers_a2b.l3_tongluo_resonance if layers_a2b else 0,
            l3_a2b_details=l3_a2b_details or "  - 无详细数据",
            l4_a2b=layers_a2b.l4_safety_check if layers_a2b else 0,
            l4_a2b_details=l4_a2b_details or "  - 无详细数据",
            match_dimensions=", ".join(result.match_dimensions),
            a_ming_zhu_star=a.source.ming_zhu_star if a.source else "未知",
            a_ming_zhu_wuxing=a.source.ming_zhu_wuxing if a.source else "未知",
            a_season=a.source.season if a.source else "未知",
            a_year_gan=a.source.year_gan if a.source else "未知",
            b_ming_zhu_star=b.source.ming_zhu_star if b.source else "未知",
            b_ming_zhu_wuxing=b.source.ming_zhu_wuxing if b.source else "未知",
            b_season=b.source.season if b.source else "未知",
            classical_context=classical_context,
        )

        return self._call_llm(SYSTEM_PROMPT_MASTER, user_prompt)

    def generate_date_report(
        self, result: DateMatchResult, profile: MultiDimProfile
    ) -> str:
        """生成择日报告"""
        classical_context = self._get_classical_context(
            f"择日 {result.classical_modifiers.get('建除十二神', '')} "
            f"{result.classical_modifiers.get('黄道十二神', '')}"
        )

        user_prompt = DATE_REPORT_TEMPLATE.format(
            date_str=result.date_str,
            event_type=result.event_suitability or "通用",
            total_score=result.total_score,
            jian_chu=result.classical_modifiers.get("建除十二神", "未知"),
            huangdao=result.classical_modifiers.get("黄道十二神", "未知"),
            event_suitability=result.event_suitability or "无特殊事件",
            ming_zhu_star=profile.source.ming_zhu_star if profile.source else "未知",
            ming_zhu_wuxing=profile.source.ming_zhu_wuxing if profile.source else "未知",
            yong_shen=profile.target.yong_shen if profile.target else "未知",
            classical_context=classical_context,
        )

        return self._call_llm(SYSTEM_PROMPT_MASTER, user_prompt)

    def generate_fengshui_report(
        self, result: SpaceMatchResult, profile: MultiDimProfile
    ) -> str:
        """生成风水报告"""
        classical_context = self._get_classical_context(
            f"风水 八宅 三元九运 {result.location_or_facing}"
        )

        # 判断东四/西四命
        life_gua_type = "东四命" if result.bazhai_score >= 20 else "西四命"

        user_prompt = FENGSHUI_REPORT_TEMPLATE.format(
            location_or_facing=result.location_or_facing,
            total_score=result.total_score,
            bazhai_score=result.bazhai_score,
            sanyuan_score=result.sanyuan_score,
            resonance_score=round(result.total_score - result.bazhai_score - result.sanyuan_score, 1),
            ming_zhu_star=profile.source.ming_zhu_star if profile.source else "未知",
            ming_zhu_wuxing=profile.source.ming_zhu_wuxing if profile.source else "未知",
            life_gua_type=life_gua_type,
            classical_context=classical_context,
        )

        return self._call_llm(SYSTEM_PROMPT_MASTER, user_prompt)

    def _get_classical_context(self, query: str) -> str:
        """从 RAG 获取古籍上下文"""
        try:
            from guiren.knowledge.rag import get_rag
            rag = get_rag()
            return rag.search_and_format(query, top_k=4)
        except Exception:
            return "（古籍知识库未加载）"


# ── OpenAI 实现 ───────────────────────────────────────

class OpenAIReportGenerator(ReportGenerator):
    """OpenAI GPT 报告生成器"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GUIREN_LLM_API_KEY", "")
        self.model = model or os.environ.get("GUIREN_LLM_MODEL", "gpt-4o")

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=4096,
        )
        return response.choices[0].message.content or ""


# ── Anthropic 实现 ────────────────────────────────────

class AnthropicReportGenerator(ReportGenerator):
    """Anthropic Claude 报告生成器"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GUIREN_LLM_API_KEY", "")
        self.model = model or os.environ.get("GUIREN_LLM_MODEL", "claude-sonnet-4-20250514")

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.content[0].text if response.content else ""


# ── 离线/Mock 实现 ────────────────────────────────────

class OfflineReportGenerator(ReportGenerator):
    """离线报告生成器 — 不调用 LLM，直接返回结构化文本"""

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        import re
        # Remove the classical textual references from the raw output in offline mode
        display_prompt = re.sub(r"## 古籍知识参考.*?请生成包含", "请生成包含", user_prompt, flags=re.DOTALL)
        
        return (
            "# 命理分析报告\n\n"
            "> ⚠️ 当前未配置 LLM API Key，以下为引擎原始数据。\n"
            "> 配置方法: 设置环境变量 `GUIREN_LLM_API_KEY`\n\n"
            "---\n\n"
            f"{display_prompt}\n"
        )


# ── Google Gemini 实现 ────────────────────────────────

class GeminiReportGenerator(ReportGenerator):
    """Google Gemini AI 报告生成器"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GUIREN_LLM_API_KEY", "")
        self.model = model or os.environ.get("GUIREN_LLM_MODEL", "gemini-2.5-flash")

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        from google import genai

        client = genai.Client(api_key=self.api_key)
        response = client.models.generate_content(
            model=self.model,
            contents=user_prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=4096,
            ),
        )
        return response.text or ""


# ── 工厂函数 ──────────────────────────────────────────

def get_report_generator() -> ReportGenerator:
    """
    根据环境变量获取报告生成器

    环境变量:
        GUIREN_LLM_PROVIDER: openai / anthropic / gemini / offline (默认 openai)
        GUIREN_LLM_API_KEY: API Key
        GUIREN_LLM_MODEL: 模型名称 (可选)
    """
    provider = os.environ.get("GUIREN_LLM_PROVIDER", "openai").lower()
    api_key = os.environ.get("GUIREN_LLM_API_KEY", "")

    if not api_key:
        return OfflineReportGenerator()

    if provider == "anthropic":
        return AnthropicReportGenerator(api_key=api_key)
    elif provider == "gemini" or provider == "google":
        return GeminiReportGenerator(api_key=api_key)
    else:
        return OpenAIReportGenerator(api_key=api_key)
