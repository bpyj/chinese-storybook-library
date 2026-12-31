"""A4 foldable paper activity books. Requires PyMuPDF, Pillow and reportlab.
Add each title's activity.json and activityPdf field to catalog.json, then
run python scripts/build_activitybook.py [book-id ...].
"""
import argparse, io, json, math
from pathlib import Path
import fitz
from PIL import Image
from build_minibook import ROOT, W, H, PW, PH, M, FONT, page, put, paragraph

BLACK=(.12,.12,.12)
GREEN=(.30,.40,.25)
TERRACOTTA=(.60,.25,.16)
GRAY=(.38,.38,.38)
LINE=(.65,.65,.65)
PALE=(.72,.72,.72)
LETTERS="ABC"

def label(p, text, x, y, size=12, color=BLACK, center=False):
    put(p,text,x,y,size,color,center)

def line(p,a,b,color=LINE,width=.7,dashes=None):
    p.draw_line(a,b,color=color,width=width,dashes=dashes)

def rect(p,x,y,w,h,color=LINE,width=.7):
    p.draw_rect(fitz.Rect(x,y,x+w,y+h),color=color,width=width)

def circle(p,x,y,r=4,fill=None):
    p.draw_circle((x,y),r,color=GRAY,width=.85,fill=fill)

def photo(p,source,x,y,w,h):
    with Image.open(source) as im:
        im=im.convert("RGB")
        im.thumbnail((600,600),Image.Resampling.LANCZOS)
        buf=io.BytesIO()
        im.save(buf,"JPEG",quality=74,optimize=True)
    p.insert_image(fitz.Rect(x,y,x+w,y+h),stream=buf.getvalue(),keep_proportion=True)

def header(doc,n,title,instruction):
    p=page(doc)
    label(p,title,PW/2,33,20,GREEN,True)
    line(p,(M,43),(PW-M,43),width=.7)
    end=paragraph(p,instruction,60,11.5,17,BLACK)
    assert end<100
    label(p,str(n),PW/2,PH-15,9,GRAY,True)
    return p

def stars(p,y):
    for x in (PW/2-49,PW/2,PW/2+49):
        pts=[]
        for n in range(10):
            a=-math.pi/2+n*math.pi/5
            r=17 if n%2==0 else 7.5
            pts.append((x+r*math.cos(a),y+r*math.sin(a)))
        pts.append(pts[0])
        sh=p.new_shape(); sh.draw_polyline(pts); sh.finish(color=GRAY,width=.9); sh.commit()

def build(entry):
    folder=(ROOT/entry["bookFile"]).parent
    book=json.loads((folder/"book.json").read_text(encoding="utf-8"))
    a=json.loads((folder/"activity.json").read_text(encoding="utf-8"))
    def scene(i):
        return folder/book["pages"][i-1]["image"]
    panels=fitz.open()
    # 1: circle the answer; large, open circles.
    p=header(panels,1,"选一选","圈出正确的答案。")
    for i,q in enumerate(a["choice"]):
        y=91+i*92
        label(p,f"{i+1}. "+q["question"],M,y,13)
        for j,opt in enumerate(q["options"]):
            yy=y+23+j*22
            circle(p,M+7,yy-4)
            label(p,LETTERS[j]+"  "+opt,M+18,yy,13)
    # 2: matching, with a generous clear corridor.
    p=header(panels,2,"连一连","把词语和正确的图片连起来。")
    m=a["match"]
    for i,(word,num) in enumerate(zip(m["words"],m["pictures"])):
        y=80+i*62
        label(p,word,M,y+24,12)
        circle(p,74,y+20,3,(.35,.35,.35))
        circle(p,118,y+20,3,(.35,.35,.35))
        photo(p,scene(num),124,y,72,51.3)
        label(p,LETTERS[i],157.5,y+59,9,GRAY,True)
    # 3: two big pictures to choose between.
    q=a["picture"]
    p=header(panels,3,"看图找答案",q["question"])
    for i,num in enumerate(q["pictures"]):
        y=80+i*91
        circle(p,M+9,y+40,6)
        label(p,LETTERS[i],M+9,y+67,11,GRAY,True)
        photo(p,scene(num),M+27,y,144,84)
    # 4: write 1,2,3 in boxes (order of events).
    p=header(panels,4,"排一排","按故事顺序，在方框里写1、2、3。")
    for i,num in enumerate(a["order"]["pictures"]):
        y=80+i*63
        rect(p,M+10,y+13,29,29,GRAY,.95)
        photo(p,scene(num),M+56,y,120,54)
    # 5: large free drawing area.
    p=header(panels,5,"画一画",a["draw"])
    rect(p,M,96,PW-2*M,PH-131,LINE,.8)
    # 6: trace two characters, then independently write one.
    p=header(panels,6,"写一写","先描一描灰色的字，再自己写。")
    for i,char in enumerate(a["trace"]):
        y=82+i*92
        label(p,char,M,y+13,15)
        for j in range(3):
            x=M+j*61
            rect(p,x,y+22,54,54,GRAY,.7)
            line(p,(x+27,y+22),(x+27,y+76),PALE,.45,"[2 2] 0")
            line(p,(x,y+49),(x+54,y+49),PALE,.45,"[2 2] 0")
            if j<2: label(p,char,x+27,y+62,37,PALE,True)
    # back: key, achievement, 3 stars children can colour.
    p=page(panels)
    label(p,"我完成啦！",PW/2,33,20,GREEN,True)
    stars(p,65)
    label(p,"给自己涂上星星！",PW/2,99,12,GRAY,True)
    line(p,(M,112),(PW-M,112))
    label(p,"家长参考答案",PW/2,133,14,center=True)
    ch="、".join(LETTERS[q["answer"]] for q in a["choice"])
    match="；".join(w+"-"+LETTERS[i] for w,i in zip(m["words"],m["answers"]))
    yy=157
    for text in ["1. 选一选："+ch,"2. 连一连：",match,"3. 看图："+LETTERS[a["picture"]["answer"]],"4. 从上到下："+ "、".join(map(str,a["order"]["answers"])),"5-6. 自由画画、练习写字。"]:
        yy=paragraph(p,text,yy,10.5,15,BLACK)
    assert yy<PH-12
    # front cover
    p=page(panels)
    label(p,"小小故事屋",PW/2,29,12,GREEN,True)
    label(p,"游戏小书",PW/2,61,25,TERRACOTTA,True)
    title=entry.get("coverTitle",book["title"])
    label(p,title,PW/2,86,min(17,(PW-2*M)/len(title)),center=True)
    if book.get("idiom"): label(p,book["idiom"]["title"],PW/2,105,12,GRAY,True)
    photo(p,ROOT/entry["cover"],M,117,PW-2*M,108)
    label(p,"姓名：",M,254,12)
    line(p,(M+39,257),(PW-M,257),GRAY,.7)
    label(p,"读故事，一起玩！",PW/2,278,10,GRAY,True)
    sheet=fitz.open(); s=sheet.new_page(width=W,height=H)
    for i,idx in enumerate([3,2,1,0,4,5,6,7]):
        col,row=i%4,i//4
        s.show_pdf_page(fitz.Rect(col*PW,row*PH,(col+1)*PW,(row+1)*PH),panels,idx,rotate=180 if row==0 else 0,keep_proportion=False)
    for x in (PW,2*PW,3*PW):
        line(s,(x,M),(x,H-M),LINE,.5,"[3 3] 0")
    for x,z in ((M,PW),(3*PW,W-M)):
        line(s,(x,PH),(z,PH),LINE,.5,"[3 3] 0")
    line(s,(PW,PH),(3*PW,PH),BLACK,.8)
    sheet.set_metadata({"title":entry["title"]+" - 游戏小书","subject":"A4 single sided. Fold dashed lines; cut only the solid centre line.","creator":"小小故事屋"})
    sheet.subset_fonts()
    path=ROOT/entry.get("activityPdf",str((folder/"activity-book.pdf").relative_to(ROOT)))
    sheet.save(path,garbage=4,deflate=True)
    print(path,path.stat().st_size)
    sheet.close(); panels.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids",nargs="*"); args=parser.parse_args()
    for entry in json.loads((ROOT/"books/catalog.json").read_text(encoding="utf-8"))["books"]:
        if (not args.ids or entry["id"] in args.ids) and (ROOT/entry["bookFile"]).with_name("activity.json").exists():
            build(entry)
