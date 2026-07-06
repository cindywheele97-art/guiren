#!/usr/bin/env python3
"""
通爻知识库 - 向量化和语义检索系统
使用 sentence-transformers 将课程文档转换为向量
"""

import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any

# 尝试导入向量化库
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    HAS_SENTENCE = True
except ImportError:
    HAS_SENTENCE = False
    print("警告：sentence-transformers 未安装，将使用模拟模式")

# 知识库路径
KNOWLEDGE_BASE_DIR = "/Users/john/Desktop/moira-project/knowledge-base"
VECTOR_DB_DIR = "/Users/john/Desktop/moira-project/knowledge-base/vector_db"

class VectorKnowledgeBase:
    """向量知识库"""

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2"):
        """
        初始化向量知识库

        Args:
            model_name: 使用的 embedding 模型
        """
        self.model_name = model_name
        self.model = None
        self.vectors = []
        self.documents = []
        self.metadata = []
        self.index = {}

        # 创建向量数据库目录
        os.makedirs(VECTOR_DB_DIR, exist_ok=True)

    def load_model(self):
        """加载 embedding 模型"""
        if not HAS_SENTENCE:
            print("无法加载模型：sentence-transformers 未安装")
            return False

        try:
            print(f"加载模型：{self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            print("模型加载完成")
            return True
        except Exception as e:
            print(f"模型加载失败：{e}")
            return False

    def chunk_document(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        将文档分块

        Args:
            text: 文档文本
            chunk_size: 每块大小（字符）
            overlap: 块间重叠

        Returns:
            文本块列表
        """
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
        """
        添加文档到向量库

        Args:
            doc_id: 文档 ID
            text: 文档文本
            metadata: 元数据
        """
        if metadata is None:
            metadata = {}

        # 分块处理
        chunks = self.chunk_document(text)

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{i}"

            if self.model:
                # 计算向量
                vector = self.model.encode(chunk, convert_to_numpy=True)
                self.vectors.append(vector)
            else:
                # 模拟向量（用于测试）
                vector = np.random.rand(384).astype(np.float32)
                self.vectors.append(vector)

            self.documents.append(chunk)
            self.metadata.append({
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "created_at": datetime.now().isoformat(),
                **metadata
            })

            # 建立索引
            if doc_id not in self.index:
                self.index[doc_id] = []
            self.index[doc_id].append(len(self.documents) - 1)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        语义搜索

        Args:
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            相关文档列表
        """
        if not self.documents:
            return []

        if self.model:
            # 计算查询向量
            query_vector = self.model.encode(query, convert_to_numpy=True)
        else:
            # 模拟查询向量
            query_vector = np.random.rand(384).astype(np.float32)

        # 计算相似度
        similarities = []
        for i, doc_vector in enumerate(self.vectors):
            # 余弦相似度
            similarity = np.dot(query_vector, doc_vector) / (
                np.linalg.norm(query_vector) * np.linalg.norm(doc_vector)
            )
            similarities.append((i, similarity))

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

        # 保存向量
        vectors_file = os.path.join(path, "vectors.npy")
        np.save(vectors_file, np.array(self.vectors))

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

        # 保存配置
        config_file = os.path.join(path, "config.json")
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump({
                "model_name": self.model_name,
                "total_documents": len(self.documents),
                "total_vectors": len(self.vectors),
                "created_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)

        print(f"向量库已保存到：{path}")

    def load(self, path: str = None):
        """加载向量库"""
        if path is None:
            path = VECTOR_DB_DIR

        # 加载向量
        vectors_file = os.path.join(path, "vectors.npy")
        if os.path.exists(vectors_file):
            self.vectors = list(np.load(vectors_file))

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

        print(f"向量库已从 {path} 加载")
        print(f"  - 文档数：{len(self.documents)}")
        print(f"  - 向量数：{len(self.vectors)}")


def build_vector_knowledge_base():
    """构建向量知识库"""
    print("=" * 60)
    print("通爻知识库 - 向量化")
    print("=" * 60)

    # 加载原始知识库
    kb_file = os.path.join(KNOWLEDGE_BASE_DIR, "knowledge_base.json")
    print(f"\n加载知识库：{kb_file}")

    with open(kb_file, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    # 创建向量知识库
    vector_kb = VectorKnowledgeBase()

    # 加载模型
    if vector_kb.load_model():
        print("使用真实模型进行向量化")
    else:
        print("使用模拟模式（仅用于测试）")

    # 向量化所有课程
    total_docs = 0
    total_chunks = 0

    for category, data in kb['categories'].items():
        print(f"\n处理类别：{category}")

        for lesson in data['lessons']:
            doc_id = f"{category}/{lesson['filename']}"

            # 获取完整内容
            text = lesson.get('full_content', lesson.get('content_preview', ''))

            if text and not text.startswith("读取错误"):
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

                if total_docs % 10 == 0:
                    print(f"  已处理 {total_docs} 个文档...")

    print(f"\n向量化完成:")
    print(f"  - 文档数：{total_docs}")
    print(f"  - 文本块数：{total_chunks}")

    # 保存向量库
    vector_kb.save()

    # 演示搜索
    print("\n" + "=" * 60)
    print("搜索演示")
    print("=" * 60)

    test_queries = [
        "紫微星在命宫是什么意思？",
        "如何看流年运势？",
        "七政四余的十二宫含义",
        "化忌入夫妻宫怎么解读？"
    ]

    for query in test_queries:
        print(f"\n查询：{query}")
        results = vector_kb.search(query, top_k=2)
        for i, result in enumerate(results, 1):
            print(f"  {i}. [相似度：{result['similarity']:.3f}]")
            print(f"     来源：{result['metadata']['category']} - {result['metadata']['lesson_title']}")
            print(f"     内容：{result['text'][:100]}...")

    return vector_kb


if __name__ == "__main__":
    build_vector_knowledge_base()
