# 第 19 题　外卖评价回复助手

陶仙居鱼籽炸酱面 · T03 · 1.5.0

一条“味道不错但漏了烧麦”的投诉，不该埋在好评里。导入50条模拟样例后可筛查三类评价，差评优先提醒。演示新增三条，保存草稿再查看确认标记，只有店主确认才归档并提供复制入口。规则冻结后另测50条，47条正确。可选DeepSeek V4.1 Flash 1214 [1] 仅接收问题标签，片中使用本地模板，不自动向平台发出。

[独立演示 MP4](https://raw.githubusercontent.com/yizhongzhang1227-ops/taoxianju-t03-review/main/review/19/T03-19.mp4)　[实录讲稿](demo.txt)　[交付源代码](https://github.com/yizhongzhang1227-ops/taoxianju-t03-review/tree/7503bf2d87d01360c0207cebe80262f91f883001)　[启动指南](../../README.md)　[模拟样例与测试](../../tests)

## 当场复验

完整下载代码，执行 `python3 server.py`，本机打开 `http://127.0.0.1:18317/owner` 或顾客首页 `/`。本地运行使用 Python 3.9 以上、SQLite 和原生网页。每题使用独立模拟库。演示环境不连接真实支付或第三方外卖。Git 7503bf2d87d01360c0207cebe80262f91f883001 对应参赛源码快照 0ad5569。三个独立测试进程各通过 103 项自动测试，可在项目目录运行 `python3 -B -m unittest discover -s tests`。

- 0:51　查看50条样例，再批量导入三种评价。三类计数更新，新增漏送进入差评清单。

- 1:14　改写漏送回复并保存，查看确认标志，再按店主确认。编号53从未确认变成已确认，另两条未处理，结果仅本机归档。

- 1:00　提交含漏送的评价，查看提醒区域及优先处理清单。界面显示新增差评提醒，可以定位对应编号。

## 五张实测截图

[前端-1-五十条样例](1.png)　
[前端-2-粘贴评价](2.png)　
[前端-3-差评提醒](3.png)　
[后端-1-确认前回读](4.png)　
[后端-2-归档核对](5.png)　
 
## AI 使用和出处

[1] [DeepSeek V4.1 Flash 1214](https://api-docs.deepseek.com/zh-cn/news/news261214/)，2026，赛事接口 deepseek-v4.1-flash-1214。可选用于点餐推荐、店长建议和评价草稿。视频演练关闭联网推理，会员和核销使用本地规则。

[2] [OpenAI Codex](https://openai.com/codex/)，2026 年辅助开发和测试。未获具体底座版本。

[3] Apple macOS 27.2.1 内置 Tingting，合成普通话解说。语音版本未披露。Playwright 实录，FFmpeg 合成。演示数据均为虚构或授权测试。菜品图使用带标注的 OpenAI ImageGen 示意图，未提供底座版本。详见[项目模型与限制](../../docs/双端大模型与验证.md)。

[评价样例与误判说明](../../docs/19.md)
