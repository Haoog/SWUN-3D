# 循光归来

无损音轨由本地脚本生成。横屏和竖屏分别使用 3 条独立音频，包含混音、配乐和环境声。[竖屏编曲](short_parts.py) 用相同的主题重新编写了 36 小节。用 `.tools/env/bin/python score/short_score.py` 从采样缓存制作 90 秒配乐，加 `--verify` 检查已渲染的短版。两版环境声和混音见 [电影制作说明](../film/README.md)。

西南民族大学航空港校区三维飞行短片原创配乐。成品位于 `work/score/music.wav`，从影片 00:00 对齐。全曲 180.000 秒，96 BPM，4/4，共 72 小节、288 拍。每拍 625 毫秒，每小节 2.5 秒，每四小节 10 秒。母带是 48 kHz、双声道、24-bit PCM WAV。

钢琴先唱出 A4–D5–E5–F♯5 的上行动机，再以 B4–D5–A4 回答。同一动机在梦云湖由越南筝接唱，在风雨中收进 B 小调，阳光回来时长弓重新拉开旋律。银杏段转向 G 大调，用自然 C 改变色彩。日落是全曲动态最高处，蓝调与初雪留下更多休止和自然尾音。最后的 A 属功能悬挂和弦和 E5 弱起接到开头 D 大调。渲染把越过第 180 秒的琴音和房间混响折回开头，开场和结尾保持同一个声场。

| 影片时间 | 小节 | 音乐 |
| --- | --- | --- |
| 0–20 秒 | 1–8 | 钢琴呈示主题。开阔弦乐和钹渐强随穿拱门进入。 |
| 20–40 秒 | 9–16 | 越南筝接主旋律，钢琴分解和弦和拨弦双音回应水波与桥。 |
| 40–60 秒 | 17–24 | B 小调的低音、短弓与鼓点拉出张力，后半段由大提琴呼应。 |
| 60–90 秒 | 25–36 | D 大调再现，弦乐加宽主题，半速军鼓和轻踩镲推动田径场及北区。 |
| 90–110 秒 | 37–44 | G 大调与 C 大九和弦，长弓和钢琴留出秋日的长线条。 |
| 110–130 秒 | 45–52 | 弦乐与钢琴共同推到高音区，鼓组从半拍推进到底鼓、军鼓的交替。 |
| 130–145 秒 | 53–58 | 钢琴下移，拨弦在句尾回应，收束鼓组和长弓的密度。 |
| 145–160 秒 | 59–64 | 钢琴留白，越南筝点出相遇，尾端弦乐已为放晴起弓。 |
| 160–180 秒 | 65–72 | 主题最后一次全奏，回到南门后把尾句接回开场。 |

## 复现

在项目根目录运行。项目已带的 Python 环境包含 NumPy、SciPy 和 SoundFile，渲染用现有 `.tools/ffmpeg` 做响度测量。

```sh
# 音源已缓存。缓存缺失时执行此行，从固定公开版本补齐并校验 Git blob。
.tools/env/bin/python -B score/fetch_samples.py

.tools/env/bin/python -B score/render.py
.tools/env/bin/python -B score/check_audio.py --json work/score/qa.json
```

- [composition.py](composition.py) 保存逐小节和声、主旋律、配器、演奏力度和转场。
- [render.py](render.py) 实现采样选择、微调音、发音与延音、声像、循环混响和两遍母带处理。演奏细节和抖动使用固定种子。
- [fetch_samples.py](fetch_samples.py) 与 [sample_manifest.json](sample_manifest.json) 固定音源仓库版本、原文件路径和 Git blob 校验值。音源缓存在 `work/score/samples/`，包含两份上游许可文本。
- [check_audio.py](check_audio.py) 在本地解码成品并检查时长、声道、峰值、响度、单声道折叠、主题音高和接点。结果写入 `work/score/qa.json`。

## 音源授权

旋律、和声与编曲为本片创作。外部声音素材是下列乐器的单音和击奏采样。两套采样均为 **CC0 1.0 Universal**，无强制署名。可选片尾鸣谢为“乐器采样：Versilian Studios LLC（VCSL、VSCO 2 Community Edition）”。[Creative Commons CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

| 来源 | 本曲音色 | 固定版本许可 |
| --- | --- | --- |
| Versilian Community Sample Library | Kawai 三角钢琴、Đàn tranh 越南筝、底鼓、军鼓、筒鼓、踩镲和吊镲 | [VCSL 版本与许可](https://github.com/sgossner/VCSL/blob/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/LICENSE) |
| VSCO 2 Community Edition | 小提琴、中提琴、大提琴、短弓大提琴与低音提琴 | [VSCO 2 CE 版本与许可](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE) |

## 近景配乐

[近景配乐脚本](walk.py) 在本地复用采样缓存，生成独立的 90 秒音乐、环境声与混音。输出在 `work/v3/score/`。
