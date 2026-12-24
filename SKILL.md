---
name: kitt-ios-app-browse
description: >-
  Open any installed iOS app on a real iPhone via WebDriverAgent (WDA), browse pages by
  accessibility label or coordinates, swipe, inspect the UI hierarchy, capture high-resolution
  PNG screenshots, and execute JSON browse plans with a manifest receipt. Use when asked to
  open an iOS app on a real device, navigate pages, inspect UI elements, or capture screenshots.
metadata:
  version: "1.0.0"
---

# kitt-ios-app-browse

基于已就绪的 WDA HTTP 服务（默认 `http://127.0.0.1:8100`），按任务打开任意已装 iOS App、读取无障碍元素树、执行点击/滑动并保存高清截图与结构化 `manifest.json`。

## 前置依赖

确保 WDA 已就绪（可使用 `kitt-ios-connect` 的 `ios_connect.py ensure --json` 先行验活）。

## 快速命令

```bash
SCRIPT=~/.agents/skills/kitt-ios-app-browse/scripts/ios_browse.py

# 1. 查看 WDA 状态与当前活跃会话
python3 "$SCRIPT" status

# 2. 激活/打开目标 App
python3 "$SCRIPT" open --bundle-id com.apple.Preferences

# 3. 读取当前页面无障碍树（--summary 提取去重标签，--out 保存完整 XML）
python3 "$SCRIPT" source --summary --out /tmp/page.xml

# 4. 点击（优先按 label 匹配中心点，或按逻辑坐标 x,y）
python3 "$SCRIPT" tap --label "通用"
python3 "$SCRIPT" tap --x 214 --y 860

# 5. 按屏幕比例平滑滑动
python3 "$SCRIPT" swipe --direction up

# 6. 抓取全屏高清截图
python3 "$SCRIPT" screenshot --out /tmp/screen.png

# 7. 按 JSON 计划批量执行浏览与截图并输出 manifest.json
python3 "$SCRIPT" run-plan --plan ./plan.json --out-dir ./output/
```

`run-plan` 步骤格式说明见 [references/plan-schema.md](./references/plan-schema.md)。

## 操作准则

- **优先无障碍标签**：点击前先读 `source --summary`，按 `label`/`name` 匹配节点中心点，减少硬编码坐标失效。
- **动作后回读验证**：每次点击或滑动后适当等待动画结束，再抓取 `source` 或 `screenshot` 核验页面已切换。
- **安全边界**：默认用于只读浏览与视觉截图留证；严禁在无明确授权下输入账号密码、短信验证码、支付/交易密码，或触发转账/下单/删除等不可逆操作。
