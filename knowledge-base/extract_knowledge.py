#!/usr/bin/env python3
"""
通爻项目知识库提取工具
从课程文档中提取结构化知识
"""

import os
import json
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime

# 基础目录
BASE_DIR = "/Users/john/Desktop/moira-project/xuan"

# 知识库输出目录
OUTPUT_DIR = "/Users/john/Desktop/moira-project/knowledge-base"

def read_docx_text(filepath):
    """从 docx 文件提取文本"""
    try:
        with zipfile.ZipFile(filepath, 'r') as zip_ref:
            document_xml = zip_ref.read('word/document.xml')
            root = ET.fromstring(document_xml)

            texts = []
            for elem in root.iter():
                if '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t' in elem.tag:
                    if elem.text:
                        texts.append(elem.text)

            return '\n'.join(texts)
    except Exception as e:
        return f"读取错误：{e}"

def get_course_category(filepath):
    """根据文件路径判断课程类别"""
    if "七政四余" in filepath:
        return "七政四余"
    elif "紫微斗数 曲文" in filepath:
        return "紫微斗数 - 曲文"
    elif "紫薇斗数 广微" in filepath:
        return "紫微斗数 - 广微"
    return "未知"

def extract_lesson_number(filename):
    """从文件名提取课号"""
    import re
    match = re.search(r'第 (\d+) 课', filename)
    if match:
        return int(match.group(1))
    # 处理 "第 3-1 课" 这种格式
    match = re.search(r'第 (\d+)-(\d+) 课', filename)
    if match:
        return f"{match.group(1)}.{match.group(2)}"
    # 处理 "第二课" 这种格式
    match = re.search(r'第 ([一二三四五六七八九十\d]+) 课', filename)
    if match:
        return match.group(1)
    return None

def scan_courses():
    """扫描所有课程文档"""
    courses = {
        "七政四余": [],
        "紫微斗数 - 曲文": [],
        "紫微斗数 - 广微": []
    }

    for category in ["七政四余", "紫微斗数 曲文", "紫薇斗数 广微"]:
        category_dir = os.path.join(BASE_DIR, category)
        if not os.path.exists(category_dir):
            continue

        for filename in os.listdir(category_dir):
            if filename.endswith('.docx') or filename.endswith('.pdf'):
                filepath = os.path.join(category_dir, filename)

                # 规范化类别名称
                if "曲文" in category:
                    cat_name = "紫微斗数 - 曲文"
                elif "广微" in category:
                    cat_name = "紫微斗数 - 广微"
                else:
                    cat_name = category

                courses[cat_name].append({
                    "filename": filename,
                    "filepath": filepath,
                    "lesson_number": extract_lesson_number(filename)
                })

    return courses

def extract_knowledge():
    """提取所有课程知识"""
    courses = scan_courses()
    knowledge_base = {
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0",
            "source": "通爻项目课程文档"
        },
        "categories": {}
    }

    for category, files in courses.items():
        print(f"\n处理类别：{category} ({len(files)} 个文件)")

        category_knowledge = {
            "name": category,
            "lessons": []
        }

        for file_info in sorted(files, key=lambda x: str(x['lesson_number'] or 'zzz')):
            filename = file_info['filename']
            filepath = file_info['filepath']

            print(f"  读取：{filename}")

            # 提取内容
            content = read_docx_text(filepath)

            lesson = {
                "filename": filename,
                "title": filename.replace('.docx', ''),
                "lesson_number": file_info['lesson_number'],
                "content_preview": content[:500] if len(content) > 500 else content,
                "content_length": len(content),
                "filepath": filepath
            }

            # 如果有完整内容，添加到 lesson
            if content and not content.startswith("读取错误"):
                lesson["full_content"] = content

            category_knowledge["lessons"].append(lesson)

        knowledge_base["categories"][category] = category_knowledge

    return knowledge_base

def main():
    print("=" * 60)
    print("通爻项目知识库提取工具")
    print("=" * 60)

    # 创建输出目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 提取知识
    knowledge_base = extract_knowledge()

    # 保存为 JSON
    output_file = os.path.join(OUTPUT_DIR, "knowledge_base.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(knowledge_base, f, ensure_ascii=False, indent=2)

    print(f"\n知识库已保存到：{output_file}")

    # 生成统计报告
    stats = {
        "total_categories": len(knowledge_base["categories"]),
        "total_lessons": sum(len(cat["lessons"]) for cat in knowledge_base["categories"].values()),
        "by_category": {
            cat: len(data["lessons"])
            for cat, data in knowledge_base["categories"].items()
        }
    }

    stats_file = os.path.join(OUTPUT_DIR, "statistics.json")
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    print(f"统计报告已保存到：{stats_file}")
    print("\n统计摘要:")
    print(f"  总类别数：{stats['total_categories']}")
    print(f"  总课程数：{stats['total_lessons']}")
    for cat, count in stats['by_category'].items():
        print(f"    - {cat}: {count} 课")

if __name__ == "__main__":
    main()
