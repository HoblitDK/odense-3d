"""Gives every file the page loads a stamp made from its content, so that a browser never mixes old and new files. Run last, before every publish.
python tools/stamp.py [page_folder]   rewrites the head and the last line of index.html"""
import sys,os,re,hashlib,json,glob
W=sys.argv[1] if len(sys.argv)>1 else 'web';P=os.path.join(W,'index.html')
def H(L):
    h=hashlib.md5()
    for f in sorted(L): h.update(os.path.relpath(f,W).replace('\\','/').encode());h.update(open(f,'rb').read())
    return h.hexdigest()[:8]
G=lambda *a:[f for p in a for f in glob.glob(os.path.join(W,p),recursive=True) if os.path.isfile(f)]
js=H(G('js/*.js','css/*','vendor/**','start/map.webp'));da=H(G('data/**','folk/**','garage/**','signs.json','sizes.json','news.json'));v=json.load(open(W+'/news.json',encoding='utf8'))['version']
s=open(P,encoding='utf8').read();s=re.sub(r'<script id="stamp">.*?</script>','',s,flags=re.S)
M={'three':'./vendor/three.module.min.js','three/addons/':'./vendor/addons/'};M.update({f'./js/{os.path.basename(f)}':f'./js/{os.path.basename(f)}?v={js}' for f in sorted(G('js/*.js'))})
s,a=re.subn(r'href="css/ui\.css[^"]*"',f'href="css/ui.css?v={js}"',s);s,b=re.subn(r'src="js/main\.js[^"]*"',f'src="js/main.js?v={js}"',s)
# the page asks for the newest version number past every cache; when the page itself is old it is fetched again, once
S='''<script id="stamp">{const V="%s",J="%s",D="%s",f=window.fetch;window.STAMP=J;
window.fetch=(u,o)=>f(typeof u=='string'&&!/^[a-z]+:|\\?/.test(u)?u+'?v='+(/^(\\.\\/)?(data|folk|garage|signs|sizes|news)/.test(u)?D:J):u,o);
f('news.json?t='+Date.now(),{cache:'no-store'}).then(r=>r.json()).then(async n=>{if(n.version==V)return;const k='odense.ny.'+n.version;if(sessionStorage[k])return;sessionStorage[k]=1;await f(location.href,{cache:'reload'});location.reload()}).catch(()=>{})}</script>'''%(v,js,da)
s,c=re.subn(r'<script type="importmap">.*?</script>',lambda _:S+'<script type="importmap">'+json.dumps({'imports':M},separators=(',',':'))+'</script>',s,flags=re.S)
assert (a,b,c)==(1,1,1),(a,b,c);open(P,'w',encoding='utf8',newline='\n').write(s);print('stamped',v,js,da)
