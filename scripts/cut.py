#!/usr/bin/env python3
"""Render clean cards and H.264 video, with optional frame-locked translations."""
import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess as sp
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
import props
from letterpress import Fonts, Plate, LAYOUTS, palette, han, WIDTH, HEIGHT

MOTION=set(props.KINDS)
SILENT=MOTION|{'blank'}
FIELDS={'kind','frames','palette','text','zh','size','index','tracking','ruby','note'}
MULTI={'h','v','step','file','split','cross'}


def validate(c):
    if not isinstance(c,dict):
        raise ValueError('需要一个镜头对象')
    if set(c)-FIELDS:
        raise ValueError(f'不认识的字段 {sorted(set(c)-FIELDS)}')
    if type(c.get('frames')) is not int or c['frames']<=0:
        raise ValueError('frames 须是正整数')
    k=c.get('kind')
    if k not in LAYOUTS|MOTION:
        raise ValueError(f'未知 kind {k!r}')
    palette(c.get('palette',''))
    for key in ['text','zh','ruby','note']:
        val=c.get(key,'')
        if not isinstance(val,str) or any(not ch.isprintable() and ch!='　' for ch in val):
            raise ValueError(f'{key} 须为纯文字，用 | 断行')
        if val and any(not s.strip() for s in val.split('|')):
            raise ValueError(f'{key} 有空白行')
    if len(c.get('zh','').split('|'))>2:
        raise ValueError('译文最多两行')
    if k in SILENT:
        if any(c.get(f) for f in ('zh','text','note','ruby')):
            raise ValueError('无字镜头不可携带字幕或文字')
        if c.keys() - {'kind','frames','palette','text','zh','note','ruby'}:
            raise ValueError('无字镜头不接受排版参数')
        return
    if not c.get('text','').strip():
        raise ValueError('缺少卡面文字')
    parts=c['text'].split('|')
    if len(parts)>1 and k not in MULTI:
        raise ValueError(f'{k} 不接受多行')
    if k in ('cross','split') and len(parts)!=2:
        raise ValueError('需用 | 隔开两组')
    if k=='split' and any(len(s)!=1 for s in parts):
        raise ValueError('split 只接受两个单字')
    if k=='file' and len(parts)>7:
        raise ValueError('表格最多七行')
    if type(c.get('size',90)) is not int or not 32<=c.get('size',90)<=360:
        raise ValueError('size 范围 32 到 360')
    if type(c.get('tracking',0)) not in (int,float) or not 0<=c.get('tracking',0)<=1:
        raise ValueError('tracking 范围 0 到 1')
    if type(c.get('index',True)) is not bool:
        raise ValueError('index 须为 true 或 false')
    for key,kinds in [('ruby',{'word','title'}),('note',{'word','title','split','file'}),
                      ('index',{'h','v','step'}),('tracking',{'h','v','step'})]:
        if key in c and (k not in kinds or '|' in str(c[key])):
            raise ValueError(f'{key} 与此卡型不相容或含换行')


def load(files,rate=None,seconds=None):
    shots=[]
    time=Fraction()
    for file in files:
        spec=json.loads(Path(file).read_text(encoding='utf-8-sig'))
        if not isinstance(spec,dict) or set(spec)-{'fps','shots','title'} or not isinstance(spec.get('shots'), list) or not spec['shots']:
            raise ValueError(f'{file.name} 需要 fps、shots 和可选的 title')
        fps=Fraction(str(spec['fps']))
        if rate is None:
            rate=fps
        if not 1<=fps<=120 or not 1<=rate<=120:
            raise ValueError('帧率应在 1 至 120 之间')
        for j,card in enumerate(spec['shots'],1):
            try:
                validate(card)
            except (ValueError,TypeError) as e:
                raise ValueError(f'{file.name} 第 {j} 镜，{e}') from e
            time+=card['frames']/fps
            shots.append((card,time))
    scale=seconds/time if seconds is not None else 1
    out=[]
    first=0
    idx=1
    for i,(card,end) in enumerate(shots,1):
        stop=round(end*rate*scale)
        if stop<=first:
            raise ValueError(f'换算后第 {i} 镜不足一帧，请增加总时长或合并镜头')
        out.append(dict(card,id=i,start=first,stop=stop,frames=stop-first,serial=idx))
        idx+=sum(map(han,card.get('text','')))
        first=stop
    return rate,out


def stamp(frame,fps):
    ms=round(frame*1000/fps)
    sec,ms=divmod(ms,1000)
    m,s=divmod(sec,60)
    h,m=divmod(m,60)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def subtitles(shots,fps):
    out=[]
    for s in shots:
        if s.get('zh'):
            out.extend([str(len(out)//4+1),stamp(s['start'],fps)+' --> '+stamp(s['stop'],fps),
                        s['zh'].replace('|','\n'),''])
    return '\n'.join(out)+('\n' if out else '')


def save_table(folder,shots,fps,*,write_srt=False):
    if write_srt:
        (folder/'zh.srt').write_text(subtitles(shots,fps),encoding='utf-8')
    with (folder/'cuts.tsv').open('w',encoding='utf-8',newline='') as f:
        keys='id start stop frames kind palette text zh'.split()
        writer=csv.DictWriter(f,fieldnames=keys,delimiter='\t',extrasaction='ignore')
        writer.writeheader()
        writer.writerows(shots)
    (folder/'timeline.json').write_text(json.dumps({'fps':str(fps),'shots':shots},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def picture(card,fonts,burn,t=.5):
    if card['kind'] in MOTION:
        p=palette(card['palette'])
        img=Image.new('RGB',(WIDTH,HEIGHT),p['bg'])
        props.draw(card['kind'],img,t,p)
        return img
    return Plate(fonts,card,card['serial'],burn).render()


def resize(img,w):
    if w==WIDTH:
        return img
    return img.resize((w,w*9//16),Image.Resampling.LANCZOS)


def proof(folder,cards,fonts,burn,width):
    folder.mkdir(exist_ok=True)
    cols=min(len(cards),4)
    for base in range(0,len(cards),24):
        batch=cards[base:base+24]
        sheet=Image.new('RGB',(cols*402+2,math.ceil(len(batch)/cols)*254+2),'#17161C')
        d=ImageDraw.Draw(sheet)
        for j,s in enumerate(batch):
            try:
                im=picture(s,fonts,burn)
            except ValueError as e:
                raise ValueError(f"第 {s['id']} 镜，{e}") from e
            resize(im,width).save(folder/f"{s['id']:03}.png")
            x,y=(j%cols)*402+2,(j//cols)*254+2
            sheet.paste(resize(im,400),(x,y))
            label=f"{s['id']:02}   {s['kind']:<7}   {s['start']:04} - {s['stop']:04}      {s['frames']}f"
            d.text((x+10,y+231),label,font=ImageFont.load_default(size=14),fill='#FFF9DE')
        sheet.save(folder.parent/f'sheet-{1+base//24:02}.jpg',quality=94,subsampling=0)


def encode(folder,cards,rate,width,audio=None):
    movie=folder/'film.mp4'
    height=width*9//16
    cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
         '-r',str(rate),'-i','pipe:0']
    if audio:
        cmd+=['-i',str(audio.resolve()),'-map','0:v:0','-map','1:a:0','-af','apad','-shortest','-c:a','aac','-b:a','192k']
    cmd+=['-map_metadata','-1','-map_chapters','-1','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',
          '-movflags','+faststart',str(movie)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        try:
            for s in cards:
                dynamic=s['kind'] in MOTION
                if not dynamic:
                    with Image.open(folder/'cards'/f"{s['id']:03}.png") as img:
                        data=img.tobytes()
                for j in range(s['frames']):
                    if dynamic:
                        im=picture(s,None,False,j/max(1,s['frames']-1))
                        data=resize(im,width).tobytes()
                    proc.stdin.write(data)
        finally:
            proc.stdin.close()
        if proc.wait()!=0:
            raise ValueError('FFmpeg 编码失败')
    check=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames',
        '-show_entries','stream=nb_read_frames,avg_frame_rate,width,height','-of','json',str(movie)])
    info=json.loads(check)['streams'][0]
    if (int(info['nb_read_frames']),Fraction(info['avg_frame_rate']),info['width'],info['height'])!=(
            cards[-1]['stop'],rate,width,height):
        raise ValueError(f'压片后帧数、帧率或尺寸不符 {info}')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('scores',type=Path,nargs='+')
    ap.add_argument('-o','--out',type=Path,required=True)
    ap.add_argument('--width',type=int,default=1920,help='16:9，宽度为 32 的倍数')
    ap.add_argument('--fps',type=Fraction)
    ap.add_argument('--seconds',type=Fraction,help='保持镜头比例，重新分配整个时间轴')
    ap.add_argument('--audio',type=Path)
    ap.add_argument('--font')
    ap.add_argument('--zh-font')
    captions=ap.add_mutually_exclusive_group()
    captions.add_argument('--subtitles',choices=('off','srt','burn'),default='off',
                          help='默认 off 无字幕，srt 仅另存字幕，burn 烧录中文字幕并另存 SRT')
    captions.add_argument('--no-burn',dest='subtitles',action='store_const',const='srt',
                          help='兼容旧版，等同于 --subtitles srt')
    ap.add_argument('--stills-only',action='store_true')
    args=ap.parse_args()
    if args.out.exists():
        ap.error('输出位置已存在，指定一个新目录以保留旧稿')
    if not 320<=args.width<=3840 or args.width%32:
        ap.error('宽度应为 320 到 3840 之间的 32 的倍数')
    if not args.stills_only and not all(shutil.which(k) for k in ['ffmpeg','ffprobe']):
        ap.error('需安装 ffmpeg 和 ffprobe，或先用 --stills-only')
    if args.audio and (args.stills_only or not args.audio.is_file()):
        ap.error('请指定本地音频文件并去掉 --stills-only')
    rate,cards=load(args.scores,args.fps,args.seconds)
    if args.subtitles != 'off' and not any(s.get('zh') for s in cards):
        print('提示：分镜没有 zh 译文，画面无字幕，SRT 为空。',file=sys.stderr)
    fonts=Fonts(args.font,args.zh_font)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temp:
        path=Path(temp)/'render'
        path.mkdir()
        proof(path/'cards',cards,fonts,args.subtitles=='burn',args.width)
        save_table(path,cards,rate,write_srt=args.subtitles!='off')
        if not args.stills_only:
            encode(path,cards,rate,args.width,args.audio)
        path.rename(args.out)
    total=cards[-1]['stop']
    print(f'{len(cards)} shots / {total} frames / {rate} fps / {float(total/rate):.3f}s -> {args.out}')


if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,OSError,sp.CalledProcessError,ZeroDivisionError) as exc:
        sys.exit(f'cut: {exc}')
