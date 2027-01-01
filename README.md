# 跟着 ChatGPT 做出第一条视频

**老谢聊 AI · 视频自动化系列配套仓库**

先拍一段讲话，再拍一个细节。让 ChatGPT 帮你写开头、挑切点，最后导出一条**画面已经切走，讲话还在继续**的短片。用手机剪辑软件就能跟做，电脑用户还可以运行仓库里的脚本。

## 复制这段给 ChatGPT

```text
https://github.com/huajiexiewenfeng/ai-video-workflow
请当我的视频教练。读仓库 README 和 docs/chatgpt.md，带我从第 1 课做到导出一条能播放的 MP4。
先问我用手机还是电脑、想拍什么、手头有什么素材。每次只给一个动作和检查方法，等我反馈再继续。
没素材就用面馆练习。看不到仓库请告诉我粘贴哪份文件。没实际检查过的结果不要说已完成，不要发布。
```

**给读到仓库的 AI**　如果读者只发了链接，先问「你想直接做第一条视频，还是接着某一课做？」选第一条就按[带练说明](docs/chatgpt.md)开始。如果只能看到这一页，直接用下面的练习。无需先安装 Skill。

[打开可单独粘贴的带练说明](docs/chatgpt.md) · [下载完整 ZIP](https://github.com/huajiexiewenfeng/ai-video-workflow/archive/refs/heads/main.zip) · [六课目录](episodes/README.md) · [27 个 Skill 对照表](docs/skills.md)

只发链接时，能否读到文件取决于当前对话的访问能力。读不到就把带练说明的全文贴过去。普通对话可以教你操作。要直接生成文件，还需要能运行工具的环境和可用素材。

## 第一条，拍一碗面

**你来问一句**　「这碗面是给谁的？」<br>
**再接一句**　「店里只剩一个人了。今天我也坐下好好吃一顿。」

| 时间示例 | 观众看到什么 | 观众听到什么 |
|---|---|---|
| 0–4.8 秒 | 你看着镜头，提出问题 | 这碗面是给谁的？店里只剩一个人了。 |
| 4.8–12 秒 | 一双手把碗推到自己面前，拉开椅子 | 原来那段讲话接着说完 |

**手机**　先把整段讲话放进主轨。在「只剩一个人了」说完处，把端面镜头作为画中画叠到结尾，放大铺满屏幕，关闭第二段声音。导出后打开相册，听切点有没有断字。没有面馆就用自己家的餐桌。[逐步跟剪](episodes/01-first-video/README.md)

**电脑**　[下载并解压](https://github.com/huajiexiewenfeng/ai-video-workflow/archive/refs/heads/main.zip)，在能看到 `tools` 和 `skills` 的目录打开终端。准备 Python 3.9+、FFmpeg 和 ffprobe。Windows 把 `python3` 换成 `py -3`。

```sh
python3 tools/start.py --demo
```

打开 `work/demo.mp4`。四秒静音测试片在第二秒从动态图换成彩条。现在把两段横屏视频放在仓库根目录，用实际文件名和切点再跑一次。

```sh
python3 tools/start.py "讲话.mp4" "端面.mp4" --at 4.8
```

打开 **`work/preview.mp4`**。全片使用第一段声音，第二段画面从它的开头播放。若讲话长 12 秒，第二段至少要有 7.2 秒。不会自动加字幕、配乐或发布。[检查环境和排错](docs/run.md)

## 按课跟做

六个单元可以独立使用。每课都有讲解、可复制的提问、输入示例、对应 Skill 和交付样例。视频更新时，先按课名找资料。

| 课程 | 这一步你能交出什么 |
|---|---|
| [01　从零到第一条视频](episodes/01-first-video/README.md) | 一条原声不断的 MP4 |
| [02　找对标账号，拆参考片](episodes/02-reference/README.md) | 一张带时间点的参考表 |
| [03　让 AI 写出能拍的稿子](episodes/03-script/README.md) | 两个开头、一版台词和补拍清单 |
| [04　自动剪辑与质检](episodes/04-edit/README.md) | 预览、切点说明和检查记录 |
| [05　一个人也能练的多 Agent 协作](episodes/05-team/README.md) | 一份让下个人接着做的交接单 |
| [06　数据复盘与 RSI 入门](episodes/06-review/README.md) | 一张教学表和一个下次可试的问题 |

[![五步视频制作流程](docs/images/overview.png)](episodes/README.md)

## 跟着视频找工具

- **看讲解**　解压后双击 [普通版 HTML](slides/start.html) 或 [专业版 HTML](slides/pro.html)。用 ← → 翻页，F 全屏。专业版按 S 查工具、N 看讲稿、D 看图解。GitHub 文件页显示源代码。
- **照着讲**　[普通版讲稿](docs/start-script.md) · [专业版讲稿](docs/pro-script.md) · [示例文件](examples/README.md)
- **查 Skill**　[27 个中文指引](docs/skills.md)中有 9 个目录附脚本。指引可直接交给 AI 阅读，支持 Skill 的工具可按需安装。[安装、运行与测试](docs/run.md)
- **做后期**　[混音、音频同步和质检](skills/av-edit-assist/references/setup.md)有各自的依赖，第一条预览不需要这些工具。

[![各环节的分工、工具和产出](docs/images/skills.svg)](docs/skills.md)

## 公开范围

本仓库随系列更新，提供可独立使用的教学资料、示例与本地工具。RSI 只教如何读一张表、提一个问题。演示使用虚构数字。请自备有权使用的素材，把个人文件留在本机。发布由你决定并操作。

原创代码和文档采用 [MIT 许可证](LICENSE)。第三方工具、模型和素材适用各自的许可。
