# 坑库日常闭环

三条命令，分别对应开工、踩坑、收尾。

## 开工前

```bash
python tools/pitfall.py list --scope project:blender-tips
```

输出前 5 条相关坑 + 旧库高频 8 条。Agent 应在动手前读一遍。

## 排查时

```bash
python tools/pitfall.py search --query "怎么调画面都不变"
```

同时搜坑页、旧库 171 条和 inbox，按症状关键词找，不要求先迁移。

## 踩坑时

```bash
python tools/pitfall.py log \
  --expected "改完立即读应等于新值" \
  --actual "读回仍是旧值" \
  --cause "依赖图未重算" \
  --detect "分两次请求读" \
  --scope project:blender-tips
```

只记“预期与实际不符且会复发”的坑；语法错、路径写错不算。

## 收尾

```bash
python tools/pitfall.py inbox
python tools/pitfall.py promote --index 0 --id docs.pitfalls.xxx \
  --title "机制陈述句" --applies-to docs.architecture --write
python tools/repo-kit/check_repo.py --root .
python tools/repo-kit/generate.py --root . --write
```

`promote` 只生成骨架，`avoid` / `recover` 需要人补。

## 命中计数

```bash
python tools/pitfall.py hit --id docs.pitfalls.cache-stale --kind adopted
```

`--kind` 四选一：`exposure`（进了开工清单）、`adopted`（因它改了做法）、
`incident`（没防住）、`false-positive`（提示了但不适用）。

两次 `false-positive` 后收窄 scope 或归档；`incident` 后升权并复核。

## 规则

- 一条坑 = 一个根因 + 一条判据；症状做别名。
- 默认 scope 是本工程；跨两个工程复现后才改 `general`。
- 拦截只对 `general` + `high/critical`；项目级高危先提示，不阻断。
- 计数在 `metrics/pitfalls.json`，不要写 frontmatter。
