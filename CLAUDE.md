# 七四知识库 (Qisi Knowledge Base)

七四知识库是基于七政四余和紫微斗数课程文档构建的结构化命理知识体系。

## 项目结构

```
moira-project/
├── knowledge-base/          # 七四知识库
│   ├── knowledge_base.json  # 原始课程知识
│   ├── vector_db/           # 向量数据库
│   ├── retrieval_api.py     # 检索 API
│   ├── mcp_server.py        # MCP 服务
│   └── README.md            # 知识库文档
├── xuan/                    # 原始课程文档
└── .venv/                   # Python 虚拟环境
```

## MCP 服务配置

在 Claude Code 中添加以下配置以使用七四知识库 MCP 服务：

```json
{
  "mcpServers": {
    "七四知识库": {
      "command": "/Users/john/Desktop/moira-project/.venv/bin/python",
      "args": ["/Users/john/Desktop/moira-project/knowledge-base/mcp_server.py"],
      "cwd": "/Users/john/Desktop/moira-project/knowledge-base"
    }
  }
}
```

## 可用工具

- `search(query, top_k=5, category=None)` - 语义搜索
- `get_knowledge_by_topic(topic, subtopic=None)` - 按主题获取
- `list_categories()` - 列出类别
- `get_course_list(category=None)` - 获取课程列表

## 类别

- 七政四余 (42 课)
- 紫微斗数 - 曲文 (12 课)
- 紫微斗数 - 广微 (16 课)

## 启动 MCP 服务

```bash
cd /Users/john/Desktop/moira-project
source .venv/bin/activate
python knowledge-base/mcp_server.py
```
