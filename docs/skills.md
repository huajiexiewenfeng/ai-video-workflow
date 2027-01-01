# 视频里的 Skill 在哪里？

专业版按 **K** 看分工，按 **S** 查本页用到的 Skill。下面将片中的 25 个名字映射到 25 份可独立阅读的公开版说明，另外两份是选题五问和 RSI 复盘。

公开版保留做事的方法、输入和判断标准。第一列有链接时可查看相关上游项目，其许可证和安装要求由各项目自行说明。第二列是本仓库重写的工作步骤，不包含对应服务、私有运行时或第三方插件。其中 9 个目录含脚本，详见[逐项能力和试跑方法](run.md)。保留本机选样逻辑、转写、分句、原录屏检查器、写稿量表和分镜模板。

## 使用方法

点开对应的 SKILL.md，把材料和任务一起交给 AI。支持本地 Skills 的工具可按需复制单个文件夹，保留其中的 scripts 和 references。安装前先检查目标位置，已有目录不要覆盖。无需全量安装。

## 主流程与复盘

| 片中的名字 | 公开版 Skill | 适用情况 |
|---|---|---|
| [manager-session](https://github.com/huajiexiewenfeng/codex-team-runtime) | [一条片的制作单](../skills/av-task-handoff/SKILL.md) | 将多人视频项目拆为带版本、执行人和验收条件的任务。用于交接、返工、去重或检查正在进行的制作。 |
| `ego-browser` | [采集清单与账号核对](../skills/av-account-check/SKILL.md) | 在已有授权下整理公开参考列表或自有创作者后台导出，核账号、覆盖范围和增量。适合检查漏页、重复计数和失效登录。 |
| `video-analysis` | [拆解一处转场](../skills/av-reference-cut/SKILL.md) | 对获准的样片或时间线做逐段拆解，找到能迁移到新素材的切镜和声音选择。适合回答某个开头或转场为什么有效。 |
| [agy](https://github.com/huajiexiewenfeng/codex-agy-skill) | [双人审稿与取舍](../skills/av-script-review/SKILL.md) | 组织两份独立短视频文稿意见，核对观点、转述、五问和最可能划走的瞬间。用于合并 Gemini 或人工审稿反馈。 |
| `选题五问` | [选题五问](../skills/video-topic-brief/SKILL.md) | 用一个明确受众、一个可见转折和一个复看指标决定是否值得制作。 |
| `qwen-voice` | [按句准备配音与复听](../skills/av-voice-sheet/SKILL.md) | 为原创旁白生成分句表，核对多音字、停顿和音量。可配合已有本地 TTS 或真人录音使用。 |
| `h3-prompt-writing` | [动作连续的镜头单](../skills/av-shot-plan/SKILL.md) | 为实拍或生成视频拆解动作方向、人物视线和前后衔接，适合修复拿反物件、手部穿帮、运动跳跃。 |
| [h3-dispatch](https://github.com/huajiexiewenfeng/codex-h3-dispatch) | [镜头分配与取回核验](../skills/av-render-report/SKILL.md) | 为多设备制片规划镜头依赖，核对已有渲染任务和取回的文件。适合本机和远端分工、断线后接续。 |
| [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/releases/tag/v5.6.16) | [音频同步、混音与质检](../skills/av-edit-assist/SKILL.md) | 使用本地 FFmpeg 与 ffmpeg-skill 核验短片，按素材条件生成同源收音同步或干声混音试听副本。 |
| `creator-publish-ops` | [交付与分站回执](../skills/av-release-check/SKILL.md) | 核对批准版本、平台草稿、预约和发布回执。适合排查同名多版本、提交后断线或平台状态不明。本公开版仅核验，不上传、不提交。 |
| `RSI 复盘` | [用反例决定下一条怎么剪](../skills/av-rsi-review/SKILL.md) | 分析自有视频的播放和互动快照，检验样本是否可比、排名是否依赖单次互动，输出下一条只改一个变量的验证方案。 |

## 不同体裁和画面

| 片中的名字 | 公开版 Skill | 适用情况 |
|---|---|---|
| `book-shortvideo-script` | [读书短稿](../skills/av-book-script/SKILL.md) | 把用户提供的书摘改成一个可口述的小故事，用于短视频选章、讲义和改稿。 |
| `seedance-book-storyboard` | [读书分镜](../skills/av-book-board/SKILL.md) | 将已定的读书稿拆成有空间关系和动作衔接的镜头表，供实拍或生成准备。 |
| `series-dialogue-video` | [双人系列对话](../skills/av-dialogue/SKILL.md) | 为固定人物的系列对话片检查说话人、声线及反应镜头的连续性。 |
| `daodejing-story-edit` | [师徒故事旁白](../skills/av-story-narration/SKILL.md) | 为古典故事短片安排固定师徒场景、插叙和旁白回接。 |
| `shanshui-aphorism-video` | [自然风光与短句](../skills/av-landscape/SKILL.md) | 为旁白、访谈后半段或静心短句选择自然景色、呼吸点与收尾。 |
| `artifact-template-book-page-photo` | [书页画面校对](../skills/av-page-art/SKILL.md) | 为用户有权使用的文字准备纸面排版和图像复核单。 |
| `metal-video-fx` | [三维特效镜头验收](../skills/av-fx-shot/SKILL.md) | 为本地三维渲染准备运镜参数、物理检查和交付标准。 |
| `digital-presenter` | [数字人口播准备](../skills/av-presenter/SKILL.md) | 为已获授权的数字人讲解准备分句、表情和口型验收表。 |
| `ai-teaching-video` | [软件实录讲解](../skills/av-tutorial/SKILL.md) | 把一段软件操作拆成观众能跟着复现的讲解、录屏和验证步骤。 |
| `obs-window-recording` | [单窗口录屏检查](../skills/av-window-record/SKILL.md) | 为产品演示规划选窗、试录和隐私检查，避免误录其他应用。 |

## 协作与文字

| 片中的名字 | 公开版 Skill | 适用情况 |
|---|---|---|
| `review-prompt` | [独立复审](../skills/av-second-review/SKILL.md) | 为另一位评审拟定不泄露预期结论的短视频复审任务。 |
| `shared-md-handoff` | [跨机交接单](../skills/av-transfer-note/SKILL.md) | 在不同剪辑工作站间交接素材版本和未完成镜头，适用于断点续作。 |
| `writing-dna-skill` | [系列口吻](../skills/av-series-voice/SKILL.md) | 从本人确认的样稿归纳可复用的叙述习惯，统一系列视频口吻。 |
| `lieflat-less-ai-tone` | [口播改写](../skills/av-spoken-copy/SKILL.md) | 把书面稿改成能自然念出的短视频旁白，保持原有事实、立场和限定词。 |
| [agent-chat](https://github.com/huajiexiewenfeng/agent-meeting-room) | [讨论结论与待办](../skills/av-meeting-note/SKILL.md) | 把获准使用的视频评审讨论整理为决定、分歧和后续问题。 |
| `orca-worker` | [并行剪辑分工](../skills/av-parallel-plan/SKILL.md) | 规划多条短视频并行制作的输入输出边界、镜头去重和最终合并。 |

## 另行准备的工具

FFmpeg、ffprobe、转写、OCR、配音和生成模型按素材选择。作品后台、账号连接、任务调度和数据看板需要单独接入。专业版提到的 own-video-performance-review 属于方法草稿。这里的 av-rsi-review 是独立教学版本。
