# lieu.py image.hdr dossier : HDRI (Poly Haven « Derelict Airfield 02 », 16K, CC0) 16k -> environnement 2k sans soleil (demi-flottants), bande d'horizon 16k, sol vu de dessus, mesures du soleil
import cv2, numpy as np, json, sys
H=cv2.imread(sys.argv[1], cv2.IMREAD_ANYDEPTH|cv2.IMREAD_COLOR)[:,:,::-1]; h,w=H.shape[:2]; o=sys.argv[2]; print(H.shape,H.dtype)
s=cv2.resize(H,(2048,1024),interpolation=cv2.INTER_AREA); L=s@[.2126,.7152,.0722]; j,i=np.unravel_index(L.argmax(),L.shape); print('soleil',i/2048,j/1024,L.max(),'médiane ciel',np.median(L[:400]),'sol',np.median(s[700:],axis=(0,1)))
y,x=np.mgrid[0:1024,0:2048]; el=(.5-(y+.5)/1024)*np.pi; az=((x+.5)/2048-.5)*2*np.pi; d=np.stack([np.cos(el)*np.cos(az),np.sin(el),np.cos(el)*np.sin(az)],-1); D=d[j,i]; dw=np.cos(el)*(np.pi/1024)*(2*np.pi/2048); ang=np.degrees(np.arccos(np.clip(d@D,-1,1)))
for a in (1,2,4,8): print(a,'deg',(s*dw[...,None])[ang<a].sum(0))
P=12.; m=np.minimum(1,P/np.maximum(L,1e-6)); E=s*m[...,None]; ex=((s-E)*dw[...,None]).sum((0,1)); print('soleil retiré',ex, 'irradiance haut', (E*np.maximum(d[...,1],0)[...,None]*dw[...,None]).sum((0,1)))
rgba=np.dstack([E,np.ones(L.shape)]).astype(np.float16)[::-1]; rgba.tofile(o+'/env.bin')
enc=lambda c: np.clip(np.where((t:=np.maximum(c,0)/(1+np.maximum(c,0)))<=.0031308,t*12.92,1.055*np.maximum(t,1e-9)**(1/2.4)-.055)*255+.5,0,255).astype(np.uint8)
b0,b1=int(.18*h),int(.68*h); B=enc(H[b0:b1]); n=4; W=w//n; print('bande',B.shape)
for k in range(n): cv2.imwrite(f'{o}/bande{k}.png',B[:,k*W:(k+1)*W][:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
cv2.imwrite(o+'/ciel.png',enc(cv2.resize(H,(4096,2048),interpolation=cv2.INTER_AREA))[:,:,::-1])
ht=1.7; T=30.; N=4096; g=(np.arange(N)+.5)/N*T-T/2; X,Z=np.meshgrid(g,g); r=np.hypot(X,Z); u=(np.arctan2(Z,X)/(2*np.pi)+.5)*w-.5; v=(.5+np.arctan2(ht,r)/np.pi)*h-.5; G=cv2.remap(H,u.astype(np.float32),v.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); cv2.imwrite(o+'/sol.png',enc(G)[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
json.dump(dict(soleil=[float(i/2048),float(j/1024)],dir=D.tolist(),retire=ex.tolist(),bande=[b0/h,b1/h],h=ht,T=T),open(o+'/lieu.json','w')); v=cv2.resize(enc(H[b0:b1]),(2000,500),interpolation=cv2.INTER_AREA); cv2.imwrite(o+'/vue.jpg',np.vstack([v,cv2.resize(enc(G),(500,500),interpolation=cv2.INTER_AREA).repeat(1,0).__class__(( 500,2000,3),np.uint8)*0+0]) [:,:,::-1] if 0 else v[:,:,::-1]); cv2.imwrite(o+'/vue_sol.jpg',cv2.resize(enc(G),(900,900),interpolation=cv2.INTER_AREA)[:,:,::-1])
