---
name: graphviz-flowchart
description: 给定 Markdown 文档或文字描述，自动分析并生成 Graphviz 流程图（DOT→PNG），遵循确定性规格说明确保一致性输出。支持自动识别插入点、依赖检查、自检微调、drawio 兜底转换。
---

# Graphviz 流程图生成 Skill

## 1. Skill 简介

**适用场景**：技术报告、学术论文、工程可行性研究、产品白皮书等文档中的流程/决策/架构类图片。

**核心价值**：
- 确定性输出：相同输入 → 相同 DOT 代码 → 相同 PNG，不允许自由裁量
- 全链路覆盖：文档分析 → 流程图规划 → DOT 生成 → PNG 渲染 → 自检 → 微调
- 排版预适配：生成内容时就考虑 Graphviz 约束，不事后裁剪

**与"文档三类图片增强工作流"的关系**：本 skill 替代其中 Mermaid 逻辑图（第二类）部分，用 Graphviz 直接生成 PNG，跳过 Mermaid 中间步骤。

---

## 2. 前置依赖检查

**首次使用或缺少依赖时必须执行**。在 SOP Step 0 自动检测，缺失则提醒用户安装。

| 依赖 | 检测命令 | 安装方式 |
|------|---------|---------|
| **Graphviz** | `dot -V` | [graphviz.org/download](https://graphviz.org/download/) 下载安装，确保 `dot.exe` 在 PATH 或记录完整路径 |
| **Python 3** | `python --version` | [python.org](https://www.python.org/downloads/) |
| **graphviz2drawio** | `pip show graphviz2drawio` | `pip install graphviz2drawio` |

> **典型 Graphviz 路径**（Windows）：`C:\Program Files\Graphviz\bin\dot.exe`

检测脚本：
```powershell
# 依赖检测（Step 0 自动执行）
$dot = Get-Command dot -ErrorAction SilentlyContinue
if (-not $dot) { 
    $dotPath = "C:\Program Files\Graphviz\bin\dot.exe"
    if (Test-Path $dotPath) { $dot = $dotPath }
    else { Write-Warning "❌ Graphviz 未安装，请从 graphviz.org/download 下载" }
}
python --version 2>$null || Write-Warning "❌ Python 3 未安装"
pip show graphviz2drawio 2>$null || Write-Warning "⚠️ graphviz2drawio 未安装，执行: pip install graphviz2drawio"
```

---

## 3. 文档分析与流程图规划

### 3.1 输入方式

| 输入类型 | 处理方式 |
|---------|---------|
| **完整 .md 文档** | 扫描全文，自动识别需要流程图的段落，输出规划文档 |
| **一段文字描述** | 直接从文字中提取逻辑结构，生成单张/多张流程图 |
| **已有 Mermaid .mmd 文件** | 按规格说明转换为 Graphviz DOT |

### 3.2 自动识别规则

扫描文档时，以下段落特征表明需要流程图：

| 特征 | 识别关键词/模式 | 建议图类型 |
|------|---------------|-----------|
| 步骤序列 | "第一步""然后""最后"、编号列表 | Type A 线性链 |
| 条件决策 | "如果""若""当…时""否则" | Type E 决策树 |
| 因果链 | "导致""引起""引发""→" | Type A 线性链 |
| 层次架构 | "包含""分为""由…组成" | Type B/D 分层/多列 |
| 分类枚举 | "分为X类""包括以下方面" | Type D 多列架构 |
| 循环流程 | "重复""迭代""循环执行" | Type A + 回环边 |

### 3.3 图片密度准则

| 准则 | 参考值 |
|------|-------|
| 目标密度 | 每 2000-3000 字 1 张流程图 |
| 10 页报告 | 全文约 3-5 张流程图（不含概念图/数据图）|
| 优先配图 | 核心算法流程、关键决策逻辑、复杂架构 |
| 不需配图 | 简单步骤（≤3步）、已有表格的内容 |

### 3.4 规划文档模板

```markdown
## 图 X-X：[图片标题]
| 字段     | 内容 |
| -------- | ---- |
| 类型     | Type X（线性链/决策树/...）|
| 插入位置 | §章节名 约行号 LXX |
| 节点数   | N 个主节点 |
| 同行最多 | M 个 |
| 图片内容 | [一句话描述] |
| 图注     | `图 X-X 标题` |
```

### 3.5 排版预适配（关键！）

> [!IMPORTANT]
> 从文档提取流程图内容时，**直接按 Graphviz 约束裁剪文本**：
> - 每行 **≤10 中文字 / ≤20 英文字符**
> - 每个节点 **≤4 行**
> - 不要先写完整长句再事后裁剪
> - 分支标签 **≤3 字**（如"是"、"否"、"弱中"）

---

## 4. 图类型分类决策树

拿到流程图内容后，按以下决策树**精确匹配**图类型：

```
Q1: 是否有菱形判断节点（条件分叉）且呈多级分叉？
├── 是 → Type E: 决策树
│
└── 否 → Q2: 是否有命名分组（子图/层次）？
    ├── 否 → Q3: 同一行最多几个主节点？
    │   ├── 1 个（可有侧注释）→ Type A
    │   └── ≥2 个且行数 ≥3  → Type C
    │   └── ≥2 个且行数 <3  → Type A（多列变体）
    │
    └── 是 → Q4: 任一分组内同行主节点 ≥2 且有跨组连线？
        ├── 否 → Type B
        └── 是 → Type D
```

> **区分规则**：
> - 只有 1 个菱形 + 分叉后汇合 → **Type A**（分叉汇合变体）
> - 多级菱形级联（菱形→分支→菱形→分支）→ **Type E**

| 类型 | 名称 | 典型特征 |
|------|------|----------|
| **A** | 线性链 | 单链纵向 + 可选侧注释或单级分叉汇合 |
| **B** | 堆叠分层 | 多个 cluster 纵向堆叠，每层 1-2 节点 |
| **C** | 蛇形网格 | ≥6 节点分多行折行 |
| **D** | 多列架构 | 多层 cluster，层内多节点，跨层连线 |
| **E** | 决策树 | 多级菱形判断，层层分叉，叶节点汇总 |

**判定规则**：
- "主节点" = 参与数据流的实心节点，不含注释/标注
- 有歧义时选编号更小的类型（更简单的策略）

---

## 5. 通用固定参数（所有类型，零例外）

### 5.1 图级参数

```dot
graph [
    rankdir=TB,
    splines=ortho,
    fontname="SimHei",
    bgcolor="white",
    dpi=500,
    size="5.51,9.0"    // A4 宽 14cm，不加 !
    // nodesep, ranksep, pad → 查 §6 类型表
];
```

### 5.2 主节点默认

```dot
node [
    shape=box,
    style="filled",
    fontname="SimHei",
    penwidth=1.5,
    fixedsize=true,
    fillcolor="#E3F2FD",
    color="#000000"
    // fontsize, width, height, margin → 查 §6 类型表
];
```

### 5.3 边默认

```dot
edge [penwidth=1.3, arrowsize=0.7, color="#000000"];
```

### 5.4 注释节点（如存在）

```dot
node [
    style="filled,dashed",
    fillcolor="#F5F5F5", color="#AAAAAA",
    fontcolor="#666666", fontsize=9,
    fixedsize=false, width=0, height=0,
    margin="0.12,0.06", penwidth=1.0
];
```

### 5.5 Cluster 子图（如存在）

```dot
subgraph cluster_XXX {
    label="标题";
    labelloc=t; labeljust=l;
    style=dashed; color="#AAAAAA"; fontcolor="#666666";
    fontname="SimHei"; fontsize=10;
}
```

### 5.6 菱形判断节点

```dot
// 直接在节点声明上覆盖，不污染全局默认
Q1 [label="条件判断?", shape=diamond, width=1.6, height=0.8, margin="0.10,0.10"];
```

| 参数 | 精确值 | 说明 |
|------|--------|------|
| shape | diamond | 菱形 |
| width | 1.6 | 单行文字标准 |
| height | 0.8 | 单行标准 |
| margin | "0.10,0.10" | 菱形内文字边距 |

> **双行菱形**：label 有2行文字时，增大到 `width=1.8, height=1.0`

### 5.7 Mermaid 文本清理映射表

如输入来自 Mermaid 源文件，需按此表清理：

| 原始 | 替换 | 说明 |
|------|------|------|
| `<b>文字</b>` | `文字` | 去 HTML |
| `<br/>` `<br>` | `\n` | 换行 |
| Emoji（🔵🟡🔴🎯🛰️🌌📊等）| 删除 | SimHei 不支持 |
| 希腊字母（α β π ρ λ Φ Δ） | ASCII 近似 | a, b, pi, rho, l, Phi, d |
| 下标（₀ ₁ ₂） | 普通数字 | 0, 1, 2 |
| 箭头（→ ← ↔） | `->` `<-` `-` | ASCII |
| 比较符（≥ ≤ ≈） | `>=` `<=` `~` | ASCII |
| `×` | `*` | 乘号 |
| `⊕` | `_E` | 地球 |

> **原则**：能用 ASCII 近似就替换，无法近似且不影响理解就删除。**不自创替换规则**。

---

## 6. 宽度、高度与间距确定

### 6.1 高度（由文本行数决定）

| 文本行数 | height |
|----------|--------|
| 1 行 | 0.5 |
| 2 行 | 0.6 |
| 3 行 | 0.8 |
| 4 行 | 1.0 |

### 6.2 宽度查找表

#### Type A (pad=0.2, nodesep=0.4)

| N（主节点列数） | 注释列 | width | fontsize | margin |
|----------------|--------|-------|----------|--------|
| 1 | 有 | 2.2 | 11 | "0.15,0.08" |
| 1/2 | 无 | 2.2 | 11 | "0.15,0.08" |
| 3 | 无 | 1.5 | 10 | "0.08,0.05" |

#### Type B (pad=0.3, nodesep=0.5)

| N | width | fontsize | margin |
|---|-------|----------|--------|
| 1 | 2.2 | 11 | "0.15,0.08" |
| 2 | 2.2 | 11 | "0.12,0.06" |

> 附加：`newrank=true`，`compound=true`（如有跨 cluster 连线）

#### Type C (pad=0.2, nodesep=0.35)

| N | width | fontsize | margin |
|---|-------|----------|--------|
| 3 | 1.5 | 10 | "0.08,0.05" |
| 4 | 1.0 | 10 | "0.08,0.05" |

#### Type D (pad=0.3, nodesep=0.5)

| N | width | fontsize | margin |
|---|-------|----------|--------|
| 2 | 2.2 | 11 | "0.12,0.06" |
| 3 | 1.3 | 10 | "0.08,0.06" |

#### Type E (pad=0.2, nodesep=0.4)

| N（同行最大叶节点数） | width | fontsize | margin |
|---------------------|-------|----------|--------|
| 2 | 2.2 | 11 | "0.15,0.08" |
| 3 | 1.5 | 10 | "0.08,0.05" |
| 4 | 1.0 | 10 | "0.08,0.05" |

### 6.3 间距参数

| 类型 | nodesep | ranksep | pad |
|------|---------|---------|-----|
| A | 0.4 | 0.45 | 0.2 |
| B | 0.5 | 0.55 | 0.3 |
| C | 0.35 | 0.6 | 0.2 |
| D | 0.5 | 0.45 | 0.3 |
| E | 0.4 | 0.5 | 0.2 |

---

## 7. 五种类型完整规格

### 7.1 Type A 线性链

**识别**：主节点单一纵向链，可有侧注释或单级分叉汇合。

**DOT 骨架 — 纯线性链（带侧注释）**：

```dot
digraph fig_X {
    graph [
        rankdir=TB, splines=ortho,
        nodesep=0.4, ranksep=0.45,
        fontname="SimHei", bgcolor="white",
        pad=0.2, dpi=500, size="5.51,9.0"
    ];
    node [
        shape=box, style="filled",
        fontname="SimHei", fontsize=11,
        penwidth=1.5,
        fixedsize=true, width=2.2, height=0.6,
        margin="0.15,0.08",
        fillcolor="#E3F2FD", color="#000000"
    ];
    edge [penwidth=1.3, arrowsize=0.7, color="#000000"];

    // === 主链路 ===
    A [label="..."]; B [label="..."];
    A -> B -> ... [weight=10];

    // === 注释节点（如需）===
    node [
        style="filled,dashed",
        fillcolor="#F5F5F5", color="#AAAAAA",
        fontcolor="#666666", fontsize=9,
        fixedsize=false, width=0, height=0,
        margin="0.12,0.06", penwidth=1.0
    ];
    B_note [label="..."];
    edge [style=dashed, color="#999999", penwidth=1.0,
          arrowsize=0.6, constraint=false];
    B_note:w -> B:e;
    edge [style=invis, constraint=true, weight=30];
    B -> B_note;
    {rank=same; B; B_note;}
}
```

**DOT 骨架 — 分叉汇合变体**：

```dot
digraph fig_X {
    // graph, node, edge 参数同上...
    A [label="..."];
    B [label="...", shape=diamond, width=1.6, height=0.8];
    // 分叉层（N=3 时 width=1.5, fontsize=10）
    node [fontsize=10, width=1.5, margin="0.08,0.05"];
    C1 [label="..."]; C2 [label="..."]; C3 [label="..."];
    // 汇合点（恢复默认）
    node [fontsize=11, width=2.2, margin="0.15,0.08"];
    D [label="..."];
    // 连线
    A -> B [weight=10];
    B -> C1; B -> C2; B -> C3;
    C1 -> D; C2 -> D; C3 -> D;
    {rank=same; C1; C2; C3;}
    edge [style=invis, weight=50]; C1 -> C2 -> C3;
}
```

**禁止事项**：
- ❌ 注释节点 `fixedsize=true`
- ❌ 省略 `weight=10`
- ❌ 注释连线 `constraint=true`
- ❌ 分叉节点不加 `{rank=same}`

---

### 7.2 Type B 堆叠分层

**识别**：多个命名层纵向堆叠，每层 1-2 节点。

```dot
digraph fig_X {
    graph [
        rankdir=TB, splines=ortho,
        nodesep=0.5, ranksep=0.55,
        fontname="SimHei", bgcolor="white",
        pad=0.3, dpi=500, size="5.51,9.0",
        newrank=true
    ];
    // node, edge 同 §5...
    subgraph cluster_L1 {
        label="第1层"; style=dashed; color="#AAAAAA";
        fontcolor="#666666"; fontname="SimHei"; fontsize=10;
        PM [label="..."];
    }
    subgraph cluster_L2 {
        label="第2层"; /* 同样属性 */
        PAR [label="..."];
    }
    PM -> PAR;
}
```

---

### 7.3 Type C 蛇形网格

**识别**：≥6 节点分多行排列。

```dot
digraph fig_X {
    graph [rankdir=TB, splines=ortho, nodesep=0.35, ranksep=0.6,
           fontname="SimHei", bgcolor="white", pad=0.2, dpi=500,
           size="5.51,9.0", newrank=true];
    node [shape=box, style="filled", fontname="SimHei", fontsize=10,
          penwidth=1.5, fixedsize=true, width=1.5, height=0.5,
          margin="0.08,0.05", fillcolor="#E3F2FD", color="#000000"];
    edge [penwidth=1.3, arrowsize=0.7, color="#000000"];
    // 行内连接
    A1 -> A2 -> A3;
    B1 -> B2 -> B3;
    // 折行连接
    A3:s -> B1:n;
    {rank=same; A1; A2; A3;}
    {rank=same; B1; B2; B3;}
    // 列对齐（排除折行列）
    edge [style=invis, weight=40]; A2 -> B2;
}
```

---

### 7.4 Type D 多列架构

**识别**：多 cluster、层内多节点、跨层连线。

```dot
digraph fig_X {
    graph [rankdir=TB, splines=ortho, nodesep=0.5, ranksep=0.45,
           fontname="SimHei", bgcolor="white", pad=0.3, dpi=500,
           size="5.51,9.0", newrank=true];
    // node, edge 同 §5...
    subgraph cluster_A {
        label="分类A"; labelloc=t; labeljust=l;
        fontname="SimHei"; fontsize=9; fontcolor="#333333";
        style=dashed; color="#999999"; penwidth=1.0;
        A1 [label="...", group=c1]; A2 [label="...", group=c2];
    }
    // ... 更多 cluster
    {rank=same; A1; A2;}
    edge [style=invis, weight=80]; A1 -> A2;
    edge [style=solid, penwidth=1.3, arrowsize=0.7, color="#000000"];
    ROOT -> A1;
}
```

**关键**：`group` 属性控制跨 cluster 纵向列对齐。

---

### 7.5 Type E 决策树

**识别**：多级菱形判断，层层分叉。

```dot
digraph fig_X {
    graph [rankdir=TB, splines=ortho, nodesep=0.4, ranksep=0.5,
           fontname="SimHei", bgcolor="white", pad=0.2, dpi=500,
           size="5.51,9.0"];
    node [shape=box, style="filled", fontname="SimHei", fontsize=11,
          penwidth=1.5, fixedsize=true, width=2.2, height=0.6,
          margin="0.15,0.08", fillcolor="#E3F2FD", color="#000000"];
    edge [penwidth=1.3, arrowsize=0.7, color="#000000"];

    Start [label="入口"];
    Q1 [label="条件?", shape=diamond, width=1.6, height=0.8,
        margin="0.10,0.10"];
    // ⛔ 不加端口约束！
    Q1 -> R  [taillabel="是", labelfontsize=8, labelfontname="SimHei"];
    Q1 -> Q2 [taillabel="否", labelfontsize=8, labelfontname="SimHei"];
    {rank=same; R; Q2;}
    edge [style=invis, weight=50]; R -> Q2;
}
```

---

## 8. 菱形节点与边路由规则

> [!IMPORTANT]
> 本章节基于实战经验总结，是确保决策树（Type E）布局干净的关键。

### 8.1 ⛔ 禁止端口约束

菱形判断节点的出边**禁止使用端口约束**（`:s`, `:n`, `:e`, `:w`）。

```dot
// ✅ 正确：让 Graphviz ortho 路由器自动选锚点
Q1 -> R  [taillabel="弱中"];
Q1 -> Q2 [taillabel="强极"];
Q1 -> Q3 [taillabel="磁暴"];

// ❌ 错误：强制 3 条边从同一个 :s 出口
Q1:s -> R:n;
Q1:s -> Q2:n;
Q1:s -> Q3:n;
```

**原理**：不加端口时，ortho 路由器自动为不同方向的目标分配菱形的不同面（左/下/右），边自然散开。强制从 `:s` 出发则 3 条边挤在一个点，必然交叉混乱。

| 扇出数 | 自动路由行为 | 效果 |
|--------|------------|------|
| 2 路 | 左下 + 右下 | ✅ 干净 |
| 3 路 | 左 + 下 + 右 | ✅ 干净 |
| ≥4 路 | 不推荐 | ⚠️ 拆为两级菱形 |

### 8.2 taillabel ≤3 字策略

```dot
// ✅ taillabel 缩写到 2-3 字
Q1 -> R [taillabel="弱中"];
// 详细说明写进目标节点 label 第一行
R [label="[弱至中度预警]\n常规监测模式"];
```

> **规则**：分支标签（taillabel）≤3 个字符。超出部分写进目标节点 label 的第一行，用方括号 `[...]` 标注。

### 8.3 菱形内文字行数与尺寸

| 行数 | width | height |
|------|-------|--------|
| 1 行 | 1.6 | 0.8 |
| 2 行 | 1.8 | 1.0 |

---

## 9. 微调提醒与 drawio 兜底

### 9.1 自检后三类结论

| 结论 | 判定条件 | 处理方式 |
|------|---------|---------|
| ✅ 全部通过 | 无 Graphviz 警告 + 目视正常 | 直接交付 |
| ⚠️ 轻微问题 | taillabel 偏移、间距略紧、OVERFLOW ≤120% | 告知用户具体项，建议可接受 |
| ❌ 不可修复 | 边穿节点、标签严重重叠、cluster 框消失 | 触发 drawio 转换 |

### 9.2 drawio 转换流程

当触发 ❌ 不可修复时：

1. **询问用户**：
   ```
   该图存在 Graphviz 底层无法修复的布局问题：[具体描述]。
   需要转换为 draw.io 格式手动微调。
   请问您使用：
   A) draw.io 桌面版
   B) draw.io 网页版 (app.diagrams.net)
   ```

2. **执行转换**：
   ```powershell
   graphviz2drawio fig_X.dot -o fig_X.drawio
   ```

3. **告知打开方式**：
   - 桌面版：直接双击 `.drawio` 文件
   - 网页版：打开 app.diagrams.net → 文件 → 打开 → 选择 `.drawio` 文件

4. **列出微调项**：告诉用户需要手动调整的具体内容（如"Q2→A1 的边需要拖动到菱形底部"）

### 9.3 已知 Graphviz 底层限制

| 限制 | 表现 | 规避方式 |
|------|------|---------|
| ortho + diamond | 边连接到菱形 bounding box 而非可见边 | 不加端口约束（§8.1） |
| taillabel 在 ortho 下 | 位置不精确，可能重叠 | 缩短到 ≤3 字（§8.2） |
| cluster 内 rank=same ≥4 | 框可能消失 | 拆分为多个 rank=same |
| ortho 边穿过中间节点 | 无法直接修复 | 转 drawio 手动调整 |
| edge label 在 ortho 下 | 位置不可控 | 改用 taillabel 或写进节点 |

---

## 10. 文件命名与目录规范

```
报告目录/
├── 报告.md                          # 主文档
└── figures/
    ├── 图片插入规划_YYYYMMDD.md     # 规划文档
    ├── graphviz/                     # Graphviz 源文件与输出
    │   ├── fig_X_X_描述.dot         # DOT 源文件
    │   └── fig_X_X_描述.png         # PNG 输出
    ├── fig_X_X_描述.png             # 所有 PNG 平铺（报告引用用）
    └── scripts/                     # 辅助脚本（如有）
        └── check_node_text_fit.py
```

> **命名规则**：`fig_章节_序号_描述`，如 `fig_3_2_energy_flow`
> **引用路径**：报告中统一 `figures/fig_X_X_描述.png`（相对路径）

---

## 11. 标准执行流程 SOP（10步）

### Step 0：依赖检查（首次自动执行）
- 检测 Graphviz、Python、graphviz2drawio
- 缺失则提醒用户安装（§2）

### Step 1：文档分析
- 扫描输入 .md 或文字
- 按 §3.2 识别需要流程图的段落
- 统计图片密度（§3.3）

### Step 2：规划输出
- 按 §3.4 模板输出规划文档
- **提交用户确认，再开始执行**

### Step 3：分类
- 对每张图按 §4 决策树判定类型
- 记录判定依据

### Step 4：文本清理与预适配
- 按 §5.7 映射表清理特殊字符
- 按 §3.5 排版约束裁剪文本（每行 ≤10 中文字）
- taillabel ≤3 字

### Step 5：查表取参数
- 按 §6 查找表取 width, height, fontsize, nodesep, ranksep, pad, margin
- **禁止自行调整参数**

### Step 6：填充 DOT 模板
- 复制对应类型骨架（§7）
- 替换节点 label 和连线
- 按 §6.1 调整每个节点 height
- 菱形节点遵守 §8 规则

### Step 7：渲染 PNG
```powershell
& "C:\Program Files\Graphviz\bin\dot.exe" -Tpng -o output.png input.dot
```

### Step 8：自检
- 运行 `check_node_text_fit.py`：
  ```powershell
  python check_node_text_fit.py input.dot
  ```
- 检查 Graphviz 原生警告（`size too small for label`）
- OVERFLOW ≤120% → TIGHT（忽略）
- OVERFLOW >120% + 原生警告 → 汇报用户精简文本
- 目视确认 PNG：框完整、箭头正确、文字不溢出

### Step 9：微调评估
- 按 §9.1 判定结论类型
- ✅ 直接交付
- ⚠️ 告知用户具体项
- ❌ 触发 drawio 转换（§9.2），询问用户使用桌面版/网页版

---

## 12. 故障排查指南

| 问题 | 原因 | 解决 |
|------|------|------|
| `dot` 命令找不到 | 未加入 PATH | 使用完整路径或添加到 PATH |
| 中文显示方框 | 字体缺失 | 确认 `fontname="SimHei"` 且系统有此字体 |
| 边穿过节点 | ortho 路由局限 | 转 drawio 微调 |
| taillabel 重叠 | 文字太长 | 缩短到 ≤3 字（§8.2） |
| cluster 框消失 | rank=same 节点过多 | 拆分为多组 |
| OVERFLOW 警告 | 文字超出节点 | 精简文本或增加 height |
| graphviz2drawio 报错 | 版本不兼容 | `pip install --upgrade graphviz2drawio` |

---

## 13. 一致性保证

每次交付前核对：

- [ ] 类型判定有记录
- [ ] 所有参数来自查找表，无自行调整
- [ ] 菱形节点使用固定尺寸 + 无端口约束
- [ ] taillabel ≤3 字
- [ ] 使用了对应类型的骨架模板
- [ ] check_node_text_fit.py 通过（忽略 ≤120%）
- [ ] 无 Graphviz 原生渲染警告（或已汇报用户）
- [ ] PNG 目视确认：框完整、箭头正确、文字不溢
- [ ] 不可修复项已转 drawio 并告知用户

---

## 14. 参考资源

- **Graphviz 精简手册**：`resources/Graphviz_精简手册.md`（DOT 语法、关键属性、布局引擎参考）
- **文字适配检查脚本**：`scripts/check_node_text_fit.py`
- **graphviz2drawio**：[PyPI](https://pypi.org/project/graphviz2drawio/) / [GitHub](https://github.com/jrfonseca/graphviz2drawio)

---

*Skill version: 1.0 | Created: 2026-03-05 | Author: Antigravity*
