# 只接入剪辑辅助

在仓库根目录运行。使用 Python 3.9+、FFmpeg 与 ffprobe，以及独立安装的 [ffmpeg-skill v5.6.16](https://github.com/kajisho5/ffmpeg-skill/releases/tag/v5.6.16)。本仓库不打包以上程序。实测环境为 macOS Apple Silicon，使用 POSIX 信号和进程组。未验证 Windows 原生运行。

## 配置本次终端

```sh
export AV_FFMPEG_BIN="/opt/av-tools/media"
export AV_SKILL_BIN="/opt/av-tools/skill"
tool="$PWD/skills/av-edit-assist/scripts"
mkdir -p checks
```

将两个目录分别换成你安装了 ffmpeg 和 ffprobe 的目录、安装了 ffmpeg-skill 的目录。默认校验的是上述版本 macOS arm64 的可执行文件。若已独立核实另一发行包的来源和完整性，才把环境变量 `AV_SKILL_SHA256` 设为该可信可执行文件摘要。指纹不匹配就停查，切勿盲目接受当前文件。

## 用自己的本地素材试一项

每项的工作目录必须是未使用过的绝对路径。请先准备对应输入，按需单独执行。

```sh
python3 -IBS "$tool/assist.py" qc --video 片子.mp4 --aspect 16:9 --work "$PWD/checks/qc-01"
python3 -IBS "$tool/assist.py" sync --reference 带现场声.mp4 --source 独录.wav --work "$PWD/checks/sync-01"
python3 -IBS "$tool/assist.py" mix --voice 干声.wav --music 配乐.wav --work "$PWD/checks/mix-01"
```

短片上限 15 分钟，优先用单音轨、单声道或双声道。先看各目录的 `report.json`。同步和混音成功时另有 `candidate.wav`，先听再决定。状态 review 需人工复核，unavailable 表示工具或输入不可用。报告会含本地路径，请留在本机。

## 可选的渲染入口

```sh
python3 -IBS "$tool/run_edit.py" --video 片子.mp4 --aspect 16:9 -- python3 render.py
```

将双横线后的示例改为自己已验证的单次渲染命令。仅包装导出 MP4 的步骤。子进程退出码反映渲染结果，质检另看检查区的 run.json。只有渲染成功且输出为新增或内容发生变化才检查。原命令不变即可关闭辅助。不要把上传、收录、发布放进渲染命令。

## 不用自己的媒体也能测试

```sh
python3 -IBS "$tool/test_run_edit.py" -v
python3 -IBS "$tool/test_assist.py" -v
```

第一组用临时渲染器检验调用次数和回退。第二组需配置二进制，使用临时测试图和噪声检验同步偏移、漂移、混音及黑场等边界情况。测试通过不代替对真实素材的人工视听。
