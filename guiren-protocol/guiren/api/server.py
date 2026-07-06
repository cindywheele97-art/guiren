"""
GuiRen REST API — FastAPI 接口层 (v2)

端点:
    POST /v1/profile         — 生成磁场画像
    POST /v1/match           — 双人贵人匹配
    POST /v1/pool            — 候选池匹配
    POST /v1/date/*          — 择日评估
    POST /v1/fengshui/*      — 风水评估
    POST /v1/report/*        — LLM 报告生成
    POST /v1/user/*          — 用户/画像管理
    GET  /v1/health          — 健康检查

启动:
    uvicorn guiren.api.server:app --reload --port 8000
"""

from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from guiren.encoders import MagneticFieldEncoder
from guiren.matcher import ResonanceDetector
from guiren.engines.date_selection import DateSelectionEngine
from guiren.engines.fengshui import FengShuiEngine
from guiren.models import (
    MatchResult,
    MultiDimProfile,
    GuiRenCandidate,
)


# ── App ───────────────────────────────────────────────────

app = FastAPI(
    title="GuiRen Protocol API",
    description="基于命理磁场编码的 Agent 匹配协议 — 确定性计算 + LLM 报告",
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 单例
_encoder = MagneticFieldEncoder()
_detector = ResonanceDetector()
_date_engine = DateSelectionEngine(_detector)
_fengshui_engine = FengShuiEngine(_detector)


# ── 请求/响应模型 ─────────────────────────────────────────

class BirthInput(BaseModel):
    """出生信息输入"""
    birthday: str = Field(..., description="出生日期 YYYY-MM-DD", examples=["1990-03-15"])
    birthtime: str = Field(..., description="出生时间 HH:MM", examples=["14:30"])
    birthplace: str = Field(..., description="出生地点", examples=["广州"])
    gender: str = Field(..., description="性别 male/female", examples=["male"])
    calendar: str = Field(default="auto", description="历法 solar/lunar/auto")
    latitude: Optional[float] = Field(default=None, description="出生纬度", examples=[23.13])
    longitude: Optional[float] = Field(default=None, description="出生经度", examples=[113.26])
    user_id: Optional[int] = Field(default=None, description="用户ID（提供则扣除积分并触发分佣）")


class MatchInput(BaseModel):
    """双人匹配输入"""
    person_a: BirthInput
    person_b: BirthInput
    include_knowledge: bool = Field(default=False, description="是否使用古籍知识增强")
    user_id: Optional[int] = Field(default=None, description="用户ID（提供则扣除积分并触发分佣）")


class MatchFromProfileInput(BaseModel):
    """从已有画像匹配"""
    profile_a: dict
    profile_b: dict
    include_knowledge: bool = Field(default=False, description="是否使用古籍知识增强")


class PoolInput(BaseModel):
    """候选池匹配输入"""
    target: BirthInput
    candidates: list[BirthInput]
    top_k: int = Field(default=10, ge=1, le=100)


class ProfileResponse(BaseModel):
    """画像响应"""
    success: bool = True
    profile: dict
    summary: dict  # 精简摘要
    billing: dict = Field(default_factory=dict, description="计费信息")


class MatchResponse(BaseModel):
    """匹配响应"""
    success: bool = True
    result: dict
    summary: dict  # 精简摘要
    knowledge_enrichment: dict = Field(default_factory=dict, description="古籍知识增强数据")
    billing: dict = Field(default_factory=dict, description="计费信息")


class PoolResponse(BaseModel):
    """候选池响应"""
    success: bool = True
    candidates: list[dict]
    total_candidates: int
    guiren_count: int


class DateEvalInput(BaseModel):
    """择日评估输入"""
    target: BirthInput
    date: str = Field(..., description="评估日期 YYYY-MM-DD", examples=["2026-05-20"])
    event_type: Optional[str] = Field(default=None, description="事件类型(可选)", examples=["结婚"])
    include_knowledge: bool = Field(default=False, description="是否包含古籍知识增强")


class DateEvalResponse(BaseModel):
    """择日评估响应"""
    success: bool = True
    result: dict


class DateSearchInput(BaseModel):
    """择日搜索池输入"""
    target: BirthInput
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD", examples=["2026-05-01"])
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD", examples=["2026-05-31"])
    event_type: Optional[str] = Field(default=None, description="事件类型(可选)", examples=["结婚"])
    top_k: int = Field(default=5, ge=1, le=30)
    include_knowledge: bool = Field(default=False, description="是否包含古籍知识增强")


class DateSearchResponse(BaseModel):
    """择日搜索池响应"""
    success: bool = True
    results: list[dict]

class SpaceEvalInput(BaseModel):
    """风水空间评估输入"""
    target: BirthInput
    location_or_facing: str = Field(..., description="空间朝向或位置", examples=["坐北朝南"])
    include_knowledge: bool = Field(default=False, description="是否包含古籍知识增强")


class SpaceEvalResponse(BaseModel):
    """风水空间评估响应"""
    success: bool = True
    result: dict


class HealthResponse(BaseModel):
    """健康检查"""
    status: str = "ok"
    version: str = "0.1.0"
    engines: dict
    timestamp: str


# ── 端点 ─────────────────────────────────────────────────

@app.get("/v1/health", response_model=HealthResponse)
async def health():
    """健康检查 — 验证引擎可用性"""
    return HealthResponse(
        engines={
            "bazi": "ready",
            "ziwei": "ready",
            "qzsy": "ready",
            "encoder": "ready",
            "matcher": "ready",
            "date": "ready",
            "fengshui": "ready",
        },
        timestamp=datetime.now().isoformat(),
    )


@app.post("/v1/profile", response_model=ProfileResponse)
async def create_profile(input: BirthInput):
    """
    生成多维命理磁场画像

    输入出生信息，返回融合了八字、紫微、七政四余的完整磁场画像，
    包含 Source(我是谁) 和 Target(我需要谁) 双画像。
    """
    try:
        profile = MagneticFieldEncoder.from_birth(
            birthday=input.birthday,
            birthtime=input.birthtime,
            birthplace=input.birthplace,
            gender=input.gender,
            calendar=input.calendar,
            latitude=input.latitude,
            longitude=input.longitude,
        )

        summary = _build_profile_summary(profile)

        # ── 经济系统 ──
        billing = {}
        if input.user_id is not None:
            from guiren.db.session import get_session
            from guiren.agent.distribution import DistributionManager
            from guiren.db.crud import save_profile as db_save_profile
            with get_session() as db:
                mgr = DistributionManager(db)
                success, spent, commission, msg = mgr.spend_and_commission(input.user_id, "full_reading")
                if not success:
                    raise HTTPException(status_code=402, detail=msg)
                billing = {"spent": spent, "commission": commission, "message": msg}
                # 保存画像到 DB
                db_save_profile(
                    session=db, user_id=input.user_id, label="自己",
                    birth_data_json=input.model_dump(mode="json"),
                    profile_json=profile.model_dump(mode="json"),
                    summary=f"{input.birthday} {input.birthtime} {input.birthplace}",
                )

        return ProfileResponse(
            profile=profile.model_dump(mode="json"),
            summary=summary,
            billing=billing,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/match", response_model=MatchResponse)
async def match_pair(input: MatchInput):
    """
    双人贵人匹配

    输入两人出生信息，计算非对称四层匹配分:
    - L1 供需互补 (0~30)
    - L2 天官映射 (0~30)
    - L3 同络共振 (0~25)
    - L4 安全检查 (-15~+15)

    注意: A→B 分数 ≠ B→A，匹配是非对称的！
    """
    try:
        profile_a = MagneticFieldEncoder.from_birth(
            birthday=input.person_a.birthday,
            birthtime=input.person_a.birthtime,
            birthplace=input.person_a.birthplace,
            gender=input.person_a.gender,
            calendar=input.person_a.calendar,
            latitude=input.person_a.latitude,
            longitude=input.person_a.longitude,
        )
        profile_b = MagneticFieldEncoder.from_birth(
            birthday=input.person_b.birthday,
            birthtime=input.person_b.birthtime,
            birthplace=input.person_b.birthplace,
            gender=input.person_b.gender,
            calendar=input.person_b.calendar,
            latitude=input.person_b.latitude,
            longitude=input.person_b.longitude,
        )

        result = _detector.compute_bidirectional(profile_a, profile_b)
        summary = _build_match_summary(result)

        enrichment = {}
        if input.include_knowledge:
            from guiren.knowledge.match_context import enrich_match_with_knowledge
            enrichment = enrich_match_with_knowledge(result, profile_a.source, profile_b.source)

        # ── 经济系统 ──
        billing = {}
        if input.user_id is not None:
            from guiren.db.session import get_session
            from guiren.agent.distribution import DistributionManager
            with get_session() as db:
                mgr = DistributionManager(db)
                success, spent, commission, msg = mgr.spend_and_commission(input.user_id, "match")
                if not success:
                    raise HTTPException(status_code=402, detail=msg)
                billing = {"spent": spent, "commission": commission, "message": msg}

        return MatchResponse(
            result=result.model_dump(mode="json"),
            summary=summary,
            knowledge_enrichment=enrichment,
            billing=billing,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/match/from-profiles", response_model=MatchResponse)
async def match_from_profiles(input: MatchFromProfileInput):
    """从已有画像进行匹配（跳过排盘，直接匹配）"""
    try:
        profile_a = MultiDimProfile(**input.profile_a)
        profile_b = MultiDimProfile(**input.profile_b)

        result = _detector.compute_bidirectional(profile_a, profile_b)
        summary = _build_match_summary(result)

        enrichment = {}
        if input.include_knowledge:
            from guiren.knowledge.match_context import enrich_match_with_knowledge
            enrichment = enrich_match_with_knowledge(result, profile_a.source, profile_b.source)

        return MatchResponse(
            result=result.model_dump(mode="json"),
            summary=summary,
            knowledge_enrichment=enrichment,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/pool", response_model=PoolResponse)
async def match_pool(input: PoolInput):
    """
    候选池匹配 — 在候选人中寻找贵人

    输出按双向贵人分降序排列，标注是否达到贵人阈值。
    """
    try:
        target_profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        candidate_profiles = []
        for c in input.candidates:
            p = MagneticFieldEncoder.from_birth(
                birthday=c.birthday,
                birthtime=c.birthtime,
                birthplace=c.birthplace,
                gender=c.gender,
                calendar=c.calendar,
                latitude=c.latitude,
                longitude=c.longitude,
            )
            candidate_profiles.append(p)

        results = _detector.find_guiren(
            target_profile, candidate_profiles, top_k=input.top_k
        )

        guiren_count = sum(
            1 for r in results if r.match_result and r.match_result.is_guiren
        )

        return PoolResponse(
            candidates=[r.model_dump(mode="json") for r in results],
            total_candidates=len(input.candidates),
            guiren_count=guiren_count,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/date/evaluate", response_model=DateEvalResponse)
async def evaluate_date(input: DateEvalInput):
    """
    择日评估 — 判定某日对特定人的能量共振
    
    输出: 混合经典规则(建除/黄道)与磁场共振分数的综合得分(0~100)
    """
    try:
        target_profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        res = _date_engine.evaluate_date(
            target_profile=target_profile,
            target_date=input.date,
            event_type=input.event_type
        )
        
        # 清除 knowledge 依据配置
        res_dict = res.model_dump(mode="json")
        if not input.include_knowledge:
            res_dict.pop("knowledge_enrichment", None)

        return DateEvalResponse(result=res_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/date/search_pool", response_model=DateSearchResponse)
async def search_date_pool(input: DateSearchInput):
    """
    择日搜索池 — 在一段时间内寻找最适合人的吉日
    """
    try:
        target_profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        results = _date_engine.find_best_dates(
            target_profile=target_profile,
            start_date=input.start_date,
            end_date=input.end_date,
            event_type=input.event_type,
            top_k=input.top_k
        )
        
        output_results = []
        for res in results:
            res_dict = res.model_dump(mode="json")
            if not input.include_knowledge:
                res_dict.pop("knowledge_enrichment", None)
            output_results.append(res_dict)

        return DateSearchResponse(results=output_results)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/fengshui/evaluate", response_model=SpaceEvalResponse)
async def evaluate_fengshui(input: SpaceEvalInput):
    """
    风水空间评估 — 判定某方位于人的能量匹配度
    
    输出: 混合八宅(东/西四命), 三元(紫白飞星)与磁场共振分数的综合得分(0~100)
    """
    try:
        target_profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        res = _fengshui_engine.evaluate_space(
            target_profile=target_profile,
            location_or_facing=input.location_or_facing
        )
        
        # 清除 knowledge 依据配置
        res_dict = res.model_dump(mode="json")
        if not input.include_knowledge:
            res_dict.pop("knowledge_enrichment", None)

        return SpaceEvalResponse(result=res_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── 内部辅助 ──────────────────────────────────────────────

def _build_profile_summary(profile: MultiDimProfile) -> dict:
    """构建画像精简摘要"""
    summary = {
        "birthday": profile.birth_data.birthday,
        "birthtime": profile.birth_data.birthtime,
        "birthplace": profile.birth_data.birthplace,
    }

    if profile.bazi:
        summary["day_master"] = profile.bazi.day_master
        summary["yong_shen"] = profile.bazi.yong_shen

    if profile.source:
        summary["ming_zhu"] = f"{profile.source.ming_zhu_star}({profile.source.ming_zhu_wuxing})"
        summary["season"] = profile.source.season
        summary["strong_stars"] = profile.source.strong_stars
        summary["chaoyang_stars"] = profile.source.chaoyang_stars

    if profile.target:
        summary["yong_xing"] = profile.target.yong_xing
        summary["ji_xing"] = profile.target.ji_xing
        summary["seasonal_notes"] = profile.target.seasonal_notes

    summary["signature_dims"] = len(profile.resonance_signature)

    return summary


def _build_match_summary(result: MatchResult) -> dict:
    """构建匹配结果精简摘要"""
    return {
        "score_a_to_b": result.score_a_to_b,
        "score_b_to_a": result.score_b_to_a,
        "bidirectional": result.bidirectional_score,
        "is_guiren": result.is_guiren,
        "dimensions": result.match_dimensions,
        "verdict": (
            "🌟 是贵人!"
            if result.is_guiren
            else "🤝 有缘分"
            if result.bidirectional_score >= 30
            else "🔍 缘分一般"
        ),
    }


# ── 启动事件 ────────────────────────────────────────

@app.on_event("startup")
def startup_event():
    """启动时初始化数据库"""
    try:
        from guiren.db.session import init_db
        init_db()
    except Exception:
        pass  # DB 依赖未安装时静默跳过


# ── 报告生成端点 ───────────────────────────────────


class ReportInput(BaseModel):
    """报告生成输入"""
    target: BirthInput
    user_id: Optional[int] = Field(default=None, description="用户ID(可选，用于保存报告)")


class MatchReportInput(BaseModel):
    """匹配报告输入"""
    person_a: BirthInput
    person_b: BirthInput
    user_id: Optional[int] = None


class DateReportInput(BaseModel):
    """择日报告输入"""
    target: BirthInput
    date: str = Field(..., description="评估日期 YYYY-MM-DD")
    event_type: Optional[str] = None
    user_id: Optional[int] = None


class FengshuiReportInput(BaseModel):
    """风水报告输入"""
    target: BirthInput
    location_or_facing: str = Field(..., description="空间朝向")
    user_id: Optional[int] = None


class ReportResponse(BaseModel):
    """报告响应"""
    success: bool = True
    report_markdown: str
    engine_result: dict
    report_id: Optional[int] = None
    billing: Optional[dict] = None


@app.post("/v1/report/profile", response_model=ReportResponse)
async def generate_profile_report(input: ReportInput):
    """生成个人命盘解读报告 (LLM 增强)"""
    try:
        profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        from guiren.report.generator import get_report_generator
        gen = get_report_generator()
        report_md = gen.generate_profile_report(profile)

        engine_result = _build_profile_summary(profile)
        report_id = None
        billing_info = None

        # 计费 + 保存
        if input.user_id:
            billing_info = _do_report_billing(input.user_id, "ai_report")
            report_id = _save_report_to_db(
                user_id=input.user_id,
                report_type="profile",
                title=f"命盘解读 - {input.target.birthday}",
                input_json=input.model_dump(mode="json"),
                engine_result_json=engine_result,
                report_markdown=report_md,
            )

        return ReportResponse(
            report_markdown=report_md,
            engine_result=engine_result,
            report_id=report_id,
            billing=billing_info,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/report/match", response_model=ReportResponse)
async def generate_match_report(input: MatchReportInput):
    """生成双人贵人匹配报告 (LLM 增强)"""
    try:
        profile_a = MagneticFieldEncoder.from_birth(
            birthday=input.person_a.birthday,
            birthtime=input.person_a.birthtime,
            birthplace=input.person_a.birthplace,
            gender=input.person_a.gender,
            calendar=input.person_a.calendar,
            latitude=input.person_a.latitude,
            longitude=input.person_a.longitude,
        )
        profile_b = MagneticFieldEncoder.from_birth(
            birthday=input.person_b.birthday,
            birthtime=input.person_b.birthtime,
            birthplace=input.person_b.birthplace,
            gender=input.person_b.gender,
            calendar=input.person_b.calendar,
            latitude=input.person_b.latitude,
            longitude=input.person_b.longitude,
        )

        result = _detector.compute_bidirectional(profile_a, profile_b)

        from guiren.report.generator import get_report_generator
        gen = get_report_generator()
        report_md = gen.generate_match_report(result, profile_a, profile_b)

        engine_result = _build_match_summary(result)
        report_id = None
        billing_info = None

        if input.user_id:
            billing_info = _do_report_billing(input.user_id, "ai_report")
            report_id = _save_report_to_db(
                user_id=input.user_id,
                report_type="match",
                title=f"贵人匹配 - {input.person_a.birthday} vs {input.person_b.birthday}",
                input_json=input.model_dump(mode="json"),
                engine_result_json=engine_result,
                report_markdown=report_md,
            )

        return ReportResponse(
            report_markdown=report_md,
            engine_result=engine_result,
            report_id=report_id,
            billing=billing_info,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/report/date", response_model=ReportResponse)
async def generate_date_report(input: DateReportInput):
    """生成择日报告 (LLM 增强)"""
    try:
        profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        date_result = _date_engine.evaluate_date(
            target_profile=profile,
            target_date=input.date,
            event_type=input.event_type
        )

        from guiren.report.generator import get_report_generator
        gen = get_report_generator()
        report_md = gen.generate_date_report(date_result, profile)

        engine_result = date_result.model_dump(mode="json")
        report_id = None
        billing_info = None

        if input.user_id:
            billing_info = _do_report_billing(input.user_id, "date_selection")
            report_id = _save_report_to_db(
                user_id=input.user_id,
                report_type="date",
                title=f"择日评估 - {input.date}",
                input_json=input.model_dump(mode="json"),
                engine_result_json=engine_result,
                report_markdown=report_md,
            )

        return ReportResponse(
            report_markdown=report_md,
            engine_result=engine_result,
            report_id=report_id,
            billing=billing_info,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/report/fengshui", response_model=ReportResponse)
async def generate_fengshui_report(input: FengshuiReportInput):
    """生成风水报告 (LLM 增强)"""
    try:
        profile = MagneticFieldEncoder.from_birth(
            birthday=input.target.birthday,
            birthtime=input.target.birthtime,
            birthplace=input.target.birthplace,
            gender=input.target.gender,
            calendar=input.target.calendar,
            latitude=input.target.latitude,
            longitude=input.target.longitude,
        )

        fs_result = _fengshui_engine.evaluate_space(
            target_profile=profile,
            location_or_facing=input.location_or_facing
        )

        from guiren.report.generator import get_report_generator
        gen = get_report_generator()
        report_md = gen.generate_fengshui_report(fs_result, profile)

        engine_result = fs_result.model_dump(mode="json")
        report_id = None
        billing_info = None

        if input.user_id:
            billing_info = _do_report_billing(input.user_id, "ai_report")
            report_id = _save_report_to_db(
                user_id=input.user_id,
                report_type="fengshui",
                title=f"风水评估 - {input.location_or_facing}",
                input_json=input.model_dump(mode="json"),
                engine_result_json=engine_result,
                report_markdown=report_md,
            )

        return ReportResponse(
            report_markdown=report_md,
            engine_result=engine_result,
            report_id=report_id,
            billing=billing_info,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


def _do_report_billing(user_id: int, service: str) -> Optional[dict]:
    """报告计费 — 扣费 + 分佣，返回 billing 摘要"""
    try:
        from guiren.db.session import get_session
        from guiren.agent.distribution import DistributionManager
        with get_session() as db:
            mgr = DistributionManager(db)
            success, spent, commission, msg = mgr.spend_and_commission(user_id, service)
            if not success:
                raise HTTPException(status_code=402, detail=msg)
            return {"spent": spent, "commission": commission, "message": msg}
    except HTTPException:
        raise
    except Exception:
        return None


def _save_report_to_db(
    user_id: int,
    report_type: str,
    title: str,
    input_json: dict,
    engine_result_json: dict,
    report_markdown: str,
) -> Optional[int]:
    """保存报告到数据库"""
    try:
        from guiren.db.session import get_session
        from guiren.db import crud
        from guiren.report.generator import get_report_generator
        gen = get_report_generator()
        provider = type(gen).__name__.replace("ReportGenerator", "").lower()

        with get_session() as session:
            report = crud.save_report(
                session=session,
                user_id=user_id,
                report_type=report_type,
                title=title,
                input_json=input_json,
                engine_result_json=engine_result_json,
                report_markdown=report_markdown,
                llm_provider=provider,
            )
            return report.id
    except Exception:
        return None


# ── 用户管理端点 ────────────────────────────────────


class CreateUserInput(BaseModel):
    name: str = Field(default="访客")
    email: Optional[str] = None


class UserResponse(BaseModel):
    success: bool = True
    user: dict


class SaveProfileInput(BaseModel):
    label: str = Field(default="自己")
    birth: BirthInput


class ProfileListResponse(BaseModel):
    success: bool = True
    profiles: list[dict]


class ReportListResponse(BaseModel):
    success: bool = True
    reports: list[dict]


@app.post("/v1/user", response_model=UserResponse)
async def create_user(input: CreateUserInput):
    """创建用户"""
    try:
        from guiren.db.session import get_session
        from guiren.db import crud
        with get_session() as session:
            user = crud.get_or_create_user(session, name=input.name, email=input.email)
            return UserResponse(user={"id": user.id, "name": user.name, "email": user.email})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/user/{user_id}/profiles", response_model=UserResponse)
async def save_user_profile(user_id: int, input: SaveProfileInput):
    """保存用户画像"""
    try:
        profile = MagneticFieldEncoder.from_birth(
            birthday=input.birth.birthday,
            birthtime=input.birth.birthtime,
            birthplace=input.birth.birthplace,
            gender=input.birth.gender,
            calendar=input.birth.calendar,
            latitude=input.birth.latitude,
            longitude=input.birth.longitude,
        )
        summary = _build_profile_summary(profile)

        from guiren.db.session import get_session
        from guiren.db import crud
        with get_session() as session:
            saved = crud.save_profile(
                session=session,
                user_id=user_id,
                label=input.label,
                birth_data_json=input.birth.model_dump(mode="json"),
                profile_json=profile.model_dump(mode="json"),
                summary=str(summary),
            )
            return UserResponse(user={"profile_id": saved.id, "label": saved.label})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/v1/user/{user_id}/profiles", response_model=ProfileListResponse)
async def list_user_profiles(user_id: int):
    """获取用户画像列表"""
    try:
        from guiren.db.session import get_session
        from guiren.db import crud
        with get_session() as session:
            profiles = crud.get_profiles_by_user(session, user_id)
            return ProfileListResponse(
                profiles=[
                    {"id": p.id, "label": p.label, "birth_data": p.birth_data_json, "created_at": str(p.created_at)}
                    for p in profiles
                ]
            )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/v1/user/{user_id}/reports", response_model=ReportListResponse)
async def list_user_reports(user_id: int, report_type: Optional[str] = None):
    """获取用户报告列表"""
    try:
        from guiren.db.session import get_session
        from guiren.db import crud
        with get_session() as session:
            reports = crud.get_reports_by_user(session, user_id, report_type)
            return ReportListResponse(
                reports=[
                    {
                        "id": r.id,
                        "type": r.report_type,
                        "title": r.title,
                        "created_at": str(r.created_at),
                        "report_markdown": r.report_markdown,
                    }
                    for r in reports
                ]
            )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Agent 与 Wallet API ─────────────────────────────────────

class AgentRegisterInput(BaseModel):
    user_id: int
    level: int = 1

class AgentBindInput(BaseModel):
    user_id: int
    invite_code: str

class WalletCheckinInput(BaseModel):
    user_id: int

class WalletTopupInput(BaseModel):
    user_id: int
    amount: int

class AgentResponse(BaseModel):
    success: bool = True
    data: dict = Field(default_factory=dict)
    message: str = ""


@app.post("/v1/agent/register", response_model=AgentResponse)
async def api_agent_register(input: AgentRegisterInput):
    """注册用户为分销 Agent"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        user = mgr.register_agent(input.user_id, initial_level=input.level)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return AgentResponse(
            data={"id": user.id, "name": user.name, "level": user.is_agent, "invite_code": user.invite_code},
            message=f"Agent 注册成功: {user.name}",
        )


@app.post("/v1/agent/bind", response_model=AgentResponse)
async def api_agent_bind(input: AgentBindInput):
    """绑定邀请人"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        success, msg = mgr.bind_inviter(input.user_id, input.invite_code)
        if not success:
            raise HTTPException(status_code=400, detail=msg)
        return AgentResponse(message=msg)


@app.get("/v1/wallet/{user_id}/balance", response_model=AgentResponse)
async def api_wallet_balance(user_id: int):
    """查看积分余额"""
    from guiren.db.session import get_session
    from guiren.db.crud import get_user
    with get_session() as db:
        user = get_user(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        return AgentResponse(data={
            "id": user.id, "name": user.name,
            "balance": user.points_balance, "level": user.is_agent or 0,
            "invite_code": user.invite_code,
        })


@app.post("/v1/wallet/checkin", response_model=AgentResponse)
async def api_wallet_checkin(input: WalletCheckinInput):
    """每日签到领积分"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        ok, reward, msg = mgr.do_checkin(input.user_id)
        if not ok:
            raise HTTPException(status_code=429, detail=msg)
        return AgentResponse(data={"reward": reward}, message=msg)


@app.post("/v1/wallet/topup", response_model=AgentResponse)
async def api_wallet_topup(input: WalletTopupInput):
    """手动充值（运营用）"""
    if input.amount <= 0:
        raise HTTPException(status_code=400, detail="充值金额必须大于 0")
    from guiren.db.session import get_session
    from guiren.db.crud import get_user
    with get_session() as db:
        user = get_user(db, input.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        user.points_balance += input.amount
        return AgentResponse(
            data={"balance": user.points_balance + input.amount},
            message=f"充值成功 +{input.amount} Credits",
        )


@app.post("/v1/wallet/spend", response_model=AgentResponse)
async def api_wallet_spend(user_id: int, service: str):
    """消费服务（扣费 + 分佣）"""
    from guiren.db.session import get_session
    from guiren.agent.distribution import DistributionManager
    with get_session() as db:
        mgr = DistributionManager(db)
        success, spent, commission, msg = mgr.spend_and_commission(user_id, service)
        if not success:
            raise HTTPException(status_code=402, detail=msg)
        return AgentResponse(
            data={"spent": spent, "commission": commission},
            message=msg,
        )


# ── 提现管理端点 ────────────────────────────────────


class WithdrawalSubmitInput(BaseModel):
    """提现申请输入"""
    user_id: int
    amount: int = Field(..., ge=100, description="提现金额 (最低100 Credits)")
    payout_info: Optional[dict] = Field(None, description='收款信息 {"method": "alipay", "account": "xxx"}')


class WithdrawalReviewInput(BaseModel):
    """审核提现输入"""
    withdrawal_id: int
    action: str = Field(..., description="approve / reject")
    review_note: Optional[str] = None
    reviewed_by: Optional[str] = None
    tx_hash: Optional[str] = None


class WithdrawalResponse(BaseModel):
    """提现响应"""
    success: bool = True
    message: str = ""
    data: Optional[dict] = None


class WithdrawalListResponse(BaseModel):
    """提现列表响应"""
    success: bool = True
    withdrawals: list = []


@app.post("/v1/wallet/withdraw", response_model=WithdrawalResponse)
async def api_submit_withdrawal(input: WithdrawalSubmitInput):
    """提交提现申请"""
    from guiren.db.session import get_session
    from guiren.db import crud
    with get_session() as db:
        ok, result = crud.submit_withdrawal(
            session=db,
            user_id=input.user_id,
            amount=input.amount,
            payout_info=input.payout_info,
        )
        if not ok:
            raise HTTPException(status_code=400, detail=result)
        return WithdrawalResponse(
            message=f"提现申请已提交 (#{result.id}), ¥{result.payout_amount:.2f}",
            data={
                "withdrawal_id": result.id,
                "amount": result.amount,
                "payout_amount": result.payout_amount,
                "status": result.status,
            },
        )


@app.get("/v1/wallet/{user_id}/withdrawals", response_model=WithdrawalListResponse)
async def api_list_withdrawals(user_id: int, status: Optional[str] = None):
    """获取用户提现记录"""
    from guiren.db.session import get_session
    from guiren.db import crud
    with get_session() as db:
        records = crud.list_withdrawals(db, user_id=user_id, status=status)
        return WithdrawalListResponse(
            withdrawals=[
                {
                    "id": r.id,
                    "amount": r.amount,
                    "payout_amount": r.payout_amount,
                    "status": r.status,
                    "exchange_rate": r.exchange_rate,
                    "review_note": r.review_note,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ]
        )


@app.post("/v1/admin/withdrawal/review", response_model=WithdrawalResponse)
async def api_review_withdrawal(input: WithdrawalReviewInput):
    """审核提现申请 (管理员)"""
    from guiren.db.session import get_session
    from guiren.db import crud
    with get_session() as db:
        ok, msg = crud.review_withdrawal(
            session=db,
            withdrawal_id=input.withdrawal_id,
            action=input.action,
            review_note=input.review_note,
            reviewed_by=input.reviewed_by,
            tx_hash=input.tx_hash,
        )
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
        return WithdrawalResponse(message=msg)


@app.get("/v1/admin/withdrawals", response_model=WithdrawalListResponse)
async def api_admin_list_withdrawals(status: Optional[str] = "pending"):
    """管理员获取提现列表 (默认筛选 pending)"""
    from guiren.db.session import get_session
    from guiren.db import crud
    with get_session() as db:
        records = crud.list_withdrawals(db, status=status)
        return WithdrawalListResponse(
            withdrawals=[
                {
                    "id": r.id,
                    "user_id": r.user_id,
                    "amount": r.amount,
                    "payout_amount": r.payout_amount,
                    "status": r.status,
                    "exchange_rate": r.exchange_rate,
                    "payout_info": r.payout_info,
                    "review_note": r.review_note,
                    "reviewed_by": r.reviewed_by,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ]
        )
