# JLCEDA PRO 硬件协作技能（jlceda-pro-hardware-collab）

[English README](README.en.md) · [MIT License](LICENSE)

一个面向硬件工程协作的 Agent Skill：以 **JLCEDA PRO（嘉立创EDA专业版）PCB 设计** 为核心，覆盖从需求访谈、原理图/PCB、优雅布线、DFM 修复、3D 打印外壳与镶嵌螺母，到 SMT 备料、验证留证和交付的完整闭环。

## 核心特点

- **PCB 正确性优先**：网表逐引脚核对、官方库器件审核、标准规则 DRC 0、重开工程复验、真实钻孔/槽孔的独立几何复核（不盲信 DRC 分类阈值）。
- **强制性行业规范检查**：固化 P01–P11 元件摆放、R01–R13 走线、F01–F06 最终放行检查表；每项必须记录 `PASS / FAIL / N/A + 证据`，关键项失败即停止。
- **优雅布线**：45°/圆弧走线、禁止 90° 直角/锐角、穿两孔走几何中线、不相切/不贴边、总线成束对称、载流/参考平面/晶振/差分/测试点逐项检查。
- **官方工具链依赖**：高度依赖 `easyeda-cli` 官方技能、LCEDA-Pro 官方 CLI 和嘉立创官方器件库；API 必须实时 `doc` 渐进查询，不编造接口。
- **安装前检查**：开工先检查官方 `easyeda-cli` 技能（`https://github.com/easyeda/easyeda-cli-skill`）是否已安装；未安装必须询问用户是否安装，未获同意不自动安装/不静默改用其他 EDA。
- **整机/外壳协同设计（PCB 开始前必问）**：先问用户外壳设计——已有外壳或旧 CNC/定位板兼容性、是否允许同步重做、整机形态/握持/工艺与数量成本、人机与按键/旋钮/屏幕/接口、固定/螺丝/嵌件/压紧、Z 堆叠/限高、散热/EMC/安规/外观；从整机一体性同时设计 PCB 与外壳，禁止先做完 PCB 再套壳。
- **开工必问**：截图策略（每步/仅最终/不需要）、KiCad 权限（仅嘉立创EDA/可辅助）、焊接偏好与条件、嘉立创元件库约束、是否可改已下单文件。
- **能力边界与分工**：遇到 DDR、信号净空区/keepout、高速/阻抗、射频、精密模拟、功率/EMC 等不擅长或高风险设计，必须立即询问用户选择：A agent 自动 / B 用户自己 / C 协同。
- **DFM / 3D 打印 / 嵌件**：CNC 薄壁/窄槽/装夹面/倒扣修复；专用 3D 打印外壳设计；按厂商规格选镶嵌螺母并核对孔径/孔深/≥3mm 壁厚/≥14×14mm 平面/压紧 PCB 高度和螺丝长度。
- **提交厂商前内部 DFM 自审**：3D 打印 STL 必须运行 `scripts/audit_stl_dfm.py`（水密/流形/单连通/无退化、按内法线测壁厚 ≥1mm、bbox）并检查悬垂/桥接/窄槽/嵌件；PCB/CNC 同步自审，未通过不得上传/下单。
- **备料与 SMT 优化**：按用户焊接条件拆分 SMT/手焊；核验实时库存；同封装同参数替代；生成独立 SMT-only BOM/CPL，不覆盖完整 BOM。
- **可复验交付**：原始 DRC/几何/STL/Gerber/库存证据、真实截图（按用户要求）、未验证项单列。

## 目录结构

```text
jlceda-pro-hardware-collab/
├── SKILL.md
├── README.md                 # 中文说明
├── README.en.md              # English README
├── LICENSE                   # MIT
├── assets/
│   └── pcb-review-record.md  # P/R/F 强制逐项检查记录模板
├── references/
│   ├── workflow.md
│   ├── whole-product-design.md
│   ├── pcb-industry-standards.md
│   ├── competence-and-division.md
│   ├── easyeda-official-cli.md
│   ├── dfm-checklists.md
│   ├── sourcing-and-smt.md
│   └── evidence-and-handoff.md
└── scripts/
    ├── check_stl.py          # 标准库二进制 STL 校验脚本
    └── audit_stl_dfm.py      # 提交前内部 DFM 自审（网格健康+壁厚）
```

## 渐进式披露

`SKILL.md` 只保留入口、必问项、工作流和强制闸门；详细规范按当前阶段读取 `references/`，避免一次性加载全部内容：

| 阶段 | 必读文件 |
| --- | --- |
| PCB 开工前整机/外壳协同 | `references/whole-product-design.md` |
| 开工访谈/基线 | `references/workflow.md` §0–§2 |
| 能力边界/高风险设计 | `references/competence-and-division.md` |
| PCB/EDA | `references/easyeda-official-cli.md`、`references/pcb-industry-standards.md`、`references/dfm-checklists.md` |
| CNC/3D 打印/嵌件 | `references/dfm-checklists.md`、`references/workflow.md` |
| 备料/SMT | `references/sourcing-and-smt.md` |
| 验证/交付 | `references/evidence-and-handoff.md` |

## 使用方式

将本仓库放到 agent 的 skills 目录，例如：

```bash
git clone https://github.com/wrtx-dev/jlceda-pro-hardware-collab.git \
  ~/.agents/skills/jlceda-pro-hardware-collab
```

开始 PCB 任务时，agent 应先读取 `SKILL.md`，再按阶段读取对应参考文件。任何强制闸门未满足（用户必问未回答、官方技能/CLI 不可用、DRC/独立几何不通过、行业检查记录缺失、嵌件/压紧不匹配等）都必须停止并向用户确认。

STL 校验与提交前内部 DFM 自审可独立使用：

```bash
python3 scripts/check_stl.py your.stl --expect-size 88,88,10.1
python3 scripts/audit_stl_dfm.py your.stl --min-wall 1.0 --samples 700 --expect-size 88,88,10.1
```

## 要求与限制

- 需要可写的本地仓库与命令行环境；EDA 任务需安装并可使用嘉立创EDA专业版及其官方 CLI，先加载可用的 `easyeda-cli` 技能。
- 默认离线，不代用户真实下单/付款、不读取未声明凭据。
- 本技能固化流程与检查要求，不替代厂商 DFM 系统、实物打样、装配公差和手感验证；交付时必须列出未验证项。
- 参考规范以项目 `AGENTS.md`、器件手册、当前厂商页面和实时工具输出为准；发生冲突时停下确认。

## 许可

本项目采用 [MIT License](LICENSE) 开源。
