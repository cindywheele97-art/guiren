#!/usr/bin/env python3
"""
七四知识库 - 检索演示
测试语义检索功能
"""

import sys
sys.path.insert(0, '/Users/john/Desktop/moira-project/knowledge-base')

from retrieval_api import search

def print_results(query, results):
    """打印搜索结果"""
    print(f"\n{'='*60}")
    print(f"查询：{query}")
    print(f"{'='*60}")

    if not results:
        print("  未找到相关结果")
        return

    for i, r in enumerate(results, 1):
        meta = r['metadata']
        print(f"\n{i}. 相似度：{r['similarity']:.4f}")
        print(f"   类别：{meta.get('category', '未知')}")
        print(f"   课程：{meta.get('lesson_title', '未知')}")
        print(f"   内容：{r['text'][:150]}...")

def main():
    """演示检索"""
    print("=" * 60)
    print("七四知识库 - 语义检索演示")
    print("=" * 60)

    # 测试查询
    queries = [
        # 紫微斗数
        ("紫微星的特性是什么", 3),
        ("化忌入夫妻宫怎么看", 3),
        ("如何看婚姻运势", 3),

        # 七政四余
        ("太阳星在命宫的含义", 3),
        ("如何推算大限", 3),
        ("天官局甲局的特点", 3),

        # 综合
        ("如何看财运", 3),
        ("怎么选择开业吉日", 3),
    ]

    for query, top_k in queries:
        results = search(query, top_k=top_k)
        print_results(query, results)

    print("\n" + "=" * 60)
    print("演示结束")
    print("=" * 60)

if __name__ == "__main__":
    main()
