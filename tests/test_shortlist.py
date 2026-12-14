"""Behavior tests for local metadata filtering; all records are synthetic."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "eastloom-find-skills"
SCRIPT = SKILL / "scripts" / "shortlist.py"
sys.path.insert(0, str(SCRIPT.parent))
from shortlist import FormatError, evaluate, render_markdown  # noqa: E402


def request(**changes):
    data = {
        "schema_version": 1,
        "task": "找能离线使用的免费技能",
        "required_capabilities": ["skill-discovery"],
        "offline_required": True,
        "free_required": True,
        "as_of": "2026-12-14",
        "max_age_days": 30,
        "installed_ids": [],
    }
    return data | changes


def metric(count=10, **changes):
    data = {
        "registry": "synthetic-registry",
        "kind": "installs",
        "scope": "skill",
        "count": count,
        "observed_on": "2026-12-14",
        "source_url": "https://example.com/synthetic/metric",
    }
    return data | changes


def candidate(repo="synthetic/alpha", **changes):
    data = {
        "name": "合成示例技能",
        "description": "只为测试提供的虚构元数据。",
        "repo": repo,
        "path": "skills/demo",
        "capabilities": ["skill-discovery"],
        "license": "MIT",
        "license_verified": True,
        "source_reviewed": True,
        "offline": True,
        "cost": "free",
        "checked_on": "2026-12-14",
        "metrics": [metric()],
    }
    return data | changes


def catalog(*candidates, **changes):
    return {"schema_version": 1, "data_kind": "synthetic", "candidates": list(candidates)} | changes


def ids(items):
    return [item["id"] for item in items]


class EvaluationBehavior(unittest.TestCase):
    def test_verified_metadata_shortlist_still_has_pending_review(self):
        result = evaluate(request(), catalog(candidate()))
        self.assertEqual(ids(result["shortlist"]), ["synthetic/alpha:skills/demo"])
        self.assertEqual(result["review"], "pending")
        self.assertFalse(result["installation_performed"])
        self.assertFalse(result["network_used"])
        self.assertEqual(result["data_kind"], "synthetic")
        self.assertEqual(result["as_of"], "2026-12-14")

    def test_installed_candidate_is_reused_even_with_fewer_installs(self):
        result = evaluate(
            request(installed_ids=["SYNTHETIC/ALPHA:skills/demo"]),
            catalog(candidate(metrics=[metric(1)]), candidate("synthetic/beta", metrics=[metric(500000)])),
        )
        self.assertEqual(ids(result["reuse"]), ["synthetic/alpha:skills/demo"])
        self.assertEqual(ids(result["shortlist"]), ["synthetic/beta:skills/demo"])

    def test_popularity_does_not_change_stable_candidate_order(self):
        older = candidate("synthetic/a", checked_on="2026-12-13", metrics=[metric(999999)])
        fresh_b = candidate("synthetic/b", metrics=[metric(2)])
        fresh_a = candidate("synthetic/aa", metrics=[metric(1)])
        result = evaluate(request(), catalog(older, fresh_b, fresh_a))
        self.assertEqual(ids(result["shortlist"]), [
            "synthetic/aa:skills/demo", "synthetic/b:skills/demo", "synthetic/a:skills/demo"])
        fresh_a["metrics"][0]["count"] = 10000000
        again = evaluate(request(), catalog(fresh_b, fresh_a, older))
        self.assertEqual(ids(again["shortlist"]), ids(result["shortlist"]))

    def test_hard_offline_and_cost_contradictions_are_excluded(self):
        result = evaluate(request(), catalog(candidate(offline=False), candidate("synthetic/paid", cost="paid")))
        self.assertEqual(ids(result["excluded"]), ["synthetic/alpha:skills/demo", "synthetic/paid:skills/demo"])
        self.assertIn("offline_required", result["excluded"][0]["reasons"])
        self.assertIn("free_required", result["excluded"][1]["reasons"])

    def test_unknown_offline_or_cost_is_not_assumed_free_or_offline(self):
        result = evaluate(request(), catalog(candidate(offline=None), candidate("synthetic/unknown", cost="unknown")))
        self.assertEqual(len(result["needs_review"]), 2)
        self.assertFalse(result["shortlist"])
        self.assertIn("offline_unknown", result["needs_review"][0]["reasons"])
        self.assertIn("cost_unknown", result["needs_review"][1]["reasons"])

    def test_optional_offline_and_free_constraints_do_not_exclude_online_paid_metadata(self):
        result = evaluate(request(offline_required=False, free_required=False), catalog(candidate(offline=False, cost="paid")))
        self.assertEqual(len(result["shortlist"]), 1)

    def test_absent_popularity_remains_unknown_instead_of_zero(self):
        result = evaluate(request(), catalog(candidate(metrics=[])))
        self.assertEqual(len(result["shortlist"]), 1)
        self.assertEqual(result["shortlist"][0]["metrics"], [])
        text = render_markdown(result)
        self.assertIn("未取得统计", text)
        self.assertNotIn("0次安装", text)

    def test_unverified_or_unknown_license_needs_review(self):
        result = evaluate(request(), catalog(candidate(license=None), candidate("synthetic/unknown", license="unknown"),
                                            candidate("synthetic/unverified", license_verified=False)))
        self.assertEqual(len(result["needs_review"]), 3)
        self.assertFalse(result["shortlist"])
        self.assertIn("license_unknown", result["needs_review"][0]["reasons"])

    def test_source_not_reviewed_and_missing_evidence_date_need_review(self):
        result = evaluate(request(), catalog(candidate(source_reviewed=False), candidate("synthetic/undated", checked_on=None)))
        self.assertEqual(len(result["needs_review"]), 2)
        self.assertIn("source_not_reviewed", result["needs_review"][0]["reasons"])
        self.assertIn("checked_on_missing", result["needs_review"][1]["reasons"])

    def test_metadata_age_boundary_is_inclusive(self):
        result = evaluate(request(), catalog(candidate(checked_on="2026-11-14"), candidate("synthetic/old", checked_on="2026-11-13")))
        self.assertEqual(ids(result["shortlist"]), ["synthetic/alpha:skills/demo"])
        self.assertEqual(ids(result["needs_review"]), ["synthetic/old:skills/demo"])
        self.assertIn("evidence_stale", result["needs_review"][0]["reasons"])

    def test_missing_required_capability_is_not_a_match(self):
        result = evaluate(request(), catalog(candidate(capabilities=["video-generation"])))
        self.assertEqual(len(result["excluded"]), 1)
        self.assertIn("capability_mismatch", result["excluded"][0]["reasons"])

    def test_same_source_duplicates_merge_provenance_without_adding_counts(self):
        a = candidate(repo="Synthetic/Alpha", checked_on="2026-12-13", metrics=[metric(100)])
        b = candidate(metrics=[metric(200, registry="another-registry", kind="downloads", scope="repository")])
        result = evaluate(request(), catalog(a, b, copy.deepcopy(b)))
        self.assertEqual(len(result["shortlist"]), 1)
        merged = result["shortlist"][0]
        self.assertEqual(merged["checked_on"], "2026-12-14")
        self.assertEqual(merged["evidence_dates"], ["2026-12-13", "2026-12-14"])
        self.assertEqual(sorted(m["count"] for m in merged["metrics"]), [100, 200])
        self.assertEqual({m["kind"] for m in merged["metrics"]}, {"installs", "downloads"})
        self.assertEqual({m["scope"] for m in merged["metrics"]}, {"skill", "repository"})
        self.assertEqual(result["duplicates_merged"], 2)

    def test_conflicting_same_source_claims_are_not_silently_resolved(self):
        result = evaluate(request(), catalog(candidate(offline=True), candidate(offline=False)))
        self.assertFalse(result["shortlist"])
        self.assertFalse(result["excluded"])
        self.assertEqual(len(result["needs_review"]), 1)
        item = result["needs_review"][0]
        self.assertIn("duplicate_conflict", item["reasons"])
        self.assertEqual(len(item["variants"]), 2)
        self.assertEqual({v["offline"] for v in item["variants"]}, {True, False})

    def test_same_name_in_different_repositories_is_not_deduplicated(self):
        result = evaluate(request(), catalog(candidate(), candidate("synthetic/beta")))
        self.assertEqual(len(result["shortlist"]), 2)

    def test_input_objects_are_not_modified(self):
        req, cat = request(), catalog(candidate(), candidate(metrics=[metric(20)]))
        before = copy.deepcopy((req, cat))
        evaluate(req, cat)
        self.assertEqual((req, cat), before)


class InputValidation(unittest.TestCase):
    def test_boolean_float_and_negative_metric_counts_are_rejected(self):
        for value in [True, 2.5, -1]:
            with self.subTest(value=value), self.assertRaises(FormatError):
                evaluate(request(), catalog(candidate(metrics=[metric(value)])))

    def test_invalid_compact_or_future_dates_are_rejected(self):
        bad = [request(as_of="20261214"), request(as_of="2026-02-30")]
        for req in bad:
            with self.subTest(req=req), self.assertRaises(FormatError):
                evaluate(req, catalog(candidate()))
        for item in [candidate(checked_on="2026-12-15"), candidate(metrics=[metric(observed_on="2026-12-15")])]:
            with self.subTest(item=item), self.assertRaises(FormatError):
                evaluate(request(), catalog(item))

    def test_absolute_parent_and_backslash_source_paths_are_rejected(self):
        for path in ["/skills/demo", "skills/../private", "..", "skills\\demo"]:
            with self.subTest(path=path), self.assertRaises(FormatError):
                evaluate(request(), catalog(candidate(path=path)))

    def test_request_schema_and_duplicate_capability_tags_are_rejected(self):
        for req in [request(schema_version=True), request(required_capabilities=[]),
                    request(required_capabilities=["skill-discovery", "skill-discovery"]),
                    request(max_age_days=True), request(offline_required="yes")]:
            with self.subTest(req=req), self.assertRaises(FormatError):
                evaluate(req, catalog(candidate()))

    def test_bad_metric_source_or_scope_is_rejected(self):
        for m in [metric(source_url="http://example.com"), metric(source_url="https://user:secret@example.com/x"),
                  metric(scope="users"), metric(kind="likes")]:
            with self.subTest(metric=m), self.assertRaises(FormatError):
                evaluate(request(), catalog(candidate(metrics=[m])))

    def test_wrong_enum_types_raise_documented_format_error(self):
        samples = [catalog(candidate(), data_kind=[]), catalog(candidate(cost=[])),
                   catalog(candidate(metrics=[metric(kind=[])])),
                   catalog(candidate(metrics=[metric(source_url="https://[broken")]))]
        for value in samples:
            with self.subTest(catalog=value):
                caught = None
                try:
                    evaluate(request(), value)
                except Exception as error:
                    caught = error
                self.assertIsInstance(caught, FormatError)

    def test_metric_url_control_characters_and_invalid_ports_are_rejected(self):
        for url in ["https://example.com/line\nbreak", "https://example.com:bad-port/x"]:
            with self.subTest(url=url), self.assertRaises(FormatError):
                evaluate(request(), catalog(candidate(metrics=[metric(source_url=url)])))


class MarkdownBehavior(unittest.TestCase):
    def test_untrusted_html_backticks_and_linebreaks_are_rendered_as_text(self):
        item = candidate(name="<img src=x onerror=alert(1)> | `oops`\nnext", description="[install](javascript:bad)")
        text = render_markdown(evaluate(request(), catalog(item)))
        self.assertNotIn("<img", text)
        self.assertIn("&lt;img", text)
        self.assertIn("\\|", text)
        self.assertIn("\\`oops\\`", text)
        self.assertNotIn("[install](javascript:bad)", text)
        self.assertIn("synthetic", text)
        self.assertIn("pending", text)


class CliBehavior(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.req = self.directory / "request.json"
        self.cat = self.directory / "catalog.json"
        self.req.write_text(json.dumps(request()), encoding="utf-8")
        self.cat.write_text(json.dumps(catalog(candidate())), encoding="utf-8")

    def run_cli(self, *extra, script=SCRIPT):
        return subprocess.run([sys.executable, str(script), "--request", str(self.req),
                               "--catalog", str(self.cat), *map(str, extra)],
                              cwd=self.directory, capture_output=True, text=True)

    def test_success_exit_zero_and_repeated_fixed_outputs_match(self):
        json_out, md_out = self.directory / "out/shortlist.json", self.directory / "out/shortlist.md"
        first = self.run_cli("--json-output", json_out, "--markdown-output", md_out)
        self.assertEqual(first.returncode, 0, first.stderr)
        payload = json.loads(json_out.read_text())
        self.assertEqual(payload["shortlist"][0]["id"], "synthetic/alpha:skills/demo")
        saved = (json_out.read_bytes(), md_out.read_bytes())
        second = self.run_cli("--json-output", json_out, "--markdown-output", md_out)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(saved, (json_out.read_bytes(), md_out.read_bytes()))

    def test_no_ready_candidate_exits_two_and_keeps_unknown_separate(self):
        self.cat.write_text(json.dumps(catalog(candidate(offline=None))), encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(len(data["needs_review"]), 1)
        self.assertFalse(data["shortlist"])

    def test_empty_successful_catalog_is_no_match_not_input_error(self):
        self.cat.write_text(json.dumps(catalog()), encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["unique_candidates"], 0)

    def test_invalid_json_exits_one_without_overwriting_reports(self):
        out = self.directory / "existing.json"
        out.write_text("keep me", encoding="utf-8")
        self.cat.write_text("{not json", encoding="utf-8")
        result = self.run_cli("--json-output", out)
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.strip())
        self.assertEqual(out.read_text(), "keep me")

    def test_duplicate_json_keys_are_not_silently_overwritten(self):
        self.req.write_text('{"schema_version": 1, "schema_version": 2}', encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.strip())

    def test_read_failure_exits_one_not_no_match(self):
        self.cat.unlink()
        result = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.strip())

    def test_output_cannot_overwrite_input_or_share_destinations(self):
        original = self.req.read_bytes()
        collision = self.run_cli("--json-output", self.req)
        self.assertEqual(collision.returncode, 1)
        self.assertEqual(self.req.read_bytes(), original)
        out = self.directory / "same.json"
        shared = self.run_cli("--json-output", out, "--markdown-output", out)
        self.assertEqual(shared.returncode, 1)
        self.assertFalse(out.exists())

    def test_output_alias_cannot_overwrite_input(self):
        alias = self.directory / "alias.json"
        alias.symlink_to(self.req)
        original = self.req.read_bytes()
        result = self.run_cli("--json-output", alias)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.req.read_bytes(), original)

    def test_write_failure_is_reported_as_input_output_error(self):
        parent = self.directory / "not-a-directory"
        parent.write_text("block", encoding="utf-8")
        result = self.run_cli("--json-output", parent / "report.json")
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.strip())

    def test_candidate_text_is_not_executed(self):
        sentinel = self.directory / "not-created"
        payload = candidate(name=f"$(touch {sentinel})")
        self.cat.write_text(json.dumps(catalog(payload)), encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(sentinel.exists())
        self.assertEqual(json.loads(result.stdout)["shortlist"][0]["name"], payload["name"])

    def test_skill_directory_alone_runs_without_repository_code(self):
        copied = self.directory / "installed-skill"
        shutil.copytree(SKILL, copied, ignore=shutil.ignore_patterns("__pycache__"))
        result = self.run_cli(script=copied / "scripts" / "shortlist.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["shortlist"][0]["id"], "synthetic/alpha:skills/demo")


if __name__ == "__main__":
    unittest.main()
