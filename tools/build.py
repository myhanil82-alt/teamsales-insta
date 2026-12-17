import json, html, os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from content import POSTS, CTA
from playwright.sync_api import sync_playwright

OUT = os.environ.get("OUT", "/home/claude/week1/img")
os.makedirs(OUT, exist_ok=True)

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:"Noto Sans CJK KR",sans-serif;background:#111;word-break:keep-all}
.card{width:1080px;height:1350px;position:relative;overflow:hidden;background:#111;color:#fff}
.band{position:absolute;left:0;right:0;top:0;height:700px;background:#ffd400}
.kicker{position:absolute;left:84px;top:96px;font-size:34px;font-weight:900;color:#111;letter-spacing:2px}
.cover h1{position:absolute;left:84px;right:84px;top:180px;font-size:118px;line-height:1.14;font-weight:900;color:#111;letter-spacing:-5px;white-space:pre-line}
.cover .sub{position:absolute;left:84px;right:84px;top:790px;font-size:46px;line-height:1.5;font-weight:700;white-space:pre-line}
b{color:#ffd400}
.foot{position:absolute;left:84px;right:84px;bottom:70px;display:flex;justify-content:space-between;font-size:26px;color:#8a8a8a}
.inner .wrap{position:absolute;left:84px;right:84px;top:96px;bottom:160px;display:flex;flex-direction:column;justify-content:center}
.num{width:120px;height:120px;background:#ffd400;color:#111;font-size:64px;font-weight:900;display:flex;align-items:center;justify-content:center;flex:none}
.inner h2{margin-top:64px}.inner .wrap>h2:first-child{margin-top:40px}.inner h2{;font-size:72px;line-height:1.25;font-weight:900;letter-spacing:-3px;white-space:pre-line}
.inner .body{margin-top:48px;font-size:46px;line-height:1.7;color:#ddd}
.quote{margin-top:48px;padding:36px 40px;border:4px solid #ffd400;font-size:42px;line-height:1.55;font-weight:700;white-space:pre-line}
.cta .band{height:620px}
.cta h1{position:absolute;left:84px;right:84px;top:180px;font-size:112px;line-height:1.14;font-weight:900;color:#111;letter-spacing:-5px;white-space:pre-line}
.cta ul{position:absolute;left:84px;right:84px;top:690px;list-style:none}
.cta li{font-size:42px;font-weight:700;line-height:1;padding:22px 0;border-bottom:1px solid #333}
.cta li:before{content:"";display:inline-block;width:18px;height:18px;background:#ffd400;margin-right:24px;vertical-align:middle}
.contact{position:absolute;left:84px;right:84px;top:1010px;font-size:44px;font-weight:900;line-height:1.6}
.contact span{color:#ffd400}
"""

FIT = """
() => {
 const fit=(el,box,min)=>{let s=parseFloat(getComputedStyle(el).fontSize);
  while((el.scrollWidth>el.clientWidth+1 || (box && el.getBoundingClientRect().bottom>box)) && s>min){s-=2;el.style.fontSize=s+'px';}};
 document.querySelectorAll('.cover h1,.cta h1').forEach(h=>{h.style.whiteSpace='pre';fit(h,640,60)});
 const w=document.querySelector('.inner .wrap');
 if(w){let bad=()=>w.scrollHeight>w.clientHeight+1;
   let els=[...w.querySelectorAll('h2,.body,.quote')];let k=0;
   while(bad()&&k<40){els.forEach(e=>{e.style.fontSize=(parseFloat(getComputedStyle(e).fontSize)*0.96)+'px'});k++;}}
 const h2=document.querySelector('.inner h2'); if(h2){h2.style.whiteSpace='pre';fit(h2,null,40)}
 const q=document.querySelector('.quote'); if(q){q.style.whiteSpace='pre';let s=parseFloat(getComputedStyle(q).fontSize);while(q.scrollWidth>q.clientWidth+1&&s>28){s-=2;q.style.fontSize=s+'px'}}
 return document.body.innerText.length;
}"""

def foot(i, n):
    return f'<div class="foot"><span>팀 세일즈파트너</span><span>{i} / {n}</span></div>'

def esc(s):  # allow <b> in sub only
    return html.escape(s)

def pages(p):
    n = len(p["slides"]) + 2
    out = []
    out.append(f'<div class="card cover"><div class="band"></div><div class="kicker">{esc(p["kicker"])}</div>'
               f'<h1>{esc(p["title"])}</h1><div class="sub">{p["sub"]}</div>{foot(1,n)}</div>')
    for k,(h,b,q) in enumerate(p["slides"]):
        qh = f'<div class="quote">{esc(q)}</div>' if q else ""
        badge = "" if re.match(r"^[①-⑤0-9Q✓]", h) else f'<div class="num">{k+1}</div>'
        out.append(f'<div class="card inner"><div class="wrap">{badge}'
                   f'<h2>{esc(h)}</h2><div class="body">{esc(b)}</div>{qh}</div>{foot(k+2,n)}</div>')
    c = CTA[p["type"]]
    lis = "".join(f"<li>{esc(x)}</li>" for x in c["lines"])
    out.append(f'<div class="card cta"><div class="band"></div><div class="kicker">{esc(c["kicker"])}</div>'
               f'<h1>{esc(c["title"])}</h1><ul>{lis}</ul>'
               f'<div class="contact"><span>DM</span> 또는 <span>010-5693-9658</span></div>{foot(n,n)}</div>')
    return out

manifest = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = br.new_page(viewport={"width":1080,"height":1350})
    for p in POSTS:
        files = []
        for i, body in enumerate(pages(p), 1):
            pg.set_content(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
            pg.evaluate(FIT)
            f = f"{OUT}/{p['id']}_{i}.png"
            pg.screenshot(path=f, clip={"x":0,"y":0,"width":1080,"height":1350})
            files.append(os.path.basename(f))
        manifest.append(dict(id=p["id"], day=p["day"], time=p["time"], type=p["type"],
                             title=p["title"].replace("\n"," "), caption=p["caption"], files=files))
    br.close()
json.dump(manifest, open(os.path.join(os.path.dirname(OUT), "manifest.json"),"w"), ensure_ascii=False, indent=1)
print(sum(len(m["files"]) for m in manifest), "images")
