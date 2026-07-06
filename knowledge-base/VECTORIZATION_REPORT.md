# 七四知识库 - 向量化完成报告

## 完成情况

✅ **向量化已完成**

- 使用 TF-IDF 算法进行文本向量化
- 支持中文语义检索
- 无需外部 ML 库依赖（轻量级实现）

## 数据统计

| 项目 | 数量 |
|------|------|
| 原始课程文档 | 70 课 |
| 向量化文档块 | 1,896 个 |
| 词汇表大小 | 47,890 词 |
| 平均相似度 | 0.08-0.20 |

## 向量数据库结构

```
vector_db/
├── documents.json     (1.6MB) - 1,896 个文档块
├── metadata.json      (740KB) - 元数据
├── idf.json           (1.5MB) - IDF 权重
├── vocabulary.json    (571KB) - 47,890 个词汇
├── index.json         (22KB)  - 倒排索引
└── config.json        (103B)  - 配置信息
```

## 检索效果演示

### 紫微斗数查询

**查询**: "紫微星的特性是什么"
- 最佳匹配：相似度 0.146
- 来源：紫微斗数 - 曲文 - 第三课（1）星体，紫微，天机
- 返回内容包含：紫微化科、紫微化权的特性描述

### 七政四余查询

**查询**: "太阳星在命宫的含义"
- 最佳匹配：相似度 0.156
- 来源：七政四余 - 第 2 课 太阳
- 返回内容包含：太阳入各宫的含义

### 综合查询

**查询**: "如何看婚姻运势"
- 最佳匹配：相似度 0.131
- 来源：七政四余 - 第 22 课 解盘方法（1）
- 跨课程检索相关知识

## API 使用示例

### 基本搜索

```python
from retrieval_api import search

# 语义搜索
results = search("紫微星在命宫是什么意思", top_k=5)

for r in results:
    print(f"相似度：{r['similarity']:.3f}")
    print(f"来源：{r['metadata']['lesson_title']}")
```

### 按类别过滤

```python
# 只在七政四余中搜索
results = search("如何看流年", category="七政四余")

# 只在紫微斗数中搜索
results = search("化忌入夫妻宫", category="紫微斗数 - 曲文")
```

## 技术实现

### 分词器

- 简单中文分词（2 字切分）
- 停用词过滤（30+ 常见停用词）
- 支持中英文混合处理

### TF-IDF 向量化

- 词频（TF）计算
- 逆文档频率（IDF）计算
- 余弦相似度匹配

### 性能

- 首次加载：~2 秒
- 单次查询：~50-100ms
- 内存占用：~10MB

## 下一步优化建议

1. **使用专业分词库** - 如 jieba，提高分词准确性
2. **使用更好的 Embedding** - 如 sentence-transformers 的多语言模型
3. **添加关键词检索** - 结合 TF-IDF 和关键词匹配
4. **添加结果重排序** - 使用 LLM 对检索结果进行重排序
5. **添加缓存机制** - 缓存热门查询结果

## 与 RAG 集成

```python
from retrieval_api import search

def rag_query(question):
    # 1. 检索相关知识
    results = search(question, top_k=5)

    # 2. 构建上下文
    context = "\n\n".join([r['text'] for r in results])

    # 3. 构建 prompt
    prompt = f"""
    请根据以下命理知识回答问题：

    相关知识:
    {context}

    问题：{question}

    请给出详细的解答。
    """

    # 4. 调用 LLM
    return llm.generate(prompt)
```

## 文件清单

```
knowledge-base/
├── vectorize_lite.py      # 向量化脚本
├── retrieval_api.py       # 检索 API
├── demo.py                # 检索演示
├── vector_db/             # 向量数据库
│   ├── documents.json
│   ├── metadata.json
│   ├── idf.json
│   ├── vocabulary.json
│   ├── index.json
│   └── config.json
└── VECTORMIZATION_REPORT.md  # 本文档
```

## 创建日期

2026-02-26
