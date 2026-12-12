"""카드뉴스 표지 → 스토리용 1080x1920 이미지
사용: python3 story.py 표지.jpg 출력.jpg 종류(dealer|customer)
"""
import sys
from PIL import Image, ImageDraw, ImageFont
src, out, kind = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 1080, 1920
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
im = Image.new("RGB", (W, H), "#111111")
d = ImageDraw.Draw(im)
label = "딜러님 필독" if kind == "dealer" else "새 카드뉴스"
f = ImageFont.truetype(R, 44)
tw = d.textlength(label, font=f)
d.rectangle([90, 250, 90 + tw + 48, 250 + 78], fill="#ffd400")
d.text((114, 258), label, font=f, fill="#111111")
card = Image.open(src).convert("RGB").resize((900, 1125), Image.LANCZOS)
im.paste(card, (90, 380))
f2 = ImageFont.truetype(B, 50)
msg = "프로필에서 전체 보기"
d.text(((W - d.textlength(msg, font=f2)) / 2, 1560), msg, font=f2, fill="#ffffff")
f3 = ImageFont.truetype(R, 36)
sub = "팀 세일즈파트너"
d.text(((W - d.textlength(sub, font=f3)) / 2, 1640), sub, font=f3, fill="#9a9a9a")
im.save(out, quality=92)
