"""
guiren.knowledge — 古籍知识库 + BM25 RAG 检索引擎

来源: 移植自 suangua (八卦推演系统) 的 knowledge/ 模块
用途: 为确定性匹配结果提供古籍注解和 AI 深度解读上下文

包含:
  - 8600+ 行经典古籍文本 (穷通宝鉴、滴天髓、子平真诠...)
  - 十神体系、神煞查法、六亲宫位
  - BM25 RAG 检索引擎 (jieba 分词)
  - 匹配结果 → 古籍上下文转换器

设计原则:
  - 核心匹配分数仍然是确定性的 (zero-LLM)
  - 古籍知识是增值层, 不影响匹配评分
  - Agent 可选择用 RAG 上下文喂给 LLM 做深度解读
"""

from guiren.knowledge.rag import ClassicalRAG, get_rag
from guiren.knowledge.match_context import enrich_match_with_knowledge

__all__ = ["ClassicalRAG", "get_rag", "enrich_match_with_knowledge"]
