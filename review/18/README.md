# 第 18 题　店主语音记账和备料建议

陶仙居鱼籽炸酱面 · T03 · 1.5.0

收店时说出卖了什么、进了多少货，陶仙居将录音转成可核对的收支草稿。试用四份财鱼烧麦和十五斤糯米，确认后看日报、周报，再把天气切换到大雨，逐项核算面条和糯米。30天模拟流水可关闭。离线语音使用Whisper large-v3-turbo [1]，合成录音初测29/30，同组复测30/30，真人噪声待验。账本仅店主电脑保存。

[独立演示 MP4](https://raw.githubusercontent.com/yizhongzhang1227-ops/taoxianju-t03-review/main/review/18/T03-18.mp4)　[实录讲稿](demo.txt)　[交付源代码](https://github.com/yizhongzhang1227-ops/taoxianju-t03-review/tree/7503bf2d87d01360c0207cebe80262f91f883001)　[启动指南](../../README.md)　[模拟样例与测试](../../tests)

## 当场复验

完整下载代码，执行 `python3 server.py`，本机打开 `http://127.0.0.1:18317/owner` 或顾客首页 `/`。本地运行使用 Python 3.9 以上、SQLite 和原生网页。每题使用独立模拟库。演示环境不连接真实支付或第三方外卖。Git 7503bf2d87d01360c0207cebe80262f91f883001 对应参赛源码快照 0ad5569。三个独立测试进程各通过 103 项自动测试，可在项目目录运行 `python3 -B -m unittest discover -s tests`。

- 1:00　先后导入合成的销售、进货录音，核对解析字段。两笔分别识别为四份烧麦销售和十五斤糯米进货。

- 1:08　分别确认两笔记录，回读日报，再切换模拟周报。接口实收48，进货60，页面可切换七天汇总。

- 1:44　改为大雨，对照晴天及大雨的同周数据。系数和面条、鱼籽、糯米克数均可核对。

## 五张实测截图

[前端-1-销售录音](1.png)　
[前端-2-进货录音](2.png)　
[前端-3-日报对照](3.png)　
[后端-1-流水回读](4.png)　
[后端-2-备料复算](5.png)　
 
## AI 使用和出处

[1] OpenAI，Whisper large-v3-turbo（2024），[原模型](https://huggingface.co/openai/whisper-large-v3-turbo)、[MLX Community 转换](https://huggingface.co/mlx-community/whisper-large-v3-turbo)，修订 a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb，mlx-whisper 0.4.3。片中本机实调，需另配权重。

[2] [OpenAI Codex](https://openai.com/codex/)，2026 年辅助开发和测试。未获具体底座版本。

[3] Apple macOS 27.2.1 内置 Tingting，合成普通话解说。语音版本未披露。Playwright 实录，FFmpeg 合成。演示数据均为虚构或授权测试。菜品图使用带标注的 OpenAI ImageGen 示意图，未提供底座版本。详见[项目模型与限制](../../docs/双端大模型与验证.md)。

[30天模拟账本与语音说明](../../docs/18.md)　[销售录音](sale.wav)　[进货录音](purchase.wav)
