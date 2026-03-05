# Graphviz 精简手册（流程图相关）

> 本文件从 Graphviz 官方文档精简而来，仅保留流程图生成所需的关键内容。
> 完整文档参见：https://graphviz.org/documentation/

---

## 1. DOT 语言基础

### 1.1 基本语法

```dot
digraph G {            // 有向图（流程图必须用 digraph）
    A -> B;            // 边：A 指向 B
    A -> B -> C;       // 链式边
    A -> {B C};        // A 同时指向 B 和 C
}
```

### 1.2 属性语法

```dot
// 图级属性
graph [rankdir=TB, splines=ortho];
// 节点默认属性
node [shape=box, style=filled];
// 边默认属性
edge [penwidth=1.3, color="#000000"];
// 单个节点属性
A [label="文字", fillcolor="#E3F2FD"];
// 单条边属性
A -> B [weight=10, label="标注"];
```

### 1.3 subgraph 与 cluster

```dot
// 匿名子图：用于 rank=same
{rank=same; A; B; C;}

// cluster 子图：名称必须以 "cluster" 开头
subgraph cluster_group1 {
    label="分组名";
    style=dashed;
    A; B;
}
```

> **cluster 注意事项**：
> - cluster 名称必须以 `cluster` 开头（`cluster_xxx`）
> - cluster 内的边会被约束在 cluster 内部
> - rank=same 在 cluster 内部使用时，3 个节点以内最安全

---

## 2. 布局引擎：dot

流程图**只使用 `dot` 引擎**（默认）。dot 特点：
- 有向图的层次布局
- 自动最小化交叉
- 支持 rankdir（TB/BT/LR/RL）

命令行：
```powershell
dot -Tpng -o output.png input.dot
# 等价于
& "C:\Program Files\Graphviz\bin\dot.exe" -Tpng -o output.png input.dot
```

---

## 3. 关键图级属性

| 属性 | 类型 | 我们的值 | 说明 |
|------|------|---------|------|
| **rankdir** | string | `TB` | 布局方向。TB=上到下，LR=左到右。**一律用 TB** |
| **splines** | string | `ortho` | 边路由模式。ortho=正交（直角折线） |
| **nodesep** | double | 查类型表 | 同 rank 节点间最小水平距离（英寸） |
| **ranksep** | double | 查类型表 | 相邻 rank 间最小垂直距离（英寸） |
| **size** | string | `"5.51,9.0"` | 最大画布尺寸。不加 `!`，Graphviz 会等比缩放 |
| **dpi** | double | `500` | 输出分辨率 |
| **pad** | double | 查类型表 | 画布内边距 |
| **bgcolor** | color | `"white"` | 背景色 |
| **newrank** | bool | 视类型 | 允许 rank=same 跨 subgraph 生效 |
| **compound** | bool | 视需要 | 允许边连接到 cluster（用 lhead/ltail） |

### 3.1 splines 选项详解

| 值 | 行为 | 适用场景 |
|----|------|---------|
| `ortho` | 直角折线 | **主选**。所有类型默认使用 |
| `polyline` | 直线段连接 | 备选。当 ortho 路由失败时考虑 |
| `true`/`spline` | 曲线 | 不推荐用于流程图 |
| `line` | 直线 | 不推荐。会穿过节点 |
| `false`/`none` | 无边 | 不使用 |

### 3.2 rank 属性

```dot
{rank=same; A; B; C;}   // A、B、C 放在同一行（同一 rank）
{rank=min; Start;}       // Start 放在最顶部
{rank=max; End;}         // End 放在最底部
```

---

## 4. 关键节点属性

| 属性 | 类型 | 说明 |
|------|------|------|
| **shape** | string | 形状。常用：`box`（矩形）、`diamond`（菱形）|
| **fixedsize** | bool | `true` 时节点大小固定，不随文本自动撑大 |
| **width** | double | 节点宽度（英寸）。fixedsize=true 时精确生效 |
| **height** | double | 节点高度（英寸） |
| **label** | string | 节点显示文字。`\n` 换行 |
| **fontname** | string | 字体名。中文用 `"SimHei"` |
| **fontsize** | double | 字号（pt） |
| **fillcolor** | color | 填充色 |
| **color** | color | 边框色 |
| **style** | string | 样式。`filled`（填充）、`dashed`（虚线）可组合 |
| **margin** | string | 文字到边框的内边距。格式 `"x,y"`（英寸） |
| **penwidth** | double | 边框线宽 |
| **group** | string | 列对齐分组。同 group 的节点优先纵向对齐 |

### 4.1 shape 常用值

| shape | 形状 | 用途 |
|-------|------|------|
| box | 矩形 | 主节点（默认） |
| diamond | 菱形 | 判断/决策节点 |
| ellipse | 椭圆 | 不使用 |
| circle | 圆 | 不使用 |
| record | 记录型 | 不使用 |
| plaintext | 纯文本 | 不使用 |

> **diamond 注意**：
> - Graphviz 的 diamond 用正方形 bounding box 旋转 45° 得到
> - ortho 边连接到 bounding box 边缘，不一定在菱形可见边上
> - 不要对 diamond 使用端口约束（`:s`, `:n` 等）

---

## 5. 关键边属性

| 属性 | 类型 | 说明 |
|------|------|------|
| **weight** | int | 边的"权重"。值越大，越倾向拉直（纵向对齐） |
| **constraint** | bool | `false` 时边不影响 rank 分配 |
| **taillabel** | string | 起点附近的标签 |
| **headlabel** | string | 终点附近的标签 |
| **label** | string | 边中间的标签 |
| **xlabel** | string | 外部标签（不影响边路由） |
| **labelfontsize** | double | taillabel/headlabel 的字号 |
| **labelfontname** | string | taillabel/headlabel 的字体 |
| **style** | string | `invis`（隐形）、`dashed`（虚线） |
| **dir** | string | 箭头方向。`forward`（默认）、`back`、`both`、`none` |
| **arrowsize** | double | 箭头大小 |

### 5.1 weight 的作用

```dot
A -> B [weight=10];   // 强拉直：A 和 B 尽可能纵向对齐
A -> C [weight=1];    // 弱约束：C 可以偏移
```

> weight 越大，dot 引擎越努力让这条边垂直（TB 模式下）。
> 隐形边 `[style=invis, weight=50]` 是控制同 rank 节点左右顺序的核心手段。

### 5.2 taillabel vs label vs xlabel

| 属性 | 位置 | ortho 下行为 |
|------|------|-------------|
| taillabel | 起点附近 | 位置大致正确，但不精确 |
| headlabel | 终点附近 | 同上 |
| label | 边中间 | ortho 下位置不可控 |
| xlabel | 不影响路由的外部标签 | 位置不稳定 |

> **最佳实践**：决策分支标签用 `taillabel`，文字 ≤3 字。

### 5.3 端口（port）

```dot
A:n -> B:s;    // 从 A 的北面出，进 B 的南面
A:e -> C:w;    // 从 A 的东面出，进 C 的西面
```

可用端口：`n`(北)、`ne`、`e`(东)、`se`、`s`(南)、`sw`、`w`(西)、`nw`、`c`(中心)

> **⛔ 菱形节点禁用端口约束**。详见 SKILL.md §8。

---

## 6. 隐形边技巧

隐形边是控制 Graphviz 布局的关键手段：

```dot
// 控制同 rank 节点的左右顺序
edge [style=invis, weight=50];
A -> B -> C;   // A 在左、B 在中、C 在右

// 控制纵向对齐
edge [style=invis, weight=40];
A1 -> B1;      // A1 和 B1 纵向对齐（列对齐）
```

> **注意**：隐形边仍然影响 rank 分配（除非 `constraint=false`）。

---

## 7. constraint=false 详解

```dot
// 普通边：影响 rank（B 在 A 的下一层）
A -> B;

// constraint=false：不影响 rank（B 的位置由其他边决定）
A -> B [constraint=false];
```

> **典型用途**：
> - 注释节点连线：`Note -> Main [constraint=false]`
> - 侧向连接：不希望产生额外的层级

---

## 8. 常见问题速查

| 问题 | 原因 | 解决 |
|------|------|------|
| 节点不在同一行 | 缺 `{rank=same}` | 添加 rank 约束 |
| 同行节点顺序错 | 缺隐形边 | 加 `[style=invis, weight=50]` |
| 边折弯太多 | ortho 路由限制 | 调整节点位置或用 `weight` |
| 文字溢出节点 | `fixedsize=true` + 宽度不够 | 增加 width 或精简文本 |
| cluster 框消失 | rank=same 节点过多 | 减少到 ≤3 个 |
| 中文显示方框 | 字体不支持 | 确认 `fontname="SimHei"` |
| 等比缩放导致字小 | size 限制触发 | 减少同行节点数或增大 size |
| 边穿过节点 | ortho 路由 bug | 调整布局或转 drawio |

---

*精简自 Graphviz 官方文档 | 版本对应：Graphviz 12.x | 整理：2026-03-05*
