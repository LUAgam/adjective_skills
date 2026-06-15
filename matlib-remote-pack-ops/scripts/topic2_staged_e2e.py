#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path


DEFAULT_INTENT = (
    "筛选适合高压全固态锂电池的固态电解质候选"
)


def post_json(api_base: str, path: str, payload: dict, *, accept_sse: bool = False, timeout: int = 60):
    headers = {"Content-Type": "application/json"}
    if accept_sse:
        headers["Accept"] = "text/event-stream"
    body = json.dumps(payload, ensure_ascii=False).encode()
    request = urllib.request.Request(f"{api_base}{path}", data=body, method="POST", headers=headers)
    return urllib.request.urlopen(request, timeout=timeout)


def get_json(url: str) -> dict:
    return json.loads(urllib.request.urlopen(url, timeout=30).read().decode())


def post_answer(api_base: str, path: str, payload: dict) -> None:
    raw = post_json(api_base, path, payload, timeout=30).read().decode()
    print("post", path, raw)


def read_sse_until(resp, stop_kinds: set[str]) -> tuple[str | None, dict | None]:
    run_id = None
    last_event = None
    for raw in resp:
        line = raw.decode("utf-8", errors="ignore").strip()
        if not line or not line.startswith("data:"):
            continue
        event = json.loads(line[5:].strip())
        run_id = event.get("run_id") or run_id
        print("sse", event.get("kind"), run_id or event.get("preflight_id"), json.dumps(event.get("content"), ensure_ascii=False)[:500])
        last_event = event
        if event.get("kind") in stop_kinds:
            break
    return run_id, last_event


def run_preflight(api_base: str, intent: str) -> dict:
    payload = {
        "goal": {
            "intent": intent,
            "optimize": "balanced",
            "preferences": {"energy": 0.4, "stability": 0.4, "safety": 0.2},
            "category": "topic2_battery",
            "constraints": {},
        },
        "mode": "agent",
    }
    resp = post_json(api_base, "/agent/preflight", payload, accept_sse=True, timeout=60)
    preflight_id = None
    latest_stage4 = None
    try:
        for raw in resp:
            line = raw.decode("utf-8", errors="ignore").strip()
            if not line or not line.startswith("data:"):
                continue
            event = json.loads(line[5:].strip())
            kind = event.get("kind")
            stage = event.get("stage")
            content = event.get("content") or {}
            preflight_id = event.get("preflight_id") or preflight_id
            print("preflight", kind, "stage", stage, json.dumps(content, ensure_ascii=False)[:500])
            if kind == "preflight_stage4":
                latest_stage4 = content
            elif kind == "preflight_awaiting_answer":
                if stage == 1:
                    answers = {"_continue": True}
                elif stage == 3:
                    answers = {"decision": "continue"}
                elif stage == 4:
                    answers = {"decision": "use_current", "roadmap": latest_stage4 or content.get("roadmap") or content}
                elif stage == 5:
                    answers = {"decision": "filled", "filled_records": []}
                else:
                    answers = {"_continue": True}
                post_answer(api_base, "/agent/preflight/answer", {
                    "preflight_id": preflight_id,
                    "stage": stage,
                    "answers": answers,
                })
            elif kind == "preflight_done":
                return content
            elif kind in {"preflight_cancelled", "preflight_error", "error"}:
                raise RuntimeError(f"preflight failed: {kind} {content}")
    finally:
        resp.close()
    raise RuntimeError("preflight did not return snapshot")


def start_run(api_base: str, intent: str, snapshot: dict) -> str:
    payload = {
        "goal": {
            "intent": intent,
            "optimize": "balanced",
            "preferences": {"energy": 0.4, "stability": 0.4, "safety": 0.2},
            "category": "topic2_battery",
            "constraints": {},
        },
        "mode": "agent",
        "from_preflight": snapshot,
        "allow_replay": False,
        "exec_route": "dag_react",
    }
    resp = post_json(api_base, "/agent/run", payload, accept_sse=True, timeout=60)
    try:
        run_id, event = read_sse_until(resp, {"awaiting_user_input", "final", "run_finished", "error"})
    finally:
        resp.close()
    if not run_id:
        raise RuntimeError(f"run did not start: {event}")
    return run_id


def latest_await(run_detail: dict) -> dict | None:
    awaits = [event for event in run_detail.get("events", []) if event.get("kind") == "awaiting_user_input"]
    return awaits[-1] if awaits else None


def wait_next(api_base: str, run_id: str, previous_request_id: str | None, timeout_s: int = 1200) -> tuple[dict, dict | None]:
    start = time.time()
    last = ""
    while time.time() - start < timeout_s:
        detail = get_json(f"{api_base}/runs/{run_id}")
        event = detail["events"][-1]
        marker = f"{detail['run']['status']} {len(detail['events'])} {event.get('kind')} {event.get('component')}"
        if marker != last:
            print("poll", marker, json.dumps(event.get("payload"), ensure_ascii=False)[:800])
            last = marker
        if detail["run"]["status"] == "done":
            return detail, None
        awaiting = latest_await(detail)
        if awaiting and awaiting["payload"].get("request_id") != previous_request_id:
            return detail, awaiting
        time.sleep(5)
    raise TimeoutError(f"run {run_id} did not advance")


def answers_for(hint: str) -> dict:
    if hint == "database-selector":
        return {
            "database": "hsse",
            "selected_database": "hsse",
            "label": "卤化物固态电解质材料数据库",
            "scale": 247,
            "accepted_ai_default": True,
        }
    if hint == "element-selector":
        return {
            "database": "hsse",
            "mode": "element",
            "search_mode": "element",
            "query_type": "element",
            "query": "Li",
            "include_elements": ["Li"],
            "elementIncludedList": ["Li"],
            "exclude_elements": [],
            "elementExcludedList": [],
            "accepted_ai_default": True,
        }
    if hint in {"property-filter-panel", "filter-draft-confirm-panel"}:
        return {
            "database": "hsse",
            "effective_database": "hsse",
            "search_mode": "element",
            "query": "Li",
            "include_elements": ["Li"],
            "exclude_elements": [],
            "application_boundary": {
                "battery_system": "all_solid_state_lithium_battery",
                "cathode_context": "high_voltage_cathode",
                "anode_context": "li_metal_assumption_for_solid_electrolyte_screening",
                "voltage_window_target": ">=4.3V_screening_target",
            },
            "optimization_priority": {
                "weights": {"electrochemical_stability": 0.4, "ion_transport": 0.4, "safety": 0.2}
            },
            "model_fill_targets": [
                {"key": "ecw", "label": "电化学窗口", "boundary": "model_fill_formula_to_ecw_properties"},
                {"key": "electricalConductivity", "label": "离子/电导率", "boundary": "model_fill_cif_structure_to_ionic_conductivity"},
            ],
            "model_fill_usage_level": "draft_screening_evidence",
            "accepted_ai_defaults": True,
            "candidate_filter_confirmed": True,
            "selected_properties": [
                {
                    "key": "bandGap",
                    "label": "带隙",
                    "unit": "eV",
                    "range": [1.4124, 5.4111],
                    "min": 1.4124,
                    "max": 5.4111,
                    "value_state": "observed_range",
                    "range_source": "topic2_collected_database_field",
                    "field_kind": "slider",
                }
            ],
        }
    raise KeyError(f"no canned answer for {hint}")


def validate_final(final: dict) -> None:
    output = final.get("run", {}).get("final_output") or {}
    text = json.dumps(output, ensure_ascii=False)
    awaits = [
        event.get("payload", {}).get("interaction", {}).get("component_hint")
        for event in final.get("events", [])
        if event.get("kind") == "awaiting_user_input"
    ]
    expected_prefix = ["database-selector", "element-selector"]
    if awaits[:2] != expected_prefix or awaits[2:] not in (["property-filter-panel"], ["filter-draft-confirm-panel"]):
        raise AssertionError(f"unexpected staged components: {awaits}")
    for key in [
        "platform_display_summary",
        "route_and_filter_summary",
        "scientist_decision_packet",
        "result_completeness",
        "suggested_asset_deposition",
        "readonly_component_outputs",
    ]:
        if not output.get(key):
            raise AssertionError(f"missing final output field: {key}")
    for needle in ["Li2ZrCl6", "ECW", "Conductivity", "no_asset_write_performed"]:
        if needle not in text:
            raise AssertionError(f"missing final evidence: {needle}")
    if "未调用 LLM" in text:
        raise AssertionError("fast-path no-LLM text found in final output")
    if output["result_completeness"].get("state") != "complete_draft_result":
        raise AssertionError(f"unexpected result_completeness: {output['result_completeness']}")


def browser_screenshot(web_base: str, run_id: str, out_dir: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ModuleNotFoundError:
        print("playwright not installed; skipping browser screenshot")
        return
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1200})
        page.goto(f"{web_base}/history/{run_id}", wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(2000)
        page.screenshot(path=str(out_dir / f"{run_id}_history.png"), full_page=True)
        try:
            page.get_by_text("JSON", exact=True).click()
            page.wait_for_timeout(1000)
            page.screenshot(path=str(out_dir / f"{run_id}_history_json.png"), full_page=True)
        finally:
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run staged topic2 E2E through remote MatLib APIs.")
    parser.add_argument("--api-base", default="http://10.186.61.36:8800")
    parser.add_argument("--web-base", default="http://10.186.61.36:5180")
    parser.add_argument("--intent", default=DEFAULT_INTENT)
    parser.add_argument("--out-dir", default="/tmp/matlib-topic2-e2e", type=Path)
    parser.add_argument("--browser-screenshot", action="store_true")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    health = get_json(f"{args.api_base}/health")
    print("health", json.dumps(health, ensure_ascii=False))
    snapshot = run_preflight(args.api_base, args.intent)
    print("preflight_snapshot", snapshot.get("preflight_id"), snapshot.get("decision"))
    run_id = start_run(args.api_base, args.intent, snapshot)
    print("run_id", run_id)

    previous_request_id = None
    while True:
        detail = get_json(f"{args.api_base}/runs/{run_id}")
        if detail["run"]["status"] == "done":
            break
        awaiting = latest_await(detail)
        if not awaiting:
            detail, awaiting = wait_next(args.api_base, run_id, previous_request_id)
            if not awaiting:
                break
        request_id = awaiting["payload"]["request_id"]
        hint = awaiting["payload"]["interaction"].get("component_hint")
        print("answering", hint, request_id)
        post_answer(args.api_base, "/agent/run/answer", {
            "run_id": run_id,
            "request_id": request_id,
            "answers": answers_for(hint),
        })
        previous_request_id = request_id
        detail, _awaiting = wait_next(args.api_base, run_id, previous_request_id)
        if detail["run"]["status"] == "done":
            break

    final = get_json(f"{args.api_base}/runs/{run_id}")
    validate_final(final)
    out_json = args.out_dir / f"{run_id}.json"
    out_json.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.browser_screenshot:
        browser_screenshot(args.web_base, run_id, args.out_dir)
    print("e2e_passed", run_id, out_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
