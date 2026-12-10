# idj-sources · iDuanJu 订阅源镜像

[![sync](https://github.com/StudyOnway/idj-sources/actions/workflows/sync.yml/badge.svg)](https://github.com/StudyOnway/idj-sources/actions/workflows/sync.yml)

iDuanJu（i短剧）**书源**与**插件订阅**的自动镜像。上游来自 [feyakit](https://github.com/feyakit)，每日同步。

---

## 订阅地址

### ① 书源

```
https://raw.githubusercontent.com/StudyOnway/idj-sources/main/curated.json
```

> **国内网络若拉不到 `raw.githubusercontent.com`**，用这条等价地址：
> ```
> https://gh-proxy.org/https://raw.githubusercontent.com/StudyOnway/idj-sources/main/curated.json
> ```

### ② 插件订阅

```
https://raw.githubusercontent.com/StudyOnway/idj-sources/main/subscription.json
```

或在 App 里填：
```
https://gh-proxy.org/https://raw.githubusercontent.com/StudyOnway/idj-sources/main/subscription.json
```

---

## 镜像内容

| 项 | 数量 | 说明 |
|---|---|---|
| 书源 | **44** 条 | 上游四步验证后剩下的可用源（原始候选 2235 条，淘汰率 98%） |
| 插件 | **68** 个 | 短剧 12 · 视频 34 · 漫画 16 · 音乐 5 · 小说 1 |
| 插件包 | **78** 个 | `plugins/own/` 10 个自有 + `plugins/packages/` 68 个上游 |

目录结构：

```
curated.json          书源（Legado 格式，iDuanJu 直接兼容）
subscription.json     插件订阅清单
plugins/
  own/*.idjplugin     feyakit 自有维护的插件
  packages/*.idjplugin 上游同步的插件
scripts/mirror.py     同步脚本
```

---

## 为什么需要镜像

1. **上游抖动时可用** —— 上游仓库改名、删除或临时不可达，你的订阅不会断
2. **订阅地址稳定** —— 换上游不用重新在 App 里改地址
3. **包与清单一起落盘** —— 订阅里 `manifest` 是相对路径，包必须同源托管，镜像保证二者始终一致

---

## 同步机制

- **频率**：每天 UTC 20:47（北京时间 04:47），错开上游 03:37 的同步时间
- **方式**：GitHub Actions 拉取上游 → 校验 → 提交
- **自检**：同步后会验证 `subscription.json` 里每个 `manifest` 都能对应到本地文件，缺包直接失败（不发布残缺版本）

手动触发：Actions → **Mirror idj sources** → Run workflow

---

## 上游来源

| 上游 | 说明 |
|---|---|
| [feyakit/idj-booksource](https://github.com/feyakit/idj-booksource) | 书源：镜像公开 Legado 合集 + 四步验证（不存正文） |
| [feyakit/idj-plugins](https://github.com/feyakit/idj-plugins) | 插件订阅源 + 自有插件 |
| [my-name-is-alan/iDuanJu](https://github.com/my-name-is-alan/iDuanJu) | App 本体（GPL-3.0） |

**四步验证**指：搜索 → 详情 → 目录 → 正文，四步全过才算可用。上游实测淘汰分布：

| 原因 | 条数 |
|---|---|
| 站点已死/打不开 | 1144 |
| 搜索解析不出书 | 635 |
| 规则过期 | 259 |
| Cloudflare/人机验证 | 148 |
| 正文过短 | 4 |
| **四步全过** | **44** |

---

## 声明

本仓库仅**镜像**上游已公开的订阅清单，不包含、不托管任何正文内容。所有源与插件版权归原作者。上游均为 MIT / 各自许可，请遵循其条款使用。
