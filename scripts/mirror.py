#!/usr/bin/env python3
"""合并镜像 iDuanJu 多上游订阅源。

上游优先级（数字越小越优先）：
  1. my-name-is-alan/idj-plugins   官方源，权威
  2. feyakit/idj-plugins           feyakit 自建，含自有插件

合并规则：
  - 按插件 id 去重，取版本号最高的；版本相同时取优先级高的上游
  - 每家上游的插件包都落到 plugins/<上游简名>/ 下
  - 书源仅来自 feyakit/idj-booksource（四步验证过的）

产物：
  curated.json        书源
  subscription.json   合并后的插件订阅
  plugins/<upstream>/*.idjplugin
"""
import json, os, re, sys, time, urllib.request, urllib.error
import concurrent.futures as cf

TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if TOKEN.startswith("Ghp_"):
    TOKEN = "g" + TOKEN[1:]

HEADERS = {"User-Agent": "idj-sources-mirror"}
if TOKEN:
    HEADERS["Authorization"] = "Bearer " + TOKEN

PROXY = "https://gh-proxy.org/"

UPSTREAMS = [
    {"key": "official", "repo": "my-name-is-alan/idj-plugins", "priority": 1, "own_dir": None},
    {"key": "feyakit",  "repo": "feyakit/idj-plugins",         "priority": 2, "own_dir": "own"},
]
BOOKSOURCE = "feyakit/idj-booksource"


def raw(repo, branch, path):
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{path}"


def get(url, binary=False, retries=2):
    """直连优先，失败回退 gh-proxy"""
    cands = [url]
    if url.startswith("https://raw.githubusercontent.com/"):
        cands.append(PROXY + url)
    last = None
    for u in cands:
        for _ in range(retries):
            try:
                req = urllib.request.Request(u, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
                return data if binary else data.decode("utf-8")
            except Exception as e:
                last = e
                time.sleep(1.0)
    raise RuntimeError(f"GET {url} 失败: {last}")


def list_dir(repo, path):
    """列目录（走 API）"""
    out, page = [], 1
    while True:
        url = f"https://api.github.com/repos/{repo}/contents/{path}?per_page=100&page={page}"
        d = json.loads(get(url))
        if not isinstance(d, list) or not d:
            break
        out += [(x["name"], x["size"]) for x in d if x["type"] == "file"]
        if len(d) < 100:
            break
        page += 1
    return out


def vtuple(v):
    m = re.findall(r"\d+", str(v))
    return tuple(int(x) for x in m[:3]) if m else (0,)


def main():
    os.makedirs("plugins", exist_ok=True)

    # ── 1. 书源 ────────────────────────────────
    print("== 书源")
    try:
        c = get(raw(BOOKSOURCE, "main", "curated.json"))
        n = len(json.loads(c))
        open("curated.json", "w", encoding="utf-8").write(c)
        print(f"   ✅ {n} 条")
    except Exception as e:
        print(f"   ❌ {e}")
        if not os.path.exists("curated.json"):
            sys.exit(1)
        print("   ⚠️ 保留旧文件")

    # ── 2. 逐个上游抓订阅 + 包 ──────────────────
    merged = {}       # id -> entry
    downloaded = []   # (upstream_key, path, name, size)

    for up in UPSTREAMS:
        key, repo = up["key"], up["repo"]
        print(f"== 上游 {key} ({repo})")
        try:
            sub = json.loads(get(raw(repo, "main", "subscription.json")))
        except Exception as e:
            print(f"   ❌ 订阅拉取失败: {e}")
            continue

        plugins = sub.get("plugins", [])
        print(f"   订阅 {len(plugins)} 个")

        # 收集需要的包
        need = {}
        for p in plugins:
            m = p.get("manifest", "")
            if not m or m.startswith("http"):
                continue
            base = os.path.basename(m)
            need[base] = m
        for base, m in need.items():
            downloaded.append((key, m, base))

        # 合并条目
        for p in plugins:
            pid = p.get("id")
            if not pid:
                continue
            e = dict(p)
            e["_upstream"] = key
            e["_priority"] = up["priority"]
            e["_manifest"] = e.get("manifest", "")
            old = merged.get(pid)
            if old is None:
                merged[pid] = e
            else:
                newv, oldv = vtuple(e.get("version")), vtuple(old.get("version"))
                if newv > oldv or (newv == oldv and up["priority"] < old["_priority"]):
                    merged[pid] = e

        # feyakit 有 own/ 目录，官方没有
        if up.get("own_dir"):
            try:
                for name, size in list_dir(repo, up["own_dir"]):
                    if name.endswith(".idjplugin"):
                        downloaded.append((key, f"{up['own_dir']}/{name}", name))
            except Exception as e:
                print(f"   own 目录失败: {e}")

    if not merged:
        print("❌ 没有任何插件，中止")
        sys.exit(1)

    # ── 3. 下载包 ──────────────────────────────
    # 先确定每个插件最终来自哪个上游（按版本择优的结果），只下载胜出的那份
    chosen = {}   # base -> (upstream_key, manifest_path)
    for pid, e in merged.items():
        base = os.path.basename(e["_manifest"])
        chosen[base] = (e["_upstream"], e["_manifest"])
    todo = [(k, m, b) for b, (k, m) in chosen.items()]
    print(f"== 下载插件包 ({len(todo)} 个，按版本择优去重)")

    def dl(item):
        key, m, base = item
        d = os.path.join("plugins", key)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, base)
        repo = next(x["repo"] for x in UPSTREAMS if x["key"] == key)
        try:
            data = get(raw(repo, "main", m), binary=True)
            if len(data) < 100:
                return (base, "过小")
            json.loads(data.decode("utf-8"))
            open(path, "wb").write(data)
            return (base, None)
        except Exception as e:
            return (base, str(e)[:70])

    ok, bad = 0, []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for base, err in ex.map(dl, todo):
            if err:
                bad.append((base, err))
            else:
                ok += 1
    print(f"   ✅ {ok} 成功 / {len(bad)} 失败")
    for b, e in bad[:8]:
        print(f"      {b}: {e}")

    # ── 4. 写订阅 ──────────────────────────────
    print("== 生成 subscription.json")
    out = []
    missing = []
    for pid, e in merged.items():
        base = os.path.basename(e["_manifest"])
        key = e["_upstream"]
        path = f"plugins/{key}/{base}"
        if not os.path.exists(path):
            missing.append((pid, path))
            continue
        out.append({
            "id": pid,
            "name": e.get("name", pid),
            "version": e.get("version", "0.0.0"),
            "type": e.get("type", "video"),
            "adult": bool(e.get("adult", False)),
            "description": e.get("description", ""),
            "manifest": path,
        })

    out.sort(key=lambda x: (x["type"], x["name"]))
    sub = {"name": "iDuanJu 插件订阅（官方 + feyakit 合并镜像）", "plugins": out}
    open("subscription.json", "w", encoding="utf-8").write(
        json.dumps(sub, ensure_ascii=False, indent=1))

    from collections import Counter
    print(f"   ✅ {len(out)} 个插件")
    print(f"   类型: {dict(Counter(x['type'] for x in out))}")
    if missing:
        print(f"   ⚠️ {len(missing)} 条缺包被跳过:")
        for p, m in missing[:5]:
            print(f"      {p} -> {m}")

    # ── 5. 清理多余包 ──────────────────────────
    keep = {os.path.basename(x["manifest"]) for x in out}
    removed = 0
    for root, _, files in os.walk("plugins"):
        for f in files:
            if f.endswith(".idjplugin") and f not in keep:
                os.remove(os.path.join(root, f))
                removed += 1
    if removed:
        print(f"== 清理 {removed} 个不再引用的包")

    print("== 完成")


if __name__ == "__main__":
    main()
