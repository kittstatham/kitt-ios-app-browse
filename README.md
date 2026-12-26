<div align="center">

# kitt-ios-app-browse

**给 AI 用的 iOS 真机应用浏览与截图 Skill：直连 WDA 打开任意 App、读元素树并点击滑动，输出高清截图与 JSON 清单回执，开箱即用。**

[![Version](https://img.shields.io/badge/version-v1.1.0-1d4ed8?style=flat-square)](./SKILL.md)
[![Runtime](https://img.shields.io/badge/python-%E2%89%A53.9-0f2a52?style=flat-square)](./scripts/ios_browse.py)
[![Dependencies](https://img.shields.io/badge/external%20dependencies-0-059669?style=flat-square)](./scripts/ios_browse.py)
[![License](https://img.shields.io/badge/license-MIT-3b82f6?style=flat-square)](./LICENSE)

</div>

---

直接让 AI 通过裸 WDA HTTP 接口操控 iPhone 真机，经常遇到三个麻烦：会话 ID 容易失效或反复重建、硬编码坐标换台机型或改版就点偏、多页面浏览和截图散落各处没有统一索引。

这个 Skill 的做法很简单：**把 WDA 会话复用、无障碍标签定位、按比例滑屏、全屏截图与 JSON 批量计划收成一个零依赖 Python 标准库脚本（`ios_browse.py`）**。全程直连本地 `8100` 端口离线运行，每次交互都能回读元素树核验，并自动输出高清 PNG 与结构化 `manifest.json` 回执。

---

## 能解决什么问题

- **标签优先、少踩坐标坑**：支持先读取无障碍树摘要，再按 `label`/`name` 自动计算中心点点击（可选底部导航优先），大幅减少分辨率变化导致的误点。
- **单步探索与批量巡检兼顾**：既可交互式执行 `open / source / tap / swipe / screenshot`，也能把固定路径写成 `plan.json` 交给 `run-plan` 一键跑完并生成清单回执。
- **开箱即用、零外部依赖**：核心脚本仅使用 Python 3 标准库，无需 `pip install` 第三方包，离线环境连上本地 WDA 即可工作。
- **默认只读与明确安全红线**：聚焦页面浏览、元素检查与截图留证，不处理密码、验证码或支付等不可逆操作，每步执行结果均可追踪核验。

---

## 工作流程

```mermaid
flowchart LR
    A["确认 WDA 就绪"] --> B["激活目标 App<br/>open"]
    B --> C["读取元素树<br/>source --summary"]
    C --> D{"选择操作方式"}
    D -->|"交互探索"| E["按标签点击或滑屏<br/>tap / swipe"]
    D -->|"批量巡检"| F["执行 JSON 计划<br/>run-plan"]
    E --> G["截图并回读核验<br/>screenshot"]
    F --> H["落盘 PNG 与 manifest.json"]
    G --> H
```

---

## 支持命令

| 命令 | 适用场景 | 核心行为 |
|---|---|---|
| `doctor` | 首次上手或异常排查 | 检查 Python、系统平台、WDA `8100` 连通性与真机会话，异常时输出中文排查指引 |
| `status` | 执行前检查通道与会话 | 查询 WDA `/status` 并返回当前就绪状态与 `sessionId` |
| `open` | 切换或拉起目标应用 | 按 `--bundle-id` 激活已安装的 iOS App |
| `source` | 查看页面结构与可点文字 | 读取当前界面无障碍树，`--summary` 提取去重标签列表 |
| `tap` | 点击按钮、Tab 或指定位置 | 优先按 `--label` 定位中心点，也支持 `--x` / `--y` 逻辑坐标 |
| `swipe` | 列表翻页或横向切屏 | 按真机窗口尺寸比例平滑滑动（`up / down / left / right`） |
| `screenshot` | 页面留证与视觉验收 | 抓取当前全屏高清 PNG 截图保存到指定路径 |
| `run-plan` | 固定多页巡检与回归采样 | 按 JSON 步骤顺序执行并输出汇总回执 `manifest.json` |

默认优先采用「`open` → `source --summary` → `tap --label` → `screenshot`」的回读验证节奏；批量计划字段定义见 [references/plan-schema.md](./references/plan-schema.md)。

---

## 使用前准备与团队分发注意

- **前置环境要求**：单机跑通需准备 **macOS + Xcode 签名运行 WDA + iPhone 开启开发者模式与 UI 自动化 + `8100` 端口转发**（或通过 `--wda-url` 连接团队共享测试机）；Windows 仅在连接远端共享 WDA 时可用。
- **团队分发提醒**：若本仓库为私有（`PRIVATE`）状态，同事直接复制 GitHub 安装链接会拉取失败；请先为同事开通仓库访问权限，或由管理员打包压缩包 / 同步至内网仓库，并建议随 `kitt-ios-connect` 一并分发。
- **首次上手建议**：先让 AI 执行一次 `doctor` 自检确认环境就绪，看到 `"ok": true` 后再开始打开 App 和截图。

---

## 安装与使用

无需手动敲命令，直接复制下面任意一段发给 AI 即可（支持 Antigravity / Claude Code / Codex，本机需已安装 Python 3 且真机 WDA `127.0.0.1:8100` 就绪）：

**首次安装并打开 App 截图**

```text
请帮我安装 Skill：
https://github.com/kittstatham/kitt-ios-app-browse
装好后用它帮我在真机上打开系统设置，
读取当前页面元素并截一张高清图给我。
```

**按页面文字导航与核验**

```text
用 kitt-ios-app-browse 打开指定 App，
先读一遍当前页面的无障碍标签，
点进「通用」页面后滑屏并截图核验结果。
```

**按计划批量巡检并出清单**

```text
用 kitt-ios-app-browse 写一份浏览计划，
依次访问目标 App 的几个核心标签页，
跑完后把截图和 manifest.json 清单发我。
```

---

## 目录结构

```text
kitt-ios-app-browse/
├── SKILL.md                       # Skill 主入口：命令速查、操作准则与安全边界
├── README.md                      # 能力说明与安装使用指南
├── LICENSE                        # MIT 许可
├── .gitignore                     # 排除缓存、截图与临时清单文件
├── scripts/
│   └── ios_browse.py              # 零依赖 Python 脚本（8 个真机浏览子命令）
└── references/
    └── plan-schema.md             # run-plan 的 JSON 浏览计划字段规范
```

---

## 什么时候不用它

- USB 真机还没连通、开发者模式或 WDA `8100` 端口尚未就绪时（请先使用连接保活类 Skill 排查通断）
- 目标设备是 Android 手机，或只需要在 iOS 模拟器（Simulator）中调试时
- 需要自动输入账号密码、短信验证码，或触发支付、下单、转账、删除等高风险不可逆操作时

---

## 开源授权

本项目基于 [MIT License](./LICENSE) 开源，可自由使用、修改与商用，保留版权声明即可。
