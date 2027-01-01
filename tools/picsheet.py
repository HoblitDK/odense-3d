"""Contact sheet of collected pictures: picsheet.py out.jpg n n n ... (number, title and year under each), 3 per row"""
import sys,json
from PIL import Image,ImageDraw,ImageFont
L={e['n']:e for e in json.load(open('data/raw/commons/index.json',encoding='utf8'))};N=[int(a) for a in sys.argv[2:]];W,H=640,480;f=ImageFont.truetype('arial.ttf',17)
o=Image.new('RGB',(W*3,(H+26)*((len(N)+2)//3)),'white');d=ImageDraw.Draw(o)
for i,n in enumerate(N):
    x,y=i%3*W,i//3*(H+26)
    try: m=Image.open(f'data/raw/commons/img/{n:04d}.jpg').convert('RGB');m.thumbnail((W,H));o.paste(m,(x,y))
    except Exception as e: d.text((x+9,y+9),'no copy',fill='red',font=f)
    d.text((x+4,y+H+3),f"{n} {L[n]['title'][:55]} {L[n].get('date','')[:4]}",fill='black',font=f)
o.save(sys.argv[1],quality=86)
