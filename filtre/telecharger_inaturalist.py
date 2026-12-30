import json,urllib.request,urllib.parse,time,os,concurrent.futures as f
os.makedirs('inat',exist_ok=True); H={'User-Agent':'Mozilla/5.0 (research script)'}; L=[]
def api(t,p,n):
    for k in range(6):
        try: return api1(t,p,n)
        except Exception as e: time.sleep(2)
    print("abandon",t,p); return []
def api1(t,p,n):
    q=urllib.parse.urlencode(dict(taxon_name=t,photos='true',photo_license='cc0,cc-by,cc-by-nc,cc-by-sa',per_page=n,page=p,order_by='id'))
    return json.load(urllib.request.urlopen(urllib.request.Request('https://api.inaturalist.org/v1/observations?'+q,headers=H),timeout=30))['results']
for t,ps,n in(('Triticum aestivum',tuple(range(1,13)),50),('Puccinia striiformis',(1,2),50),('Puccinia triticina',(1,2),50),('Zymoseptoria tritici',(1,2),50),('Blumeria graminis',(1,2),50)):
    for p in ps:
        for o in api(t,p,n):
            for ph in o['photos'][:2]: L.append((o['id'],ph['id'],t,ph['license_code'],ph['url'].replace('square','medium')))
        time.sleep(1.1)
def g(x):
    p=f'inat/{x[0]}_{x[1]}.jpg'
    if not os.path.exists(p):
        try: open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(x[4],headers=H),timeout=30).read())
        except Exception: return 0
    return 1
with f.ThreadPoolExecutor(6) as e: print(sum(e.map(g,L)),'/',len(L))
json.dump(L,open('inat.json','w'))
