# 输血反应病例相似性搜索系统

## 项目背景

输血反应是临床工作中需要紧急处置的危险情况。护士和医生在面对疑似输血反应时，往往需要快速判断反应类型并采取相应处置措施。本系统通过构建症状向量库，对接输血科反应记录和 HIS 护理记录，输入当前患者症状序列，检索相似历史案例，推荐「最可能反应类型」和「处置预案」，帮助医护人员快速决策。

## 功能特性

- **症状向量构建**：将症状列表转换为 8 维加权向量，支持严重程度加权
- **Case-Based Retrieval**：基于余弦相似度的 KNN 检索，返回 Top-K 最相似历史案例
- **反应类型分类**：基于规则引擎的过敏性/溶血性/发热性/其他四分类
- **匹配解释**：生成可读的症状匹配/不匹配说明
- **CLI 彩色报告**：终端彩色输出，包含患者信息、预测类型、相似案例、处置建议
- **HTML 可视化看板**：包含症状热力图、反应类型分布图、相似度条形图

## 技术栈

- Python 3.9+（核心引擎：症状向量、CBR、分类器）
- Node.js / TypeScript（CLI 包装器）
- scikit-learn（向量相似度计算）
- Jinja2（HTML 模板）
- Chart.js（可视化图表）

## 安装说明

### Python 依赖

```bash
pip install -r requirements.txt
```

### Node.js 依赖

```bash
npm install
```

## 使用示例

### 文本报告

```bash
cd src && python cli.py --input ../data/sample_patient.json --format text
```

### JSON 输出

```bash
cd src && python cli.py --input ../data/sample_patient.json --format json --output output.json
```

### HTML 报告

```bash
cd src && python cli.py --input ../data/sample_patient.json --html --output report.html
```

### 交互式输入

```bash
cd src && python cli.py --interactive
```

### TypeScript CLI

```bash
cd src && npx ts-node cli.ts --input ../data/sample_patient.json --format text
```

## 输出格式说明

### 文本报告结构

1. 患者基本信息（患者ID、血制品、输血量）
2. 反应类型预测（预测类型 + 置信度）
3. Top-K 相似案例列表
   - case_id、相似度分数
   - 匹配症状 / 不匹配症状
   - 反应类型、处置步骤
4. 处置建议

### JSON 字段说明

```json
{
  "patient_id": "P001",
  "predicted_reaction_type": "ALLERGIC",
  "predicted_confidence": 0.85,
  "results": [
    {
      "case_id": "C001",
      "similarity": 0.92,
      "reaction_type": "ALLERGIC",
      "matched_symptoms": ["RASH", "DYSPNEA"],
      "disposal_steps": ["停止输血", "抗过敏治疗"]
    }
  ]
}
```

## 目录结构

```
transfusion-reaction-similarity-search/
├── src/                        # Python 源代码
│   ├── __init__.py             # 包导出
│   ├── symptom_types.py        # 症状类型定义（枚举）
│   ├── models.py               # 数据模型（ReactionCase, CurrentPatient, SearchResult）
│   ├── symptom_vector_engine.py # 症状向量构建引擎
│   ├── cbr_engine.py           # Case-Based Retrieval 检索引擎
│   ├── reaction_classifier.py  # 反应类型分类器（规则引擎）
│   ├── match_explainer.py      # 症状匹配解释器
│   ├── result_ranker.py        # 搜索结果排序与过滤
│   ├── search_service.py       # 主搜索服务（整合各模块）
│   ├── data_adapter.py         # 数据适配层（历史案例加载/模拟数据生成）
│   ├── config_manager.py       # 配置管理（YAML 加载、验证、热更新）
│   ├── data_validator.py       # 数据验证模块
│   ├── logger.py               # 日志管理
│   ├── error_handler.py        # 统一错误处理
│   ├── report_formatter.py     # CLI 彩色报告格式化
│   ├── report_generator.py     # HTML 可视化报告生成器
│   └── cli.py                  # Python CLI 主入口
├── scripts/                     # 辅助脚本
│   ├── generate_cases.py       # 生成模拟案例
│   └── eval_recall.py          # 检索召回率评估
├── tests/                       # 单元测试
│   ├── test_symptom_vector.py
│   ├── test_cbr_engine.py
│   ├── test_reaction_classifier.py
│   ├── test_search_service.py
│   └── test_data_validator.py
├── templates/                   # HTML 模板
│   └── report_template.html    # Jinja2 HTML 报告模板
├── data/                        # 数据目录
│   ├── reaction_cases.json     # 历史输血反应案例（≥100 条）
│   └── sample_patient.json     # 示例患者数据（3 种症状组合）
├── config.yaml                  # 配置文件（症状类型权重、反应类型规则、阈值）
├── src/cli.ts                   # TypeScript CLI 入口（包装 Python 引擎）
├── tsconfig.json                # TypeScript 配置
├── requirements.txt             # Python 依赖
├── package.json                 # Node.js 依赖
├── .gitignore                   # Git 忽略配置
├── README.md                    # 项目说明（本文）
└── buymeacoffee.png             # 打赏二维码
```

## 许可

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
