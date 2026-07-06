#!/usr/bin/env python3
"""
通爻知识库 - 结构化知识体系
将课程文档映射为 GEP Gene 策略和知识库
"""

import os
import json
from datetime import datetime

OUTPUT_DIR = "/Users/john/Desktop/moira-project/knowledge-base"

# 知识本体定义
ONTOLOGY = {
    "七政四余": {
        "基础概念": ["12 宫", "天干地支", "阴阳五行"],
        "星体系统": {
            "七政": ["太阳", "月亮", "金星", "木星", "水星", "火星", "土星"],
            "四余": ["紫炁", "月孛", "罗睺", "计都"]
        },
        "神煞系统": ["天星", "地煞", "年神", "月神"],
        "星宿系统": ["28 星宿", "12 次"],
        "高级技法": {
            "天官八法": ["甲局", "乙局", "丙局", "丁局", "戊局", "己局", "庚局", "辛局", "壬局", "癸局"],
            "天地盘": ["天盘", "地盘", "人盘"],
            "虚实登籍论": [],
            "解盘方法": ["本命解盘", "流年解盘", "大限解盘"]
        },
        "应用专题": {
            "大限": ["大限推演", "大限应期"],
            "流年": ["流年推演", "流年应期"],
            "情感": ["婚姻", "恋爱", "子女"],
            "健康": ["疾病判断", "健康运势"],
            "合盘": ["夫妻合盘", "合作合盘"]
        }
    },
    "紫微斗数": {
        "基础概念": ["12 宫", "天干地支", "阴阳五行", "排盘方法"],
        "星体系统": {
            "主星": ["紫微", "天机", "太阳", "武曲", "天同", "廉贞", "天府", "太阴", "贪狼", "巨门", "天相", "天梁", "七杀", "破军"],
            "辅星": ["左辅", "右弼", "天魁", "天钺", "文昌", "文曲", "天马"],
            "煞星": ["擎羊", "陀罗", "火星", "铃星", "地空", "地劫"],
            "杂曜": ["禄存", "桃花星", "修道星", "空星", "贵人星", "鬼神星"]
        },
        "四化系统": {
            "天干四化": ["化禄", "化权", "化科", "化忌"],
            "四化成象": [],
            "四化法则": [],
            "飞宫法则": []
        },
        "高级技法": {
            "河洛理数": ["河图", "洛书"],
            "斗数棋盘": ["紫微盘", "紫破盘", "紫府盘", "紫贪盘", "紫相盘", "紫杀盘"],
            "主星搭配": ["紫武廉", "杀破狼", "府相", "巨机同梁"]
        },
        "应用专题": {
            "感情": ["婚恋喜好", "婚恋选择", "合盘", "虐恋", "多角恋"],
            "财富": ["财富层次", "求财策略", "投资", "合伙"],
            "事业": ["职业类型", "行运事业", "上下级关系"],
            "学习": ["表达习惯", "学习习惯", "考试运", "专业选择"],
            "健康": ["个人健康", "亲属健康", "造人择时"]
        }
    }
}

# GEP Gene 策略模板
GENE_TEMPLATES = {
    "命理解读": {
        "category": "innovate",
        "signals_match": ["本命盘解读", "性格分析", "运势分析"],
        "strategy": [
            "1. 接收用户出生信息（时间、地点）",
            "2. 排盘计算（七政四余或紫微斗数）",
            "3. 检索相关课程知识",
            "4. 按宫位/星体/四化维度分析",
            "5. 生成结构化解读"
        ],
        "constraints": {
            "max_files": 1,
            "forbidden_paths": []
        },
        "validation": []
    },
    "流年分析": {
        "category": "optimize",
        "signals_match": ["流年运势", "大限运势", "行运分析"],
        "strategy": [
            "1. 接收本命盘和流年信息",
            "2. 计算流年星体位置",
            "3. 分析流年与本命互动",
            "4. 检索大限/流年课程知识",
            "5. 生成流年运势报告"
        ],
        "constraints": {
            "max_files": 1,
            "forbidden_paths": []
        },
        "validation": []
    },
    "合盘分析": {
        "category": "innovate",
        "signals_match": ["合盘", "配对", "关系分析", "夫妻盘"],
        "strategy": [
            "1. 接收双方出生信息",
            "2. 分别排盘",
            "3. 分析双方星体互动",
            "4. 检索合盘课程知识",
            "5. 生成关系分析报告"
        ],
        "constraints": {
            "max_files": 1,
            "forbidden_paths": []
        },
        "validation": []
    },
    "择日选择": {
        "category": "optimize",
        "signals_match": ["择日", "选日子", "开业", "结婚", "搬家"],
        "strategy": [
            "1. 接收事件类型和地点",
            "2. 计算候选日期的天星位置",
            "3. 筛选吉日",
            "4. 检索择日课程知识",
            "5. 输出最佳日期建议"
        ],
        "constraints": {
            "max_files": 1,
            "forbidden_paths": []
        },
        "validation": []
    },
    "化解建议": {
        "category": "repair",
        "signals_match": ["化解", "改运", "风水调整", "趋吉避凶"],
        "strategy": [
            "1. 分析问题盘局",
            "2. 识别凶煞位置",
            "3. 检索化解课程知识",
            "4. 生成化解方案"
        ],
        "constraints": {
            "max_files": 1,
            "forbidden_paths": []
        },
        "validation": []
    }
}

def create_knowledge_index():
    """创建知识索引"""
    with open(f"{OUTPUT_DIR}/knowledge_base.json", 'r', encoding='utf-8') as f:
        kb = json.load(f)

    index = {
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0"
        },
        "topic_index": {},  # 主题索引
        "lesson_index": {},  # 课程索引
        "gene_mapping": {}  # Gene 策略映射
    }

    # 构建课程索引
    for category, data in kb['categories'].items():
        for lesson in data['lessons']:
            lesson_id = f"{category}/{lesson['filename']}"
            index['lesson_index'][lesson_id] = {
                "title": lesson['title'],
                "category": category,
                "content_length": lesson['content_length'],
                "has_full_content": 'full_content' in lesson
            }

    # 构建主题索引（基于本体论）
    for main_category, topics in ONTOLOGY.items():
        for topic, subtopics in topics.items():
            if isinstance(subtopics, dict):
                for subtopic, items in subtopics.items():
                    key = f"{main_category}/{topic}/{subtopic}"
                    index['topic_index'][key] = {
                        "main_category": main_category,
                        "topic": topic,
                        "subtopic": subtopic,
                        "items": items
                    }
            else:
                key = f"{main_category}/{topic}"
                index['topic_index'][key] = {
                    "main_category": main_category,
                    "topic": topic,
                    "items": subtopics
                }

    # Gene 策略映射
    for gene_name, gene_data in GENE_TEMPLATES.items():
        index['gene_mapping'][gene_name] = {
            "id": f"gene_tongyao_{gene_name.lower()}",
            "category": gene_data['category'],
            "signals_match": gene_data['signals_match'],
            "strategy_steps": len(gene_data['strategy'])
        }

    return index

def create_gene_library():
    """创建 Gene 策略库"""
    gene_library = {
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0",
            "description": "通爻命理分析 Gene 策略库"
        },
        "genes": []
    }

    for name, template in GENE_TEMPLATES.items():
        gene = {
            "type": "Gene",
            "schema_version": "1.5.0",
            "id": f"gene_tongyao_{name.lower().replace(' ', '_')}",
            "category": template['category'],
            "signals_match": template['signals_match'],
            "summary": f"通爻命理分析：{name}",
            "preconditions": [
                "用户已提供出生信息（时间、地点）",
                "已选择分析类型（本命/流年/合盘等）"
            ],
            "strategy": template['strategy'],
            "constraints": template['constraints'],
            "validation": template['validation'],
            "knowledge_sources": []
        }

        # 为每个 Gene 关联相关知识课程
        if name == "命理解读":
            gene['knowledge_sources'] = [
                "七政四余/解盘方法",
                "紫微斗数/基础概念",
                "紫微斗数/星体系统"
            ]
        elif name == "流年分析":
            gene['knowledge_sources'] = [
                "七政四余/大限",
                "七政四余/流年",
                "紫微斗数/应用专题/行运"
            ]
        elif name == "合盘分析":
            gene['knowledge_sources'] = [
                "七政四余/合盘",
                "紫微斗数/应用专题/感情"
            ]
        elif name == "择日选择":
            gene['knowledge_sources'] = [
                "七政四余/天地盘",
                "天星择日"
            ]
        elif name == "化解建议":
            gene['knowledge_sources'] = [
                "七政四余/化解",
                "七政四余/神煞系统"
            ]

        gene_library['genes'].append(gene)

    return gene_library

def create_capsule_schema():
    """创建 Capsule（案例）数据结构"""
    return {
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0",
            "description": "通爻命理分析 Capsule 结构定义"
        },
        "capsule_template": {
            "type": "Capsule",
            "schema_version": "1.5.0",
            "id": "capsule_<timestamp>_<unique_id>",
            "trigger": ["用户问题类型", "星盘特征"],
            "gene": "sha256:<gene_id>",
            "summary": "案例简述",
            "confidence": 0.0,
            "blast_radius": {
                "files": 1,
                "lines": 0
            },
            "outcome": {
                "status": "success",
                "score": 0.0
            },
            "analysis_result": {
                "chart_type": "七政四余/紫微斗数",
                "birth_info": {
                    "year": 0,
                    "month": 0,
                    "day": 0,
                    "hour": 0,
                    "location": ""
                },
                "key_findings": [],
                "recommendations": []
            },
            "success_streak": 1,
            "env_fingerprint": {}
        },
        "example_capsules": []
    }

def main():
    print("=" * 60)
    print("通爻知识库 - 创建结构化知识体系")
    print("=" * 60)

    # 创建知识索引
    print("\n[1/3] 创建知识索引...")
    index = create_knowledge_index()
    with open(f"{OUTPUT_DIR}/knowledge_index.json", 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    print(f"  已创建：knowledge_index.json")
    print(f"  - 主题数：{len(index['topic_index'])}")
    print(f"  - 课程数：{len(index['lesson_index'])}")
    print(f"  - Gene 策略数：{len(index['gene_mapping'])}")

    # 创建 Gene 库
    print("\n[2/3] 创建 Gene 策略库...")
    gene_library = create_gene_library()
    with open(f"{OUTPUT_DIR}/gene_library.json", 'w', encoding='utf-8') as f:
        json.dump(gene_library, f, ensure_ascii=False, indent=2)
    print(f"  已创建：gene_library.json")
    print(f"  - Gene 数量：{len(gene_library['genes'])}")

    # 创建 Capsule 结构
    print("\n[3/3] 创建 Capsule 结构定义...")
    capsule_schema = create_capsule_schema()
    with open(f"{OUTPUT_DIR}/capsule_schema.json", 'w', encoding='utf-8') as f:
        json.dump(capsule_schema, f, ensure_ascii=False, indent=2)
    print(f"  已创建：capsule_schema.json")

    print("\n" + "=" * 60)
    print("知识库创建完成！")
    print("=" * 60)
    print(f"\n输出目录：{OUTPUT_DIR}")
    print("\n文件列表:")
    print("  - knowledge_base.json    : 原始课程知识")
    print("  - knowledge_index.json   : 结构化知识索引")
    print("  - gene_library.json      : GEP Gene 策略库")
    print("  - capsule_schema.json    : Capsule 结构定义")
    print("  - statistics.json        : 统计信息")

if __name__ == "__main__":
    main()
