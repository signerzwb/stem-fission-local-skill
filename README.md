# 用 AI 写的歌，换你自己唱

[**下载分轨 Skill 压缩包**](https://github.com/signerzwb/stem-fission-local-skill/releases/download/v1.0.0/stem-fission-local.zip) · [三步使用说明](使用说明.md) · [上游 Meta Stem Fission](https://github.com/facebookresearch/stem-fission)

把自己有权使用的歌曲交给能操作本机的智能体。这个 Skill 会引导它检查电脑、按需安装 Meta 的分轨模型、把整首歌或一个文件夹拆成四轨，然后另存伴奏、练唱和无鼓版。保留原歌，已有分轨可反复混音。

## 第一次怎么用

1. 下载上面的 **stem-fission-local.zip**。在 WorkBuddy 桌面端的技能页选「添加技能 → 上传技能」，导入该 ZIP。也可以解压，把 stem-fission-local 文件夹交给能在本机执行命令的助手。GitHub 自动打包的 Source code 不是本期导入包。
2. 新建一个文件夹，放入自己的 WAV 或 FLAC 歌曲，选它作为任务目录。先发第一段话，核对空间、授权和下载项。
3. 完成安装后发第二段话，打开生成的「伴奏.wav」或「练唱_20%.wav」试听。

> 请用 stem-fission-local 检查显卡、磁盘和 Python 环境。先告诉我要下载什么，确认后再用独立环境安装小模型，优先走魔搭。

> 把这个文件夹里的歌做成伴奏和保留两成人声的练唱版。保留原歌，另存到新目录，告诉我花了多长时间。

下一次改音量，可以直接说「复用上一首的四轨，把示范人声改成一成，另存一份」。练鼓可以要无鼓版，同一份分轨不必再做推理。两成指人声的线性增益，约相当于降低 14 dB。

## 本机实测

Windows 11，RTX 3090 24 GB，BF16。5 首 ACE Music 原创成曲共 298.4 秒，每批跑一次，首曲含预热。整批包括导入、校验、加载、读写和推理，不含首次安装和模型下载。

| 设置 | 纯推理 | 整批 | PyTorch 分配峰值 |
|---|---:|---:|---:|
| Small 默认中档 | 21.54 秒 | 43.15 秒 | 2.91 GiB |
| Large 中档 | 185.79 秒 | 218.00 秒 | 5.17 GiB |
| Large 默认最高档 | 1094.30 秒 | 1127.11 秒 | 5.18 GiB |

推荐从 Small 开始。先听副歌里有没有残余人声，再决定是否试 Large。四轨是人声、鼓、贝斯和其他乐器，吉他与钢琴可能在一起。独立去混响只处理分离出的人声。混好的成品没有原始独立录音可作标准答案，速度差也不能代表音质差。

## 环境与范围

- 建议 Python 3.12 和支持 BF16 的 NVIDIA 显卡。小版权重约 1.77 GB，建议先为环境、模型和缓存预留至少 15 GB 磁盘。上游估计小版约需 4 GB 显存、大版和去混响各约 7 GB。实测分配峰值不含整卡的其他占用，未在低显存卡上验证。
- 安装包只有说明、脚本和校验清单。首次需要联网，默认使用魔搭，另有 Hugging Face 选项。运行库与权重放入独立目录，歌曲由本机处理。只给助手必要的文件访问权限。
- 已验证本机分轨、断点续传、文件校验、四轨重混与输出防覆盖。WorkBuddy 导入步骤按官方文档整理，未实测所有客户端或全新电脑从零安装。操作参数见 [SKILL.md](SKILL.md)。
- 上游代码和权重遵循其 MIT 许可，仓库不含歌曲或模型文件。请确认自己拥有音频处理和分享权限。

[魔搭模型](https://modelscope.cn/models/facebook/stem-fission) · [Hugging Face 模型](https://huggingface.co/facebook/stem-fission) · [WorkBuddy 技能说明](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)

神都猫 AI 研究所。遇到问题可提 Issue 或在视频下留言，附系统、显卡、设置和脱敏报错即可。