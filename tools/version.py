"""New version: moves the present one into the history of web/news.json. version.py 1.2 2027-01-02 "line" "line" ..."""
import sys,json,re
p='web/news.json';s=open(p,encoding='utf8').read();d=json.loads(s);v,date,*N=sys.argv[1:];J=lambda o:json.dumps(o,ensure_ascii=False)
L=lambda n,i:'[\n'+',\n'.join(' '*(i+2)+J(t) for t in n)+'\n'+' '*i+']'
H=[{'version':d['version'],'date':d['date'],'news':d['news']}]+d['history']
h='{\n  "version": %s,\n  "date": %s,\n  "featured": %s,\n  "news": %s,\n  "history": [\n'%(J(v),J(date),J(d['featured']),L(N,2))+',\n'.join('    {\n      "version": %s,\n      "date": %s,\n      "news": %s\n    }'%(J(q['version']),J(q['date']),L(q['news'],6)) for q in H)+'\n  ],\n'
s=h+s[s.index('  "tours"'):];json.loads(s);open(p,'w',encoding='utf8',newline='\n').write(s)
