"""White/yellow/red title layers. Each | separates a phrase, never printed."""
import argparse
from PIL import Image, ImageFilter
from cover_title import headline

# x, y, width, height, color(s), optional angle, optional background.
# A multi-color slot takes a phrase for each color, typeset on one baseline.
COLORS={'w':'#ffffff','y':'#ffed22','r':'#ff3730','k':'#101116'}
STYLES={
 'B01':('双行分色','年会|开场|怎么拍|才燃？',[(65,936,950,203,'wy'),(55,1160,970,210,'wr')]),
 'B02':('左叠右大','年会|开场|必看',[(55,956,410,128,'w'),(55,1110,410,244,'y'),(495,958,536,400,'r')]),
 'B03':('单行通栏','全员|当|主角',[(48,1110,984,245,'ywr')]),
 'B04':('数字放大','3|个技巧|拍好|年会',[(48,922,300,458,'y'),(370,945,655,178,'w'),(370,1150,655,210,'wr')]),
 'B05':('红底反白','照片|太少？|试试这一招',[(85,932,910,175,'wy'),(70,1130,940,239,'w',0,'r')]),
 'B06':('斜向错位','今年|年会|全员|出镜',[(51,890,780,242,'wy',6),(210,1135,820,255,'rw',6)]),
 'B07':('关键词标黄','年会|怎么拍|才有|电影感？',[(55,941,335,172,'k',0,'y'),(413,941,602,172,'w'),(55,1150,970,215,'wr')]),
 'B08':('三行阶梯','年会|开场|别再放|PPT',[(54,880,370,130,'w'),(235,1020,455,153,'y'),(297,1195,727,179,'wr')]),
 'B09':('左右问答','不会演？|别慌！|让|AI|来帮忙',[(55,928,475,176,'w',4),(555,928,460,176,'y',-4),(55,1150,970,220,'wrw')])
}

def render(style,text,font=None,index=2):
    slots=STYLES[style][2]
    parts=text.split('|')
    count=sum(len(s[4]) for s in slots)
    if len(parts)!=count or any(not t.strip() or '\n' in t for t in parts):
        raise ValueError(f'{style} 需要 {count} 个非空词组，用 | 分隔')
    it=iter(parts)
    out=Image.new('RGBA',(1080,1440))
    for x,y,w,h,colors,*opts in slots:
        angle=opts[0] if opts else 0
        bg=opts[1] if len(opts)>1 else None
        masks=[headline(next(it),5000,360,'flat',font,index) for c in colors]
        # Equalize ink height for mixed Chinese/Latin runs.
        widths=[round(320*m.width/m.height) for m in masks]
        line=Image.new('RGBA',(sum(widths)+12*(len(widths)-1),320))
        start=0
        for mask,width,c in zip(masks,widths,colors):
            glyph=Image.new('RGBA',(width,320),COLORS[c])
            glyph.putalpha(mask.resize(glyph.size,Image.Resampling.LANCZOS))
            line.alpha_composite(glyph,(start,0))
            start+=width+12
        if angle:
            line=line.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        scale=min((w-(52 if bg else 0))/line.width,(h-(40 if bg else 0))/line.height)
        if scale*320<76:
            raise ValueError('字号过小，请按语义调整分组或换模板')
        line=line.resize((round(line.width*scale),round(line.height*scale)),Image.Resampling.LANCZOS)
        if bg:
            out.paste(COLORS[bg],(x,y,x+w,y+h))
        out.alpha_composite(line,(x+(w-line.width)//2,y+(h-line.height)//2))
    shadow=Image.new('RGBA',out.size)
    shadow.putalpha(out.getchannel('A').filter(ImageFilter.GaussianBlur(6)))
    base=Image.new('RGBA',out.size)
    base.alpha_composite(shadow,(4,8))
    base.alpha_composite(out)
    return base

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('style',choices=STYLES)
    p.add_argument('text')
    p.add_argument('output')
    p.add_argument('--font')
    p.add_argument('--index',type=int,default=2)
    a=p.parse_args()
    result=render(a.style,a.text,a.font,a.index)
    with open(a.output,'xb') as stream:
        result.save(stream,'PNG')
