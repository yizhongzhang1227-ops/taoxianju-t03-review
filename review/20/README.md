# 第 20 题　鱼籽炸酱面门店海报和图文

陶仙居鱼籽炸酱面 · T03 · 1.5.0

围绕鱼籽炸酱面与财鱼烧麦，以“一拌一蒸”组织两张A2竖版海报、一套A3菜单和六张小红书图文。试把热干面改价并将烧麦标售罄，再生成当日全图菜单，能直接核对新价。提供可编辑SVG、PDF、PNG和文案。菜品图为OpenAI ImageGen [1] 生成示意，均已标识。价格为示例，正式印刷需先打样。

[独立演示 MP4](https://raw.githubusercontent.com/yizhongzhang1227-ops/taoxianju-t03-review/main/review/20/T03-20.mp4)　[实录讲稿](demo.txt)　[交付源代码](https://github.com/yizhongzhang1227-ops/taoxianju-t03-review/tree/7503bf2d87d01360c0207cebe80262f91f883001)　[启动指南](../../README.md)　[模拟样例与测试](../../tests)

## 当场复验

完整下载代码，执行 `python3 server.py`，本机打开 `http://127.0.0.1:18317/owner` 或顾客首页 `/`。本地运行使用 Python 3.9 以上、SQLite 和原生网页。每题使用独立模拟库。演示环境不连接真实支付或第三方外卖。Git 7503bf2d87d01360c0207cebe80262f91f883001 对应参赛源码快照 0ad5569。三个独立测试进程各通过 103 项自动测试，可在项目目录运行 `python3 -B -m unittest discover -s tests`。

- 0:54　浏览两款A2海报与A3全图菜单，修改供应后重排。两张竖版海报分别展示双招牌，菜单出现新价格和售罄提示。

- 1:38　切换小红书页，逐张查看封面及五张内容图。依次可见六张图片、独立正文及复制入口。

- 1:01　对照图面标注和服务端逐个源文件读取结果。海报、菜单和六张社交图文可见AI标识。

## 五张实测截图

[前端-1-面条海报](1.png)　
[前端-2-烧麦海报](2.png)　
[前端-3-六张图文](3.png)　
[后端-1-后台改价](4.png)　
[后端-2-重排菜单](5.png)　
 
## AI 使用和出处

[1] OpenAI 内置 ImageGen，2026 年制作菜品示意图，工具未报告底座版本和权重。见[图像提示词记录](../../docs/AI-images.md)。

[2] [OpenAI Codex](https://openai.com/codex/)，2026 年辅助开发和测试。未获具体底座版本。

[3] Apple macOS 27.2.1 内置 Tingting，合成普通话解说。语音版本未披露。Playwright 实录，FFmpeg 合成。演示数据均为虚构或授权测试。菜品图使用带标注的 OpenAI ImageGen 示意图，未提供底座版本。详见[项目模型与限制](../../docs/双端大模型与验证.md)。

[海报、菜单、图文及全部可编辑源文件](../../web/print/)　[印刷和发布说明](../../docs/20.md)
