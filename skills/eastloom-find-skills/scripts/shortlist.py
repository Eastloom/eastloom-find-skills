"""Offline Skill metadata helper, version 0.1.0.

Maintained by 东织AI（Eastloommind，广州东织彤雅网络科技有限责任公司）.
Review flags are supplied metadata, not an automatic source or license audit.
"""
# SPDX-License-Identifier: MIT

import argparse
from datetime import date
import html
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from urllib.parse import urlsplit


class FormatError(ValueError):
    """The supplied metadata does not satisfy the documented contract."""


def evaluate(request, catalog):
    """Filter caller-supplied metadata without fetching or executing candidates."""
    req = _request(request)
    source = _object(catalog, "catalog")
    _version(source, "catalog")
    if not isinstance(source.get("data_kind"), str) or source["data_kind"] not in {"synthetic", "collected"}:
        raise FormatError("catalog.data_kind must be synthetic or collected")
    raw = _list(source.get("candidates"), "catalog.candidates")
    groups = {}
    for index, value in enumerate(raw):
        item = _candidate(value, req["as_of"], f"candidates[{index}]")
        groups.setdefault(item["id"], []).append(item)

    report = {
        "schema_version": 1,
        "data_kind": source["data_kind"],
        "task": req["task"],
        "as_of": req["as_of"],
        "required_capabilities": req["required_capabilities"],
        "constraints": {key: req[key] for key in ("offline_required", "free_required", "max_age_days")},
        "installed_ids": req["installed_ids"],
        "review": "pending",
        "installation_performed": False,
        "network_used": False,
        "duplicates_merged": len(raw) - len(groups),
        "reuse": [], "shortlist": [], "needs_review": [], "excluded": [],
    }
    for identity in sorted(groups):
        variants = groups[identity]
        item = _merge(variants)
        fingerprints = {_fingerprint(value) for value in variants}
        if len(fingerprints) > 1:
            item["variants"] = variants
            category, reasons = "needs_review", ["duplicate_conflict"]
        else:
            category, reasons = _classify(item, req)
        item["reasons"] = reasons
        report[category].append(item)
    for category in ("reuse", "shortlist", "needs_review", "excluded"):
        report[category].sort(key=_order)
    report["summary"] = {
        "input_records": len(raw), "unique_candidates": len(groups),
        **{key: len(report[key]) for key in ("reuse", "shortlist", "needs_review", "excluded")},
    }
    return report


def _object(value, field):
    if not isinstance(value, dict):
        raise FormatError(f"{field} must be an object")
    return value


def _list(value, field):
    if not isinstance(value, list):
        raise FormatError(f"{field} must be a list")
    return value


def _string(value, field, allow_empty=False):
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise FormatError(f"{field} must be a {'possibly empty ' if allow_empty else 'nonempty '}string")
    return value


def _boolean(value, field):
    if type(value) is not bool:
        raise FormatError(f"{field} must be a boolean")
    return value


def _integer(value, field):
    if type(value) is not int or value < 0:
        raise FormatError(f"{field} must be a nonnegative integer, not a boolean")
    return value


def _version(value, field):
    if type(value.get("schema_version")) is not int or value["schema_version"] != 1:
        raise FormatError(f"{field}.schema_version must be integer 1")


def _day(value, field):
    _string(value, field)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise FormatError(f"{field} must use exact YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise FormatError(f"{field} is not a real calendar date") from error
    return parsed


def _tags(value, field, require_nonempty=False, require_unique=False):
    values = _list(value, field)
    for item in values:
        _string(item, field)
    if require_nonempty and not values:
        raise FormatError(f"{field} must not be empty")
    if require_unique and len(set(values)) != len(values):
        raise FormatError(f"{field} must contain unique tags")
    return sorted(set(values))


def _repo(value, field):
    _string(value, field)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", value):
        raise FormatError(f"{field} must be owner/repository, not a URL")
    return value.lower()


def _path(value, field):
    _string(value, field)
    if value != value.strip() or value.startswith("/") or "\\" in value or ".." in value.split("/"):
        raise FormatError(f"{field} must be a relative POSIX directory without parent traversal")
    normalized = str(PurePosixPath(value))
    if normalized == ".":
        raise FormatError(f"{field} must name a skill directory")
    return normalized


def _identity(value, field):
    _string(value, field)
    if ":" not in value:
        raise FormatError(f"{field} must use owner/repository:skill/directory")
    repo, path = value.split(":", 1)
    return _repo(repo, field) + ":" + _path(path, field)


def _request(value):
    source = _object(value, "request")
    _version(source, "request")
    task = _string(source.get("task"), "request.task")
    as_of = source.get("as_of")
    _day(as_of, "request.as_of")
    installed = _list(source.get("installed_ids", []), "request.installed_ids")
    return {
        "task": task, "as_of": as_of,
        "required_capabilities": _tags(source.get("required_capabilities"), "request.required_capabilities", True, True),
        "offline_required": _boolean(source.get("offline_required"), "request.offline_required"),
        "free_required": _boolean(source.get("free_required"), "request.free_required"),
        "max_age_days": _integer(source.get("max_age_days"), "request.max_age_days"),
        "installed_ids": sorted({_identity(item, "request.installed_ids") for item in installed}),
    }


def _metric(value, as_of, field):
    source = _object(value, field)
    result = {"registry": _string(source.get("registry"), field + ".registry")}
    for key, choices in (("kind", {"installs", "downloads", "stars"}), ("scope", {"skill", "repository"})):
        if not isinstance(source.get(key), str) or source[key] not in choices:
            raise FormatError(f"{field}.{key} must be one of {sorted(choices)}")
        result[key] = source[key]
    result["count"] = _integer(source.get("count"), field + ".count")
    observed = source.get("observed_on")
    if _day(observed, field + ".observed_on") > _day(as_of, "request.as_of"):
        raise FormatError(f"{field}.observed_on is later than as_of")
    result["observed_on"] = observed
    url = _string(source.get("source_url"), field + ".source_url")
    if any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in url):
        raise FormatError(f"{field}.source_url must not contain whitespace or control characters")
    try:
        parsed = urlsplit(url)
        parsed.port  # Validate a supplied port without contacting the source.
    except ValueError as error:
        raise FormatError(f"{field}.source_url is not a valid URL") from error
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise FormatError(f"{field}.source_url must be an HTTPS URL without embedded credentials")
    result["source_url"] = url
    return result


def _candidate(value, as_of, field):
    source = _object(value, field)
    repo = _repo(source.get("repo"), field + ".repo")
    path = _path(source.get("path"), field + ".path")
    license_name = source.get("license")
    if license_name is not None:
        _string(license_name, field + ".license", allow_empty=True)
    offline = source.get("offline")
    if offline is not None:
        _boolean(offline, field + ".offline")
    if not isinstance(source.get("cost"), str) or source["cost"] not in {"free", "paid", "unknown"}:
        raise FormatError(f"{field}.cost must be free, paid or unknown")
    checked = source.get("checked_on")
    if checked is not None and _day(checked, field + ".checked_on") > _day(as_of, "request.as_of"):
        raise FormatError(f"{field}.checked_on is later than as_of")
    metrics = _list(source.get("metrics"), field + ".metrics")
    return {
        "id": repo + ":" + path,
        "name": _string(source.get("name"), field + ".name"),
        "description": _string(source.get("description"), field + ".description", allow_empty=True),
        "repo": repo, "path": path,
        "capabilities": _tags(source.get("capabilities"), field + ".capabilities"),
        "license": license_name,
        "license_verified": _boolean(source.get("license_verified"), field + ".license_verified"),
        "source_reviewed": _boolean(source.get("source_reviewed"), field + ".source_reviewed"),
        "offline": offline, "cost": source["cost"], "checked_on": checked,
        "metrics": [_metric(item, as_of, f"{field}.metrics[{index}]") for index, item in enumerate(metrics)],
    }


def _fingerprint(item):
    keys = ("capabilities", "license", "license_verified", "source_reviewed", "offline", "cost")
    return json.dumps({key: item[key] for key in keys}, sort_keys=True, ensure_ascii=False)


def _merge(variants):
    dates = sorted({item["checked_on"] for item in variants if item["checked_on"] is not None})
    result = dict(variants[0])
    result["checked_on"] = dates[-1] if dates else None
    result["evidence_dates"] = dates
    result["variant_count"] = len(variants)
    metrics = {}
    for item in variants:
        for value in item["metrics"]:
            key = json.dumps(value, sort_keys=True, ensure_ascii=False)
            metrics[key] = value
    result["metrics"] = [metrics[key] for key in sorted(metrics)]
    return result


def _classify(item, req):
    excluded = []
    if not set(req["required_capabilities"]).issubset(item["capabilities"]):
        excluded.append("capability_mismatch")
    if req["offline_required"] and item["offline"] is False:
        excluded.append("offline_required")
    if req["free_required"] and item["cost"] == "paid":
        excluded.append("free_required")
    if excluded:
        return "excluded", excluded
    review = []
    if item["license"] is None or item["license"].strip().casefold() in {"", "unknown"}:
        review.append("license_unknown")
    if not item["license_verified"]:
        review.append("license_not_verified")
    if not item["source_reviewed"]:
        review.append("source_not_reviewed")
    if req["offline_required"] and item["offline"] is None:
        review.append("offline_unknown")
    if req["free_required"] and item["cost"] == "unknown":
        review.append("cost_unknown")
    if item["checked_on"] is None:
        review.append("checked_on_missing")
    elif (_day(req["as_of"], "as_of") - _day(item["checked_on"], "checked_on")).days > req["max_age_days"]:
        review.append("evidence_stale")
    if review:
        return "needs_review", review
    return ("reuse" if item["id"] in req["installed_ids"] else "shortlist"), []


def _order(item):
    ordinal = _day(item["checked_on"], "checked_on").toordinal() if item["checked_on"] else 0
    return -ordinal, item["id"]


def _md_text(value):
    text = " ".join(str(value).split())
    text = html.escape(text, quote=False)
    return re.sub(r"([\\`*_{}\[\]()!|])", r"\\\1", text)


def render_markdown(report):
    """Render the report as text; metadata does not become executable markup."""
    label = "合成示例数据" if report["data_kind"] == "synthetic" else "调用方采集的元数据"
    lines = ["# Skill候选核对清单", "", f"数据类型：{label}（{report['data_kind']}）",
             f"判断日期：{report['as_of']}", f"任务：{_md_text(report['task'])}", "",
             "状态：review=pending。source_reviewed、license_verified是输入声明；脚本没有代做代码或许可审计。",
             "此脚本不联网、不执行候选、不安装；安装量、下载量和仓库星数各自保留，不求和、不作为适配或安全评分。", ""]
    for category, title in (("reuse", "优先评估已有技能"), ("shortlist", "可继续比较的候选"),
                            ("needs_review", "需要补证据或人工核对"), ("excluded", "本次条件不符")):
        lines.extend([f"## {title}（{len(report[category])}）", ""])
        if not report[category]:
            lines.extend(["无。", ""])
        for item in report[category]:
            offline = "unknown" if item["offline"] is None else str(item["offline"]).lower()
            lines.extend([f"### {_md_text(item['name'])}", f"- 身份：{_md_text(item['id'])}",
                          f"- 描述：{_md_text(item['description'])}",
                          f"- 能力标签：{_md_text(', '.join(item['capabilities']))}",
                          f"- 许可输入：{_md_text(item['license'] or 'unknown')}；许可核对声明：{str(item['license_verified']).lower()}",
                          f"- 源码已读声明：{str(item['source_reviewed']).lower()}；离线声明：{offline}；费用声明：{_md_text(item['cost'])}",
                          f"- 元数据核对日期：{item['checked_on'] or 'unknown'}；原始日期：{_md_text(', '.join(item['evidence_dates']) or 'unknown')}",
                          f"- 原因：{_md_text(', '.join(item['reasons']) or '本次元数据条件未发现阻断项，仍待人工复核')}"])
            if item["metrics"]:
                for value in item["metrics"]:
                    lines.append(f"- 独立统计：{_md_text(value['registry'])} / {value['kind']} / {value['scope']}：{value['count']}；"
                                 f"统计日{value['observed_on']}；来源{_md_text(value['source_url'])}")
            else:
                lines.append("- 热度：未取得统计（unknown），不能据此判断人气。")
            if "variants" in item:
                lines.append(f"- 同一身份存在{len(item['variants'])}条核心声明记录；矛盾项保存在JSON的variants中，未自动选择。")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise FormatError(message)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FormatError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_object)


def _same_path(left, right):
    if left.resolve() == right.resolve():
        return True
    return left.exists() and right.exists() and os.path.samefile(left, right)


def _write_reports(destinations, inputs):
    for path, _ in destinations:
        if any(_same_path(path, source) for source in inputs):
            raise FormatError("an output destination cannot overwrite an input file")
        if path.is_dir():
            raise FormatError("an output destination must be a file, not a directory")
    if len(destinations) == 2 and _same_path(destinations[0][0], destinations[1][0]):
        raise FormatError("JSON and Markdown destinations must differ")
    staged = []
    try:
        for path, content in destinations:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent,
                                             prefix=".shortlist-", delete=False) as stream:
                temporary = Path(stream.name)
                staged.append((temporary, path))
                stream.write(content)
        for temporary, path in staged:
            temporary.replace(path)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = _Parser(description="Filter local Skill metadata; never fetch, execute or install candidates.")
    parser.add_argument("--request", required=True, help="request JSON file")
    parser.add_argument("--catalog", required=True, help="candidate catalog JSON file")
    parser.add_argument("--json-output", help="optional JSON report path")
    parser.add_argument("--markdown-output", help="optional Markdown report path")
    try:
        args = parser.parse_args(argv)
        result = evaluate(_load(args.request), _load(args.catalog))
        text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        destinations = []
        if args.json_output:
            destinations.append((Path(args.json_output), text))
        if args.markdown_output:
            destinations.append((Path(args.markdown_output), render_markdown(result)))
        _write_reports(destinations, [Path(args.request), Path(args.catalog)])
        if not destinations:
            print(text, end="")
        return 0 if result["reuse"] or result["shortlist"] else 2
    except (FormatError, OSError, UnicodeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
