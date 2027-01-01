"""Writes web/pictures.html: every source that facts about facades and streets came from"""
import json,glob,os,html,collections
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));G=collections.OrderedDict()
for f in sorted(glob.glob(R+'/data/facades/*.json')):
    for e in json.load(open(f,encoding='utf8')):
        for s in ([e.get('source')] if isinstance(e.get('source'),str) else e.get('source') or []):
            if not str(s).startswith('http'): continue
            a=e.get('adr') or e.get('street') or '';a=a if isinstance(a,str) else a[0]+(' – '+a[-1] if len(a)>1 else '');g=G.setdefault(s,{'by':e.get('by') or '','lic':e.get('lic') or e.get('license') or '','for':[]})
            if a and a not in g['for']: g['for'].append(a)
q=html.escape;L=sorted(G.items(),key=lambda k:('commons.wikimedia' not in k[0],k[1]['for'][:1]))
row=lambda s,g:f"<tr><td>{q(', '.join(g['for'][:6]))}{' …' if len(g['for'])>6 else ''}</td><td><a href=\"{q(s)}\">{q(s.split('/')[-1].replace('File:','').replace('_',' ')[:70] or s.split('/')[2])}</a></td><td>{q(str(g['by'])[:80])}</td><td>{q(str(g['lic'])[:60])}</td></tr>"
open(R+'/web/pictures.html','w',encoding='utf8',newline='\n').write('<!doctype html><html lang="da"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Billeder brugt som kilde</title><style>body{font:15px/1.5 system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:.35rem .6rem;border-bottom:1px solid #ddd;vertical-align:top}</style><h1>Billeder brugt som kilde</h1><p>Farver, materialer, etager og inventar er læst ud af disse billeder og sider. Ingen af billederne er kopieret ind i kortet.</p><table><tr><th>Sted</th><th>Kilde</th><th>Af</th><th>Licens</th></tr>'+''.join(row(s,g) for s,g in L)+'</table></html>\n')
print(len(L),'sources')
