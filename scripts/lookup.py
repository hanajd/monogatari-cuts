"""只读查询本地研习库。无需第三方 Python 包。"""
import argparse,csv
from pathlib import Path
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('query',nargs='?',default='',help='技术关键词或画面特征')
ap.add_argument('--ep',type=int,choices=range(1,16))
ap.add_argument('--frame',type=int,help='指定集内零起帧，匹配覆盖片段及同帧图片')
ap.add_argument('--limit',type=int,default=6,help='每类最多显示数')
ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]/'study')
ap.add_argument('--media',type=Path,help='已还原的媒体根目录，默认 out')
a=ap.parse_args()
media=(a.media or Path(__file__).resolve().parents[1]/'out').expanduser().resolve()
if a.frame is not None and a.ep is None:ap.error('帧号需要 --ep')
if a.limit<=0:ap.error('limit 应为正整数')
root=a.root.expanduser().resolve()
if not (root/'静帧索引.csv').is_file():ap.error('未找到素材库。请用 --root 指向study 或直接读技法说明。')
def matches(i):return a.ep is None or a.ep==int(i)
def show(title,lines):
 print(title,len(lines))
 for x in lines[:a.limit]:print(x)
def tc(n):
 m=round(int(n)*1001/24)
 return f'{m//60000:02d}:{m//1000%60:02d}.{m%1000:03d}'
notes=[]
for line in (root/'选读笔记.txt').read_text().splitlines():
 i,t,*ns,note=line.split()
 if matches(i) and a.query in line and (a.frame is None or str(a.frame) in ns):notes.append(f'E{int(i):02d} {t} F{" ".join(ns)} {note}')
show('选读',notes)
for name in ('剪辑','静帧'):
 rows=[]
 with (root/(name+'手法.tsv')).open(encoding='utf-8-sig') as f:
  for r in csv.DictReader(f,delimiter='\t'):
   if not matches(r['集']) or a.query not in r['候选手法']:continue
   n=int(r['起帧'])
   if a.frame is not None and not n<=a.frame<int(r['止帧不含']):continue
   path=media/r['路径']
   mark='' if path.is_file() else ' [索引，需还原]'
   off='' if a.frame is None or name=='静帧' else f' 片内+{a.frame-n}帧'
   rows.append(f"{tc(n)} F{n} {r['候选手法']}{off} {path}{mark}")
 show(name,rows)
