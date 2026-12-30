"""Build one-sided A4 mini-books. Requires PyMuPDF, Pillow, reportlab.
Run from any directory: python scripts/build_minibook.py [book-id ...]
After building, add printPdf to that book's catalogue entry.
"""
from pathlib import Path
import argparse, io, json
from urllib.parse import quote
import fitz
from PIL import Image
from reportlab.graphics.barcode import qrencoder

MM = 72 / 25.4
W, H = 297 * MM, 210 * MM
PW, PH = W / 4, H / 2
M = 5 * MM
INK = (0.22, 0.16, 0.11)
MUTED = (0.43, 0.34, 0.25)
GREEN = (0.29, 0.40, 0.25)
FONT = fitz.Font("china-s")
BASE = "https://bpyj.github.io/chinese-storybook-library/"
ROOT = Path(__file__).resolve().parent.parent

def page(doc):
    p = doc.new_page(width=PW, height=PH)
    p.insert_font(fontname="CJK", fontbuffer=FONT.buffer)
    return p

def put(p, text, x, y, size, color=INK, center=False):
    if center:
        x -= FONT.text_length(text, fontsize=size) / 2
    p.insert_text((x, y), text, fontsize=size, fontname="CJK", color=color)

def lines(text, size, width):
    # Keep closing punctuation attached to the previous character and opening
    # punctuation attached to the next character.
    import re
    tokens=re.findall(r'[“‘（《【]*[^“‘（《【，。！？；：、”’）》】][，。！？；：、”’）》】]*|.',text)
    result, line = [], ""
    for token in tokens:
        if line and FONT.text_length(line+token,fontsize=size)>width:
            result.append(line); line=token
        else:
            line+=token
    if line: result.append(line)
    return result

def paragraph(p, text, y, size, step, color=INK, center=False):
    for line in lines(text, size, PW - 2*M):
        put(p, line, PW/2 if center else M, y, size, color, center)
        y += step
    return y

def picture(p, path, y):
    with Image.open(path) as source:
        im = source.convert("RGB")
        im.thumbnail((780, 780), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        im.save(out, "JPEG", quality=76, optimize=True)
        width = PW-2*M
        height = min(width*im.height/im.width, 125)
        p.insert_image(fitz.Rect(M, y, PW-M, y+height), stream=out.getvalue(), keep_proportion=True)
    return y+height

def qr(p,url,y):
    code=qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
    code.addData(url)
    code.make()
    n=len(code.modules)
    size=27*MM; unit=size/(n+8); x=(PW-size)/2
    sh=p.new_shape()
    for row, values in enumerate(code.modules):
        for col, black in enumerate(values):
            if black:
                sh.draw_rect(fitz.Rect(x+(col+4)*unit,y+(row+4)*unit,x+(col+5)*unit,y+(row+5)*unit))
    sh.finish(color=None,fill=(0,0,0)); sh.commit()

def build(entry):
    data_path=ROOT / entry["bookFile"]
    b=json.loads(data_path.read_text(encoding="utf-8"))
    assert len(b["pages"])==6, "Mini-book template requires six story pages"
    panels=fitz.open()
    for i, story in enumerate(b["pages"],1):
        p=page(panels)
        bottom=picture(p,data_path.parent/story["image"],M+2)
        end=paragraph(p,story["hanzi"],bottom+27,14.5,23)
        assert end-23 < PH-30, f"Text overflow on {entry['id']} page {i}"
        put(p,str(i),PW/2,PH-17,9,MUTED,True)
    p=page(panels) # Back cover
    put(p,"小小故事屋",PW/2,32,15,GREEN,True)
    idiom=b.get("idiom")
    heading=idiom["title"] if idiom else "好朋友，互相帮助"
    put(p,heading,PW/2,68,16,INK,True)
    meaning=idiom["meaning"] if idiom else "朋友遇到困难时，我们可以一起帮忙。"
    end=paragraph(p,meaning,91,11.5,18,MUTED,True)
    qr(p,BASE+"reader.html?book="+quote(entry["id"]),max(162,end+9))
    put(p,"扫码听故事、玩游戏",PW/2,265,10,GREEN,True)
    p=page(panels) # Front cover
    put(p,"小小故事屋",PW/2,30,12,GREEN,True)
    title=entry.get("coverTitle",b["title"])
    put(p,title,PW/2,60,min(21,(PW-2*M)/len(title)),INK,True)
    put(p,entry.get("coverSubtitle",entry["series"]),PW/2,82,13,MUTED,True)
    picture(p,ROOT / entry["cover"],104)
    put(p,"慢慢的奇妙世界" if idiom else "和慢慢一起读故事",PW/2,PH-35,11,GREEN,True)
    sheet=fitz.open()
    s=sheet.new_page(width=W,height=H)
    # Indexes: pages 1..6, back, front. Top row is inverted.
    for i, idx in enumerate([3,2,1,0,4,5,6,7]):
        col,row=i%4,i//4
        rect=fitz.Rect(col*PW,row*PH,(col+1)*PW,(row+1)*PH)
        s.show_pdf_page(rect,panels,idx,rotate=180 if row==0 else 0,keep_proportion=False)
    # Solid line = cut only; dashed lines = fold.
    for x in (PW,2*PW,3*PW):
        s.draw_line((x,M),(x,H-M),color=(.55,.55,.55),width=.5,dashes="[3 3] 0")
    for a,z in ((M,PW),(3*PW,W-M)):
        s.draw_line((a,PH),(z,PH),color=(.55,.55,.55),width=.5,dashes="[3 3] 0")
    s.draw_line((PW,PH),(3*PW,PH),color=(0,0,0),width=.8)
    sheet.set_metadata({"title":entry["title"]+" - A4 Mini Book","subject":"Single-sided A4: fold dashed lines; cut only solid centre line","creator":"小小故事屋"})
    sheet.subset_fonts()
    target=ROOT/entry["printPdf"] if entry.get("printPdf") else data_path.parent/"mini-book.pdf"
    sheet.save(target,garbage=4,deflate=True)
    print(target, target.stat().st_size)
    sheet.close(); panels.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids",nargs="*")
    args=parser.parse_args()
    catalog=json.loads((ROOT/"books/catalog.json").read_text(encoding="utf-8"))
    for entry in catalog["books"]:
        if not args.ids or entry["id"] in args.ids:
            build(entry)
