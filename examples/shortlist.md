# Skill候选核对清单

数据类型：合成示例数据（synthetic）
判断日期：2026-12-14
任务：为中文企业官网挑选可离线使用、无需付费API的SEO检查Skill

状态：review=pending。source_reviewed、license_verified是输入声明；脚本没有代做代码或许可审计。
此脚本不联网、不执行候选、不安装；安装量、下载量和仓库星数各自保留，不求和、不作为适配或安全评分。

## 优先评估已有技能（1）

### 已装本地检查示例
- 身份：synthetic/local-audit:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-12-14；原始日期：2026-12-13, 2026-12-14
- 原因：本次元数据条件未发现阻断项，仍待人工复核
- 独立统计：synthetic-installs / installs / skill：1200；统计日2026-12-13；来源https://example.com/synthetic/local-audit-installs
- 独立统计：synthetic-downloads / downloads / repository：3000；统计日2026-12-14；来源https://example.com/synthetic/local-audit-downloads

## 可继续比较的候选（1）

### 无热度统计的检查示例
- 身份：synthetic/document-tools:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：本次元数据条件未发现阻断项，仍待人工复核
- 热度：未取得统计（unknown），不能据此判断人气。

## 需要补证据或人工核对（4）

### 同一来源矛盾声明示例
- 身份：synthetic/conflicting:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：duplicate\_conflict
- 热度：未取得统计（unknown），不能据此判断人气。
- 同一身份存在2条核心声明记录；矛盾项保存在JSON的variants中，未自动选择。

### 许可待核示例
- 身份：synthetic/license-unknown:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：unknown；许可核对声明：false
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：license\_unknown, license\_not\_verified
- 热度：未取得统计（unknown），不能据此判断人气。

### 运行条件待核示例
- 身份：synthetic/runtime-unknown:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：unknown；费用声明：unknown
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：offline\_unknown, cost\_unknown
- 热度：未取得统计（unknown），不能据此判断人气。

### 元数据核对过期示例
- 身份：synthetic/stale-evidence:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-11-01；原始日期：2026-11-01
- 原因：evidence\_stale
- 热度：未取得统计（unknown），不能据此判断人气。

## 本次条件不符（2）

### 依赖付费API的检查示例
- 身份：synthetic/paid-cloud:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：seo-audit
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：false；费用声明：paid
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：offline\_required, free\_required
- 热度：未取得统计（unknown），不能据此判断人气。

### 能力不匹配的高热度示例
- 身份：synthetic/unrelated-video:skills/site-check
- 描述：独立合成的教学元数据，不指向实际技能或真实安装统计。
- 能力标签：video-generation
- 许可输入：MIT；许可核对声明：true
- 源码已读声明：true；离线声明：true；费用声明：free
- 元数据核对日期：2026-12-14；原始日期：2026-12-14
- 原因：capability\_mismatch
- 独立统计：synthetic-installs / installs / skill：900000；统计日2026-12-14；来源https://example.com/synthetic/unrelated-video
