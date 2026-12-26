# JSON 浏览计划格式（`plan.json`）

`ios_browse.py run-plan --plan plan.json --out-dir ./out` 按顺序执行 `steps` 数组，并在 `out-dir` 下生成 `manifest.json`。

## 示例

```json
{
  "name": "sample-ios-browse",
  "bundleId": "com.example.app",
  "steps": [
    { "action": "open", "bundleId": "com.example.app" },
    { "action": "wait", "seconds": 2.5 },
    { "action": "screenshot", "file": "01-home.png" },
    { "action": "source", "file": "01-home.xml" },
    { "action": "tap", "label": "发现", "optional": false },
    { "action": "wait", "seconds": 1.5 },
    { "action": "screenshot", "file": "02-discover.png" },
    { "action": "swipe", "direction": "up" },
    { "action": "wait", "seconds": 1.0 },
    { "action": "screenshot", "file": "03-discover-scroll.png" }
  ]
}
```

## 支持的 `action`

| action | 必填字段 | 可选字段 | 说明 |
| :--- | :--- | :--- | :--- |
| `open` | `bundleId` | - | 激活目标 App（自动复用或新建 WDA 会话） |
| `wait` | `seconds` | - | 等待页面加载或动画结束 |
| `tap` | `label` 或 `x`+`y` | `exact`（默认 false）、`optional`（默认 false）、`preferBottom`（默认 false） | 点击匹配元素中心点或指定逻辑坐标；`preferBottom` 按真机屏幕高度底部约 22% 区域优先匹配（自动适配各尺寸 iPhone） |
| `swipe` | `direction`（`up`/`down`/`left`/`right`） | - | 按屏幕比例平滑滑动 |
| `screenshot` | `file` | - | 抓取全屏 PNG 存入 `out-dir/file` |
| `source` | `file` | - | 抓取无障碍树 XML 存入 `out-dir/file` |

## 安全红线

- 只在明确授权的页面范围内执行只读浏览。
- 严禁在 `plan.json` 中存放密码、验证码或支付操作步骤。
