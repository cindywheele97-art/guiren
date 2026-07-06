#!/usr/bin/env python3
"""
七四知识库 - 检索 API v2
使用 BM25 算法改进短文本检索效果
"""

import os
import json
import math
import re
from collections import Counter
from typing import List, Dict, Any, Tuple

# 向量数据库路径
VECTOR_DB_DIR = "/Users/john/Desktop/moira-project/knowledge-base/vector_db"

# 命理领域停用词（扩展版）
DOMAIN_STOPWORDS = {
    '的', '了', '和', '是', '在', '就', '都', '而', '及', '与', '着',
    '或', '一个', '没有', '我们', '你们', '他们', '它', '这', '那',
    '之', '其', '此', '所', '以', '上', '下', '中', '为', '等',
    '宫', '在', '入', '主', '化', '星', '度', '宫位', '如果', '可以',
    '代表', '表示', '意思', '什么', '如何', '怎么', '看', '论', '断'
}

# 命理领域关键词（需要保留的术语）
DOMAIN_KEYWORDS = {
    '紫微', '天机', '太阳', '武曲', '天同', '廉贞', '天府', '太阴',
    '贪狼', '巨门', '天相', '天梁', '七杀', '破军', '化禄', '化权',
    '化科', '化忌', '七政', '四余', '命宫', '夫妻', '子女', '财帛',
    '官禄', '福德', '父母', '兄弟', '迁移', '交友', '疾厄', '田宅',
    '天官', '天盘', '地盘', '大限', '流年', '本命', '排盘'
}


class BM25Tokenizer:
    """改进的分词器 - 结合 n-gram 和领域词典"""

    def __init__(self):
        self.stopwords = DOMAIN_STOPWORDS
        self.keywords = DOMAIN_KEYWORDS
        # 常见命理术语（2-4 字词）
        self.terms = {
            '紫微斗数', '七政四余', '夫妻宫', '命宫', '财帛宫', '官禄宫',
            '福德宫', '田宅宫', '子女宫', '父母宫', '兄弟宫', '迁移宫',
            '交友宫', '疾厄宫', '化禄', '化权', '化科', '化忌', '四化',
            '天官局', '天盘', '地盘', '人盘', '大限', '流年', '本命盘',
            '太阳星', '太阴星', '紫微星', '天机星', '武曲星', '天同星',
            '廉贞星', '天府星', '贪狼星', '巨门星', '天相星', '天梁星',
            '七杀星', '破军星', '文昌', '文曲', '左辅', '右弼', '天魁',
            '天钺', '擎羊', '陀罗', '火星', '铃星', '地空', '地劫',
            '禄存', '天马', '桃花', '红鸾', '天喜', '孤辰', '寡宿'
        }

    def tokenize(self, text: str, for_index: bool = False) -> List[str]:
        """
        分词：优先匹配领域术语，然后使用 2-gram

        Args:
            text: 输入文本
            for_index: 是否用于索引（索引时使用更多特征）
        """
        # 移除标点符号
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        text = text.lower()

        words = []

        # 1. 先匹配领域术语（3-4 字）
        for term in self.terms:
            if term in text:
                words.append(term)
                text = text.replace(term, ' ')

        # 2. 匹配 2 字关键词
        i = 0
        chars = text
        while i < len(chars) - 1:
            if '\u4e00' <= chars[i] <= '\u9fff':
                bigram = chars[i:i+2]
                if bigram not in self.stopwords:
                    words.append(bigram)
                i += 2
            else:
                i += 1

        # 3. 对于索引，添加单字特征（有助于匹配）
        if for_index:
            for char in text:
                if '\u4e00' <= char <= '\u9fff' and char not in self.stopwords:
                    # 只添加重要的单字
                    if any(char in kw for kw in self.keywords):
                        words.append(char)

        return words


class BM25Retriever:
    """BM25 检索器 - 比 TF-IDF 更适合短文本"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """
        BM25 参数:
        - k1: 词频饱和度 (1.2-2.0, 默认 1.5)
        - b: 长度归一化强度 (0.5-1.0, 默认 0.75)
        """
        self.k1 = k1
        self.b = b
        self.tokenizer = BM25Tokenizer()

        self.documents: List[str] = []
        self.metadata: List[Dict] = []
        self.avg_doc_length: float = 0
        self.doc_lengths: List[int] = []
        self.idf: Dict[str, float] = {}
        self.term_freqs: Dict[int, Dict[str, int]] = {}  # doc_id -> {term -> freq}

    def load(self):
        """加载向量库"""
        with open(os.path.join(VECTOR_DB_DIR, "documents.json"), 'r', encoding='utf-8') as f:
            self.documents = json.load(f)

        with open(os.path.join(VECTOR_DB_DIR, "metadata.json"), 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)

        self._build_index()
        print(f"BM25 索引已加载：{len(self.documents)} 个文档块")

    def _build_index(self):
        """构建 BM25 索引"""
        n_docs = len(self.documents)

        # 分词并计算文档长度
        doc_terms: List[List[str]] = []
        term_doc_freq: Dict[str, int] = Counter()  # 包含该词的文档数

        for i, doc in enumerate(self.documents):
            terms = self.tokenizer.tokenize(doc, for_index=True)
            doc_terms.append(terms)
            self.doc_lengths.append(len(terms))

            # 计算词频
            self.term_freqs[i] = Counter(terms)

            # 计算文档频率
            for term in set(terms):
                term_doc_freq[term] += 1

        # 计算平均文档长度
        self.avg_doc_length = sum(self.doc_lengths) / n_docs if n_docs > 0 else 0

        # 计算 IDF (使用 BM25 标准公式)
        for term, df in term_doc_freq.items():
            # IDF = log((N - df + 0.5) / (df + 0.5) + 1)
            self.idf[term] = math.log((n_docs - df + 0.5) / (df + 0.5) + 1)

    def _bm25_score(self, query_terms: List[str], doc_id: int) -> float:
        """计算单个文档的 BM25 分数"""
        if doc_id not in self.term_freqs:
            return 0.0

        doc_terms = self.term_freqs[doc_id]
        doc_len = self.doc_lengths[doc_id]

        # 长度归一化因子
        len_norm = 1 - self.b + self.b * (doc_len / self.avg_doc_length)

        score = 0.0
        for term in query_terms:
            if term not in doc_terms:
                continue

            tf = doc_terms[term]
            idf = self.idf.get(term, 0)

            # BM25 词频部分
            tf_score = (tf * (self.k1 + 1)) / (tf + self.k1 * len_norm)

            score += idf * tf_score

        return score

    def search(self, query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
        """
        搜索

        Args:
            query: 查询文本
            top_k: 返回结果数
            category: 类别过滤

        Returns:
            相关文档列表
        """
        query_terms = self.tokenizer.tokenize(query)

        if not query_terms:
            return []

        # 计算所有文档的 BM25 分数
        scores: List[Tuple[int, float]] = []

        for i in range(len(self.documents)):
            # 类别过滤
            if category and self.metadata[i].get('category') != category:
                continue

            score = self._bm25_score(query_terms, i)
            if score > 0.1:  # 过滤低分
                scores.append((i, score))

        # 排序
        scores.sort(key=lambda x: x[1], reverse=True)

        # 返回结果
        results = []
        for idx, score in scores[:top_k]:
            results.append({
                "text": self.documents[idx],
                "metadata": self.metadata[idx],
                "similarity": score  # BM25 分数，不是余弦相似度
            })

        return results

    def hybrid_search(self, query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
        """
        混合搜索：BM25 + 关键词_boost
        对领域关键词匹配给予额外加分
        """
        results = self.search(query, top_k * 2, category)  # 先取更多结果

        # 提取查询中的关键词
        query_terms = self.tokenizer.tokenize(query)
        keyword_bonus = {}

        for term in query_terms:
            if term in self.tokenizer.keywords:
                keyword_bonus[term] = 0.3  # 关键词额外加分

        # 重新评分
        for result in results:
            doc_id = self.documents.index(result['text'])
            bonus = 0.0

            if keyword_bonus:
                doc_terms = self.term_freqs.get(doc_id, {})
                for kw, bonus_score in keyword_bonus.items():
                    if kw in doc_terms:
                        bonus += bonus_score

            result['similarity'] += bonus

        # 重新排序
        results.sort(key=lambda x: x['similarity'], reverse=True)

        return results[:top_k]


# 全局实例（延迟加载）
_retriever = None


def get_retriever() -> BM25Retriever:
    """获取或创建检索器实例"""
    global _retriever
    if _retriever is None:
        _retriever = BM25Retriever(k1=1.5, b=0.75)
        _retriever.load()
    return _retriever


def search(query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
    """搜索函数"""
    return get_retriever().search(query, top_k, category)


def hybrid_search(query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
    """混合搜索函数"""
    return get_retriever().hybrid_search(query, top_k, category)


if __name__ == "__main__":
    print("=" * 60)
    print("七四知识库检索 API v2 (BM25)")
    print("=" * 60)

    queries = [
        ("紫微星的特性", 3),
        ("如何看婚姻运势", 3),
        ("化禄的含义", 3),
        ("七政四余排盘方法", 3),
        ("太阳星在命宫", 3),
        ("天官局甲局特点", 3),
    ]

    for query, k in queries:
        print(f"\n查询：{query}")
        results = search(query, top_k=k)
        for i, r in enumerate(results, 1):
            print(f"  {i}. [BM25={r['similarity']:.4f}] {r['metadata']['category']} - {r['metadata']['lesson_title']}")
            print(f"     {r['text'][:80]}...")
