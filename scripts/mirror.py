#!/usr/bin/env python3
"""镜像 feyakit 的 iDuanJu 订阅源。

产物：
  curated.json        书源（原样镜像，已由上游四步验证）
  subscription.json   插件订阅（重写 manifest 相对路径，保证从本仓可下载）
  plugins/own/*.idjplugin      自有插件包
  plugins/packages/*.idjplugin 上游插件包

关键：订阅里的 manifest 是相对路径，iDuanJu 会按订阅地址的同级目录下载，
      所以包必须一起镜像，且路径结构保持一致。
"""
import json, os, sys, time, urllib.request, urllib.error, concurrent.futures as cf

GH_API = "https://api.github.com/repos/feyakit"
RAW = "https://raw.githubusercontent.com/feyakit/idj-plugins/main"
RAW_PROXY = "https://gh-proxy.org/https://raw.githubusercontent.com/feyakit/idj-plugins/main"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if TOKEN.startswith("Ghp_"):
    TOKEN = "g" + TOKEN[1:]

HEADERS = {"User-Agent": "idj-sources-mirror"}
if TOKEN:
    HEADERS["Authorization"] = "Bearer " + TOKEN


def get(url, binary=False, retries=2):
    """先直连，失败后走 gh-proxy 回退（本地测试环境 raw 可能不通）"""
    candidates = [url]
    if RAW in url:
        candidates.append(url.replace(RAW, RAW_PROXY))
    last = None
    for u in candidates:
        for i in range(retries):
            try:
                req = urllib.request.Request(u, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
                return data if binary else data.decode("utf-8")
            except Exception as e:
                last = e
                time.sleep(1.0)
    raise RuntimeError(f"GET {url} 失败: {last}")


def fetch_list(repo, path):
    """列目录，走 API（raw 拉不了目录）"""
    out, page = [], 1
    while True:
        url = f"{GH_API}/{repo}/contents/{path}?per_page=100&page={page}"
        d = json.loads(get(url))
        if not isinstance(d, list) or not d:
            break
        out += [(x["name"], x["size"]) for x in d if x["type"] == "file"]
        if len(d) < 100:
            break
        page += 1
    return out


def main():
    print("== 1. 书源 curated.json")
    try:
        curated = get(RAW.replace("idj-plugins", "idj-booksource") + "/curated.json")
        json.loads(curated)  # 校验
        os.makedirs(".", exist_ok=True)
        open("curated.json", "w", encoding="utf-8").write(curated)
        print(f"   OK {len(curated)} 字节, {len(json.loads(curated))} 条源")
    except Exception as e:
        print(f"   ❌ {e}")
        sys.exit(1)

    print("== 2. 插件订阅")
    try:
        sub_text = get(RAW + "/subscription.json")
        sub = json.loads(sub_text)
        print(f"   上游 {len(sub.get('plugins', []))} 个插件")
    except Exception as e:
        print(f"   ❌ {e}")
        sys.exit(1)

    print("== 3. 插件包")
    want = {"own", "packages"}
    plan = []
    for d in want:
        try:
            files = fetch_list("idj-plugins", d)
            for name, size in files:
                if name.endswith(".idjplugin"):
                    plan.append((d, name, size))
        except Exception as e:
            print(f"   列目录 {d} 失败: {e}")

    print(f"   待下载 {len(plan)} 个, 共 {sum(p[2] for p in plan)/1024:.0f} KB")

    def dl(item):
        d, name, _ = item
        os.makedirs(os.path.join("plugins", d), exist_ok=True)
        p = os.path.join("plugins", d, name)
        try:
            data = get(f"{RAW}/{d}/{name}", binary=True)
            if len(data) < 100:
                return (name, "太小，疑似错误页")
            open(p, "wb").write(data)
            # 校验是合法 JSON 包
            json.loads(data.decode("utf-8"))
            return (name, None)
        except Exception as e:
            return (name, str(e)[:80])

    ok, bad = 0, []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for name, err in ex.map(dl, plan):
            if err:
                bad.append((name, err))
            else:
                ok += 1
    print(f"   ✅ {ok} 个成功, {len(bad)} 个失败")
    for n, e in bad[:10]:
        print(f"      {n}: {e}")

    print("== 4. 重写订阅（manifest 指向 plugins/ 目录）")
    for p in sub.get("plugins", []):
        m = p.get("manifest", "")
        if m.startswith("own/"):
            p["manifest"] = f"plugins/own/{os.path.basename(m)}"
        elif m.startswith("packages/"):
            p["manifest"] = f"plugins/packages/{os.path.basename(m)}"
    sub["name"] = sub.get("name", "iDuanJu 插件") + "（StudyOnway 镜像）"
    open("subscription.json", "w", encoding="utf-8").write(
        json.dumps(sub, ensure_ascii=False, indent=1))
    print(f"   写出 subscription.json, {len(sub['plugins'])} 条")

    print("== 5. 自检")
    missing = []
    for p in sub["plugins"]:
        m = p["manifest"]
        if not os.path.exists(m):
            missing.append((p["id"], m))
    if missing:
        print(f"   ⚠️ {len(missing)} 个条目缺包:")
        for i, m in missing[:10]:
            print(f"      {i} -> {m}")
        sys.exit(1)
    print("   ✅ 全部 manifest 可解析到本地文件")


if __name__ == "__main__":
    main()
