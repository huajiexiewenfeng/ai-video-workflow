# 04　自动剪辑与质检

[课程目录](../README.md) · [带练说明](../../docs/chatgpt.md)

## 准备

一段有声音的横屏讲话 A，一段补充画面 B。先听 A 找句尾。[字幕片段](../../examples/scene.srt)只有两句，不能直接充当整片字幕。

**本课 Skill**　[单切点预览](../../skills/av-reference-cut/SKILL.md) · [技术检查](../../skills/av-window-record/SKILL.md) · [选用后期工具](../../skills/av-edit-assist/references/setup.md)

## 复制给 ChatGPT

> A 长 12 秒，B 长 9 秒。第二句说完在 4.8 秒，只换画面，B 的声音不用。请先算 B 够不够，按我的系统给一条导出命令和一个新文件名。最后列出我必须亲自看或听的三件事。

## 跟着讲

剪片最容易忽略的是声音。第一段有完整的一句话，第二段可能全是锅碗的响声。先只听第一段，把声音一直铺到结尾，就能判断这个切点对不对。

## 跟着做

**样例操作**　在仓库根目录运行，Windows 用 `py -3`。第二条命令检查导出的文件。

```sh
python3 tools/start.py "讲话.mp4" "端面.mp4" --at 4.8 --out "work/面馆-v2.mp4"
python3 skills/av-window-record/scripts/check_recording.py inspect "work/面馆-v2.mp4" --out-dir work/qa-v2
```

**样例检查单**　B 可用 9 秒，需要 7.2 秒。输出横屏 1280×720。看 `work/qa-v2/report.json` 的 `technical_ok`，再人工听 4.8 秒前后、看碗有没有出画、确认结尾没卡在半个动作。没有报告时标待查。

## 做完怎么检查

把技术检查和亲自试听分开写。只有一条混合音轨时跳过分轨混音，已有同期声时不强行同步。

[下一课 · 一个人也能练的多 Agent 协作](../05-team/README.md)
