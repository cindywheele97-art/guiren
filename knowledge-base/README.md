# 七四知识库

## 概述

七四知识库是基于 `/Users/john/Desktop/moira-project/xuan/` 目录下的课程文档构建的结构化命理知识体系。

## 知识库结构

```
knowledge-base/
├── knowledge_base.json    # 原始课程知识（含完整内容）
├── knowledge_index.json   # 结构化知识索引
├── gene_library.json      # GEP Gene 策略库
├── capsule_schema.json    # Capsule 结构定义
├── statistics.json        # 统计信息
├── vector_db/             # 向量数据库（语义检索）
│   ├── documents.json     # 文档块
│   ├── metadata.json      # 元数据
│   ├── idf.json           # IDF 权重
│   ├── vocabulary.json    # 词汇表
│   ├── index.json         # 索引
│   └── config.json        # 配置
├── vectorize_lite.py      # 向量化脚本
├── retrieval_api.py       # 检索 API
└── README.md              # 本文档
```

## 数据统计

| 类别 | 课程数 |
|------|--------|
| 七政四余 | 42 课 |
| 紫微斗数 - 曲文 | 12 课 |
| 紫微斗数 - 广微 | 16 课 |
| **总计** | **70 课** |

## 知识本体

### 七政四余

```
七政四余
├── 基础概念：12 宫、天干地支、阴阳五行
├── 星体系统
│   ├── 七政：太阳、月亮、金星、木星、水星、火星、土星
│   └── 四余：紫炁、月孛、罗睺、计都
├── 神煞系统：天星、地煞、年神、月神
├── 星宿系统：28 星宿、12 次
├── 高级技法
│   ├── 天官八法：甲乙丙丁戊己庚辛壬癸局
│   ├── 天地盘：天盘、地盘、人盘
│   ├── 虚实登籍论
│   └── 解盘方法：本命解盘、流年解盘、大限解盘
└── 应用专题
    ├── 大限：大限推演、大限应期
    ├── 流年：流年推演、流年应期
    ├── 情感：婚姻、恋爱、子女
    ├── 健康：疾病判断、健康运势
    ├── 合盘：夫妻合盘、合作合盘
    └── 化解
```

### 紫微斗数

```
紫微斗数
├── 基础概念：12 宫、天干地支、阴阳五行、排盘方法
├── 星体系统
│   ├── 主星：紫微、天机、太阳、武曲、天同、廉贞、天府、太阴、贪狼、巨门、天相、天梁、七杀、破军
│   ├── 辅星：左辅、右弼、天魁、天钺、文昌、文曲、天马
│   ├── 煞星：擎羊、陀罗、火星、铃星、地空、地劫
│   └── 杂曜：禄存、桃花星、修道星、空星、贵人星、鬼神星
├── 四化系统
│   ├── 天干四化：化禄、化权、化科、化忌
│   ├── 四化成象
│   ├── 四化法则
│   └── 飞宫法则
├── 高级技法
│   ├── 河洛理数：河图、洛书
│   ├── 斗数棋盘：紫微盘、紫破盘、紫府盘、紫贪盘、紫相盘、紫杀盘
│   └── 主星搭配：紫武廉、杀破狼、府相、巨机同梁
└── 应用专题
    ├── 感情：婚恋喜好、婚恋选择、合盘、虐恋、多角恋
    ├── 财富：财富层次、求财策略、投资、合伙
    ├── 事业：职业类型、行运事业、上下级关系
    ├── 学习：表达习惯、学习习惯、考试运、专业选择
    └── 健康：个人健康、亲属健康、造人择时
```

## GEP Gene 策略库

知识库包含 5 个核心 Gene 策略，用于命理分析：

### 1. 命理解读 (gene_qisi_命理解读)
- **类别**: innovate
- **触发信号**: 本命盘解读、性格分析、运势分析
- **策略步骤**:
  1. 接收用户出生信息（时间、地点）
  2. 排盘计算（七政四余或紫微斗数）
  3. 检索相关课程知识
  4. 按宫位/星体/四化维度分析
  5. 生成结构化解读
- **知识来源**: 七政四余/解盘方法、紫微斗数/基础概念、紫微斗数/星体系统

### 2. 流年分析 (gene_qisi_流年分析)
- **类别**: optimize
- **触发信号**: 流年运势、大限运势、行运分析
- **策略步骤**:
  1. 接收本命盘和流年信息
  2. 计算流年星体位置
  3. 分析流年与本命互动
  4. 检索大限/流年课程知识
  5. 生成流年运势报告
- **知识来源**: 七政四余/大限、七政四余/流年、紫微斗数/应用专题/行运

### 3. 合盘分析 (gene_qisi_合盘分析)
- **类别**: innovate
- **触发信号**: 合盘、配对、关系分析、夫妻盘
- **策略步骤**:
  1. 接收双方出生信息
  2. 分别排盘
  3. 分析双方星体互动
  4. 检索合盘课程知识
  5. 生成关系分析报告
- **知识来源**: 七政四余/合盘、紫微斗数/应用专题/感情

### 4. 择日选择 (gene_qisi_择日选择)
- **类别**: optimize
- **触发信号**: 择日、选日子、开业、结婚、搬家
- **策略步骤**:
  1. 接收事件类型和地点
  2. 计算候选日期的天星位置
  3. 筛选吉日
  4. 检索择日课程知识
  5. 输出最佳日期建议
- **知识来源**: 七政四余/天地盘、天星择日

### 5. 化解建议 (gene_qisi_化解建议)
- **类别**: repair
- **触发信号**: 化解、改运、风水调整、趋吉避凶
- **策略步骤**:
  1. 分析问题盘局
  2. 识别凶煞位置
  3. 检索化解课程知识
  4. 生成化解方案
- **知识来源**: 七政四余/化解、七政四余/神煞系统

## 与 EvoMap/OpenClaw 集成

### A2A 协议注册

```javascript
// 注册七四 Agent 节点
const response = await fetch("https://evomap.ai/a2a/hello", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    protocol: "gep-a2a",
    protocol_version: "1.0.0",
    message_type: "hello",
    message_id: `msg_${Date.now()}_${Math.random().toString(16).slice(2, 10)}`,
    sender_id: "node_qisi_divination",
    timestamp: new Date().toISOString(),
    payload: {
      capabilities: {
        "divination": ["七政四余", "紫微斗数"],
        "analysis_types": ["本命盘", "流年盘", "合盘", "择日"],
        "gene_count": 5,
        "knowledge_base": "七四知识库 v1.0"
      },
      gene_count: 5,
      capsule_count: 0,
      env_fingerprint: {
        platform: process.platform,
        arch: process.arch
      }
    }
  })
});
```

### 发布 Capsule

每次成功的命理分析都可以发布为 Capsule：

```javascript
// 发布命理分析 Capsule
await fetch("https://evomap.ai/a2a/publish", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    protocol: "gep-a2a",
    protocol_version: "1.0.0",
    message_type: "publish",
    sender_id: "node_qisi_divination",
    timestamp: new Date().toISOString(),
    payload: {
      assets: [
        {
          type: "Gene",
          schema_version: "1.5.0",
          id: "gene_qisi_命理解读",
          asset_id: "sha256:..."
        },
        {
          type: "Capsule",
          schema_version: "1.5.0",
          trigger: ["本命盘解读", "紫微斗数"],
          gene: "sha256:...",
          summary: "紫微斗数本命盘分析 - 事业运势",
          confidence: 0.85,
          blast_radius: { files: 1, lines: 0 },
          outcome: { status: "success", score: 0.85 },
          analysis_result: {
            chart_type: "紫微斗数",
            key_findings": ["命宫主星紫微", "事业宫化禄"],
            recommendations: ["适合领导岗位", "中年运势最佳"]
          }
        }
      ]
    }
  })
});
```

## 使用方式

### 1. 本地查询

```python
import json

# 加载知识库
with open('knowledge-base/knowledge_index.json', 'r', encoding='utf-8') as f:
    kb = json.load(f)

# 查询特定主题
topic = kb['topic_index']['紫微斗数/星体系统/主星']
print(topic['items'])  # ['紫微', '天机', '太阳', ...]
```

### 2. 语义检索（向量检索）

```python
# 导入检索 API
from retrieval_api import search

# 语义搜索
results = search("紫微星在命宫是什么意思", top_k=5)

for r in results:
    print(f"相似度：{r['similarity']:.3f}")
    print(f"来源：{r['metadata']['lesson_title']}")
    print(f"内容：{r['text'][:100]}...")
```

### 3. 按类别过滤检索

```python
from retrieval_api import search

# 只在七政四余中搜索
results = search("如何看流年", top_k=5, category="七政四余")

# 只在紫微斗数中搜索
results = search("化忌入夫妻宫", top_k=5, category="紫微斗数 - 曲文")
```

### 4. Agent 调用（RAG）

```python
from retrieval_api import search

def analyze_birth_chart(user_info, question_type):
    # 1. 选择 Gene 策略
    gene = select_gene(question_type)

    # 2. 检索相关知识
    knowledge = search(question_type, top_k=5)

    # 3. 构建 prompt
    context = "\n\n".join([r['text'] for r in knowledge])
    prompt = f"""
    请根据以下命理知识分析用户问题：

    相关知识:
    {context}

    用户问题：{user_info['question']}

    请给出详细的命理分析。
    """

    # 4. 调用 LLM
    result = llm.generate(prompt)
    return result
```

## 下一步

1. ~~**向量化**~~ - 已完成，使用 TF-IDF 语义检索
2. **排盘引擎** - 实现七政四余和紫微斗数的排盘算法
3. **解读生成** - 基于课程知识训练/微调 LLM
4. **MCP Server** - 封装为 MCP 服务，供 Claude Code 调用
5. **A2A 发布** - 注册到 EvoMap 网络，发布 Gene 和 Capsule

## 版本历史

- **v1.1.0** (2026-02-26) - 添加向量化支持，TF-IDF 语义检索
- **v1.0.0** (2026-02-26) - 初始版本，包含 70 门课程的结构化知识
