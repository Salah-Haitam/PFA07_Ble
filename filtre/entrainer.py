import numpy as np,json,sys,hashlib,os,collections
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold,cross_val_score
n=sys.argv[1]; D={k:np.load(f'{k}_{n}.npz') for k in('coco','plantdoc','long_train','long_val','inat')}
h=lambda s:int(hashlib.sha256(('D27'+s).encode()).hexdigest(),16)%100
b=lambda p:os.path.basename(str(p))
io=np.array([h(b(p).split('_')[0]) for p in D['inat']['p']]); co=np.array([h(b(p)) for p in D['coco']['p']])
L=json.load(open('plantdoc/liste.json')); pdt=np.array([L[b(p)[:-4]].startswith('test') for p in D['plantdoc']['p']])
X=lambda k,m=slice(None):D[k]['X'][m]
P=[X('long_train'),X('inat',io<50)]; N=[X('coco',co<50),X('plantdoc',~pdt)]
A=np.vstack(P+N); y=np.r_[np.ones(sum(map(len,P))),np.zeros(sum(map(len,N)))]
mu,sd=A.mean(0),A.std(0)+1e-6; Z=lambda a:(a-mu)/sd
rng=np.random.RandomState(27); g=rng.randint(0,10**9,len(A))
c0=len(X('long_train')); g[c0:c0+(io<50).sum()]=[int(b(p).split('_')[0]) for p in D['inat']['p'][io<50]]
sc={C:cross_val_score(LogisticRegression(C=C,class_weight='balanced',max_iter=3000),Z(A),y,groups=g,cv=GroupKFold(5),scoring='roc_auc').mean() for C in(1e-4,1e-3,1e-2,1e-1)}
C=max(sc,key=sc.get); m=LogisticRegression(C=C,class_weight='balanced',max_iter=3000).fit(Z(A),y); print('AUC interne',{k:round(v,5) for k,v in sc.items()},'C',C)
w=(m.coef_[0]/sd); b0=float(m.intercept_[0]-(w*mu).sum()); s=lambda a:a@w+b0
def q(a): v=np.sort(s(a)); return v[int(np.floor(.03*len(v)))]
r=(io>=50)&(io<75); t=min(q(X('long_val')),q(X('inat',r))); print('seuil',round(t,3),'long_val',round(q(X('long_val')),3),'inat_reglage',round(q(X('inat',r)),3), r.sum())
te=io>=75; ct=co>=50
def ic(k,N):
    from scipy.stats import beta; return [round(100*x,1) for x in(beta.ppf(.025,k,N-k+1) if k else 0,beta.ppf(.975,k+1,N-k) if k<N else 1)]
out={}
for nom,a,sens in(('ble iNaturalist accepte',X('inat',te),1),('Long validation accepte (reglage)',X('long_val'),1),('COCO refuse',X('coco',ct),0),('PlantDoc test refuse',X('plantdoc',pdt),0)):
    v=s(a)>=t; k=int((v==sens).sum()); out[nom]=[k,len(v),round(100*k/len(v),1),ic(k,len(v))]; print(nom,out[nom])
# par contenu COCO
J=json.load(open('coco/annotations/instances_val2017.json')); cat={c['id']:(c['supercategory'],c['name']) for c in J['categories']}
im=collections.defaultdict(set)
for a in J['annotations']: im[f"{a['image_id']:012d}.jpg"]|=set(cat[a['category_id']])
ps=[b(p) for p in D['coco']['p'][ct]]; v=s(X('coco',ct))
for c in('car','person','vehicle','animal','food','furniture','electronic','potted plant','traffic light'):
    i=[k for k,p in enumerate(ps) if c in im[p]]; print('  ',c,len(i),'refuse %.1f %%'%(100*np.mean(v[i]<t)))
np.savez(f'filtre_{n}.npz',w=w.astype(np.float32),b=b0,t=t); json.dump(out,open(f'res_{n}.json','w'))
faux=[ps[i] for i in np.argsort(-v) if v[i]>=t]; json.dump(faux,open(f'faux_{n}.json','w')); print(len(faux))
lp=D['inat']['p'][te]; sv=s(X('inat',te)); json.dump([str(lp[i]) for i in np.argsort(sv) if sv[i]<t],open(f'rates_{n}.json','w'))
