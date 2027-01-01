# AI 视频自动化 · 老谢聊 AI

**一条片剪完，下一条还要从头教 AI 吗？** 这套实战把一次剪辑里的判断留下来。从听出一句话的转折、找到换画面的时机，到确认发对版本，再用数据决定下一条改哪里。

**[下载全部资料 ZIP](https://github.com/huajiexiewenfeng/ai-video-workflow/archive/refs/heads/main.zip)**　·　[27 份 Skill 对照表](docs/skills.md)　·　[普通版口播稿](docs/start-script.md)　·　[专业版口播稿](docs/pro-script.md)　·　[跟做示例](examples/)

[![从找风格、换内容、发出去、再试一次，到把经验带回下一轮选题](docs/images/overview.png)](https://github.com/huajiexiewenfeng/ai-video-workflow/archive/refs/heads/main.zip)

## 下载后能直接用吗？

**27 个 Skill 都有中文任务指引，其中 9 个目录带脚本。** 可以让支持 Skill 的 AI 按规则做选题、写稿、分镜和复审。用 Python 3.9+ 就能试跑下面的本地流程，无需账号、模型或网络。实际剪视频另需 FFmpeg。

在解压后的仓库根目录打开终端，运行一条命令。Windows 可用 `py -3` 替换 `python3`。

```sh
python3 tools/demo.py --out work/first
```

打开 `work/first`，查看选片结果 `ranking.json`、带时码字幕 `text/cues.json`、文稿 `text/text.txt`、分句单 `voice.json` 和复盘 `review.txt`。测试使用教学数据，重复运行请换新目录。只看测试结果可省略 `--out work/first`。

### 换成你的两个镜头

准备一段带声音的讲话视频和一段够长的空镜。装好带 libx264 的 FFmpeg 和 ffprobe，加入 PATH。把示例文件名换成自己的文件名。

```sh
python3 skills/av-reference-cut/scripts/preview.py "讲话.mp4" "街景.mp4" --at 4.8 --out "预览.mp4"
```

得到一条横屏 MP4。第 4.8 秒换画面，声音仍是第一段的讲话。切点按你的句子调整。空镜不够长时会提示换素材，不会偷偷定格或重复。想先用测试图试剪，安装 Pillow 后运行 `python3 tools/demo.py --media --out work/media`，再打开 `work/media/preview.mp4`。

### 安装到自己的 AI 工具

以 Codex 为例，先查看，再按需安装。也可以只复制所需的完整目录。安装器校验文件，遇到同名目录会停下，不改动已有 Skill。

```sh
python3 tools/kit.py
python3 tools/kit.py video-topic-brief av-reference-cut --target ~/.codex/skills
python3 tools/kit.py video-topic-brief av-reference-cut --target ~/.codex/skills --apply
```

让工具重新发现技能后试一句「用 $av-reference-cut 读取我提供的字幕和两个镜头，找一个不截断原意的切点，先给我看预览」。[查看每项功能、本机对应关系和依赖](docs/run.md)。

## 第一次来，先打开讲解

点上方 **下载全部资料 ZIP**，解压后双击文件。两套讲解都能离线翻页，浏览器即可播放。GitHub 文件页显示 HTML 源码。

| 你想看什么 | 解压后打开 | 可以跟着做 |
|---|---|---|
| 用自己的素材学一次转场 | [slides/start.html](slides/start.html) | 从找风格到再试一次，五步走完 |
| 一个团队怎么分工、交片、复盘 | [slides/pro.html](slides/pro.html) | 20 页正文、8 张图解、逐页讲稿和两个互动案例 |
| 视频中的 Skill 在哪里 | [docs/skills.md](docs/skills.md) | 25 个片中名称逐项对应，另附选题五问与数据复盘 |

两版通用　**← →** 翻页　**1–5** 选章节　**0** 总图　**F** 全屏<br>
专业版　**K** 分工全景　**S** Skill 索引　**N** 讲稿　**D** 图解　**G** 目录

> **录屏可以从这里切入**　专业版第 9 页讲清楚为什么 5.60 秒换画面，声音却不断。第 15 页点“查作品列表”，演示提交后断线怎样查回执。第 17 页点“假设少一次收藏”，看看第一名会掉到哪里。

## 先试一个真实的剪辑问题

我喜欢的一个转场是，人还在书房里说话，镜头已经到了街头。下次换成面馆的故事，什么地方该切？把[选题五问](skills/video-topic-brief/SKILL.md)和下面这段话交给 AI，换成你自己能用的镜头。

> 我想做一条 25 秒的短片，给经常加班、总凑合吃晚饭的人看。我有自己对镜头讲述的素材，还有收摊后店主给自己下了一碗面的镜头。
>
> 请分别从顾客和店主的角度想一个开头，用五问选一个。写清在哪一句切到那碗面，声音是否继续，观众会在哪个动作上改主意。再给我一个最容易让人划走的理由。只给剪辑方案，别发布。

**我会看它有没有交出一个可检查的选择。** 比如，先让人以为这碗面给最后一位顾客。讲到“店里只剩一个人”时切到店主解围裙、拉椅子。先听见拉椅子的声音，再看他坐下。手里没有这个动作，就把它列成补拍项。

## 哪个环节用哪个 Skill

[![视频制作中各阶段的执行者、Skill、动作和产出](docs/images/skills.svg)](docs/skills.md)

| 环节 | 推荐从这里开始 | 交出来的东西 |
|---|---|---|
| 找参考 | [拆一处转场](skills/av-reference-cut/SKILL.md) · [清点增量](skills/av-account-check/SKILL.md) | 原声、字幕、动作和音乐的时码表，外加一个反例 |
| 选题与分工 | [选题五问](skills/video-topic-brief/SKILL.md) · [审稿](skills/av-script-review/SKILL.md) · [制作单](skills/av-task-handoff/SKILL.md) | 面向谁、最值得看的一幕、谁交什么、如何验收 |
| 原声或原创 | [动作分镜](skills/av-shot-plan/SKILL.md) · [配音复听](skills/av-voice-sheet/SKILL.md) · [风光剪辑](skills/av-landscape/SKILL.md) | 原声保留语境，原创故事把人物和动作接起来 |
| 后期与交付 | [剪辑辅助](skills/av-edit-assist/SKILL.md) · [发布核对](skills/av-release-check/SKILL.md) | 试听副本、质检报告、成片版本和各站回执 |
| 复盘再试 | [RSI 复盘](skills/av-rsi-review/SKILL.md) | 对照、反例和下一条只改的一处 |

可以直接阅读任意 `SKILL.md`，也可以把所需的整个 Skill 文件夹放入支持该格式的工具。先选一个环节试，不需要一次装完。视频里的原工具名称、公开版目录与上游项目见[对照表](docs/skills.md)。

## 跑一次复盘，看看一次收藏有多大影响

只需 Python 3.9+。在解压后的仓库根目录运行，无需安装依赖或登录平台。

```sh
python3 skills/av-rsi-review/scripts/compare.py examples/noon.csv --target C
```

专业版第 17 页的教学样本里，C 有 250 次播放、2 次收藏，每千次播放收藏数是 **8.00**。假设少一次，就变成 **4.00**，从第一掉到第三。原表保持不变。这样的排名还撑不起批量选题的决定。[查看三条样本和换数据的方法 →](examples/README.md)

## 给有剪辑环境的朋友

[运行说明与测试](skills/av-edit-assist/references/setup.md)提供了三个可独立使用的入口。带现场参考声的独立录音可以做同步，分开的干声和配乐可以试混，新导出的短片可以查黑场、静音等异常。试听副本和报告单独保存，原片保留。

以上三项需要自行准备 FFmpeg、ffprobe 和 [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/releases/tag/v5.6.16)。实测环境为 macOS Apple Silicon。讲解和数据演算可独立使用。

## 公开版的范围

这是「老谢聊 AI」视频自动化系列的配套资料。公开版按实际流程整理，画面使用示意图，运营数字用于教学。仓库没有真实账号、原声及影视素材、模型权重或后台连接。发布环节提供核对方法和离线演示，不会登录、排期或提交作品。

原创代码和文档采用 [MIT 许可证](LICENSE)。外部工具、模型和自行准备的素材各自遵循相应许可。
