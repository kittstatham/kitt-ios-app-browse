---
name: kitt-ios-app-browse
description: >-
  Open any installed iOS app on a real iPhone via WebDriverAgent (WDA), browse pages by
  accessibility label or coordinates, swipe, inspect the UI hierarchy, capture high-resolution
  PNG screenshots, and execute JSON browse plans with a manifest receipt. Use when asked to
  open an iOS app on a real device, navigate pages, inspect UI elements, or capture screenshots.
metadata:
  version: "1.1.0"
---

# kitt-ios-app-browse

基于已就绪的 WDA HTTP 服务（默认 `http://127.0.0.1:8100`），按任务打开任意已装 iOS App、读取无障碍元素树、执行点击/滑动并保存高清截图与结构化 `manifest.json`。

## 前置环境与不满足时的引导

- **单机完整前置链路**：macOS + Xcode 签名运行 WebDriverAgent（WDA）+ iPhone 开启「开发者模式」与「UI 自动化」+ `8100` 端口转发（推荐配合 `kitt-ios-connect` 的 `ios_connect.py ensure --json` 验活）。
- **共享测试机场景**：若由公用 Mac 挂载真机并对外提供 WDA 服务，可通过顶层参数 `--wda-url http://<host>:8100` 连接。
- **AI 执行引导规则**：
  - 首次使用或遇到连接异常时，**先执行 `doctor` 子命令自检**。
  - 若 `doctor` 提示非 macOS 且未提供远端 `--wda-url`、或 `8100` 端口不可达、或提示 iPhone 锁屏，**直接按返回的 `hints` 向用户清晰说明缺失项与处理步骤**，不要反复盲目重试操作命令。

## 快速命令

```bash
# 将 <skill-dir> 替换为本 Skill 的实际安装目录（如 ~/.agents/skills/kitt-ios-app-browse）
SCRIPT="<skill-dir>/scripts/ios_browse.py"

# 1. 一键环境自检（检查 Python、系统平台、WDA 连通性与真机会话）
python3 "$SCRIPT" doctor

# 2. 查看 WDA 状态与当前活跃会话
python3 "$SCRIPT" status

# 3. 激活/打开目标 App
# 常见系统 App：系统设置 com.apple.Preferences、Safari com.apple.mobilesafari
# 业务 App bundleId 可向开发/测试确认，或在 macOS 用 ideviceinstaller / go-ios 查看
python3 "$SCRIPT" open --bundle-id com.apple.Preferences

# 4. 读取当前页面无障碍树（--summary 提取去重标签，--out 保存完整 XML）
python3 "$SCRIPT" source --summary --out /tmp/page.xml

# 5. 点击（优先按 label 匹配中心点，或按逻辑坐标 x,y）
python3 "$SCRIPT" tap --label "通用"
python3 "$SCRIPT" tap --x 214 --y 860

# 6. 按屏幕比例平滑滑动
python3 "$SCRIPT" swipe --direction up

# 7. 抓取全屏高清截图
python3 "$SCRIPT" screenshot --out /tmp/screen.png

# 8. 按 JSON 计划批量执行浏览与截图并输出 manifest.json
python3 "$SCRIPT" run-plan --plan ./plan.json --out-dir ./output/
```

`run-plan` 步骤格式说明见 [references/plan-schema.md](./references/plan-schema.md)。

## 操作准则

- **优先无障碍标签**：点击前先读 `source --summary`，按 `label`/`name` 匹配节点中心点，减少硬编码坐标失效。
- **动作后回读验证**：每次点击或滑动后适当等待动画结束，再抓取 `source` 或 `screenshot` 核验页面已切换。
- **安全边界**：默认用于只读浏览与视觉截图留证；严禁在无明确授权下输入账号密码、短信验证码、支付/交易密码，或触发转账/下单/删除等不可逆操作。
