#!/usr/bin/env python3
"""知识引用统计。

扫描工作区里项目文件的 `[[K-xxxx]]` 与 task/knowledge 页的 `knowledge: [K-xxxx]`，
按 `(项目, 任务/文件)` 去重，生成高频榜与零引用清单。

    index   生成 知识库/.index.md 与 知识库/metrics.json
    refs    查看某个知识点的引用
    stats   高频与零引用摘要

引用写进正文用 `[[K-0001]]`；写进 frontmatter 用 `knowledge: [K-0001]`。
两者都算，同一文件内重复只算一次。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("DEPENDENCY_MISSING: 需要 PyYAML（python -m pip install -r requirements.txt）", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent.parent
KID_RE = re.compile(r"^K-\d{3,}$")
WIKI_RE = re.compile(r"\[\[(K-\d{3,})(?:\|[^\]]+)?\]\]")
SKIP_DIRS = {".git", ".locks", "__pycache__", "_归档", "node_modules", "模板库", "tasks"}


def read_page(path: Path) -> tuple[dict, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}, ""
    fm: dict = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            try:
                data = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError:
                data = {}
            if isinstance(data, dict):
                fm = data
            body = parts[2]
    return fm, body


def load_knowledge(workspace: Path) -> dict[str, dict]:
    folder = workspace / "知识库" / "知识点"
    items: dict[str, dict] = {}
    if not folder.exists():
        return items
    for path in sorted(folder.glob("*.md")):
        if path.name.startswith("_"):
            continue
        fm, body = read_page(path)
        kid = str(fm.get("id") or "")
        if KID_RE.match(kid):
            items[kid] = {"path": path, "fm": fm, "body": body}
    return items


def iter_files(workspace: Path):
    for project in sorted(workspace.iterdir()):
        if not project.is_dir() or project.name.startswith("."):
            continue
        if project.name in ("知识库", "_归档"):
            continue
        for path in project.rglob("*.md"):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            yield project, path


def unit_key(project: Path, path: Path, fm: dict) -> tuple[str, str]:
    """返回 (单元键, 项目名)。任务按任务 id，其他文件按相对路径。"""
    stem = path.stem
    if stem.startswith("T-"):
        return f"{project.name}/{fm.get('id') or stem}", project.name
    return f"{project.name}/{path.relative_to(project).as_posix()}", project.name


def collect(workspace: Path) -> tuple[dict[str, set[str]], dict[str, dict]]:
    refs: dict[str, set[str]] = {}
    meta: dict[str, dict] = {}
    for project, path in iter_files(workspace):
        fm, body = read_page(path)
        ids: set[str] = set()
        for match in WIKI_RE.finditer(body):
            ids.add(match.group(1))
        raw = fm.get("knowledge")
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, str) and KID_RE.match(item):
                    ids.add(item)
        if not ids:
            continue
        unit, project_name = unit_key(project, path, fm)
        date = str(fm.get("updated_at") or fm.get("last_reviewed") or "")
        if not date:
            date = datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
        meta[unit] = {
            "project": project_name,
            "file": path.relative_to(workspace).as_posix(),
            "date": date,
        }
        for kid in ids:
            refs.setdefault(kid, set()).add(unit)
    return refs, meta


def build_rows(workspace: Path) -> tuple[list[dict], dict]:
    knowledge = load_knowledge(workspace)
    refs, meta = collect(workspace)
    rows = []
    for kid, item in knowledge.items():
        units = refs.get(kid, set())
        projects = sorted({meta[u]["project"] for u in units if u in meta})
        dates = [meta[u]["date"] for u in units if u in meta and meta[u]["date"]]
        rows.append({
            "id": kid,
            "title": item["fm"].get("title", ""),
            "ref_count": len(units),
            "project_count": len(projects),
            "last_used": max(dates) if dates else "",
            "projects": projects,
            "refs": sorted(units),
        })
    rows.sort(key=lambda row: (-row["ref_count"], -row["project_count"], row["id"]))
    orphans = {
        kid: sorted(units) for kid, units in refs.items() if kid not in knowledge
    }
    return rows, orphans


def render_index(rows: list[dict], orphans: dict) -> str:
    lines = [
        "# 知识引用索引（生成物）",
        "",
        "> 来源：项目文件里的 `[[K-xxxx]]` 与 `knowledge: [K-xxxx]`；按 `(项目, 任务/文件)` 去重。勿手改。",
        "",
        f"## 高频（{len([r for r in rows if r['ref_count'] > 0])}）",
        "",
        "| 知识点 | 引用 | 项目 | 最近 |",
        "|---|---|---|---|",
    ]
    used = [row for row in rows if row["ref_count"] > 0]
    if used:
        for row in used:
            lines.append(
                f"| {row['id']} {row['title']} | {row['ref_count']} | "
                f"{row['project_count']} | {row['last_used']} |"
            )
    else:
        lines.append("| （无） | 0 | 0 | |")
    zero = [row for row in rows if row["ref_count"] == 0]
    lines += ["", f"## 零引用（{len(zero)}）", ""]
    if zero:
        for row in zero:
            lines.append(f"- {row['id']} {row['title']}")
    else:
        lines.append("（无）")
    if orphans:
        lines += ["", f"## 悬空引用（{len(orphans)}）", ""]
        for kid, units in sorted(orphans.items()):
            lines.append(f"- {kid}：{len(units)} 处（{units[0]} 等）")
    return "\n".join(lines).rstrip() + "\n"


def extract_summary(body: str) -> str:
    lines = [line.strip() for line in body.splitlines()]
    for index, line in enumerate(lines):
        if line.startswith("## 一句话"):
            for nxt in lines[index + 1:]:
                if nxt and not nxt.startswith("#") and not nxt.startswith("<!--"):
                    return nxt[:200]
    for line in lines:
        if line and not line.startswith("#") and not line.startswith("<!--"):
            return line[:200]
    return ""


def render_md(body: str) -> str:
    try:
        from markdown_it import MarkdownIt
        return MarkdownIt("commonmark").render(body)
    except Exception:
        pass
    import html
    out = []
    in_code = False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            out.append("<pre><code>" if in_code else "</code></pre>")
        elif in_code:
            out.append(html.escape(line))
        elif line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("### "):
            out.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("- "):
            out.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            out.append(f"<p>{html.escape(line)}</p>")
    return "\n".join(out)


def cmd_web(args) -> int:
    workspace = Path(args.workspace).resolve()
    rows, _orphans = build_rows(workspace)
    metrics = {row["id"]: row for row in rows}
    cards = []
    for kid, item in load_knowledge(workspace).items():
        fm = item["fm"]
        body = item["body"]
        row = metrics.get(kid, {})
        tags = fm.get("tags") or []
        cards.append({
            "id": kid,
            "title": fm.get("title", ""),
            "summary": fm.get("summary") or extract_summary(body),
            "tags": [str(tag) for tag in tags],
            "body": body,
            "body_html": render_md(body),
            "ref_count": row.get("ref_count", 0),
            "project_count": row.get("project_count", 0),
            "last_used": row.get("last_used", ""),
            "projects": row.get("projects", []),
            "refs": row.get("refs", []),
        })
    template_path = Path(__file__).resolve().parent / "dashboard.html"
    if not template_path.exists():
        print(f"ERROR: 缺看板模板 {template_path}", file=sys.stderr)
        return 2
    payload = json.dumps(cards, ensure_ascii=False).replace("</", "<\\/")
    html = template_path.read_text(encoding="utf-8").replace("__DATA__", payload)
    target = Path(args.out) if args.out else workspace / "知识库" / "看板.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8", newline="\n")
    print(f"DASHBOARD {target} (cards={len(cards)})")
    return 0


def cmd_index(args) -> int:
    workspace = Path(args.workspace).resolve()
    rows, orphans = build_rows(workspace)
    metrics = {
        row["id"]: {
            "title": row["title"],
            "ref_count": row["ref_count"],
            "project_count": row["project_count"],
            "last_used": row["last_used"],
            "projects": row["projects"],
            "refs": row["refs"],
        }
        for row in rows
    }
    metrics["_orphans"] = orphans
    index_text = render_index(rows, orphans)
    target = workspace / "知识库" / ".index.md"
    metrics_path = workspace / "知识库" / "metrics.json"
    target.parent.mkdir(parents=True, exist_ok=True)

    if args.check:
        old_index = target.read_text(encoding="utf-8") if target.exists() else ""
        old_metrics = metrics_path.read_text(encoding="utf-8") if metrics_path.exists() else ""
        new_metrics = json.dumps(metrics, ensure_ascii=False, indent=2) + "\n"
        if old_index != index_text or old_metrics != new_metrics:
            print("KNOWLEDGE CHECK: FAIL（索引或 metrics 过期，运行 index 重建）")
            return 1
        print(f"KNOWLEDGE CHECK: PASS (points={len(rows)}, orphans={len(orphans)})")
        return 0

    target.write_text(index_text, encoding="utf-8", newline="\n")
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")
    print(f"INDEX {target} (points={len(rows)}, orphans={len(orphans)})")
    return 0


def cmd_refs(args) -> int:
    workspace = Path(args.workspace).resolve()
    rows, _orphans = build_rows(workspace)
    row = next((item for item in rows if item["id"] == args.id), None)
    if not row:
        print(f"ERROR: 找不到知识点 {args.id}", file=sys.stderr)
        return 2
    print(f"{row['id']} {row['title']}  refs={row['ref_count']} projects={row['project_count']}")
    for unit in row["refs"]:
        print(f"- {unit}")
    return 0


def cmd_stats(args) -> int:
    workspace = Path(args.workspace).resolve()
    rows, orphans = build_rows(workspace)
    used = [row for row in rows if row["ref_count"] > 0]
    zero = [row for row in rows if row["ref_count"] == 0]
    print(f"points={len(rows)} used={len(used)} zero={len(zero)} orphans={len(orphans)}")
    for row in rows[: args.top]:
        print(f"{row['id']:<10} refs={row['ref_count']:<4} projects={row['project_count']:<3} {row['title']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="知识引用统计")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("index", help="生成引用索引与 metrics")
    p.add_argument("--workspace", default=str(ROOT.parent))
    p.add_argument("--check", action="store_true")
    p.set_defaults(func=cmd_index)

    p = sub.add_parser("web", help="生成单文件知识看板")
    p.add_argument("--workspace", default=str(ROOT.parent))
    p.add_argument("--out", default="")
    p.set_defaults(func=cmd_web)

    p = sub.add_parser("refs", help="查看某个知识点的引用")
    p.add_argument("--workspace", default=str(ROOT.parent))
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_refs)

    p = sub.add_parser("stats", help="高频与零引用摘要")
    p.add_argument("--workspace", default=str(ROOT.parent))
    p.add_argument("--top", type=int, default=10)
    p.set_defaults(func=cmd_stats)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
