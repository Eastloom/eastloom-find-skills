# 本轮复现与边界

执行日期：2026-12-14；环境：macOS，Python 3.12.14。项目要求Python 3.10及以上，本轮没有逐一测试所有Python版本或Agent。数据判断日期由输入固定为2026-12-14，与实际运行日期分别记录。

## 运行

在源码根目录运行：

```sh
python3 skills/eastloom-find-skills/scripts/shortlist.py --request examples/request.json --catalog examples/catalog.json --json-output reports/shortlist.json --markdown-output reports/shortlist.md
python3 -m unittest discover -s tests -v
```

辅助脚本仅依赖Python标准库。它读取本地输入，不联网、不调用模型、不安装或执行候选；运行技能发现工作流所用的Agent和联网工具另按实际环境处理。

## 已实际观察的结果

| 项目 | 本轮结果 |
| --- | --- |
| 合成输入记录 | 10条 |
| 按仓库和技能路径去重后 | 8个身份 |
| `reuse` | 1 |
| `shortlist` | 1 |
| `needs_review` | 4 |
| `excluded` | 2 |
| `duplicates_merged` | 2 |
| 固定样例CLI | 退出0 |
| 两次完整生成 | JSON、Markdown逐字节一致 |
| 标准库unittest | 34项通过 |
| 所有报告的复核状态 | `review=pending` |

公开期望输出为`examples/shortlist.json`及`examples/shortlist.md`，来源与哈希见[验证记录](verification.json)。合成候选、热度数字及核对声明不对应真实技能、榜单或安全审核。辅助脚本不自动验证这些输入声明的真实性。

将整个`skills/eastloom-find-skills`目录复制到临时位置，不带仓库根目录代码，再从其`scripts/shortlist.py`读取外部输入，也已运行通过。技能内[输入格式](../skills/eastloom-find-skills/references/input-format.md)的两个JSON代码块抽取后可直接作为输入，所得`shortlist=1`，仍为待复核。

## 测试覆盖的关键行为

- 已装技能优先复用；扩大安装数不改变排序，缺失热度显示未知而不是0。
- 同名不同仓库不合并；同身份核心条件冲突优先待核；多个统计分开保留而不求和。
- 明确离线/费用不符与未知条件分开；许可及已读声明、缺失或过时核对日期分别处理。
- 合法日期、数量和HTTPS出处格式；布尔值/负数/浮点统计、未来或非法日期、路径回退、网址控制字符/非法端口等错误被拒绝。
- CLI有候选为0；有效输入没有就绪候选为2；解析/格式/读写错误为1，错误不当作无匹配。
- 输出不覆盖输入，JSON与Markdown不共用同一目标，别名路径也检查；不把候选文本作为命令执行，报告中的不可信HTML/Markdown文本作转义。
- 单独复制技能目录运行，不依赖仓库根目录的其他代码。

这些是固定输入与边界用例上的观察，不是恶意代码扫描、许可法律评估、模型测评或生产可用结论。脚本执行成功也不证明任何候选实际可用。

## 上游与本次改动

上游原文及MIT许可按固定提交原样留档，字节和SHA-256一致，见[来源记录](../upstream/SOURCE.json)。原版已有在用户愿意继续之后安装的步骤；本项目保留其授权边界，新增中文任务与证据流程、调整安装范围示例，并实现这个本地筛选器。

原版工作流的三题模拟本身也能避免一些常见误判。本项目不由此编造改善比例或声称修复原版未存在的授权缺陷；新增代码功能以本轮明确用例与结果说明。

开源本工具不授予其他技能、模型、客户资料或第三方内容的再分发权。本工具不证明GEO被引用、获客或客户收益。
