# graphviz-flowchart

> Antigravity AI Skill：给定 Markdown 文档或文字描述，自动分析并生成 Graphviz 流程图（DOT → PNG）。

## ✨ 功能特性

- **确定性输出**：相同输入 → 相同 DOT 代码 → 相同 PNG，零自由裁量
- **5 种图类型**：线性链（A）、堆叠分层（B）、蛇形网格（C）、多列架构（D）、决策树（E）
- **排版预适配**：生成时即考虑 Graphviz 约束，不事后裁剪
- **自检微调**：内置文字适配检查脚本，自动评估节点文字是否溢出
- **drawio 兜底**：遇到 Graphviz 底层无法修复的布局问题时，自动转换为 draw.io 格式

## 📦 前置依赖

| 依赖 | 检测命令 | 安装方式 |
|------|---------|---------|
| **Graphviz** | `dot -V` | [graphviz.org/download](https://graphviz.org/download/) |
| **Python 3** | `python --version` | [python.org](https://www.python.org/downloads/) |
| **graphviz2drawio** | `pip show graphviz2drawio` | `pip install graphviz2drawio` |

## 🚀 安装/使用

### 方式一：作为 Antigravity Skill 使用

将本仓库克隆到 Antigravity 的 skills 目录：

```bash
git clone https://github.com/wenruimu-cloud/graphviz-flowchart.git \
    ~/.gemini/antigravity/skills/graphviz-flowchart
```

之后在对话中即可自动调用此 skill。

### 方式二：独立使用检查脚本

```bash
# 检查 .dot 文件中节点文字是否溢出
python scripts/check_node_text_fit.py your_diagram.dot
```

## 📁 文件结构

```
graphviz-flowchart/
├── SKILL.md                           # 主指令文件（完整规格说明）
├── scripts/
│   └── check_node_text_fit.py         # 节点文字适配检查脚本
└── resources/
    └── Graphviz_精简手册.md             # Graphviz DOT 语法精简参考
```

## 📖 核心流程（10 步 SOP）

1. **依赖检查** — 自动检测 Graphviz/Python 是否安装
2. **文档分析** — 扫描文档识别需要流程图的段落
3. **规划输出** — 生成规划文档，提交用户确认
4. **类型分类** — 按决策树判定图类型（A-E）
5. **文本清理** — 特殊字符映射、排版预适配
6. **查表取参** — 从规格表获取精确参数
7. **填充模板** — 使用对应类型的 DOT 骨架模板
8. **渲染 PNG** — 调用 `dot` 命令生成图片
9. **自检** — 运行检查脚本 + 目视确认
10. **微调/交付** — 通过则交付，不可修复则转 drawio

详见 [SKILL.md](SKILL.md) 获取完整规格说明。

## 📄 License

[MIT License](LICENSE)
