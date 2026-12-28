"""Read decoded frames once for the contact sheet, cuts and all seven-frame holds."""
from pathlib import Path
import json
import subprocess

import numpy as np
from PIL import Image
from timing import CUT


def check(movie, folder):
    width, height = 480, 270
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(movie),
           "-vf", f"scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    size = width * height * 3
    tiles = Image.new("RGB", (1440, 4 * 203))
    endings = Image.new("RGB", (7 * 176, 8 * 99))
    picks = [n + offset for n in CUT[:8] for offset in (12, 39)]
    prev = None
    stats, starts = [], {}
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for n in range(CUT[-1]):
            data = proc.stdout.read(size)
            if len(data) != size:
                raise ValueError(f"无法解码第 {n} 帧")
            im = Image.frombytes("RGB", (width, height), data)
            gray = np.asarray(im.convert("L"), dtype="f")
            if n in picks:
                k = picks.index(n)
                tiles.paste(im.resize((360, 203)), (k % 4 * 360, k // 4 * 203))
            if n in CUT[1:-1]:
                starts[n] = round(float(np.abs(gray - prev).mean()), 3)
            for i, end in enumerate(CUT[1:-1]):
                j = n - (end - 7)
                if 0 <= j < 7:
                    endings.paste(im.resize((176, 99)), (j * 176, i * 99))
                    if j:
                        delta = np.abs(gray - prev)
                        stats.append({"frame": n, "mean": float(delta.mean()),
                                      "block": float(delta.reshape(9, 30, 16, 30).mean((1, 3)).max())})
            prev = gray
        im.save(folder / "片尾.png")
        if proc.stdout.read() or proc.wait():
            raise ValueError("请检查帧数或 FFmpeg")
    tiles.save(folder / "画面检查.png")
    endings.save(folder / "镜尾检查.png")
    (folder / "scenes.json").write_text(json.dumps(
        {"cut_mean_change": starts, "holds": stats}, indent=2), encoding="utf-8")
    if any(d["mean"] > 1.6 or d["block"] > 9 for d in stats):
        raise ValueError("检查镜尾是否有闪光或位移")
    print("切点亮度变化", starts)
