# 七政四余（Qi Zheng Si Yu）开源项目调研报告

> 调研日期：2026-04-04
> 目标：寻找可用于 LLM 微调/RAG 的七政四余开源代码和数据

---

## 一、背景

在对 suangua、ichingshifa、iztro 三个中国术数开源项目进行深度分析后，发现七政四余（Qi Zheng Si Yu）是所有项目中都缺失的系统。本次调研专门搜索 GitHub 上的七政四余相关项目。

### 搜索关键词
- `七政四余` / `qizhengsiyu` / `qizheng`
- `果老星宗`（七政四余的古典名称）
- `seven-stars-and-four-remainders`

---

## 二、项目清单与评估

### 推荐项目（有源码、可研究）

#### 1. Herakleios/Horosa-Web ⭐⭐⭐⭐⭐（QZSY 实现最深）

| 属性 | 详情 |
|------|------|
| URL | https://github.com/Herakleios/Horosa-Web |
| Stars | 3 |
| 技术栈 | Python (CherryPy) + Java (Spring Boot 2.7.6) + React 17 |
| 天文引擎 | pyswisseph (Swiss Ephemeris) |
| 规模 | ~105 MB，Python ~463K 行，Java ~2.8M 行，前端 ~1.6M 行 |
| 起源 | 原为星阙（Zheng）开发，2018年起在 horosa.com 运行，后开源 |

**覆盖系统：**
1. 西方占星（本命、太阳弧、合盘、ACG）
2. 印度吠陀占星（20种分盘 D1-D60）
3. 八字（PaiBaZiController, BaZiDirect, BaZiPattern）
4. 紫微斗数（四化、将星）
5. 六壬（昼夜区分）
6. 六爻（卦占）
7. **果老星宗/七政四余**（核心价值）
8. 二十八宿（34个独立 UI 组件）
9. 术数特盘：八卦、遁甲、太乙、风叶
10. 节气（真太阳时计算）

**QZSY 核心实现：**

- **`astropy/astrostudy/guostarsect/guo74.py`** — `Guo74` 类
  - `virtualSu28()`：以立春时瑶光（Alkaid/北斗七星破军星）的赤经为基准，按38度偏移从天蝎座房宿开始排列28宿，每宿有不等宽度（井=29度、角=12度等），通过 `swisseph.cotrans` 转赤经→黄经，分配五行和禽属性
  - `compute()`：将所有行星映射到对应28宿

- **`astropy/astrostudy/guostarsect/gotables.py`** — 28宿映射表
  - 完整28宿中文名映射
  - 西方星座→宿细分（每星座分3宿，约10度/宿）
  - 七分类系统：安重/和善/毒害/猛恶/急速/轻燥/刚柔，含对应职责和出生特征
  - 宿关系序列和六兽分配

- **`astropy/astrostudy/perchart.py`** — 集成层
  - `setPlanetSu28()`：按赤经将行星映射到最近的宿
  - `getFixedStarSu28()`：两种模式——调整模式（含恒星自行修正）vs 斗柄虚拟模式
  - `getAdjustFixedStarSu28()`：对胃宿和鬼宿应用年份相关的自行修正
  - `getDoubingSu28SignsRA()`：斗柄法黄道宿位分配

- **`flatlib-ctrad2/flatlib/const.py`** — 扩展常量
  - 28颗恒星 ID 映射到真实星名（角宿=Spica，瑶光=Alkaid）
  - `Su28WuXing` 字典：每宿→五行
  - `Su28Animal` 字典：每宿→禽名

- **前端**：6个果老星宗组件 + 34个二十八宿组件

**优势：**
- 唯一有实质性 QZSY 实现的开源项目
- `virtualSu28()` 算法展示了对果老星宗天文学的真正理解
- 28宿七分类系统直接来自古典文本
- 曾在线上运行多年，经过验证

**劣势：**
- QZSY 仅在 Python 侧实现，Java 后端无并行实现
- 全栈三层（Python+Java+React），集成复杂度高
- 无中文文档

---

#### 2. weijingtai/xuan-qizhengsiyu ⭐⭐⭐⭐（架构最好、PRD最有价值）

| 属性 | 详情 |
|------|------|
| URL | https://github.com/weijingtai/xuan-qizhengsiyu |
| Stars | 0 |
| 技术栈 | Dart/Flutter |
| 天文引擎 | sweph (Swiss Ephemeris) |
| 规模 | ~58 MB |
| 创建时间 | 2026-02-01 |

**架构（Clean Architecture）：**
```
domain/     → 实体、模型、管理器
data/       → 数据源、仓库
presentation/ → UI
controllers/
viewmodels/
```

**核心模块：**
- **行限计算器**：`base_xian_calculator.dart`、`da_xian_calculator.dart`、`fei_xian_calculator.dart`、`xiao_xian_calculator.dart`
- **枚举系统**：
  - `enum_twelve_gong`（十二宫）
  - `enum_qi_zheng`（七政）
  - `enum_school`（果老星宗/天池两派）
  - `enum_panel_system_type`（多种坐标系统：回归现代/回归古典/恒星/宋代赤道/汉代赤道）
  - `enum_star_position_status`（顺行/逆行/留）
- **常量数据**：`qi_zheng_si_yu_constant_resources.dart` — 28宿精确度数映射（每宿起止黄经度数）
- **星曜影响力模型**：`star_influence_model.dart` — 同宫/对宫等角度关系
- **天文集成**：sweph + tyme（中国历法库）+ drift（SQLite 本地存储）

**PRD 文档亮点（`docs/PRDs.md`）：**
- 支持多种坐标系统（黄道现代/古典、恒星、宋代/汉代赤道）
- 支持果老星宗/天池两派
- 逆行计算
- 神煞系统
- 格局分析

**优势：**
- 架构最专业（Clean Architecture + 代码生成）
- PRD 文档最有教育价值，解释了 QZSY 领域知识
- 28宿精确度数数据可直接提取
- 支持多学派/多坐标系统

**劣势：**
- Flutter/Dart，Python 项目无法直接集成
- 0 stars，可能未完成（从更大 monorepo 迁移而来）
- 无测试

---

#### 3. xiadazhuang/qizheng-tool ⭐⭐⭐（Python 最易集成）

| 属性 | 详情 |
|------|------|
| URL | https://github.com/xiadazhuang/qizheng-tool |
| Stars | 0 |
| 技术栈 | Python 3.10+ |
| 天文引擎 | pyswisseph (Swiss Ephemeris) |
| 创建时间 | 2026-04-01（3天前，全新项目） |
| 描述 | 八字 + 紫微斗数 + 七政四余 三体系整合命盘排盘工具 |

**目录结构：**
```
src/
  __init__.py         → 导出 calculate_qizheng + to_json
  core.py             → 核心入口：calculate_qizheng()
  seven_planets.py    → 七政：日月五星黄经计算
  four_remnants.py    → 四余：罗睺/计都/月孛/紫炁
  mansions.py         → 二十八宿映射
  lunar.py            → 八字（via sxtwl）
  integrate.py        → 三系统集成（BaZi + Ziwei + QZSY）
  cli.py              → argparse CLI
  web_app.py          → Streamlit Web UI
  output.py           → JSON 格式化
```

**核心算法：**
- **七政**：`swe.calc_ut()` 计算日月五星黄经
- **四余**：
  - 罗睺：`swe.TRUE_NODE`（月球升交点）
  - 计都：罗睺 + 180°
  - 月孛：`swe.MEAN_APOG`（月球远地点）
  - 紫炁：授时历算法，28年周期，参考历元 1280-12-14，古度→现代度转换
- **二十八宿**：简化等宽映射（非历史精确宽度）
- **集成**：可选 iztro-py 生成紫微盘

**依赖：**
```
pyswisseph>=2.10.0    ← 实际使用
sxtwl>=1.0            ← 实际使用
iztro-py>=0.3.4       ← 可选
skyfield>=1.50        ← 未使用（残留）
lunarcalendar>=0.1.0  ← 未使用（残留）
ephem>=4.1.5          ← 未使用（残留）
```

**优势：**
- Python，最易集成
- 紫炁的授时历算法有详细中文注释
- CLI + Web UI + JSON 输出

**劣势：**
- 原型级代码（sys.path hack，无测试，无类型提示）
- 3个依赖声明了但未使用
- 28宿使用简化等宽而非历史精确宽度
- 仅500行代码，范围小

---

### 不推荐项目

| Repo | 原因 |
|------|------|
| zhoub/moira | 仅打包了 Moira 排盘软件的 Windows 二进制文件（JRE 7），无源码。README 明确说"文件全部来自原始安装包 Moira-jre.exe，没有代码上的任何修改"。GPL-2.0 授权。63 stars。可作为输出验证工具。 |
| masterai-top/Zhouyi_Eight-Characters_* | 商业 SaaS 门面，只有 Java 接口定义（`getQzsyData()` 等方法签名），核心算法不公开。需通过 Telegram (@xuzongbin001) 购买。31 stars。 |
| masterai-top/Zhouyi | 同一商家的 Vue.js 前端壳，仅3个文件，所有计算在服务端。2 stars。 |

---

## 三、技术对比总览

| 维度 | Horosa-Web | xuan-qizhengsiyu | qizheng-tool |
|------|-----------|-----------------|-------------|
| QZSY 深度 | **最深** | 深 | 中 |
| 代码质量 | 高（线上产品） | **最高** | 原型 |
| 28宿数据 | 有（分类+五行+禽） | **有（精确度数）** | 有（简化等宽） |
| 架构 | 全栈3层 | Clean Architecture | 扁平模块 |
| 易集成性 | 难（Java+Python） | 难（Dart） | **易（Python）** |
| 文档/PRD | 中 | **最好** | 差 |
| 培训数据价值 | **最高** | 高 | 中 |
| 活跃度 | 中 | 低 | 刚创建 |

---

## 四、关键技术点

### QZSY 天文基础
七政四余需要真实天文数据（行星实时位置），这与八字（纯历法周期）和紫微斗数（查表算法）根本不同。所有有价值的开源项目都依赖 **Swiss Ephemeris**（pyswisseph / sweph）。

### Swiss Ephemeris 在 QZSY 中的用途
- `swe.calc_ut()` → 日月五星黄经
- `swe.TRUE_NODE` → 罗睺（月球升交点）
- `swe.MEAN_APOG` → 月孛（月球远地点）
- `swisseph.cotrans` → 赤经↔黄经转换
- 内置恒星目录 → 固定恒星位置

### 紫炁计算
紫炁是最特殊的四余之一，不是现代天文天体。各项目实现：
- **qizheng-tool**：授时历算法，28年周期，参考历元 1280-12-14
- **Horosa-Web**：通过恒星模式处理
- **xuan-qizhengsiyu**：多坐标系统支持

### 28宿映射方案
- **精确方案**（Horosa-Web, xuan-qizhengsiyu）：每宿不等宽度，基于历史数据
- **简化方案**（qizheng-tool）：近似等宽，代码注释中注明了历史精确宽度但未使用

---

## 五、与之前分析的三个项目的关系

| 项目 | 主要系统 | QZSY 关系 |
|------|---------|----------|
| suangua | 六爻/奇门/风水 | 无 QZSY，FastAPI 架构可集成 qizheng-tool |
| ichingshifa | 易经占卜 | 无 QZSY，互补关系 |
| iztro | 紫微斗数 | 无 QZSY，但 qizheng-tool 直接依赖 iztro-py |
| Horosa-Web | 全系统 | 包含 QZSY + 八字 + 紫微 + 六壬 + 六爻 |
| xuan-qizhengsiyu | QZSY 专精 | 最深入的 QZSY 实现 |
| qizheng-tool | 八字+紫微+QZSY | 最轻量的 Python 集成方案 |

---

## 六、建议下一步

1. **提取训练数据**：优先从 Horosa-Web 的 `guotables.py` 和 `guo74.py` 提取28宿分类/五行/禽属性数据，从 xuan-qizhengsiyu 的 PRD 和常量文件提取精确度数数据
2. **Moira 反编译成果利用**：你已反编译了 Moira，其算法可作为 QZSY 输出准确性的黄金标准验证工具
3. **Python 集成起点**：如果要在 Python 项目中实现 QZSY，qizheng-tool 是最快的起点，但需要补全28宿精确宽度和解释逻辑
4. **参考架构**：xuan-qizhengsiyu 的 Clean Architecture 和多学派/多坐标系统设计值得参考

---

## 七、完整项目 URL

| 项目 | URL |
|------|-----|
| Horosa-Web | https://github.com/Herakleios/Horosa-Web |
| xuan-qizhengsiyu | https://github.com/weijingtai/xuan-qizhengsiyu |
| qizheng-tool | https://github.com/xiadazhuang/qizheng-tool |
| moira (二进制) | https://github.com/zhoub/moira |
