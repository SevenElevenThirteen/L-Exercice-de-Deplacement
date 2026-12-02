# 法语动词数据

## 来源

- 数据库：Verbiste（Pierre Sarrazin），由 verbecc 项目补充英文释义并维护
- 仓库：https://github.com/bretttolbert/verbecc （`verbecc/data/xml/`）
- 获取日期：2026-10-13
- 许可：数据文件为 GPL-2.0-or-later（见 XML 文件头注释）；verbecc 代码为 LGPL-3.0（`source/LICENSE-verbecc.txt`）

## 文件

| 文件 | 说明 |
|-|-|
| `source/verbs-fr.xml` | 原始数据：7011 个动词 → 变位模板 + 英文释义 |
| `source/conjugations-fr.xml` | 原始数据：146 个变位模板，含各时态词尾 |
| `source/pedagogical_supplement.json` | 全量教学补充源数据：中文常用释义、清洗后英文释义、Collins 词频段（0–5）及代词式属性 |
| `verbs-fr.csv` | 由 `verbs-fr.xml` 转换的原始动词列表（UTF-8） |
| `templates-fr.csv` | 各模板下的动词数量和示例动词，按数量降序排列 |
| `verbs-fr-metadata.csv` | **全量教学元数据表（7,012 个基础动词）**：含中文释义、CEFR A1–C2 等级、51 个变位模型、词根家族、助动词与代词式/无人称标记（离线构建，未接入前端） |
| `lexicon_full.json` | **结构化全量词汇元数据库（7,036 个词条，含独立代词式词条）**：与前端 `lexicon_db` 结构兼容，可通过 `python tools/build_full_metadata.py` 重新生成 |

## 字段

`verbs-fr.csv`：

- `verb`：不定式
- `template`：Verbiste 模板名，冒号前为词干、冒号后为变化部分，如 `t:enir`
- `model`：模板代表动词，如 `tenir`
- `translation_en`：英文释义
- `aspirate_h`：1 表示嘘音 h（不省音，如 `je hais`）

## 注意

- 模板按变位规律划分，与 PRD 的"变位模型"概念相近，但粒度不同：
  例如 `venir`、`devenir`、`prévenir` 都归入 `t:enir` 模板。
- 原始数据不含 CEFR 等级和中文释义，需要另外补充。
- 模板只包含简单时态；复合时态（passé composé 等）需用助动词 + 过去分词生成。
