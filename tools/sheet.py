"""Contact sheet: python tools/sheet.py prefix n cols"""
import sys
from PIL import Image
p,n,c=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);I=[Image.open(f'{p}{i}.jpg') for i in range(n)];w,h=(960,540) if c==2 else (1280,720)
o=Image.new('RGB',(w*c,h*-(-n//c)))
for i,a in enumerate(I):o.paste(a.resize((w,h)),(i%c*w,i//c*h))
o.save(p+'sheet.jpg',quality=86)
