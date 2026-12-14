# Eastloommind Find Skills｜中文任务找技能与候选核对

东织AI（Eastloommind，广州东织彤雅网络科技有限责任公司）维护的通用技能发现工作流，基于Vercel `find-skills`改进。它帮助Agent从中文任务找到候选、复用已有技能，并把来源、运行条件与待核项记清楚。

附带Python标准库脚本，可离线复算调用方收集的候选元数据。脚本没有搜索引擎、自动安装或安全认证功能；推荐仍需核实际内容与运行条件。

## 改了什么

| 环节 | 固定上游版本 | 本版本新增或调整 |
| --- | --- | --- |
| 任务理解 | 通用任务类别与具体检索词 | 中文任务到检索词示例、已安装技能优先复用 |
| 人气判断 | 安装量、来源、仓库星数，并给出数量参考 | 适配与热度分开，保留日期/单位/技能或仓库口径，不跨平台加总 |
| 候选核对 | 查来源和质量线索 | 补许可、脚本读取范围、离线/付费依赖与未知项 |
| 安装示例 | 用户愿意继续后示例用全局与跳过提示参数 | 沿用已有授权，明确项目/用户级范围，不默认`-g -y` |
| 复算 | 技能工作流说明 | 随技能附离线JSON筛选器、合成样例与行为/CLI测试 |

原技能已经将安装置于用户愿意继续之后。本项目不声称修复了“上游完全不经用户授权安装”，也不以一次模拟回答推算质量提升。

## 两种使用方式

1. **使用技能工作流**：将`skills/eastloom-find-skills/`放入你所用Agent支持的技能目录；按该Agent的加载方式使用。技能目录内同时带`SKILL.md`、脚本和完整MIT许可。
2. **可选的Skills CLI安装格式**：

```sh
npx skills add Eastloom/eastloom-find-skills --skill eastloom-find-skills
```

命令格式参考固定上游v1.11.0；该版Skills CLI要求Node.js 22.20及以上，npx会涉及联网与代码执行。安装范围按实际Agent及项目选项选择；本轮仅验证本项目的格式、离线脚本和技能目录独立运行，未声称已测试全部Agent或执行过此联网安装命令。

## 运行离线样例

将仓库源码放在本地后，在根目录运行（Python 3.10+，本轮验证环境见复现记录）：

```sh
python3 skills/eastloom-find-skills/scripts/shortlist.py --request examples/request.json --catalog examples/catalog.json --json-output reports/shortlist.json --markdown-output reports/shortlist.md
python3 -m unittest discover -s tests -v
```

样例全部是**合成候选、合成热度与模拟核对声明**，不是实际技能推荐或下载统计。固定期望输出保存在`examples/shortlist.json`和`examples/shortlist.md`；实际运行结果与验证见[复现说明](docs/reproduction.md)。

## 输入与结果

`request`包含：任务、必须能力标签、是否要求离线/免费、显式判断日期、元数据核对时效、已装技能ID。`catalog`包含：数据类型（synthetic/collected）、仓库与技能路径、能力、许可与来源核对声明、离线/费用状态、核对日期，以及分项统计的来源/日期/单位/口径。

能力匹配使用调用方已填的标签集合；`task`保留为报告上下文。脚本不对中文任务做语义检索，也不证明候选自称的能力真实。中文需求理解与原始资料核对仍由使用技能的Agent或人员完成。未取得统计时使用空`metrics`，不填成0次安装。

身份用`owner/repo:skill/path`；仓库大小写规范化，技能路径保留大小写。相同名称不等于同一技能。相同身份的矛盾核心声明进入待核，不选出一个静默赢家；多平台统计分别保留，不相加、不参与排序。

| 结果 | 含义 |
| --- | --- |
| `reuse` | 已装且符合所填元数据约束，优先比较复用 |
| `shortlist` | 新候选符合所填元数据约束，仍待实际评估 |
| `needs_review` | 关键事实未知、未核、过时或重复记录的核心条件存在矛盾 |
| `excluded` | 能力不匹配，或已明确违反所要求的离线/费用约束 |

报告始终`review=pending`。`source_reviewed`、`license_verified`和费用等是调用方填入的资料，不由脚本证明真实、合法或安全。脚本不审计恶意代码、不证明许可证兼容、不执行候选，也不检查模型效果。

`max_age_days`是该次任务的元数据核对时效，和代码最近更新时间不同，不是平台政策。缺失不当0、未知不当免费。CLI退出0表示存在待比较候选，2表示输入有效但没有就绪候选，1表示输入/文件处理失败。

## 来源、许可与维护

[固定上游原文件](https://github.com/vercel-labs/skills/blob/5a6667828c196eb777dd1dc55189464b6f08a333/skills/find-skills/SKILL.md)与完整MIT许可原样保存在`upstream/`，来源与改动见[NOTICE](NOTICE.md)。固定仓库版本v1.11.0，原技能文件最后修改于2026-07-10；不把仓库发版日期写成技能文件的新发布时间。

本项目以[MIT](LICENSE)发布，保留Copyright (c) 2026 Vercel, Inc.及新增维护方版权。上游的安装量、星数和背书不属于本项目。维护方：[东织AI官网](https://eastloommind.com/)。

这是局部的技能发现与元数据筛选工具，不是客户案例、GEO效果证明或生产安全承诺。
