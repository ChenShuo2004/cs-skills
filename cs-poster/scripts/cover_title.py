"""Render a transparent headline with Pillow. Coordinates refer to final canvas."""
import argparse
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

def headline(text, width, height, side, font=None, index=2):
    if not text.strip() or '\n' in text:
        raise ValueError('每层输入一行非空标题')
    if not font:
        font = next(Path('/System/Library/AssetsV2').glob('**/AssetData/Lantinghei.ttc'), None)
        if not font:
            raise ValueError('请用 --font 和 --index 指定已授权的超粗黑体')
    face = ImageFont.truetype(str(font), 360, index=index)
    x,y,r,b = face.getbbox(text,stroke_width=2)
    ink = Image.new('L',(r-x+8,b-y+8))
    ImageDraw.Draw(ink).text((4-x,4-y),text,font=face,fill=255,stroke_width=2)
    bounds = ink.getbbox()
    if bounds is None:
        raise ValueError('无可见文字')
    ink = ink.crop(bounds)
    w,h = ink.size
    scale = min(width/w, height/h)
    W,H = round(w*scale), round(h*scale)
    if min(W,H)<2:
        raise ValueError('文字区域太小')
    # Inverse perspective projection. Both edges converge towards the far end.
    k = 0 if side=='flat' else .32
    if side=='right':
        ink = ink.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    # At horizontal fraction t the visible span is [kt/2, 1-kt/2].
    # Map both edges back to the full source height and t=1 to x=w.
    mask = ink.transform((W,H),Image.Transform.PERSPECTIVE,
        (w*(1-k)/W,0,0,-h*k*.5/W,h/H,0,-k/W,0),Image.Resampling.BICUBIC)
    if side=='right':
        mask = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return mask.crop(mask.getbbox())

def layer(size, text, box, side="flat", font=None,index=2, align=None):
    x,y,w,h=box
    d=max(1,round(size[0]*.006))
    if min(x,y)<0 or min(w,h)<=d or x+w>size[0] or y+h>size[1]:
        raise ValueError('标题框越界或过小')
    mask=headline(text,w-d,h-d,side,font,index)
    if align is None:
        align = 'right' if side == 'right' else 'left'
    x += {'left': 0, 'center': (w-d-mask.width)//2, 'right': w-d-mask.width}[align]
    if side=='right':
        y+=h-d-mask.height
    out=Image.new('RGBA',size)
    out.paste((12,14,21,210),(x+d,y+d,x+d+mask.width,y+d+mask.height),mask)
    out.paste((213,251,82,255),(x,y,x+mask.width,y+mask.height),mask)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('text')
    p.add_argument('output')
    p.add_argument('--size',type=int,nargs=2,default=(1080,1440))
    p.add_argument('--box',type=int,nargs=4,required=True,metavar=('X','Y','WIDTH','HEIGHT'))
    p.add_argument('--side',choices=['left','right','flat'],default='flat')
    p.add_argument('--align',choices=['left','center','right'])
    p.add_argument('--font')
    p.add_argument('--index',type=int,default=2)
    a=p.parse_args()
    result = layer(a.size,a.text,a.box,a.side,a.font,a.index,a.align)
    with open(a.output,'xb') as f:
        result.save(f,'PNG')
