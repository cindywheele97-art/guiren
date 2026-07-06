"""
test_knowledge.py — 古籍知识库 + RAG 引擎测试
"""

import pytest

# Check if knowledge dependencies are available
try:
    import jieba
    import rank_bm25
    HAS_KNOWLEDGE = True
except ImportError:
    HAS_KNOWLEDGE = False

skipif_no_knowledge = pytest.mark.skipif(
    not HAS_KNOWLEDGE,
    reason="knowledge dependencies not installed (pip install rank-bm25 jieba)"
)


@skipif_no_knowledge
class TestKnowledgeRAG:
    """BM25 RAG 引擎测试"""

    def test_rag_build(self):
        """测试 RAG 索引构建"""
        from guiren.knowledge.rag import ClassicalRAG

        rag = ClassicalRAG()
        rag.build()
        assert rag.corpus_size > 100, f"语料库太小: {rag.corpus_size}"

    def test_rag_search_zheng_guan(self):
        """测试搜索: 正官 贵人"""
        from guiren.knowledge.rag import get_rag

        rag = get_rag()
        chunks = rag.search("正官 贵人 天乙", top_k=5)
        assert len(chunks) > 0, "应该找到正官相关的古籍段落"
        # 检查返回格式
        for c in chunks:
            assert "id" in c
            assert "text" in c
            assert "score" in c

    def test_rag_search_tiaoyou(self):
        """测试搜索: 调候用神"""
        from guiren.knowledge.rag import get_rag

        rag = get_rag()
        chunks = rag.search("调候 用神 寒暖", top_k=3)
        assert len(chunks) > 0

    def test_rag_format_context(self):
        """测试格式化输出"""
        from guiren.knowledge.rag import get_rag

        rag = get_rag()
        chunks = rag.search("十神 比肩 劫财", top_k=3)
        context = rag.format_context(chunks)
        assert "【相关古籍知识】" in context
        assert len(context) > 50

    def test_rag_search_and_format(self):
        """测试搜索+格式化一体"""
        from guiren.knowledge.rag import get_rag

        rag = get_rag()
        text = rag.search_and_format("天乙贵人 逢凶化吉", top_k=3)
        assert "【相关古籍知识】" in text

    def test_rag_singleton(self):
        """测试单例模式"""
        from guiren.knowledge.rag import get_rag

        r1 = get_rag()
        r2 = get_rag()
        assert r1 is r2


@skipif_no_knowledge
class TestKnowledgeData:
    """知识库数据完整性测试"""

    def test_shishen_data(self):
        """测试十神数据存在"""
        from guiren.knowledge.shishen_shensha import SHISHEN, SHENSHA

        assert len(SHISHEN) == 10, f"十神应有10个, 实际{len(SHISHEN)}"
        assert "正官" in SHISHEN
        assert "正财" in SHISHEN
        assert "天乙贵人" in SHENSHA

    def test_shensha_data(self):
        """测试神煞数据结构"""
        from guiren.knowledge.shishen_shensha import SHENSHA

        tygr = SHENSHA["天乙贵人"]
        assert "口诀" in tygr
        assert "查法" in tygr
        assert "意义" in tygr

    def test_liuqin_data(self):
        """测试六亲宫位数据"""
        from guiren.knowledge.shishen_shensha import LIUQIN_GONGWEI

        assert "上司贵人" in LIUQIN_GONGWEI
        assert "天乙贵人" in LIUQIN_GONGWEI["上司贵人"]["取法"]

    def test_bazi_classical_exists(self):
        """测试八字经典数据"""
        from guiren.knowledge import bazi_classical
        # 检查模块有内容
        attrs = [a for a in dir(bazi_classical) if not a.startswith("_")]
        assert len(attrs) > 0


@skipif_no_knowledge
class TestMatchContextEnrichment:
    """测试匹配结果 → 古籍上下文转换"""

    def _make_mock_match_result(self):
        from guiren.models import MatchLayerScores, MatchResult

        layers = MatchLayerScores(
            l1_supply_demand=15.0,
            l2_tianguan_mapping=12.0,
            l3_tongluo_resonance=10.0,
            l4_safety_check=5.0,
            l1_details=["✓ A用星火星是B的强势星", "✓ B强势星火星(火)匹配A的八字用神火"],
            l2_details=["✓ B的土星化A的正官(同络命主!) +10", "✓ B的金星化A的正财 +8"],
            l3_details=["✓ 基础同络: ['太阳', '火星'] (2颗共享)"],
            l4_details=["✓ B的火星(火)生A命主土 +5"],
        )

        return MatchResult(
            score_a_to_b=42.0,
            score_b_to_a=35.0,
            bidirectional_score=38.0,
            layers_a_to_b=layers,
            layers_b_to_a=layers,
            match_dimensions=["供需互补(A←B)", "天官映射(A←B)"],
            is_guiren=False,
        )

    def _make_mock_source(self):
        from guiren.models import SourceProfile

        return SourceProfile(
            ming_zhu_wuxing="土",
            ming_zhu_star="土星",
            season="冬",
            year_gan="甲",
        )

    def test_enrich_basic(self):
        """测试基本知识增强"""
        from guiren.knowledge.match_context import enrich_match_with_knowledge

        result = self._make_mock_match_result()
        source = self._make_mock_source()

        enrichment = enrich_match_with_knowledge(result, source, source)
        assert "classical_context" in enrichment
        assert len(enrichment["classical_context"]) > 0
        assert "interpretation_prompt" in enrichment
        assert "queries_used" in enrichment

    def test_enrich_has_zheng_guan(self):
        """测试: 匹配有正官时, 应检索正官相关古籍"""
        from guiren.knowledge.match_context import enrich_match_with_knowledge

        result = self._make_mock_match_result()
        source = self._make_mock_source()

        enrichment = enrich_match_with_knowledge(result, source, source)
        queries = enrichment["queries_used"]
        assert any("正官" in q for q in queries), "应包含正官相关检索"

    def test_enrich_prompt_format(self):
        """测试: 解读 prompt 格式正确"""
        from guiren.knowledge.match_context import enrich_match_with_knowledge

        result = self._make_mock_match_result()
        source = self._make_mock_source()

        enrichment = enrich_match_with_knowledge(result, source, source)
        prompt = enrichment["interpretation_prompt"]
        assert "贵人匹配结果解读" in prompt
        assert "A→B 贵人分" in prompt
        assert "相关古籍知识" in prompt
