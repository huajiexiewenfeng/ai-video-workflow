# 从下载到第一条预览

在仓库根目录运行。所有示例只用本机文件，教学数据随包提供。只打开 HTML 无需安装任何工具。命令行使用 Python 3.9 或更新版本。报告、抽帧和转写可能包含自己的文件路径和素材，请保存在仓库外或本机的 work 目录。

## 第一次试剪

在仓库根目录运行，Windows 把 python3 换成 py -3。只想跟着做，先读[单页带练](chatgpt.md)。

```sh
python3 tools/start.py --check
python3 tools/start.py --demo
python3 tools/start.py "讲话.mp4" "端面.mp4" --at 4.8
```

第二条生成静音测试片 work/demo.mp4，第三条需要你自己的素材，生成 work/preview.mp4。每次重剪请在命令后加上新的文件名，例如 `--out "work/试剪2.mp4"`。

| 看到什么 | 怎么处理 |
|---|---|
| 终端找不到 python3 | 安装 [Python 3.9 或更新版本](https://www.python.org/downloads/)，重新打开终端 |
| 找不到 tools/start.py | 先解压整个 ZIP，在 README.md 所在目录打开终端 |
| 缺少 ffmpeg、ffprobe、libx264 或 AAC | 选用[包含所需编码器的 FFmpeg 构建](https://ffmpeg.org/download.html)，把两个程序所在目录加入 PATH，再检查 |
| Expected a local file | 文件名和扩展名要一致，包含空格的路径请加引号 |
| second clip is too short | 第二段至少要覆盖第一段在切点后的剩余时长，换更长的素材 |
| Align the speaker recording | 先在剪辑软件对齐主讲影音，导出单视频轨、单音轨的讲话素材 |
| 预览有黑边或颜色不对 | 脚本按比例补边，建议先用横屏、普通动态范围的素材 |

## 只用 Python

运行 `python3 tools/demo.py --out work/first`。脚本先在新目录试装全部 27 项，再调用安装副本。不会写入你的 AI 工具目录。以下是可以单独使用的命令，运行时先创建一个新的 work 目录或替换输出路径。

```sh
python3 skills/av-reference-cut/scripts/video_analysis.py rank --inventory examples/inventory.csv --top 1 --expected-count 5 --out ranking.json
python3 skills/av-reference-cut/scripts/subtitles.py examples/scene.srt --out subtitle-output
python3 skills/av-voice-sheet/scripts/voice_plan.py examples/lines.txt --limit 10 --out voice.json
python3 skills/av-rsi-review/scripts/compare.py examples/noon.csv --target C
```

第一条故意演示不完整数据，会生成结果并返回退出码 1。A 重复，E 是图文，D 缺点赞数。B 的 1.2 万与 C 的 12020 可能重叠，所以前一名留下两条候选。查看 duplicates_removed、unknown_metrics 和 selected。若没有结果文件，检查错误信息。每次用新输出目录，别覆盖上次证据。

## 再加本机媒体工具

准备 FFmpeg、ffprobe，确保命令行能调用，或设置 AV_FFMPEG_BIN 指向二者所在目录。剪预览需 libx264 和 AAC。联系表另装 Pillow。建议安装在独立 Python 环境中。仅用于可信、获准处理的本机素材。

```sh
python3 -m pip install Pillow
python3 tools/demo.py --media --out work/media
python3 skills/av-reference-cut/scripts/video_analysis.py inspect --input "讲话.mp4" --out frames
python3 skills/av-reference-cut/scripts/preview.py "讲话.mp4" "空镜.mp4" --at 4.8 --out "预览.mp4"
python3 skills/av-window-record/scripts/check_recording.py inspect "预览.mp4" --out-dir qa
```

最后一条同样支持 AV_FFMPEG_BIN 或 PATH，亦可用 --ffmpeg 和 --ffprobe 指定两个程序的完整路径。打开 qa 内的 report.json 和三张关键帧，核对画面后仍要听一遍。预览是新增的单切点示例，不含自动选电影、生成配乐或自动发布。

已有离线转写环境时，安装 numpy、faster-whisper，准备兼容的完整本地模型，将 AV_WHISPER_MODEL 指向含 model.bin 的模型目录。在 inspect 命令后加 `--transcribe --language zh --device cpu`。转写为待核文本。检查切点前后的否定、引用、转述对象和最后一个字。

## 9 个带脚本的目录

| 公开版 | 对应本机能力 | 脚本实际完成的事 |
|---|---|---|
| [av-reference-cut](../skills/av-reference-cut/SKILL.md) | video-analysis | 复用排序、字幕解析、抽帧和本机转写逻辑，单独提供换画面预览。输入本地导出或素材，不附平台下载和浏览器连接 |
| [av-window-record](../skills/av-window-record/SKILL.md) | obs-window-recording | 保留录屏检查原脚本。全解码、抽帧和无声副本，不控制 OBS |
| [av-voice-sheet](../skills/av-voice-sheet/SKILL.md) | qwen-voice | 复用角色解析和切句。保留文本，不附音色、推理服务和模型 |
| [av-book-script](../skills/av-book-script/SKILL.md) | book-shortvideo-script | 本地项目路径检查原脚本，写审由 AI 按模板和十项清单完成 |
| [av-book-board](../skills/av-book-board/SKILL.md) | seedance-book-storyboard | 本地项目路径检查原脚本，AI 按旁白拆节拍和动作，不调用生成服务 |
| [av-second-review](../skills/av-second-review/SKILL.md) | review-prompt | 本地项目路径检查原脚本，另由 AI 准备独立评审任务 |
| [av-edit-assist](../skills/av-edit-assist/SKILL.md) | ffmpeg-skill 和剪辑辅助 | 按条件做同步、试混和质检。[三项的依赖与命令](../skills/av-edit-assist/references/setup.md) |
| [av-release-check](../skills/av-release-check/SKILL.md) | creator-publish-ops | 按八件交付格式核对七个文件的 SHA-256。只检查文件，不写后台 |
| [av-rsi-review](../skills/av-rsi-review/SKILL.md) | RSI 复盘 | 根据教学表算每千次播放收藏数，仅读取本地 CSV |

## 另外 18 项

[完整对照表](skills.md)给出每一项对应的本机方法。选题五问、原声审稿、分镜、写作、交接和会议记录由 AI 读取规则和输入后完成。生成、录制、登录、队列调度和跨会话通信还需要使用者自己的运行环境与明确授权。不能把写出镜头单当成拿到了视频。没有部署相关服务时，使用导出文件、手工交接和人工复查即可。

| 本机工具 | 可选源码与用途 |
|---|---|
| manager-session | [团队运行时](https://github.com/huajiexiewenfeng/codex-team-runtime/tree/e5381bdbc573cca9ffc7b4f76ca929bd750d93ed) 负责真正的角色绑定与派工 |
| agy | [审稿 CLI 适配](https://github.com/huajiexiewenfeng/codex-agy-skill/tree/f5182dd891c2c547b75b56ae1313a803d4e087ab/skills/agy) 此提交的 SKILL.md 和 agy.py 与本次本机文件相同 |
| h3-dispatch | [渲染调度](https://github.com/huajiexiewenfeng/codex-h3-dispatch/tree/ed2f00a08210ab6e4975393975c76198ccaee329) 需另备生成设备及服务 |
| agent-chat | [会议室](https://github.com/huajiexiewenfeng/agent-meeting-room/tree/4183d4e643a41f67566a039c58cb01d66a07bd7f) 需自己的服务和成员身份 |

上述独立项目按其各自安装说明使用。除特别标注的文件外，链接仅供定位功能，不代表版本逐字一致。不要复制别人的登录态、音色库或服务配置。

## 校验与安装

以下以 Codex 为例。先预览要复制的目录，确认后再执行最后一条。也可以只在对话里阅读相关的 SKILL.md。

```sh
python3 tools/kit.py
python3 tools/kit.py video-topic-brief av-reference-cut --target ~/.codex/skills
python3 tools/kit.py video-topic-brief av-reference-cut --target ~/.codex/skills --apply
```


`python3 tools/kit.py` 对照 skills.lock.json 检查文件与目录，发现缺件或多余文件时停止。校验用于检查下载和复制完整性，不能代替对来源的判断。默认只预览，明确指定 --apply 才复制。目标是各 Skill 文件夹的父目录。使用 --all 可一次复制全部。安装器不联网、不补依赖、不写宿主配置，不覆盖现有同名目录。项目内的示例文件只用于命令行演示。

文字蒸馏与口语清理沿用 [Writing DNA](https://github.com/larashero3-dotcom/writing-dna-skill/tree/35a38cf4690d6048aca10fd2692c2b55de5bcb3f) 的规则和模板，保留各目录许可。FFmpeg Skill 原始指南附来源许可。第三方工具和模型没有随包安装。
