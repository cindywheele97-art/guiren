#!/usr/bin/env python3
"""
七四知识库 - MCP Server
提供语义检索服务供 Claude Code 调用
"""

import os
import sys
import json
from mcp.server.fastmcp import FastMCP

# 添加知识库路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from retrieval_api_v2 import search as api_search, hybrid_search

# 创建 MCP 服务器
mcp = FastMCP("七四知识库")


@mcp.tool()
def search(query: str, top_k: int = 5, category: str = None) -> list[dict]:
    """
    语义搜索七四知识库中的命理知识

    Args:
        query: 搜索查询，例如 "紫微星在命宫是什么意思"
        top_k: 返回结果数量，默认 5
        category: 可选，过滤类别
            - "七政四余"
            - "紫微斗数 - 曲文"
            - "紫微斗数 - 广微"

    Returns:
        相关文档列表，每项包含:
        - text: 文档内容
        - metadata: 元数据（来源课程、类别等）
        - similarity: 相似度分数
    """
    results = api_search(query, top_k=top_k, category=category)

    # 格式化返回结果
    formatted = []
    for r in results:
        formatted.append({
            "text": r["text"],
            "source": f"{r['metadata'].get('category', '未知')} - {r['metadata'].get('lesson_title', '未知')}",
            "similarity": round(r["similarity"], 4)
        })

    return formatted


@mcp.tool()
def get_knowledge_by_topic(topic: str, subtopic: str = None) -> list[dict]:
    """
    按主题获取七四知识库中的知识

    Args:
        topic: 主题名称，例如:
            - "星体系统"
            - "四化系统"
            - "十二宫"
            - "大限"
            - "流年"
        subtopic: 子主题，例如:
            - "主星"、"煞星"（星体系统下）
            - "化禄"、"化忌"（四化系统下）

    Returns:
        相关文档列表
    """
    results = api_search(f"{topic} {subtopic or ''}".strip(), top_k=10)

    formatted = []
    for r in results:
        formatted.append({
            "text": r["text"],
            "source": f"{r['metadata'].get('category', '未知')} - {r['metadata'].get('lesson_title', '未知')}",
            "similarity": round(r["similarity"], 4)
        })

    return formatted


@mcp.tool()
def list_categories() -> list[str]:
    """
    列出知识库中所有可用的类别

    Returns:
        类别名称列表
    """
    return ["七政四余", "紫微斗数 - 曲文", "紫微斗数 - 广微"]


@mcp.tool()
def get_course_list(category: str = None) -> list[dict]:
    """
    获取知识库中的课程列表

    Args:
        category: 可选，过滤类别
            - "七政四余"
            - "紫微斗数 - 曲文"
            - "紫微斗数 - 广微"

    Returns:
        课程列表，每项包含课程标题和类别
    """
    # 加载元数据获取课程列表
    vector_db_dir = "/Users/john/Desktop/moira-project/knowledge-base/vector_db"
    metadata_file = os.path.join(vector_db_dir, "metadata.json")

    with open(metadata_file, 'r', encoding='utf-8') as f:
        metadata = json.load(f)

    # 提取唯一课程
    courses = {}
    for meta in metadata:
        cat = meta.get('category', '未知')
        title = meta.get('lesson_title', '未知')

        if category and cat != category:
            continue

        key = f"{cat}/{title}"
        if key not in courses:
            courses[key] = {
                "title": title,
                "category": cat
            }

    return list(courses.values())


if __name__ == "__main__":
    # 运行 MCP 服务器
    mcp.run()
