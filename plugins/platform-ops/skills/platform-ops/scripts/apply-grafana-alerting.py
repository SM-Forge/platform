#!/usr/bin/env python3
"""Apply <platform-repo>/observability/alerts/platform.yaml to Grafana Cloud (runbook 08).

Secrets come from the environment only (never args or files), e.g.:
  infisical run --projectId <platform> --env prod --path /grafana-api -- \
  infisical run --projectId <platform> --env prod --path /telegram -- \
  python3 apply-grafana-alerting.py --cluster m1 observability/alerts/platform.yaml
Env: URL, TOKEN (Grafana service account, Editor), BOT_TOKEN, CHAT_ID.
--dry-run prints the payloads (Telegram values masked) without calling the API.
"""
import argparse, json, os, sys, urllib.error, urllib.request
import yaml

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cluster", required=True)
    ap.add_argument("--datasource", default="grafanacloud-prom")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("file")
    a = ap.parse_args()
    c = a.cluster
    spec = yaml.safe_load(open(a.file).read().replace("${CLUSTER}", c))
    folder, cp, mute = f"platform-{c}", f"telegram-{c}", "always"

    rules = []
    for r in spec["rules"]:
        assert r["expr"] and "${" not in r["expr"], r["id"]
        rules.append({
            "uid": f"{c}-{r['id']}"[:40], "title": f"[{c}] {r['title']}", "condition": "C",
            "folderUID": folder, "ruleGroup": c, "for": r.get("for", "0s"),
            "noDataState": "OK", "execErrState": "Error",
            "labels": {"cluster": c, **r.get("labels", {})},
            "annotations": {"summary": r["title"]},
            "data": [
                {"refId": "A", "datasourceUid": a.datasource, "relativeTimeRange": {"from": 900, "to": 0},
                 "model": {"refId": "A", "expr": r["expr"], "instant": True}},
                {"refId": "C", "datasourceUid": "__expr__", "relativeTimeRange": {"from": 0, "to": 0},
                 "model": {"refId": "C", "type": "threshold", "expression": "A",
                           "conditions": [{"evaluator": {"type": "gt", "params": [0]}}]}},
            ]})
    group = {"title": c, "interval": spec.get("interval", 60), "rules": rules}
    contact = {"uid": cp, "name": f"Telegram ({c})", "type": "telegram",
               "settings": {"bottoken": os.environ.get("BOT_TOKEN", ""), "chatid": os.environ.get("CHAT_ID", "")}}
    ours = [
        {"receiver": contact["name"], "object_matchers": [["cluster", "=", c], ["env", "=", "staging"]], "mute_time_intervals": [mute]},
        {"receiver": contact["name"], "object_matchers": [["cluster", "=", c], ["env", "=", "prod"], ["severity", "=", "critical"]]},
    ]
    if a.dry_run:
        masked = {**contact, "settings": {k: "***" for k in contact["settings"]}}
        print(json.dumps({"group": group, "contact": masked, "routes": ours}, indent=1))
        return

    url, token = os.environ["URL"].rstrip("/"), os.environ["TOKEN"]
    assert contact["settings"]["bottoken"] and contact["settings"]["chatid"], "BOT_TOKEN / CHAT_ID missing"

    def call(method, path, body=None, ok404=False):
        req = urllib.request.Request(url + path, method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if ok404 and e.code == 404:
                return None
            sys.exit(f"{method} {path}: HTTP {e.code} {e.read().decode()[:300]}")

    if call("GET", f"/api/folders/{folder}", ok404=True) is None:
        call("POST", "/api/folders", {"uid": folder, "title": f"Platform {c}"})
    print("folder ok")
    if any(m["name"] == mute for m in call("GET", "/api/v1/provisioning/mute-timings")):
        print("mute timing ok")
    else:
        call("POST", "/api/v1/provisioning/mute-timings",
             {"name": mute, "time_intervals": [{"times": [{"start_time": "00:00", "end_time": "24:00"}]}]})
        print("mute timing created")
    if any(p.get("uid") == cp for p in call("GET", "/api/v1/provisioning/contact-points")):
        call("PUT", f"/api/v1/provisioning/contact-points/{cp}", contact)
    else:
        call("POST", "/api/v1/provisioning/contact-points", contact)
    print("contact point ok")
    tree = call("GET", "/api/v1/provisioning/policies")
    keep = [r for r in tree.get("routes", []) or [] if ["cluster", "=", c] not in (r.get("object_matchers") or [])]
    tree["routes"] = ours + keep
    call("PUT", "/api/v1/provisioning/policies", tree)
    print("policies ok")
    call("PUT", f"/api/v1/provisioning/folder/{folder}/rule-groups/{c}", group)
    print(f"rule group ok: {len(rules)} rules")

if __name__ == "__main__":
    main()
