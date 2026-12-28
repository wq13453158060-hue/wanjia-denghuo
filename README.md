# 万家灯火

**让第一声鼓点落在一扇窗上，再沿街道、桥梁和河岸点亮一座城。**

这是一个给 Codex 使用的中文 Skill。输入一个县市名，按当地地标重新选片、逐张 AI 高清重建，最后把八张画面做成一支约 15 秒的横屏短片。

[下载 Skill 安装包](https://github.com/wq13453158060-hue/wanjia-denghuo/releases/latest/download/wanjia-denghuo.zip) · [下载柳林样片 MP4](https://github.com/wq13453158060-hue/wanjia-denghuo/releases/download/v1.0.0/liulin.mp4) · [下载配套音频 WAV](https://github.com/wq13453158060-hue/wanjia-denghuo/releases/download/v1.0.0/bed.wav) · [使用范围](MEDIA.md)

[![柳林夜景重建版封面，点击查看样片](examples/liulin.jpg)](https://github.com/wq13453158060-hue/wanjia-denghuo/releases/download/v1.0.0/liulin.mp4)

**样片《点亮山西 · 柳林》**　14.73 秒 · 1920 × 1080 · 30 fps · H.264 / AAC

先看三个地方。开场的三排拱窗依次亮起，约 3.5 秒时光沿清河桥墩转弯，约 10.3 秒时中央喷泉先亮，停一下再接两侧。画面以实景为参考，八张均经 AI 重建，其中两张由日景模拟夜景。

装好后，新开一个 Codex 会话，直接说「用万家灯火，给山西柳林做一支灯火短片。」

## 第一次用，从这里开始

### 1. 安装

下载上面的安装包，解压后，把整个 `wanjia-denghuo` 文件夹放入 Codex 的技能目录。也可以直接克隆仓库，任选一种方法即可。不要只下载 SKILL.md。

```bash
git clone https://github.com/wq13453158060-hue/wanjia-denghuo.git "$HOME/.codex/skills/wanjia-denghuo"
```

从旧版升级时，请先把旧版技能文件夹移到技能目录之外备份，避免重复加载。

检查文件位置为 `~/.codex/skills/wanjia-denghuo/SKILL.md`。如果已有同名文件夹，先保留自己的改动。重新打开 Codex 会话，输入 `$wanjia-denghuo` 调用。也可以让 Codex 直接读取解压目录下的 SKILL.md。

### 2. 准备环境

- Python 3.10 或更新版本，安装 NumPy、Pillow。
- 系统可执行 `ffmpeg` 和 `ffprobe`，FFmpeg 需支持 libx264 和 AAC。
- 一款支持中文的字体。默认尝试系统宋体、苹方、微软雅黑或 Noto CJK。找不到时设置 `WANJIA_DENGHUO_FONT` 为字体文件的完整路径。
- Codex 需要有可用的图像编辑能力（imagegen）。自动搜图还需要联网，已有照片也可以直接交给 Codex。图像服务的使用条件与可能产生的费用取决于你的账户。

下面是 macOS / Linux 示例。在制作项目时告诉 Codex 使用这个虚拟环境中的 Python。

```bash
K="$HOME/.codex/skills/wanjia-denghuo"
python3 -m venv "$HOME/.venvs/wanjia-denghuo"
P="$HOME/.venvs/wanjia-denghuo/bin/python"
"$P" -m pip install -r "$K/requirements.txt"
ffmpeg -version
ffprobe -version
```

### 3. 复制一句话给 Codex

**从县名开始**

> 用 $wanjia-denghuo 做一支山西平顺县的灯火短片，第一镜用当地人一眼就能认出的城区地标。逐张做 AI 高清重建，沿真实灯路卡点。请交付视频、封面和发布简介。

**手里有照片**

> 用 $wanjia-denghuo 从我给的照片文件夹里选八张。先看夜景、构图和灯光走势，原图分辨率不用作筛选条件。请保留原图，把每个镜头重建后再做片。

**只想先看选图**

> 用 $wanjia-denghuo 给我的家乡选图。先出候选联系表，标出每张第一盏灯和重音位置，先别生成或渲染。

## 它怎么做

| 阶段 | 做法 |
| --- | --- |
| 选图 | 优先真实城区夜景，先找能分段点亮的街道、窗格、屋檐和倒影。首镜强调当地辨识度。 |
| 重建 | 每张都用原图做 AI 编辑，核对机位、地形、屋顶层数、匾额和人物干扰，保留比对记录。 |
| 分区 | 在 640 × 360 坐标图上按实体边缘标出区域，分别安排灯、受光面与倒影。 |
| 卡点 | 暗灰开场，短击触发局部复色，迅速达到亮度峰值再回到本色。停拍留白，镜尾七帧保持清晰。 |
| 验收 | 解码最终 MP4，跟踪选定的物体，比较亮度变化和音头。偏差超过一帧的点要复核。 |

图像重建、逐镜选区和人工审看由 Codex 与创作者协作完成。Python 脚本负责生成坐标图、渲染、编码和质检。单独运行 setup.py 只会建立工程，无法自动画出另一个县的灯路。

[制作与验收步骤](references/workflow.md) · [分区代码写法](references/routes.md) · [柳林八镜完整分区示例](examples/liulin-routes.md)

## 自己跑命令

在技能目录之外新建空项目。下面沿用安装时的 K 和 P。

```bash
mkdir my-county-film
cd my-county-film
"$P" -B "$K/scripts/setup.py"
```

把原照、AI 重建图和提示词保留在项目内。按[制作说明](references/workflow.md)填写 `film.json`，用 `setup.py sheet` 生成坐标图。将 `scene.py` 中的 BEGIN ROUTES 与 END ROUTES 之间替换为本项目的八镜分区。准备好 `发布简介.txt` 后再执行以下步骤。

```bash
"$P" -B "$K/scripts/render_lights.py" preview --jobs 2
# 看完 proof 内的变化过程、细节和镜尾，确认封面与片尾后再导出
"$P" -B "$K/scripts/render_lights.py" render --jobs 2
"$P" -B "$K/scripts/finish.py" --name "万家灯火_第一版"
```

在 `delivery/万家灯火_第一版/` 取视频、封面和简介。打开 `qc/万家灯火_第一版/` 查看质检图和 `timing.json`。已有帧序列时，下一版请新开项目目录。渲染内存不足可以改为 `--jobs 1`。

### 换音乐

随附的 `assets/bed.wav` 与 `assets/beats.json` 配套。使用自己的音乐时，准备可用的 44.1 kHz、立体声、16 位 PCM WAV。当前模板固定为 442 帧，音频长度需接近 14.733 秒（误差小于 0.05 秒）。请先重新测量音头，更新项目的 `beats.json`、分区和检查点，最后用 `finish.py --name "自选音乐版" --audio "我的音乐.wav"` 导出。改总时长或分镜数需要调整脚本。

## 开源范围

[MIT 许可证](LICENSE)适用于代码与文档。示例音频、视频和封面单独列在[素材说明](MEDIA.md)中，未授予额外的音乐或图片使用许可。制作公开作品请选用已获授权的素材。
