# idj-sources · iDuanJu 订阅源镜像

[![sync](https://github.com/StudyOnway/idj-sources/actions/workflows/sync.yml/badge.svg)](https://github.com/StudyOnway/idj-sources/actions/workflows/sync.yml)

iDuanJu（i短剧）**书源**与**插件订阅**的自动合并镜像。以官方源为主，feyakit 为补充，每日同步。

---

## 订阅地址

### ① 书源（44 条）

```
https://raw.githubusercontent.com/StudyOnway/idj-sources/main/curated.json
```

> 国内网络拉不到 `raw.githubusercontent.com` 时用这条：
> ```
> https://gh-proxy.org/https://raw.githubusercontent.com/StudyOnway/idj-sources/main/curated.json
> ```

### ② 插件订阅（70 个）

```
https://raw.githubusercontent.com/StudyOnway/idj-sources/main/subscription.json
```

或走代理：
```
https://gh-proxy.org/https://raw.githubusercontent.com/StudyOnway/idj-sources/main/subscription.json
```

---

## 镜像内容

| 项 | 数量 |
|---|---|
| 书源 | **44** 条 |
| 插件 | **70** 个 |
| 插件包 | **70** 个 |

插件类型分布：

| 类型 | 数量 |
|---|---|
| 长视频 video | 34 |
| 漫画 comic | 16 |
| 短剧 shortdrama | 14 |
| 音乐 music | 5 |
| **小说 novel** | **1**（番茄小说） |

---

## 合并策略

两个上游按 **插件 id 去重，版本号高的胜出**；版本相同时官方优先。

| 上游 | 优先级 | 贡献 |
|---|---|---|
| [`my-name-is-alan/idj-plugins`](https://github.com/my-name-is-alan/idj-plugins)（官方 ★92） | 1 | **61 个** |
| [`feyakit/idj-plugins`](https://github.com/feyakit/idj-plugins) | 2 | **9 个**（版本更高者） |

**feyakit 胜出的 9 个**（因为它自己维护得更新）：

| 插件 | 官方 | feyakit |
|---|---|---|
| QQ 音乐 | 1.0.1 | **1.0.2** |
| 全平台音乐目录（洛雪伴侣） | 1.0.1 | **1.0.2** |
| 汽水音乐 | 1.0.2 | **1.0.3** |
| 酷狗音乐 | 1.0.0 | **1.0.1** |
| SOOP 短视频 | 1.0.0 | **1.0.1** |
| SOOP | 1.0.0 | **1.0.1** |
| SOOP 录播 | 1.0.0 | **1.0.1** |
| CAM4 | 1.0.0 | **1.0.1** |
| Komikindo | 1.0.0 | **1.0.1** |

> 其余同名插件官方更新，例如红果短剧：官方 **2.0.20** vs feyakit 2.0.5。

书源仅来自 [`feyakit/idj-booksource`](https://github.com/feyakit/idj-booksource)，因为它做过**四步验证**（搜索 → 详情 → 目录 → 正文全过才收录）。

---

## 目录结构

```
curated.json                    书源（Legado 格式）
subscription.json               合并后的插件订阅
plugins/
  official/*.idjplugin          来自官方的 61 个
  feyakit/*.idjplugin           来自 feyakit 的 9 个（版本更高）
scripts/mirror.py               同步脚本
```

订阅里 `manifest` 为相对路径（如 `plugins/official/fanqie.idjplugin`），App 会按订阅地址同级目录下载，故包与本清单同源托管。

---

## 同步机制

- **频率**：每天 UTC 20:47（北京时间 04:47）
- **自检**：
  - 每个包校验为合法 JSON、大小合理
  - `subscription.json` 中每个 `manifest` 必须能对应到本地文件，否则失败不发布
  - 自动清理不再被引用的旧包
- **手动触发**：Actions → **Mirror idj sources** → Run workflow

---

## 生态现状备忘

截至 2026-12-10，社区里 **`type: novel` 的插件只有 1 个**（番茄小说，纯文字只读，无 `audioPlay`）。

**目前还没有任何带听书（`audioPlay`）能力的插件** —— 有声书需要走 `type: novel` + `capabilities: audioPlay`，是个空位。

---

## 声明

本仓库仅镜像上游已公开的订阅清单与插件包，不包含、不托管任何正文或音视频内容。所有源与插件版权归原作者，请遵循各自许可条款。
