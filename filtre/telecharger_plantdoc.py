import json,urllib.request,urllib.parse,os,time,random,concurrent.futures as f
H={'User-Agent':'Mozilla/5.0'}
def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40).read()
        except Exception as e: err=e; time.sleep(1+k)
    return None
R='pratikkayal/PlantDoc-Dataset'
br=json.loads(get(f'https://api.github.com/repos/{R}'))['default_branch']
A=json.loads(get(f'https://api.github.com/repos/{R}/git/trees/{br}?recursive=1'))
im=[x['path'] for x in A['tree'] if x['path'].lower().endswith(('.jpg','.jpeg','.png')) and x.get('size',9e9)<1.5e6]
tr=[p for p in im if p.startswith('train')]; te=[p for p in im if p.startswith('test')]
random.seed(27); random.shuffle(tr); S=tr[:900]+te; print(len(tr),len(te),A.get('truncated'))
os.makedirs('plantdoc/img',exist_ok=True); json.dump({str(i):p for i,p in enumerate(S)},open('plantdoc/liste.json','w'))
def g(a):
    i,p=a; d=f'plantdoc/img/{i}.jpg'
    if os.path.exists(d): return 1
    b=get(f'https://raw.githubusercontent.com/{R}/{br}/'+urllib.parse.quote(p))
    if b: open(d,'wb').write(b); return 1
    return 0
with f.ThreadPoolExecutor(12) as e: print(sum(e.map(g,enumerate(S))),'/',len(S))
