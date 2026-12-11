"""카드 이미지 여러 장 + 배경음 → 1080x1920 릴스 mp4
사용: python3 reel.py 출력.mp4 음악.mp3 카드1.png 카드2.png ...
"""
import sys, subprocess, os, tempfile
from PIL import Image, ImageDraw, ImageFont

out, music, cards = sys.argv[1], sys.argv[2], sys.argv[3:]
START = float(os.environ.get("MUSIC_START", "0"))  # 음악 시작 지점(초)
W, H = 1080, 1920
CW, CH = 960, 1200
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
tmp = tempfile.mkdtemp()
font = ImageFont.truetype(FONT, 34)

frames = []
for i, c in enumerate(cards):
    bg = Image.new("RGB", (W, H), "#111111")
    d = ImageDraw.Draw(bg)
    # 위쪽 진행 표시줄
    n = len(cards); gap = 10; bw = (W - 120 - gap * (n - 1)) / n
    for k in range(n):
        x0 = 60 + k * (bw + gap)
        d.rectangle([x0, 230, x0 + bw, 238], fill="#ffd400" if k <= i else "#3a3a3a")
    d.text((60, 160), "팀 세일즈파트너", font=font, fill="#bdbdbd")
    card = Image.open(c).convert("RGB").resize((CW, CH), Image.LANCZOS)
    bg.paste(card, ((W - CW) // 2, 300))
    f = os.path.join(tmp, f"f{i}.png"); bg.save(f); frames.append(f)

hold, fade, last = 3.5, 0.5, 4.5
MAXLEN = float(os.environ.get("MAX_LEN", "0"))  # 음악 길이에 맞출 최대 영상 길이
n = len(cards)
if MAXLEN and hold * (n - 1) + last - fade * (n - 1) > MAXLEN:
    # 마지막 장을 1초 더 길게 두고 나머지를 같은 길이로 줄임
    hold = (MAXLEN + fade * (n - 1) - 1.0) / n
    last = hold + 1.0
durs = [hold] * (len(frames) - 1) + [last]
total = sum(durs) - fade * (len(frames) - 1)
args = ["ffmpeg", "-y", "-v", "error"]
for f, dur in zip(frames, durs):
    args += ["-loop", "1", "-t", str(dur), "-framerate", "30", "-i", f]
args += ["-ss", str(START), "-i", music]
fc, prev, off = [], "0:v", 0.0
for k in range(1, len(frames)):
    off += durs[k - 1] - fade
    lab = f"v{k}"
    fc.append(f"[{prev}][{k}:v]xfade=transition=slideleft:duration={fade}:offset={off:.2f}[{lab}]")
    prev = lab
fc.append(f"[{prev}]format=yuv420p[vout]")
fc.append(f"[{len(frames)}:a]atrim=0:{total:.2f},afade=t=in:d=0.3,afade=t=out:st={total-1.5:.2f}:d=1.5,loudnorm=I=-14:TP=-1.5[aout]")
args += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{total:.2f}", out]
subprocess.run(args, check=True)
print(out, round(total, 2), "s")
