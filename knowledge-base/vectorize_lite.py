#!/usr/bin/env python3
"""
七四知识库 - 轻量级向量检索系统
使用 TF-IDF + 余弦相似度实现语义检索
不依赖外部 ML 库
"""

import os
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import List, Dict, Any, Tuple

# 知识库路径
KNOWLEDGE_BASE_DIR = "/Users/john/Desktop/moira-project/knowledge-base"
VECTOR_DB_DIR = "/Users/john/Desktop/moira-project/knowledge-base/vector_db"

class SimpleTokenizer:
    """简单中文分词器"""

    def __init__(self):
        # 常见停用词
        self.stopwords = set([
            '的', '了', '和', '是', '在', '就', '都', '而', '及', '与', '着',
            '或', '一个', '没有', '我们', '你们', '他们', '它', '这', '那',
            '之', '其', '此', '所', '以', '上', '下', '中', '为', '与', '等'
        ])

    def tokenize(self, text: str) -> List[str]:
        """
        简单分词：按字符分割，去除停用词
        实际使用时可以替换为 jieba 等分词库
        """
        # 移除标点符号和特殊字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)

        # 单字分词（简单处理）
        words = []
        i = 0
        while i < len(text):
            char = text[i]
            if '\u4e00' <= char <= '\u9fff':  # 中文字符
                # 尝试取 2 字词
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


class TFIDFVectorizer:
    """TF-IDF 向量化器"""

    def __init__(self):
        self.tokenizer = SimpleTokenizer()
        self.idf = {}
        self.vocabulary = set()
        self.documents = []
        self.doc_vectors = []

    def _compute_tf(self, text: str) -> Dict[str, float]:
        """计算词频 TF"""
        words = self.tokenizer.tokenize(text)
        counter = Counter(words)
        total = len(words)

        if total == 0:
            return {}

        return {word: count / total for word, count in counter.items()}

    def _compute_idf(self, corpus: List[str]):
        """计算逆文档频率 IDF"""
        n_docs = len(corpus)
        doc_freq = defaultdict(int)

        for text in corpus:
            words = set(self.tokenizer.tokenize(text))
            for word in words:
                doc_freq[word] += 1
                self.vocabulary.add(word)

        # IDF = log(N / df)
        for word, df in doc_freq.items():
            self.idf[word] = math.log((n_docs + 1) / (df + 1)) + 1

    def fit(self, corpus: List[str]):
        """拟合 IDF"""
        self._compute_idf(corpus)

    def transform(self, texts: List[str]) -> List[Dict[str, float]]:
        """转换为 TF-IDF 向量"""
        vectors = []

        for text in texts:
            tf = self._compute_tf(text)
            # TF-IDF = TF * IDF
            vector = {word: tf.get(word, 0) * self.idf.get(word, 0)
                     for word in self.vocabulary}
            vectors.append(vector)

        return vectors

    def fit_transform(self, corpus: List[str]) -> List[Dict[str, float]]:
        """拟合并转换"""
        self.fit(corpus)
        return self.transform(corpus)


class VectorKnowledgeBase:
    """向量知识库"""

    def __init__(self):
        self.vectorizer = TFIDFVectorizer()
        self.documents = []
        self.metadata = []
        self.index = {}

        # 创建向量数据库目录
        os.makedirs(VECTOR_DB_DIR, exist_ok=True)

    def chunk_document(self, text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
        """将文档分块"""
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk.strip())
            start += chunk_size - overlap
        return chunks

    def add_document(self, doc_id: str, text: str, metadata: Dict[str, Any] = None):
        """添加文档到向量库"""
        if metadata is None:
            metadata = {}

        chunks = self.chunk_document(text)

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{i}"
            self.documents.append(chunk)
            self.metadata.append({
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "created_at": datetime.now().isoformat(),
                **metadata
            })

            if doc_id not in self.index:
                self.index[doc_id] = []
            self.index[doc_id].append(len(self.documents) - 1)

    def build_index(self):
        """构建 TF-IDF 索引"""
        print("构建 TF-IDF 索引...")
        self.vectorizer.fit_transform(self.documents)
        print(f"  词汇表大小：{len(self.vectorizer.vocabulary)}")
        print(f"  文档数：{len(self.documents)}")

    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """计算余弦相似度"""
        # 找到共同的词
        common_words = set(vec1.keys()) & set(vec2.keys())

        if not common_words:
            return 0.0

        # 计算点积
        dot_product = sum(vec1[word] * vec2[word] for word in common_words)

        # 计算模长
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """语义搜索"""
        if not self.documents:
            return []

        # 将查询转换为 TF-IDF 向量
        query_tf = self.vectorizer._compute_tf(query)
        query_vector = {word: query_tf.get(word, 0) * self.vectorizer.idf.get(word, 0)
                       for word in self.vectorizer.vocabulary}

        # 计算与所有文档的相似度
        similarities = []
        doc_vectors = self.vectorizer.transform([self.documents[i] for i in range(len(self.documents))])

        for i, doc_vector in enumerate(doc_vectors):
            sim = self._cosine_similarity(query_vector, doc_vector)
            if sim > 0:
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

    def save(self, path: str = None):
        """保存向量库"""
        if path is None:
            path = VECTOR_DB_DIR

        # 保存文档
        docs_file = os.path.join(path, "documents.json")
        with open(docs_file, 'w', encoding='utf-8') as f:
            json.dump(self.documents, f, ensure_ascii=False, indent=2)

        # 保存元数据
        meta_file = os.path.join(path, "metadata.json")
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

        # 保存索引
        index_file = os.path.join(path, "index.json")
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(self.index, f, ensure_ascii=False, indent=2)

        # 保存 IDF
        idf_file = os.path.join(path, "idf.json")
        with open(idf_file, 'w', encoding='utf-8') as f:
            json.dump(self.vectorizer.idf, f, ensure_ascii=False, indent=2)

        # 保存词汇表
        vocab_file = os.path.join(path, "vocabulary.json")
        with open(vocab_file, 'w', encoding='utf-8') as f:
            json.dump(list(self.vectorizer.vocabulary), f, ensure_ascii=False, indent=2)

        # 保存配置
        config_file = os.path.join(path, "config.json")
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump({
                "total_documents": len(self.documents),
                "vocabulary_size": len(self.vectorizer.vocabulary),
                "created_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)

        print(f"向量库已保存到：{path}")

    def load(self, path: str = None):
        """加载向量库"""
        if path is None:
            path = VECTOR_DB_DIR

        # 加载文档
        docs_file = os.path.join(path, "documents.json")
        if os.path.exists(docs_file):
            with open(docs_file, 'r', encoding='utf-8') as f:
                self.documents = json.load(f)

        # 加载元数据
        meta_file = os.path.join(path, "metadata.json")
        if os.path.exists(meta_file):
            with open(meta_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)

        # 加载索引
        index_file = os.path.join(path, "index.json")
        if os.path.exists(index_file):
            with open(index_file, 'r', encoding='utf-8') as f:
                self.index = json.load(f)

        # 加载 IDF
        idf_file = os.path.join(path, "idf.json")
        if os.path.exists(idf_file):
            with open(idf_file, 'r', encoding='utf-8') as f:
                self.vectorizer.idf = json.load(f)

        # 加载词汇表
        vocab_file = os.path.join(path, "vocabulary.json")
        if os.path.exists(vocab_file):
            with open(vocab_file, 'r', encoding='utf-8') as f:
                self.vectorizer.vocabulary = set(json.load(f))

        print(f"向量库已从 {path} 加载")
        print(f"  - 文档数：{len(self.documents)}")
        print(f"  - 词汇表大小：{len(self.vectorizer.vocabulary)}")


def build_vector_knowledge_base():
    """构建向量知识库"""
    print("=" * 60)
    print("七四知识库 - 向量化 (轻量级 TF-IDF)")
    print("=" * 60)

    # 加载原始知识库
    kb_file = os.path.join(KNOWLEDGE_BASE_DIR, "knowledge_base.json")
    print(f"\n加载知识库：{kb_file}")

    with open(kb_file, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    # 创建向量知识库
    vector_kb = VectorKnowledgeBase()

    # 向量化所有课程
    total_docs = 0
    total_chunks = 0

    for category, data in kb['categories'].items():
        print(f"\n处理类别：{category}")

        for lesson in data['lessons']:
            doc_id = f"{category}/{lesson['filename']}"

            # 获取完整内容
            text = lesson.get('full_content', lesson.get('content_preview', ''))

            if text and not text.startswith("读取错误") and len(text) > 50:
                # 添加元数据
                metadata = {
                    "category": category,
                    "lesson_title": lesson['title'],
                    "lesson_number": lesson.get('lesson_number'),
                    "content_length": lesson.get('content_length', 0)
                }

                # 添加到向量库
                vector_kb.add_document(doc_id, text, metadata)
                total_docs += 1
                total_chunks += len(vector_kb.chunk_document(text))

                if total_docs % 20 == 0:
                    print(f"  已处理 {total_docs} 个文档...")

    print(f"\n文档加载完成:")
    print(f"  - 文档数：{total_docs}")
    print(f"  - 文本块数：{total_chunks}")

    # 构建索引
    vector_kb.build_index()

    # 保存向量库
    vector_kb.save()

    # 演示搜索
    print("\n" + "=" * 60)
    print("搜索演示")
    print("=" * 60)

    test_queries = [
        "紫微星在命宫是什么意思",
        "如何看流年运势",
        "七政四余的十二宫含义",
        "化忌入夫妻宫怎么解读",
        "太阳星在官禄宫",
        "天官局甲局特点"
    ]

    for query in test_queries:
        print(f"\n查询：{query}")
        results = vector_kb.search(query, top_k=3)
        for i, result in enumerate(results, 1):
            print(f"  {i}. [相似度：{result['similarity']:.4f}]")
            print(f"     来源：{result['metadata']['category']} - {result['metadata']['lesson_title']}")
            print(f"     内容：{result['text'][:80]}...")
        print()

    return vector_kb


if __name__ == "__main__":
    build_vector_knowledge_base()
