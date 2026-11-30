#!/usr/bin/env python3
"""坑捕获、检索、沉淀的最小工具。

不替代 repo-kit，只补日常闭环：

    log     一行入 inbox（踩坑当下）
    list    开工前相关坑（含旧库高频）
    inbox   查看未沉淀
    promote 把 inbox 转成正式的 kind: pitfall 页
    stats   规模与计数

用法示例：

    python tools/pitfall.py list --scope project:blender-tips
    python tools/pitfall.py log --expected "改完应等于新值" --actual "读回还是旧值" \
        --cause "依赖图未重算" --detect "分两次请求读" --scope project:blender-tips
    python tools/pitfall.py inbox
    python tools/pitfall.py promote --index 0 --id docs.pitfalls.cache-stale \
        --title "依赖图未重算" --applies-to docs.architecture --write
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("DEPENDENCY_MISSING: 需要 PyYAML（python -m pip install -r requirements.txt）", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent.parent
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SCOPE_RE = re.compile(r"^(general|version:\d+(\.\d+)*|project:[a-z0-9][a-z0-9-]*)$")
TRIGGER_RE = re.compile(r"^(before_task|when_writing|when_calling|after_change): .+$")
ID_RE = re.compile(r"^[a-z0-9]+(\.[a-z0-9-]+)+$")


def read_frontmatter(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        data = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def load_pages() -> list[tuple[Path, dict]]:
    folder = ROOT / "docs" / "pitfalls"
    if not folder.exists():
        return []
    pages = []
    for path in sorted(folder.glob("*.md")):
        fm = read_frontmatter(path)
        if fm.get("kind") == "pitfall":
            pages.append((path, fm))
    return pages


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def load_inbox() -> list[dict]:
    path = ROOT / "metrics" / "pitfall-inbox.jsonl"
    if not path.exists():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            items.append(item)
    return items


def legacy_top(limit: int) -> list[str]:
    path = ROOT / "rules" / "坑库.md"
    if not path.exists() or limit <= 0:
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if text.startswith("- ") and ("★" in text or "**" in text):
            items.append(text[2:].strip())
            if len(items) >= limit:
                break
    return items


def scope_match(scope: str, wanted: set[str]) -> bool:
    return scope == "general" or scope in wanted


def cmd_list(args) -> int:
    wanted = set(args.scope or [])
    rows = []
    for _path, fm in load_pages():
        status = str(fm.get("status") or "active")
        if status not in ("active", "draft"):
            continue
        scope = str(fm.get("scope") or "general")
        if wanted and not scope_match(scope, wanted):
            continue
        rows.append((fm, scope))
    rows.sort(key=lambda row: (
        SEVERITY_ORDER.get(str(row[0].get("severity", "")), 9),
        0 if row[1] in wanted else 1,
        str(row[0].get("id", "")),
    ))
    rows = rows[: max(args.limit, 0)]
    inbox = load_inbox()
    legacy = legacy_top(args.legacy)

    if args.json:
        print(json.dumps({
            "pages": [
                {
                    "id": fm.get("id"),
                    "title": fm.get("title"),
                    "severity": fm.get("severity"),
                    "scope": scope,
                    "symptom": fm.get("symptom"),
                    "triggers": fm.get("triggers") or [],
                }
                for fm, scope in rows
            ],
            "inbox": len(inbox),
            "legacy": legacy,
        }, ensure_ascii=False, indent=2))
        return 0

    print(f"## 开工前相关坑（top {len(rows)}）")
    if not rows:
        print("（没有匹配的 pitfall 页；看下面的旧库高频）")
    for index, (fm, scope) in enumerate(rows, 1):
        print(f"{index}. [{fm.get('severity', '?')}][{scope}] {fm.get('title', '')}")
        print(f"   症状：{fm.get('symptom', '')}")
        triggers = fm.get("triggers") or []
        if triggers:
            print(f"   触发：{'; '.join(str(t) for t in triggers)}")
    if inbox:
        print(f"\n## 未沉淀：{len(inbox)} 条（python tools/pitfall.py inbox）")
    if legacy:
        print(f"\n## 旧库高频（未迁移，top {len(legacy)}）")
        for item in legacy:
            print(f"- {item}")
    return 0


def cmd_log(args) -> int:
    if not args.expected or not args.actual:
        print("ERROR: --expected 与 --actual 必填", file=sys.stderr)
        return 2
    scope = args.scope or "project:blender-tips"
    if not SCOPE_RE.match(scope):
        print(f"ERROR: scope 格式非法：{scope}（general / version:X / project:Y）", file=sys.stderr)
        return 2
    for trigger in args.trigger or []:
        if not TRIGGER_RE.match(trigger):
            print(f"ERROR: trigger 格式非法：{trigger}（四前缀 + 冒号 + 空格）", file=sys.stderr)
            return 2

    now = datetime.now()
    record = {
        "id": f"inbox-{now:%Y%m%d-%H%M%S-%f}",
        "ts": now.isoformat(timespec="seconds"),
        "expected": args.expected,
        "actual": args.actual,
        "cause": args.cause or "",
        "detect": args.detect or "",
        "scope": scope,
        "triggers": args.trigger or [],
        "status": "pending",
    }
    path = ROOT / "metrics" / "pitfall-inbox.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"LOGGED {record['id']}")
    return 0


def cmd_inbox(args) -> int:
    items = load_inbox()
    if not items:
        print("INBOX: 空")
        return 0
    for index, item in enumerate(items):
        print(f"{index}. [{item.get('scope', '?')}] {item.get('actual', '')}")
        print(f"   预期：{item.get('expected', '')}")
        if item.get("cause"):
            print(f"   根因：{item['cause']}")
    return 0


def cmd_promote(args) -> int:
    items = load_inbox()
    if not items:
        print("ERROR: inbox 为空", file=sys.stderr)
        return 2
    if args.index < 0 or args.index >= len(items):
        print(f"ERROR: index 越界（0..{len(items) - 1}）", file=sys.stderr)
        return 2
    if not ID_RE.match(args.id or ""):
        print("ERROR: --id 必填且形如 docs.pitfalls.foo", file=sys.stderr)
        return 2
    if not args.title:
        print("ERROR: --title 必填", file=sys.stderr)
        return 2
    if not args.applies_to:
        print("ERROR: --applies-to 至少一个页面 id", file=sys.stderr)
        return 2
    if args.severity not in SEVERITY_ORDER:
        print("ERROR: --severity 用 low/medium/high/critical", file=sys.stderr)
        return 2

    item = items[args.index]
    fm = {
        "id": args.id,
        "title": args.title,
        "summary": (item.get("actual") or args.title)[:240],
        "type": "how-to",
        "kind": "pitfall",
        "status": "active",
        "owner": args.owner,
        "severity": args.severity,
        "silence": args.silence,
        "scope": item.get("scope") or "project:blender-tips",
        "symptom": item.get("actual") or args.title,
        "cause": item.get("cause") or "待确认",
        "detect": item.get("detect") or "待补：写一条可执行的检查。",
        "avoid": "待补：下次怎么做对。",
        "recover": "待补：已经踩了怎么退出来。",
        "applies_to": list(args.applies_to),
        "legacy_ref": item.get("id", ""),
        "source_type": "doc",
        "source": "metrics/pitfall-inbox.jsonl",
        "last_reviewed": date.today().isoformat(),
        "review_days": 90,
        "confidence": "medium",
        "related": [],
    }
    if item.get("triggers"):
        fm["triggers"] = item["triggers"]

    text = "---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).rstrip() + "\n---\n\n"
    text += (
        f"# {args.title}\n\n"
        f"## 症状\n\n{item.get('actual') or ''}\n\n"
        f"## 根因\n\n{item.get('cause') or '待确认'}\n\n"
        f"## 判据\n\n{item.get('detect') or '待补'}\n\n"
        "## 避免\n\n待补。\n\n"
        "## 恢复\n\n待补。\n"
    )

    if not args.write:
        print(text)
        return 0

    target = ROOT / "docs" / "pitfalls" / f"{args.id.split('.')[-1]}.md"
    if target.exists():
        print(f"ERROR: 目标已存在：{target}", file=sys.stderr)
        return 2
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")

    remaining = [value for index, value in enumerate(items) if index != args.index]
    inbox_path = ROOT / "metrics" / "pitfall-inbox.jsonl"
    inbox_path.write_text(
        "".join(json.dumps(value, ensure_ascii=False) + "\n" for value in remaining),
        encoding="utf-8", newline="\n",
    )

    metrics_path = ROOT / "metrics" / "pitfalls.json"
    metrics = load_json(metrics_path, {})
    if not isinstance(metrics, dict):
        metrics = {}
    metrics[args.id] = {"exposure": 0, "adopted": 0, "incidents": 0, "false_positives": 0}
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")

    print(f"PROMOTED {args.id} -> {target}")
    print("接下来：python tools/repo-kit/check_repo.py --root . && python tools/repo-kit/generate.py --root . --write")
    return 0


def cmd_search(args) -> int:
    query = (args.query or "").strip().lower()
    if not query:
        print("ERROR: --query 必填", file=sys.stderr)
        return 2

    def page_text(fm: dict) -> str:
        parts = [
            fm.get("id", ""), fm.get("title", ""), fm.get("symptom", ""),
            fm.get("cause", ""), fm.get("detect", ""),
        ]
        parts += fm.get("symptoms") or []
        parts += fm.get("triggers") or []
        return " ".join(str(part) for part in parts).lower()

    pages = [(fm, path) for path, fm in load_pages() if query in page_text(fm)]
    legacy = []
    legacy_path = ROOT / "rules" / "坑库.md"
    if legacy_path.exists():
        for lineno, line in enumerate(legacy_path.read_text(encoding="utf-8").splitlines(), 1):
            if query in line.lower():
                legacy.append((lineno, line.strip()))
    inbox = [item for item in load_inbox() if query in json.dumps(item, ensure_ascii=False).lower()]

    limit = max(args.limit, 0)
    if args.json:
        print(json.dumps({
            "pages": [
                {"id": fm.get("id"), "title": fm.get("title"),
                 "severity": fm.get("severity"), "symptom": fm.get("symptom")}
                for fm, _path in pages[:limit]
            ],
            "legacy": [{"line": lineno, "text": text} for lineno, text in legacy[:limit]],
            "inbox": inbox[:limit],
        }, ensure_ascii=False, indent=2))
        return 0

    print(f"## pitfall 页（{len(pages)}）")
    if not pages:
        print("（无）")
    for fm, path in pages[:limit]:
        print(f"- [{fm.get('severity', '?')}] {fm.get('title', '')}（{path.relative_to(ROOT).as_posix()}）")
        print(f"  症状：{fm.get('symptom', '')}")
    print(f"\n## 旧库（未迁移，{len(legacy)}）")
    if not legacy:
        print("（无）")
    for lineno, text in legacy[:limit]:
        print(f"- L{lineno} {text}")
    if inbox:
        print(f"\n## inbox（{len(inbox)}）")
        for item in inbox[:limit]:
            print(f"- [{item.get('scope', '?')}] {item.get('actual', '')}")
    return 0


def cmd_hit(args) -> int:
    pages = {str(fm.get("id")): fm for _path, fm in load_pages()}
    if args.id not in pages:
        print(f"ERROR: 没有这个 pitfall 页：{args.id}", file=sys.stderr)
        return 2
    if args.n < 1:
        print("ERROR: --n 至少为 1", file=sys.stderr)
        return 2
    key = {
        "exposure": "exposure",
        "adopted": "adopted",
        "incident": "incidents",
        "false-positive": "false_positives",
    }[args.kind]
    path = ROOT / "metrics" / "pitfalls.json"
    metrics = load_json(path, {})
    if not isinstance(metrics, dict):
        metrics = {}
    row = metrics.get(args.id)
    if not isinstance(row, dict):
        row = {}
    for name in ("exposure", "adopted", "incidents", "false_positives"):
        row[name] = int(row.get(name, 0) or 0)
    row[key] += args.n
    metrics[args.id] = row
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"HIT {args.id} {key}+{args.n} -> {row[key]}")
    return 0


def cmd_stats(args) -> int:
    pages = load_pages()
    inbox = load_inbox()
    metrics = load_json(ROOT / "metrics" / "pitfalls.json", {})
    by_status: dict[str, int] = {}
    by_scope: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    for _path, fm in pages:
        status = str(fm.get("status") or "?")
        by_status[status] = by_status.get(status, 0) + 1
        scope = str(fm.get("scope") or "general")
        by_scope[scope] = by_scope.get(scope, 0) + 1
        severity = str(fm.get("severity") or "?")
        by_severity[severity] = by_severity.get(severity, 0) + 1
    totals = {"exposure": 0, "adopted": 0, "incidents": 0, "false_positives": 0}
    if isinstance(metrics, dict):
        for row in metrics.values():
            if isinstance(row, dict):
                for key in totals:
                    totals[key] += int(row.get(key, 0) or 0)
    print(f"pages={len(pages)} inbox={len(inbox)}")
    print("status: " + ", ".join(f"{k}={v}" for k, v in sorted(by_status.items())))
    print("scope: " + ", ".join(f"{k}={v}" for k, v in sorted(by_scope.items())))
    print("severity: " + ", ".join(f"{k}={v}" for k, v in sorted(by_severity.items())))
    print("counters: " + ", ".join(f"{k}={v}" for k, v in totals.items()))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="坑捕获、检索、沉淀的最小工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="开工前相关坑")
    p.add_argument("--scope", action="append", default=[], help="可重复：general / version:X / project:Y")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--legacy", type=int, default=8)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("log", help="记一条坑到 inbox")
    p.add_argument("--expected", required=True)
    p.add_argument("--actual", required=True)
    p.add_argument("--cause", default="")
    p.add_argument("--detect", default="")
    p.add_argument("--scope", default="project:blender-tips")
    p.add_argument("--trigger", action="append", default=[])
    p.set_defaults(func=cmd_log)

    p = sub.add_parser("inbox", help="查看未沉淀")
    p.set_defaults(func=cmd_inbox)

    p = sub.add_parser("search", help="按症状/关键词搜索坑页与旧库")
    p.add_argument("--query", required=True)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("promote", help="把 inbox 转成 pitfall 页")
    p.add_argument("--index", type=int, default=0)
    p.add_argument("--id", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--applies-to", nargs="+", required=True)
    p.add_argument("--severity", default="high")
    p.add_argument("--silence", default="silent", choices=["silent", "error", "crash"])
    p.add_argument("--owner", default="@simiely")
    p.add_argument("--write", action="store_true")
    p.set_defaults(func=cmd_promote)

    p = sub.add_parser("hit", help="给某条坑的计数加一")
    p.add_argument("--id", required=True)
    p.add_argument("--kind", default="adopted",
                   choices=["exposure", "adopted", "incident", "false-positive"])
    p.add_argument("--n", type=int, default=1)
    p.set_defaults(func=cmd_hit)

    p = sub.add_parser("stats", help="规模与计数")
    p.set_defaults(func=cmd_stats)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
