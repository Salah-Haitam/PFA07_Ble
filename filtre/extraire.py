"""Vecteurs de l'extracteur ; meme bilineaire que l'application (demi-pixels, sans antialias), pixels / 255."""
import sys,numpy as np,io
from PIL import Image,ImageOps
from concurrent.futures import ProcessPoolExecutor
def redim(a,n=224):
    h,w,_=a.shape; a=a.astype(np.float32)
    def ax(s): v=(np.arange(n,dtype=np.float32)+.5)*np.float32(s/n)-np.float32(.5); f=np.floor(v); return np.maximum(f,0).astype(int),np.minimum(np.ceil(v),s-1).astype(int),(v-f).astype(np.float32)
    x0,x1,lx=ax(w); y0,y1,ly=ax(h); lx=lx[None,:,None]; ly=ly[:,None,None]
    t=a[y0][:,x0]+(a[y0][:,x1]-a[y0][:,x0])*lx; b=a[y1][:,x0]+(a[y1][:,x1]-a[y1][:,x0])*lx
    return t+(b-t)*ly
I={}
def vec(a):
    from ai_edge_litert.interpreter import Interpreter
    p,n=a
    if n not in I: i=Interpreter(f'modeles/embed_{n}.tflite',num_threads=1); i.allocate_tensors(); I[n]=i
    i=I[n]
    try: im=np.asarray(ImageOps.exif_transpose(Image.open(p)).convert('RGB'))
    except Exception: return None
    i.set_tensor(i.get_input_details()[0]['index'],(redim(im)/255)[None].astype(np.float32)); i.invoke()
    return i.get_tensor(i.get_output_details()[0]['index'])[0].copy()
def lot(ps,n):
    with ProcessPoolExecutor(10) as e: r=list(e.map(vec,[(p,n) for p in ps],chunksize=16))
    return [p for p,v in zip(ps,r) if v is not None],np.array([v for v in r if v is not None])
