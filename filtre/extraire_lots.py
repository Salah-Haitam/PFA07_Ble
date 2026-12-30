from extraire import *; import glob,time,csv,sys,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
def lg(s): return [R+'data/long2023/'+r['path'] for r in csv.DictReader(open(R+f'out/long2023_composantes300/split_{s}.csv',encoding='utf-8'))]
if __name__=='__main__':
    t=time.time(); n=sys.argv[1]
    for nom,ps in dict(coco=sorted(glob.glob('coco/val2017/*.jpg')),plantdoc=sorted(glob.glob('plantdoc/img/*.jpg')),long_train=lg('train'),long_val=lg('val'),inat=sorted(glob.glob('inat/*.jpg'))).items():
        p,X=lot(ps,n); np.savez(f'{nom}_{n}.npz',p=p,X=X); print(nom,X.shape,len(ps),round(time.time()-t))
