"""
guiren.knowledge.rag — BM25 古籍知识 RAG 检索引擎

移植自 suangua 的 knowledge/rag.py, 适配 guiren-protocol 的模块结构

使用:
    from guiren.knowledge.rag import get_rag
    rag = get_rag()
    chunks = rag.search("正官 贵人 土星", top_k=5)
    context = rag.format_context(chunks)
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import Any, Dict, List, Optional, Tuple

_rag_instance: Optional["ClassicalRAG"] = None


class ClassicalRAG:
    """
    BM25 古籍检索引擎

    自动索引 guiren.knowledge 下所有知识库模块中的文本片段,
    使用 jieba 进行中文分词, BM25 排序返回最相关段落。
    """

    def __init__(self):
        self._corpus: List[Tuple[str, str]] = []  # [(doc_id, text), ...]
        self._bm25 = None
        self._built = False

    def build(self) -> None:
        """扫描所有知识库模块, 构建 BM25 索引"""
        import jieba
        from rank_bm25 import BM25Okapi

        jieba.setLogLevel("ERROR")

        corpus: List[Tuple[str, str]] = []
        seen: set = set()

        def harvest(obj: Any, prefix: str, depth: int = 0) -> None:
            if depth > 5:
                return
            if isinstance(obj, str):
                text = obj.strip()
                if len(text) >= 20 and text not in seen:
                    seen.add(text)
                    corpus.append((prefix, text))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    harvest(v, f"{prefix}.{k}", depth + 1)
            elif isinstance(obj, (list, tuple)):
                for i, v in enumerate(obj):
                    if isinstance(v, str):
                        harvest(v, f"{prefix}[{i}]", depth + 1)
                    else:
                        harvest(v, prefix, depth + 1)

        # 扫描 guiren.knowledge 下的所有模块
        import guiren.knowledge as _kb_pkg

        for info in pkgutil.iter_modules(_kb_pkg.__path__):
            if info.name in ("rag", "match_context", "__init__"):
                continue
            try:
                mod = importlib.import_module(f"guiren.knowledge.{info.name}")
                for attr in dir(mod):
                    if attr.startswith("_"):
                        continue
                    val = getattr(mod, attr)
                    if isinstance(val, (str, dict, list)):
                        harvest(val, f"{info.name}.{attr}")
            except Exception:
                pass

        self._corpus = corpus
        tokenized = [list(jieba.cut(text)) for _, text in corpus]
        self._bm25 = BM25Okapi(tokenized)
        self._built = True

    def _ensure_built(self) -> None:
        if not self._built:
            self.build()

    def search(
        self,
        query: str,
        top_k: int = 6,
        min_score: float = 1.0,
        exclude_prefix: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        检索最相关的古籍段落

        Args:
            query: 检索关键词 (如 "正官 贵人 土星")
            top_k: 返回数量
            min_score: 最低 BM25 分数
            exclude_prefix: 排除的 doc_id 前缀

        Returns:
            [{"id": str, "text": str, "score": float}]
        """
        self._ensure_built()
        import jieba

        jieba.setLogLevel("ERROR")
        tokens = list(jieba.cut(query))
        scores = self._bm25.get_scores(tokens)

        indexed = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        results = []
        for idx, score in indexed:
            if score < min_score:
                break
            if len(results) >= top_k:
                break
            doc_id, text = self._corpus[idx]
            if exclude_prefix and any(doc_id.startswith(p) for p in exclude_prefix):
                continue
            results.append({"id": doc_id, "text": text, "score": round(float(score), 2)})

        return results

    def format_context(
        self,
        chunks: List[Dict[str, Any]],
        header: str = "【相关古籍知识】",
    ) -> str:
        """格式化检索结果为 LLM 可用的上下文字符串"""
        if not chunks:
            return ""
        lines = [header]
        for i, c in enumerate(chunks, 1):
            parts = c["id"].split(".")
            section = ".".join(parts[:2]) if len(parts) >= 2 else c["id"]
            lines.append(f"{i}. [{section}] {c['text']}")
        return "\n".join(lines)

    def search_and_format(
        self,
        query: str,
        top_k: int = 6,
        header: str = "【相关古籍知识】",
    ) -> str:
        """便捷: 搜索 + 格式化"""
        chunks = self.search(query, top_k=top_k)
        return self.format_context(chunks, header=header)

    @property
    def corpus_size(self) -> int:
        self._ensure_built()
        return len(self._corpus)


def get_rag() -> ClassicalRAG:
    """获取全局 RAG 实例 (懒加载)"""
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = ClassicalRAG()
    return _rag_instance
