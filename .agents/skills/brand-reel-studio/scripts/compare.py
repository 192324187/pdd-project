"""Build a standalone visual comparison from trusted, self-contained SVG marks."""
import argparse,base64,html,pathlib,xml.etree.ElementTree as ET
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("brand")
p.add_argument("routes",nargs="+",metavar="SVG|Title|Reason")
p.add_argument("-o",default="directions.html")
a=p.parse_args()
if not 2<=len(a.routes)<=4:p.error("Use two to four routes")
esc=html.escape
cards=[]
for letter,item in zip("ABCD",a.routes):
    if item.count("|")!=2:p.error("Use SVG|Title|Reason")
    src,title,why=item.split("|")
    data=pathlib.Path(src).read_bytes()
    root=ET.fromstring(data)
    if not root.tag.endswith("svg") or not root.get("viewBox"):p.error("Supply a scalable SVG with viewBox")
    url="data:image/svg+xml;base64,"+base64.b64encode(data).decode()
    cards.append(f'<article><b>{letter} &nbsp; {esc(title)}</b><img alt="{esc(title)}" src="{url}"><section><img alt="" width="24" height="24" src="{url}">{esc(a.brand)}</section><p>{esc(why)}</p></article>')
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Logo directions</title><style>
body{margin:6%;background:#f1f1ed;color:#191919;font:17px/1.45 system-ui}h1{letter-spacing:-.05em;font-size:clamp(32px,5vw,76px);overflow-wrap:anywhere}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,245px),1fr));gap:16px}article{background:white;border-radius:20px;padding:24px;overflow-wrap:anywhere}article>img{display:block;margin:48px auto;width:65%;height:168px;object-fit:contain}section{border-top:1px solid #ddd;padding-top:20px;display:flex;gap:10px;align-items:center;font-weight:650}section img{object-fit:contain;flex:none}p{color:#505050;font-size:15px}</style>"""
pathlib.Path(a.o).write_text(page+"<h1>"+esc(a.brand)+"</h1><main>"+"".join(cards)+"</main></html>",encoding="utf-8")
