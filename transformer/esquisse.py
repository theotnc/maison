# esquisse.py sortie modele az dist h champ colonnes L H s... : aperçu logiciel (tampon de profondeur), temps en SECONDES
import sys, numpy as np, json; from PIL import Image, ImageDraw; import numba as nb
import os; ICI=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[ICI,ICI+'/outils']; S=ICI+'/travail/'
import transfo as X, animation as an
CO=dict(tole=(70,78,92),gant=(150,120,80),os=(150,152,158),g=(120,150,190),d=(190,140,115))
class Vue:
    def __init__(s, mod):
        s.R=an.ouvrir(S+mod+'/robot.json'); T=s.R.T; B=open(S+mod+'/robot.bin','rb').read(); V=[];F=[];G=[];n=0
        for o in T['objets']:
            v=np.frombuffer(B,np.float32,o['n']*3,o['p']).reshape(-1,3); f=np.frombuffer(B,np.uint32,o['i'],o['f']).reshape(-1,3); V.append(v); F.append(f.astype(np.int64)+n); G.append(np.full(len(v),s.R_idx(o['g']) if 0 else o['g'])); n+=len(v)
        nom=[g['nom'] for g in s.R.G]; ix={a:i for i,a in enumerate(nom)}; s.V=np.concatenate(V).astype(np.float32); s.F=np.concatenate(F); s.G=np.array([ix[a] for a in np.concatenate(G)],np.int32); s.nom=nom
        s.C=np.zeros((len(nom),3),np.float32)
        for i,g in enumerate(s.R.G): s.C[i]=CO['tole'] if nom[i] in s.R.tolerie else (CO['g'] if nom[i].endswith('_g') else CO['d'] if nom[i].endswith('_d') else CO['os'])
        s.souple=np.array([a.startswith('~') for a in nom])
    def image(s, A, cam, cible, champ, L, H):
        M=A[:,:12].reshape(-1,3,4).astype(np.float32); M2=A[:,12:24].reshape(-1,3,4).astype(np.float32); cam=np.array(cam,float); z=np.array(cible,float)-cam; z/=np.linalg.norm(z); x=np.cross(z,[0,1.,0]); x/=np.linalg.norm(x); y=np.cross(x,z); f=H/2/np.tan(np.radians(champ)/2)
        return Image.fromarray(trace(s.V,s.F,s.G,M,s.souple,s.C,cam.astype(np.float32),np.stack([x,y,z]).astype(np.float32),f,L,H))
@nb.njit(parallel=True,fastmath=True)
def proj(V,G,M,cam,R,f,L,H):
    P=np.empty((len(V),3),np.float32); W=np.empty((len(V),3),np.float32)
    for i in nb.prange(len(V)):
        m=M[G[i]]; v=V[i]; w0=m[0,0]*v[0]+m[0,1]*v[1]+m[0,2]*v[2]+m[0,3]; w1=m[1,0]*v[0]+m[1,1]*v[1]+m[1,2]*v[2]+m[1,3]; w2=m[2,0]*v[0]+m[2,1]*v[1]+m[2,2]*v[2]+m[2,3]; W[i,0]=w0;W[i,1]=w1;W[i,2]=w2; a=w0-cam[0];b=w1-cam[1];c=w2-cam[2]
        z=R[2,0]*a+R[2,1]*b+R[2,2]*c; P[i,2]=z; P[i,0]=L/2+f*(R[0,0]*a+R[0,1]*b+R[0,2]*c)/z; P[i,1]=H/2-f*(R[1,0]*a+R[1,1]*b+R[1,2]*c)/z
    return P,W
@nb.njit(fastmath=True)
def trace(V,F,G,M,sou,C,cam,R,f,L,H):
    P,W=proj(V,G,M,cam,R,f,L,H); Z=np.full((H,L),1e9,np.float32); I=np.zeros((H,L,3),np.uint8)
    for j in range(H):      # sol quadrillé d'un mètre
        for i in range(L):
            u=(i-L/2)/f; v=(H/2-j)/f; d=R[0]*np.float32(u)+R[1]*np.float32(v)+R[2]; I[j,i]=(38+j*12//H)
            if d[1]<0:
                k=-cam[1]/d[1]; X=cam[0]+k*d[0]; Y=cam[2]+k*d[2]
                if k<60: g=(int(np.floor(X))+int(np.floor(Y)))%2; I[j,i]=58+9*g; Z[j,i]=k
    l=np.array([-.45,.75,-.48],np.float32)
    for t in range(len(F)):
        a,b,c=F[t]
        if sou[G[a]]: continue
        x0,y0,z0=P[a];x1,y1,z1=P[b];x2,y2,z2=P[c]
        if z0<.1 or z1<.1 or z2<.1: continue
        s=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if s==0: continue
        i0=max(0,int(np.ceil(min(x0,x1,x2)-.5)));i1=min(L-1,int(np.floor(max(x0,x1,x2)-.5)));j0=max(0,int(np.ceil(min(y0,y1,y2)-.5)));j1=min(H-1,int(np.floor(max(y0,y1,y2)-.5)))
        if i0>i1 or j0>j1: continue
        e=W[b]-W[a];g=W[c]-W[a];nx=e[1]*g[2]-e[2]*g[1];ny=e[2]*g[0]-e[0]*g[2];nz=e[0]*g[1]-e[1]*g[0];q=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-20; h=.32+.78*abs((nx*l[0]+ny*l[1]+nz*l[2])/q)*(.75+.25*np.sign(ny)*1.); co=C[G[a]]; r=(min(255,int(co[0]*h*1.25)),min(255,int(co[1]*h*1.25)),min(255,int(co[2]*h*1.25)))
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                px=i+.5;py=j+.5;w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/s;w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/s
                if w1<-1e-4 or w2<-1e-4 or w1+w2>1.0001: continue
                z=1/((1-w1-w2)/z0+w1/z1+w2/z2)
                if z<Z[j,i]: Z[j,i]=z; I[j,i,0]=r[0];I[j,i,1]=r[1];I[j,i,2]=r[2]
    return I
def cadre(s,W,az,d,h):
    a=np.radians(az); cx=X.XF/1000+1.; zt=2.35; return (cx-d*np.cos(a),h,-d*np.sin(a)),(cx,zt,0)
if __name__=='__main__':
    o,mod=sys.argv[1:3]; az,d,h,f,k,L,H=map(float,sys.argv[3:10]); k,L,H=int(k),int(L),int(H); U=Vue(mod); I=[]
    for s in map(float,sys.argv[10:]):
        W=X.corps(s/X.DUREE); a=U.image(U.R.evaluer(W,s/X.DUREE),*cadre(s,W,az,d,h),f,L,H); ImageDraw.Draw(a).text((6,4),f'{s:.2f} s',fill='yellow'); I.append(a)
    P=Image.new('RGB',(L*k,H*((len(I)+k-1)//k))); [P.paste(a,(i%k*L,i//k*H)) for i,a in enumerate(I)]; P.save(o+'.jpg',quality=88); print(P.size)
