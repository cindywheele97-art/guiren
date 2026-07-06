# 七四知识库 - MCP 服务配置

## 安装依赖

```bash
cd /Users/john/Desktop/moira-project

# 使用 uv 创建虚拟环境（Python 3.12+）
uv venv --python 3.12
source .venv/bin/activate

# 安装 MCP
uv pip install mcp
```

## 在 Claude Code 中配置 MCP 服务

在 Claude Code 的设置中添加以下配置：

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

或者在 Claude Code 中直接使用 `/settings` 命令添加 MCP 服务器。

## 可用工具

配置完成后，Claude Code 可以使用以下工具：

### `search(query, top_k=5, category=None)`
语义搜索知识库内容。

**参数**:
- `query`: 搜索查询
- `top_k`: 返回结果数量（默认 5）
- `category`: 可选，过滤类别（"七政四余"、"紫微斗数 - 曲文"、"紫微斗数 - 广微"）

**示例**:
```
search "紫微星在命宫是什么意思"
search "如何看流年" category="七政四余"
```

### `get_knowledge_by_topic(topic, subtopic=None)`
按主题获取知识。

**参数**:
- `topic`: 主题名称（如"星体系统"、"四化系统"）
- `subtopic`: 子主题（如"主星"、"化禄"）

**示例**:
```
get_knowledge_by_topic "星体系统" "主星"
```

### `list_categories()`
列出所有可用的知识类别。

### `get_course_list(category=None)`
获取课程列表，可按类别过滤。

## 使用示例

### 示例 1：查询紫微斗数知识

```
search "紫微星在命宫是什么意思" top_k=5
```

### 示例 2：查询七政四余知识

```
search "太阳星的特性" category="七政四余"
```

### 示例 3：按主题获取知识

```
get_knowledge_by_topic "四化系统" "化忌"
```

## 故障排除

### 向量库加载失败
确保 `knowledge-base/vector_db/` 目录存在且包含以下文件：
- documents.json
- metadata.json
- idf.json
- vocabulary.json
- index.json
- config.json

### Python 版本问题
MCP 库需要 Python 3.10+，请使用 `uv venv --python 3.12` 创建虚拟环境。
