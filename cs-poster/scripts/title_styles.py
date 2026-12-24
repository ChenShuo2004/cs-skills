"""Render numbered transparent promo headline layouts. Use | for semantic breaks."""
import argparse
from PIL import Image
from cover_title import layer

# Each slot is a bounding rectangle on a 1080 x 1440 design grid.
# Rotation is applied before fitting the rectangle so corners stay intact.
STYLES = {
 '01':('顶端横幅',[(55,65,970,285)]),
 '02':('方阵大字',[(70,210,940,495),(70,735,940,495)]),
 '03':('右侧直排',[(720,70,300,1300,0,'vertical')]),
 '04':('对角呼应',[(55,65,690,345),(335,1030,690,345)]),
 '05':('上扬斜排',[(55,410,970,620,19)]),
 '06':('左右夹景',[(55,90,240,560,0,'vertical'),(785,790,240,560,0,'vertical')]),
 '07':('底部透视',[(55,1060,970,315,0,'right')]),
 '08':('逐字阶梯',[(55,120,970,1200,0,'steps')]),
 '09':('弧形拱顶',[(55,75,970,470,0,'arch')]),
 '10':('数字主角',[(55,80,970,430),(55,525,970,230)]),
 '11':('双行倾斜',[(55,620,800,380,10),(180,1010,845,365,10)]),
 '12':('上下框景',[(55,70,970,270),(55,1090,970,280)]),
 '13':('侧栏横题',[(55,75,225,470,0,'vertical'),(335,365,690,260)]),
 '14':('左小右大',[(55,860,285,510,0,'vertical'),(365,860,660,510)]),
 '15':('三段递进',[(55,110,400,205),(55,345,635,315),(55,690,970,490)]),
 '16':('交叉倾角',[(55,175,925,455,13),(135,675,890,470,-12)]),
 '17':('纵深双行',[(55,65,970,315,0,'left'),(55,410,970,315,0,'right')]),
 '18':('中心聚焦',[(305,360,470,145),(55,530,970,395),(240,955,600,165)])
}

def render(style,text,size=(1080,1440),font=None,index=2):
    slots=STYLES[style][1]
    parts=text.split('|')
    if len(parts)!=len(slots) or any(not t.strip() or '\n' in t for t in parts):
        raise ValueError(f'{style} 需要 {len(slots)} 个非空词组，用 | 分隔')
    canvas=Image.new('RGBA',size)
    def place(t,x,y,w,h,angle=0,mode='flat'):
        if mode in ('vertical','steps','arch'):
            n=len(t)
            if n>8 or any(c.isspace() for c in t):
                raise ValueError('逐字排版请使用 1–8 个无空格字符')
            for i,c in enumerate(t):
                u=i/max(1,n-1)
                if mode=='vertical':
                    place(c,x,y+i*h/n,w,h/n*.96)
                elif mode=='steps':
                    d=min(w/(1+.72*(n-1)),h/n)
                    place(c,x+u*(w-d),y+i*h/n,d,d*.97)
                else:
                    d=w/n
                    place(c,x+i*d,y+(h-min(d,h))*(2*u-1)**2,d*.99,min(d,h),32*(.5-u))
            return
        tile=layer((1600,1200),t,(0,0,1600,1200),mode,font,index)
        tile=tile.crop(tile.getbbox())
        if angle:
            tile=tile.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        scale=min(w*size[0]/1080/tile.width,h*size[1]/1440/tile.height)
        tile=tile.resize((max(1,round(tile.width*scale)),max(1,round(tile.height*scale))),Image.Resampling.LANCZOS)
        pos=(round((x+w/2)*size[0]/1080-tile.width/2),round((y+h/2)*size[1]/1440-tile.height/2))
        canvas.alpha_composite(tile,pos)
    for t,slot in zip(parts,slots):
        place(t,*slot)
    return canvas

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('style',choices=STYLES)
    p.add_argument('text')
    p.add_argument('output')
    p.add_argument('--size',nargs=2,type=int,default=(1080,1440))
    p.add_argument('--font')
    p.add_argument('--index',type=int,default=2)
    args=p.parse_args()
    result=render(args.style,args.text,tuple(args.size),args.font,args.index)
    with open(args.output,'xb') as stream:
        result.save(stream,'PNG')
