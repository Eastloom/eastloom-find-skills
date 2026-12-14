# 离线筛选器输入格式

这些JSON由使用者收集并核对后提供，不由脚本搜索或证实。下面完全是合成资料，不对应真实仓库、安装量或安全审计。将真实任务的判断日期显式写入`as_of`，不要照搬样例日期当今天。

## request.json

```json
{
  "schema_version": 1,
  "task": "选择适合当前任务的离线免费技能",
  "required_capabilities": ["seo"],
  "offline_required": true,
  "free_required": true,
  "as_of": "2026-12-14",
  "max_age_days": 30,
  "installed_ids": []
}
```

`required_capabilities`是调用方选择的非空标签集合，匹配的是候选标签，不做语义推理。`installed_ids`填写`owner/repo:skill/path`；仓库名规范为小写，路径区分大小写。`max_age_days`是用户选择的元数据核对时效，不是代码更新周期或平台政策。

## catalog.json

```json
{
  "schema_version": 1,
  "data_kind": "synthetic",
  "candidates": [
    {
      "name": "合成SEO候选",
      "description": "只用于格式示范，不是真实技能推荐。",
      "repo": "demo-owner/demo-skills",
      "path": "skills/demo-seo",
      "capabilities": ["seo"],
      "license": "MIT",
      "license_verified": true,
      "source_reviewed": true,
      "offline": true,
      "cost": "free",
      "checked_on": "2026-12-14",
      "metrics": [
        {
          "registry": "synthetic-demo",
          "kind": "installs",
          "scope": "skill",
          "count": 1000,
          "observed_on": "2026-12-14",
          "source_url": "https://example.com/synthetic-metric"
        }
      ]
    }
  ]
}
```

真实收集资料使用`data_kind=collected`。`cost`可为`free`、`paid`、`unknown`；`offline`可为布尔值或null；`checked_on`及`license`可为null，但关键事实缺失会影响分类。已明确不符合当前能力、离线或费用要求时先排除；其余候选的核对声明为false时进入待核，不以非空许可证名称代替实际核对。同身份核心条件冲突时优先待核，不挑一条作排除或推荐依据。

每条metric分别保留来源、`installs/downloads/stars`类型、`skill/repository`范围、非负整数count、观察日和HTTPS出处。不填布尔值、负数、未来日期或把未知值凑成0。未取得热度时用空数组`metrics: []`。

同身份的能力、许可与核对声明、离线或费用等核心条件冲突时进入待核；不同来源、日期或数值的统计分别保留、不相加，也不自动判定统计真伪。仓库与路径只是候选标识，不证明仓库存在或内容已核，名称/说明也可能不真实。需复查的候选版本、原始页面和审查范围应由收集者另存原始依据，脚本不下载或锁定候选源码。

## 运行与含义

```sh
python3 <skill-directory>/scripts/shortlist.py --request request.json --catalog catalog.json --json-output shortlist.json --markdown-output shortlist.md
```

输出`reuse/shortlist/needs_review/excluded`与各自原因，并始终保留`review=pending`。排序不使用热度；已装优先、元数据核对日期和稳定身份用于展示顺序。元数据分类不等于安全审核、许可证兼容结论或安装授权。

退出0是有可比较候选，2是输入有效但没有就绪候选，1是输入/读写失败。错误不能写成0命中。
