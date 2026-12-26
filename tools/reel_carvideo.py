"""차 영상 + 카드뉴스 문구형 릴스 (9:16)
사용: python3 reel4.py spec.json 출력.mp4
spec = {"music": "...mp3", "music_start": 8, "scenes": [
   {"clip": "a.mp4", "ss": 1.0, "dur": 3.4, "head": [["무심사 ", "Y"], ["장기렌트", "W"]], "sub": ["신용등급 상관없이", "..."]}, ...],
  "end": 2.4}
글자는 인스타 화면 가림 영역(위 230px, 아래 480px, 오른쪽 230px)을 피해 아래쪽 안전 영역에 둔다.
"""
import sys, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

spec = json.load(open(sys.argv[1])); out = sys.argv[2]
W, H = 1080, 1920
BLK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
if not os.path.exists(BLK): BLK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
COL = {"Y": (255, 212, 0), "W": (255, 255, 255), "G": (200, 200, 200)}
tmp = tempfile.mkdtemp()

def shadow_text(im, xy, txt, font, fill):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 3, xy[1] + 4), txt, font=font, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(sh)
    ImageDraw.Draw(im).text(xy, txt, font=font, fill=fill + (255,))

def overlay(scene, i):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 아래쪽 어둡게 (글자 가독성)
    g = Image.new("L", (1, H), 0)
    for y in range(H):
        t = max(0.0, (y - 900) / 700) if not scene.get("hook") else 0.55
        g.putpixel((0, y), int(min(1, t) * 200))
    im.alpha_composite(Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (g.resize((W, H)),)))
    d = ImageDraw.Draw(im)
    x = 80
    fh = ImageFont.truetype(BLK, scene.get("head_size", 104))
    fs = ImageFont.truetype(BLD, 54)
    sub = scene.get("sub", [])
    heads = scene["head"]
    if scene.get("hook"):
        fh = ImageFont.truetype(BLK, scene.get("head_size", 124))
    hl = int(fh.size * 1.25)
    y = 1400 - len(sub) * 74 - 30 - len(heads) * hl
    if scene.get("hook"):
        y = 640
    for line in heads:
        cx = x
        for txt, c in line:
            shadow_text(im, (cx, y), txt, fh, COL[c]); cx += d.textlength(txt, font=fh)
        y += hl
    y += 20
    for line in sub:
        parts = line if isinstance(line, list) else [[line, "W"]]
        cx = x
        for txt, c in parts:
            shadow_text(im, (cx, y), txt, fs, COL[c]); cx += d.textlength(txt, font=fs)
        y += 74
    # 위쪽 작은 계정 표시
    shadow_text(im, (x, 250), "팀 세일즈파트너", ImageFont.truetype(BLD, 36), COL["Y"])
    p = os.path.join(tmp, f"o{i}.png"); im.save(p); return p

def end_card(dur, line="신차 장기렌트 상담 · 딜러 협업", cta="DM으로 편하게 물어보세요"):
    im = Image.new("RGB", (W, H), (17, 17, 17)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(BLK, 96); f2 = ImageFont.truetype(BLD, 52); f3 = ImageFont.truetype(BLK, 64)
    def c(t, f, y, col):
        d.text(((W - 230 - d.textlength(t, font=f)) / 2 + 115, y), t, font=f, fill=col)
    c("팀 세일즈파트너", f1, 700, COL["Y"])
    c(line, f2, 840, COL["W"])
    d.rounded_rectangle([250, 960, 830, 1070], radius=55, fill=COL["Y"])
    c("010-5693-9658", f3, 970, (17, 17, 17))
    c(cta, f2, 1110, COL["Y"])
    p = os.path.join(tmp, "end.png"); im.save(p); return p

scenes = spec["scenes"]; end = spec.get("end", 2.4); fade = 0.2
args = ["ffmpeg", "-y", "-v", "error"]
fc = []; n = 0
for i, s in enumerate(scenes):
    args += ["-ss", str(s["ss"]), "-t", f"{s['dur'] + fade:.2f}", "-i", s["clip"]]
    args += ["-loop", "1", "-t", f"{s['dur'] + fade:.2f}", "-i", overlay(s, i)]
for k, s in enumerate(scenes):
    v, o = 2 * k, 2 * k + 1
    fc.append(f"[{v}:v]scale={int(W*1.06)}:{int(H*1.06)}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1,"
              f"eq=contrast=1.04:saturation=0.95,tpad=stop_mode=clone:stop_duration=2[b{k}]")
    fc.append(f"[{o}:v]format=rgba[t{k}]" if s.get("hook") else f"[{o}:v]format=rgba,fade=t=in:st=0.05:d=0.15:alpha=1[t{k}]")
    fc.append(f"[b{k}][t{k}]overlay=0:0:shortest=1,format=yuv420p[s{k}]")
ei = 2 * len(scenes)
args += ["-loop", "1", "-t", f"{end:.2f}", "-framerate", "30", "-i", end_card(end, spec.get("end_line", "신차 장기렌트 상담 · 딜러 협업"), spec.get("end_cta", "DM으로 편하게 물어보세요"))]
fc.append(f"[{ei}:v]scale={W}:{H},setsar=1,format=yuv420p[s{len(scenes)}]")
prev, off = "s0", 0.0
for k in range(1, len(scenes) + 1):
    off += (scenes[k - 1]["dur"] + fade) - fade if k == 1 else scenes[k - 1]["dur"]
    fc.append(f"[{prev}][s{k}]xfade=transition=fade:duration={fade}:offset={off:.2f}[x{k}]"); prev = f"x{k}"
total = sum(s["dur"] for s in scenes) + end
args += ["-ss", str(spec.get("music_start", 0)), "-i", spec["music"]]
mi = ei + 1
if spec.get("voice"):
    args += ["-i", spec["voice"]]
    vi = mi + 1
    vd = f"{spec.get('voice_delay', 0.3)*1000:.0f}"
    fc.append(f"[{mi}:a]atrim=0:{total:.2f},volume=0.16,afade=t=out:st={total - 1.2:.2f}:d=1.2[m]")
    fc.append(f"[{vi}:a]highpass=f=80,acompressor=threshold=0.1:ratio=3,adelay={vd}|{vd},apad[v]")
    fc.append(f"[m][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]")
else:
    fc.append(f"[{mi}:a]atrim=0:{total:.2f},afade=t=out:st={total - 1.2:.2f}:d=1.2,loudnorm=I=-14:TP=-1.5[a]")
args += ["-filter_complex", ";".join(fc), "-map", f"[{prev}]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-t", f"{total:.2f}", out]
subprocess.run(args, check=True)
print(out, round(total, 2), "s")
