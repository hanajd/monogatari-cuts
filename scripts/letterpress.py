"""Typeset at a fixed 1920 × 1080 master. All coordinates are display pixels."""
from functools import lru_cache
from pathlib import Path
import os

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1920, 1080
PALETTES = {
    # Background / foreground / spot ink / secondary solid. Adapted for contrast.
    'coral':  ('#D24A36', '#FFF8EF', '#FFEBAC', '#923C38'),
    'shell':  ('#F9F5F2', '#BA422C', '#613733', '#E9B393'),
    'leaf':   ('#AED556', '#253817', '#B52122', '#648044'),
    'sprout': ('#FAF8F2', '#506923', '#B52122', '#B5D27D'),
    'rose':   ('#F28088', '#41182A', '#711625', '#C83A53'),
    'blush':  ('#FCF7F1', '#A32346', '#41182A', '#E994AF'),
    'aqua':   ('#6BD0DE', '#093945', '#771626', '#4FA0B4'),
    'ice':    ('#F9F7F0', '#116476', '#771626', '#ABDFE3'),
    'stone':  ('#B7AA97', '#2F251C', '#521C1E', '#8D725C'),
    'chalk':  ('#FCF9F2', '#64564A', '#521C1E', '#D3BDA5'),
    'red':    ('#BD2026', '#FCF7F1', '#FFCF77', '#7A1926'),
    'paper':  ('#FBF8F2', '#B72128', '#164D63', '#DCC3A9'),
    'blue':   ('#196489', '#FBF8F2', '#FFCB68', '#10354F'),
    'mist':   ('#FBF8F2', '#196489', '#AC282F', '#C3D7D7'),
    'gold':   ('#F8C66E', '#503024', '#8E1922', '#DF934C'),
    'honey':  ('#FCF7EB', '#98511C', '#8B203A', '#D9BA89'),
    'ink':    ('#17161C', '#FFF8E8', '#F24232', '#457683'),
    'ivory':  ('#F9F6EC', '#18161A', '#C01D12', '#1B666C'),
}
LAYOUTS = {'h','v','step','word','aside','title','build','file','mask','cross','split','blank'}


def palette(name):
    if name not in PALETTES:
        raise ValueError(f'未知色板 {name!r}，可选 {", ".join(PALETTES)}')
    return dict(zip(('bg','fg','accent','muted'),PALETTES[name]))


def font_sources():
    mac = Path('/System/Library/Fonts')
    jp = [(f,0) for f in mac.glob('*明朝*ProN.ttc')]
    zh = [(mac/'Hiragino Sans GB.ttc',0),(mac/'Supplemental/Songti.ttc',6)]
    root = Path('/usr/share/fonts')
    for folder in [root/'opentype/noto',root/'truetype/noto',Path.home()/'.local/share/fonts']:
        for family in ['Serif','Sans']:
            ttc = folder/f'Noto{family}CJK-Regular.ttc'
            jp.extend([(ttc,0),(folder/f'Noto{family}CJKjp-Regular.otf',0)])
            zh.extend([(ttc,2),(folder/f'Noto{family}CJKsc-Regular.otf',0)])
    win = Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    jp.extend([(win/'yumin.ttf',0),(win/'msmincho.ttc',0),(win/'YuGothM.ttc',0)])
    zh.extend([(win/'msyh.ttc',0),(win/'simsun.ttc',0)])
    return jp,zh


def face_spec(arg):
    a,sep,b = arg.rpartition('#')
    src = (Path(a).expanduser(),int(b)) if sep and b.isdigit() else (Path(arg).expanduser(),0)
    if not src[0].is_file():
        raise ValueError(f'找不到字体 {src[0]}')
    return src


@lru_cache(24)
def charset(face):
    with TTFont(str(face[0]),fontNumber=face[1],lazy=True) as f:
        return frozenset(f.getBestCmap())


@lru_cache(128)
def font(face,n):
    return ImageFont.truetype(str(face[0]),size=n,index=face[1])


class Fonts:
    def __init__(self,main=None,sub=None):
        jp,zh = font_sources()
        if main:
            jp.insert(0,face_spec(main))
        if sub:
            zh.insert(0,face_spec(sub))
        self.faces = [[v for v in a if v[0].is_file()] for a in (jp+zh,zh+jp)]
        if not self.faces[0]:
            raise ValueError('缺少中日文字体。安装 Noto CJK 或指定 --font 和 --zh-font。')

    @lru_cache(4096)
    def get(self,g,n,sub=False):
        for face in self.faces[sub]:
            if ord(g) in charset(face):
                return font(face,n)
        raise ValueError(f'缺字 {g!r} U+{ord(g):04X}，请指定包含此字的字体。')


def han(g):
    return '\u3400' <= g <= '\u9fff' or '\U00020000' <= g <= '\U000323af'


def flow(text):
    return text.split('|')


class Plate:
    def __init__(self,fonts,card,index,burn):
        self.fonts, self.card, self.index = fonts, card, index
        self.p = palette(card['palette'])
        self.fg, self.spot = self.p['fg'], self.p['accent']
        self.im = Image.new('RGB',(WIDTH,HEIGHT),self.p['bg'])
        self.d = ImageDraw.Draw(self.im)
        # Unused translations must never shift or resize the original type.
        self.caption = card.get('zh','') if burn else ''

    def mark(self,g,x,y,n,col,sub=False,rotate=False):
        if g.isspace():
            return
        f = self.fonts.get(g,n,sub)
        a,b,r,h = self.d.textbbox((0,0),g,font=f)
        dx,dy = round(x-(a+r)/2),round(y-(b+h)/2)
        if rotate:
            mask = Image.new('L',(max(1,r-a),max(1,h-b)))
            ImageDraw.Draw(mask).text((-a,-b),g,font=f,fill=255)
            mask = mask.transpose(Image.Transpose.ROTATE_270)
            self.im.paste(col,(round(x-mask.width/2),round(y-mask.height/2)),mask)
        else:
            self.d.text((dx,dy),g,font=f,fill=col)

    def span(self,s,n,gap,sub=False):
        return sum(self.fonts.get(g,n,sub).getlength(g) for g in s)+gap*(len(s)-1)

    def line(self,s,x,y,n,col=None,gap=0,limit=1700,sub=False,left=False,minimum=18):
        if not s:
            return
        while n>=minimum:
            w=self.span(s,n,gap,sub)
            if w<=limit:
                break
            n-=1
        if n<minimum:
            raise ValueError(f'行过长，需重新断句 {s[:24]}')
        u = x if left else x-w/2
        # Same baseline for Latin, punctuation and kana.
        for g in s:
            f = self.fonts.get(g,n,sub)
            self.d.text((round(u),round(y+n*.355)),g,font=f,fill=col or self.fg,anchor='ls')
            u+=f.getlength(g)+gap

    def captions(self):
        text=self.caption
        if not text:
            return
        rows=flow(text)
        if len(rows)==1 and len(text)>30:
            k=min((i+1 for i,ch in enumerate(text) if ch in '，。？！、；' and 5<i<len(text)-6),
                  key=lambda i:abs(i-len(text)/2),default=len(text)//2)
            rows=[text[:k],text[k:]]
        if len(rows)>2:
            raise ValueError('中文译文最多两行，请精简或拆卡')
        for i,row in enumerate(rows):
            self.line(row,960,990-(len(rows)-1-i)*62,46,sub=True,minimum=34)

    def block(self,rows,vertical,step=False):
        n=self.card.get('size',88)
        ceiling=824 if len(self.caption)>30 or '|' in self.caption else 885
        center=ceiling/2+22 if self.caption else 525
        indexed=self.card.get('index',True)
        while n>=32:
            gap=round(n*self.card.get('tracking',.17))
            pitch=round(n*(1.94 if indexed else 1.58))
            if vertical:
                spans=[len(s)*(n+gap)-gap+(j*n*.51 if step else 0) for j,s in enumerate(rows)]
                width=(len(rows)-1)*pitch+n
                height=max(spans)
            else:
                spans=[self.span(s,n,gap) for s in rows]
                width=max(spans)
                height=(len(rows)-1)*pitch+n+(n*.46 if indexed else 0)
            if width<=1690 and height<=ceiling-72:
                break
            n-=1
        if n<32:
            raise ValueError('正文排不下，请用 | 按语义分行或拆成两卡')
        for j,s in enumerate(rows):
            u=960-(width if len(rows)>1 else spans[j])/2
            v=center-height/2+n/2
            if vertical:
                u=960+((len(rows)-1)/2-j)*pitch
                if step:
                    v+=j*n*.51
            else:
                v+=j*pitch
            for g in s:
                if vertical:
                    if g in '、。，．':
                        self.mark(g,u+n*.30,v-n*.32,n,self.fg)
                    elif g in 'ぁぃぅぇぉゃゅょっァィゥェォャュョッ':
                        self.mark(g,u+n*.09,v-n*.09,n,self.fg)
                    else:
                        self.mark(g,u,v,n,self.fg,rotate=g in '「」『』（）()ー―—…【】')
                    ix,iy=u+n*.75,v
                    v+=n+gap
                else:
                    f=self.fonts.get(g,n)
                    advance=f.getlength(g)
                    self.d.text((round(u),round(v+n*.355)),g,font=f,fill=self.fg,anchor='ls')
                    ix,iy=u+advance/2,v+n*.79
                    u+=advance+gap
                if indexed and han(g):
                    self.line(f'{self.index:02d}',ix,iy,max(14,round(n*.255)),limit=n*.99,minimum=10)
                    self.index+=1

    def render(self):
        card=self.card
        kind=card['kind']
        rows=flow(card.get('text',''))
        n=card.get('size')
        if kind in ('h','v','step'):
            self.block(rows,kind!='h',kind=='step')
        elif kind=='word':
            center = 411 if card.get("ruby") or card.get("note") else (459 if self.caption else 520)
            self.line(rows[0],960,center,n or 294,gap=14,limit=1400,minimum=min(n or 110,110))
            self.line(card.get('ruby',''),960,654,38,gap=10)
            self.line(card.get('note',''),960,747,33,gap=8)
        elif kind=='title':
            self.line(card.get('note',''),960,172,36,self.spot,11)
            self.line(rows[0],960,470,n or 132,gap=25)
            self.line(card.get('ruby',''),960,727,39,self.spot,10)
        elif kind=='aside':
            self.line(rows[0],1430,637,n or 62,gap=7,limit=660)
        elif kind=='build':
            self.line(rows[0],252,450,n or 110,gap=14,limit=1480,left=True,minimum=n or 110)
        elif kind=='file':
            self.d.rectangle((252,125,1668,790),outline=self.fg,width=5)
            self.line(card.get('note',''),960,212,54,self.spot,16,limit=1290)
            count=len(rows)
            for j,s in enumerate(rows):
                yy=300+j*490/count
                self.d.line((252,yy,1668,yy),self.fg,3)
                self.line(f'{j+1:02d}',350,yy+245/count,39,self.spot)
                self.line(s,488,yy+245/count,min(n or 62,round(305/count)),gap=8,limit=1100,left=True)
        elif kind=='mask':
            size=min(n or 120,int(1560/len(rows[0])/1.3))
            if size<34:
                raise ValueError('缺字卡太长')
            for j,g in enumerate(rows[0]):
                x=960+(j-(len(rows[0])-1)/2)*size*1.3
                if g=='_':
                    r=size*.44
                    self.d.rectangle((x-r,469-r,x+r,469+r),fill=self.spot)
                else:
                    self.mark(g,x,469,size,self.fg)
        elif kind=='cross':
            a,b=rows
            if len(a)%2!=1 or len(b)%2!=1 or a[len(a)//2]!=b[len(b)//2]:
                raise ValueError('十字的两轴须均为奇数字数、共用同一个中心字')
            size=min(n or 158,round(780/(len(b)*1.15)),round(1550/(len(a)*1.15)))
            if size<32:
                raise ValueError('十字的字数太多')
            for axis,s in enumerate(rows):
                for j,g in enumerate(s):
                    delta=j-len(s)//2
                    if axis and not delta:
                        continue
                    self.mark(g,960+(not axis)*delta*size*1.15,461+axis*delta*size*1.15,
                              size,self.spot if not delta else self.fg)
        elif kind=='split':
            self.line(rows[0],680,345,n or 378)
            self.line(rows[1],1150,615,n or 385,self.spot)
            self.d.line((312,525,901,525),self.spot,5)
            self.line(card.get('note',''),1535,570,52,gap=4,limit=480)
        self.captions()
        return self.im
