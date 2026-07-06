"""
guiren.knowledge.match_context — 匹配结果 → 古籍上下文转换器

将确定性匹配结果转换为 RAG 检索 query, 从古籍知识库中获取相关注解。
这是 AI-native 项目的关键桥梁: 确定性分数 + 古籍解读 + LLM 深度分析。

使用:
    from guiren.knowledge.match_context import enrich_match_with_knowledge
    result = enrich_match_with_knowledge(match_result, a_source, b_source)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from guiren.models import MatchLayerScores, MatchResult, SourceProfile


def _build_match_queries(
    layers: MatchLayerScores,
    a_source: Optional[SourceProfile] = None,
    b_source: Optional[SourceProfile] = None,
) -> List[str]:
    """
    从四层匹配结果中提取关键词, 构建 RAG 检索 query

    策略:
    - L1 供需互补: 用命主五行 + 用神 + 季节 构建 query
    - L2 天官映射: 用十神角色 (正官/正财等) 构建 query
    - L3 同络共振: 用星体名称构建 query
    - L4 安全检查: 用五行克制关系构建 query
    """
    queries: List[str] = []

    # 从 L2 details 中提取十神角色
    for detail in layers.l2_details:
        if "正官" in detail:
            queries.append("正官 贵人 天官 为官")
        if "正财" in detail:
            queries.append("正财 财运 天官 经商")
        if "正印" in detail:
            queries.append("正印 护佑 母亲 学问")
        if "食神" in detail:
            queries.append("食神 福禄 才艺 口才")
        if "七杀" in detail:
            queries.append("七杀 压力 克制 强势")
        if "伤官" in detail:
            queries.append("伤官 才华 叛逆 创新")

    # 从 L1 details 中提取用神信息
    for detail in layers.l1_details:
        if "用神" in detail:
            # 提取五行关键词
            for wx in ["木", "火", "土", "金", "水"]:
                if wx in detail:
                    queries.append(f"用神 {wx} 调候 喜用")
                    break
        if "季节互补" in detail:
            queries.append("季节 四时 调候 寒暖")

    # 从命主五行构建 query
    if a_source and a_source.ming_zhu_wuxing:
        queries.append(
            f"命主 {a_source.ming_zhu_wuxing} 贵人 吉星"
        )

    # 从 L4 details 中提取安全信息
    for detail in layers.l4_details:
        if "克" in detail:
            queries.append("五行相克 生克制化 忌神")
        if "罗睺" in detail:
            queries.append("罗睺 计都 四余 能量")
        if "月孛" in detail:
            queries.append("月孛 阴暗 四余")

    # 默认: 如果没有其他 query, 查贵人通用知识
    if not queries:
        queries.append("贵人 天乙 匹配 缘分")

    return queries[:5]  # 最多5个 query


def enrich_match_with_knowledge(
    match_result: MatchResult,
    a_source: Optional[SourceProfile] = None,
    b_source: Optional[SourceProfile] = None,
    top_k: int = 6,
) -> Dict[str, Any]:
    """
    用古籍知识增强匹配结果

    Args:
        match_result: 四层匹配结果
        a_source: A的源画像
        b_source: B的源画像
        top_k: 每个 query 返回的段落数

    Returns:
        {
            "classical_context": [{"id": ..., "text": ..., "score": ...}, ...],
            "interpretation_prompt": "可喂给 LLM 的解读 prompt",
            "queries_used": ["正官 贵人...", ...]
        }
    """
    try:
        from guiren.knowledge.rag import get_rag
    except ImportError:
        return {
            "classical_context": [],
            "interpretation_prompt": "",
            "queries_used": [],
            "error": "知识库依赖未安装 (pip install guiren-protocol[knowledge])",
        }

    rag = get_rag()

    # 收集所有 query 的结果 (去重)
    all_chunks: List[Dict[str, Any]] = []
    seen_ids: set = set()
    queries: List[str] = []

    # 从 A→B 维度构建 query
    if match_result.layers_a_to_b:
        queries.extend(
            _build_match_queries(match_result.layers_a_to_b, a_source, b_source)
        )

    # 从 B→A 维度构建 query (如果有)
    if match_result.layers_b_to_a:
        queries.extend(
            _build_match_queries(match_result.layers_b_to_a, b_source, a_source)
        )

    # 去重 queries
    queries = list(dict.fromkeys(queries))

    for q in queries:
        chunks = rag.search(q, top_k=3, min_score=0.5)
        for chunk in chunks:
            if chunk["id"] not in seen_ids:
                seen_ids.add(chunk["id"])
                all_chunks.append(chunk)

    # 按分数排序, 取 top_k
    all_chunks.sort(key=lambda x: x["score"], reverse=True)
    final_chunks = all_chunks[:top_k]

    # 构建解读 prompt
    prompt = _build_interpretation_prompt(
        match_result, final_chunks, a_source, b_source
    )

    return {
        "classical_context": final_chunks,
        "interpretation_prompt": prompt,
        "queries_used": queries,
    }


def _build_interpretation_prompt(
    match_result: MatchResult,
    chunks: List[Dict[str, Any]],
    a_source: Optional[SourceProfile],
    b_source: Optional[SourceProfile],
) -> str:
    """
    构建可喂给 LLM 的解读 prompt

    包含:
    1. 匹配分数概要
    2. 四层评分明细
    3. 古籍知识上下文
    4. 解读指引
    """
    lines = []

    # 匹配概要
    lines.append("# 贵人匹配结果解读")
    lines.append("")
    lines.append(f"- A→B 贵人分: {match_result.score_a_to_b}")
    lines.append(f"- B→A 贵人分: {match_result.score_b_to_a}")
    lines.append(f"- 双向贵人分: {match_result.bidirectional_score}")
    lines.append(f"- 是否为贵人: {'✅ 是' if match_result.is_guiren else '❌ 否'}")
    lines.append("")

    # 匹配维度
    if match_result.match_dimensions:
        lines.append("## 匹配维度")
        for dim in match_result.match_dimensions:
            lines.append(f"- {dim}")
        lines.append("")

    # 命主信息
    if a_source:
        lines.append("## 命主信息")
        lines.append(f"- A 命宫主五行: {a_source.ming_zhu_wuxing}")
        lines.append(f"- A 命宫主星: {a_source.ming_zhu_star}")
        lines.append(f"- A 出生季节: {a_source.season}")
        lines.append(f"- A 年干: {a_source.year_gan}")
        lines.append("")

    if b_source:
        lines.append(f"- B 命宫主五行: {b_source.ming_zhu_wuxing}")
        lines.append(f"- B 命宫主星: {b_source.ming_zhu_star}")
        lines.append(f"- B 出生季节: {b_source.season}")
        lines.append("")

    # 四层评分明细
    if match_result.layers_a_to_b:
        l = match_result.layers_a_to_b
        lines.append("## A→B 四层评分明细")
        lines.append(f"- L1 供需互补: {l.l1_supply_demand}")
        lines.append(f"- L2 天官映射: {l.l2_tianguan_mapping}")
        lines.append(f"- L3 同络共振: {l.l3_tongluo_resonance}")
        lines.append(f"- L4 安全检查: {l.l4_safety_check}")
        for detail in l.l2_details:
            lines.append(f"  - {detail}")
        lines.append("")

    # 古籍知识
    if chunks:
        lines.append("## 相关古籍知识")
        for i, c in enumerate(chunks, 1):
            parts = c["id"].split(".")
            section = ".".join(parts[:2]) if len(parts) >= 2 else c["id"]
            lines.append(f"{i}. [{section}] {c['text']}")
        lines.append("")

    # 解读指引
    lines.append("## 解读指引")
    lines.append("请根据以上匹配数据和古籍知识, 分析:")
    lines.append("1. B 为何是/不是 A 的贵人?")
    lines.append("2. 贵人关系的具体表现 (财运/事业/感情等)")
    lines.append("3. 相处建议和注意事项")
    lines.append("4. 贵人方位和时间窗口建议")

    return "\n".join(lines)
