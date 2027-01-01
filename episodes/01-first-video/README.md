# 01　从零到第一条视频

[课程目录](../README.md) · [带练说明](../../docs/chatgpt.md)

## 准备

把[三句台词](../../examples/lines.txt)交给 AI。第一段拍你讲完全部台词，第二段只拍端碗、拉椅子、坐下。给观众几秒钟猜一猜，这碗面到底要端给谁。

**本课 Skill**　[选题五问](../../skills/video-topic-brief/SKILL.md) · [原声剪辑](../../skills/av-reference-cut/SKILL.md)

## 复制给 ChatGPT

> 我第一次做视频。请先问我用什么设备、有没有两段素材。如果没有，用“这碗面是给谁的”教我拍两段。一步步陪我做到导出 MP4，别先讲工具清单。

## 跟着讲

先放整段讲话。说完“只剩一个人了”，再把镜头切到拉椅子的手。这里最容易出错的是把后半句声音一起删了。我们只盖住画面，把那句话留到最后。

## 跟着做

**手机**　导入 A → 把播放头移到前一句末尾 → 添加画中画 B → 放大铺满 → B 音量归零 → 拖到 A 的结尾 → 导出。回到相册打开导出的文件，别只看工程预览。

**电脑**　[解压仓库](https://github.com/huajiexiewenfeng/ai-video-workflow/archive/refs/heads/main.zip)，在根目录放入两段视频。装好 Python、FFmpeg 和 ffprobe，Windows 用 `py -3` 替换 `python3`。

```sh
python3 tools/start.py --check
python3 tools/start.py "讲话.mp4" "端面.mp4" --at 4.8
```

**样例成品**　`work/preview.mp4`。假设 A 长 12 秒，B 长 9 秒，4.8 秒换画面，片长仍约 12 秒。B 只用前 7.2 秒，坐下的动作要拍在这个范围内。还没拍好可用 `python3 tools/start.py --demo` 检查导出。

## 做完怎么检查

关屏听一遍，说话连贯。静音再看一遍，能看懂这碗面最后给了谁。

[下一课 · 找对标账号，拆参考片](../02-reference/README.md)
