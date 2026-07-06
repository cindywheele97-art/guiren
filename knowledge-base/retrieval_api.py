#!/usr/bin/env python3
"""
七四知识库 - 检索 API
提供语义检索功能
"""

import os
import json
import math
import re
from collections import Counter
from typing import List, Dict, Any

# 向量数据库路径
VECTOR_DB_DIR = "/Users/john/Desktop/moira-project/knowledge-base/vector_db"

class SimpleTokenizer:
    """简单中文分词器"""

    def __init__(self):
        self.stopwords = set([
            '的', '了', '和', '是', '在', '就', '都', '而', '及', '与', '着',
            '或', '一个', '没有', '我们', '你们', '他们', '它', '这', '那',
            '之', '其', '此', '所', '以', '上', '下', '中', '为', '与', '等'
        ])

    def tokenize(self, text: str) -> List[str]:
        import re
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)
        words = []
        i = 0
        while i < len(text):
            char = text[i]
            if '\u4e00' <= char <= '\u9fff':
                if i + 1 < len(text):
                    word = text[i:i+2]
                    if word not in self.stopwords:
                        words.append(word)
                    i += 2
                else:
                    if char not in self.stopwords:
                        words.append(char)
                    i += 1
            else:
                i += 1
        return words


class RetrievalAPI:
    """检索 API"""

    def __init__(self):
        self.documents = []
        self.metadata = []
        self.idf = {}
        self.vocabulary = set()
        self.tokenizer = SimpleTokenizer()
        self.load()

    def load(self):
        """加载向量库"""
        # 加载文档
        with open(os.path.join(VECTOR_DB_DIR, "documents.json"), 'r', encoding='utf-8') as f:
            self.documents = json.load(f)

        # 加载元数据
        with open(os.path.join(VECTOR_DB_DIR, "metadata.json"), 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)

        # 加载 IDF
        with open(os.path.join(VECTOR_DB_DIR, "idf.json"), 'r', encoding='utf-8') as f:
            self.idf = json.load(f)

        # 加载词汇表
        with open(os.path.join(VECTOR_DB_DIR, "vocabulary.json"), 'r', encoding='utf-8') as f:
            self.vocabulary = set(json.load(f))

        print(f"向量库已加载：{len(self.documents)} 个文档块")

    def _compute_tf(self, text: str) -> Dict[str, float]:
        """计算词频 TF"""
        words = self.tokenizer.tokenize(text)
        total = len(words)
        if total == 0:
            return {}
        counter = Counter(words)
        return {word: count / total for word, count in counter.items()}

    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """计算余弦相似度"""
        import math
        common_words = set(vec1.keys()) & set(vec2.keys())
        if not common_words:
            return 0.0
        dot_product = sum(vec1[word] * vec2[word] for word in common_words)
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot_product / (norm1 * norm2)

    def search(self, query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
        """
        语义搜索

        Args:
            query: 查询文本
            top_k: 返回结果数量
            category: 可选，过滤类别（七政四余/紫微斗数 - 曲文/紫微斗数 - 广微）

        Returns:
            相关文档列表
        """
        from collections import Counter
        import math

        # 将查询转换为 TF-IDF 向量
        query_tf = self._compute_tf(query)
        query_vector = {word: query_tf.get(word, 0) * self.idf.get(word, 0)
                       for word in self.vocabulary}

        # 计算与所有文档的相似度
        similarities = []
        for i, doc in enumerate(self.documents):
            # 类别过滤
            if category and self.metadata[i].get('category') != category:
                continue

            # 计算 TF
            doc_tf = self._compute_tf(doc)
            doc_vector = {word: doc_tf.get(word, 0) * self.idf.get(word, 0)
                         for word in self.vocabulary}

            # 计算相似度
            sim = self._cosine_similarity(query_vector, doc_vector)
            if sim > 0.01:  # 过滤太低的结果
                similarities.append((i, sim))

        # 排序并返回 top_k
        similarities.sort(key=lambda x: x[1], reverse=True)
        results = []
        for idx, sim in similarities[:top_k]:
            results.append({
                "text": self.documents[idx],
                "metadata": self.metadata[idx],
                "similarity": float(sim)
            })

        return results

    def get_knowledge(self, topic: str, subtopic: str = None) -> List[Dict[str, Any]]:
        """
        按主题获取知识

        Args:
            topic: 主题（如：星体系统、四化系统）
            subtopic: 子主题（如：主星、煞星）

        Returns:
            相关文档列表
        """
        results = []
        for i, meta in enumerate(self.metadata):
            lesson_title = meta.get('lesson_title', '')

            # 简单匹配
            if topic in lesson_title or (subtopic and subtopic in lesson_title):
                results.append({
                    "text": self.documents[i],
                    "metadata": meta,
                    "similarity": 1.0
                })

        return results[:10]  # 限制返回数量


# 创建全局实例
api = RetrievalAPI()


def search(query: str, top_k: int = 5, category: str = None) -> List[Dict[str, Any]]:
    """便捷搜索函数"""
    return api.search(query, top_k, category)


if __name__ == "__main__":
    # 演示
    print("七四知识库检索 API")
    print("=" * 60)

    queries = [
        "紫微星的特性",
        "如何看婚姻运势",
        "化禄的含义",
        "七政四余排盘方法"
    ]

    for query in queries:
        print(f"\n查询：{query}")
        results = search(query, top_k=3)
        for i, r in enumerate(results, 1):
            print(f"  {i}. [{r['similarity']:.3f}] {r['metadata']['lesson_title']}")
            print(f"     {r['text'][:60]}...")
