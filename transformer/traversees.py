# traversees.py modele t0 t1 pas [n_vues] [--img t az] : traversées VISIBLES. Deux pièces voisines à l'écran, à la même profondeur, dont les surfaces se balayent l'une l'autre
import sys, os, numpy as np, json, pickle; from esquisse import *
import mecanisme as M, squelette as Q
@nb.njit(fastmath=True)
def trace_id(V,F,G,M_,sou,cam,R,f,L,H):
    P,W=proj(V,G,M_,cam,R,f,L,H); Z=np.full((H,L),1e9,np.float32); I=np.full((H,L),-1,np.int32); N=np.zeros((H,L,3),np.float32)
    for t in range(len(F)):
        a,b,c=F[t]
        if sou[G[a]]: continue
        x0,y0,z0=P[a];x1,y1,z1=P[b];x2,y2,z2=P[c]
        s=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if s==0: continue
        i0=max(0,int(np.ceil(min(x0,x1,x2)-.5)));i1=min(L-1,int(np.floor(max(x0,x1,x2)-.5)));j0=max(0,int(np.ceil(min(y0,y1,y2)-.5)));j1=min(H-1,int(np.floor(max(y0,y1,y2)-.5)))
        if i0>i1 or j0>j1: continue
        e=W[b]-W[a];g=W[c]-W[a];n0=e[1]*g[2]-e[2]*g[1];n1=e[2]*g[0]-e[0]*g[2];n2=e[0]*g[1]-e[1]*g[0];q=np.sqrt(n0*n0+n1*n1+n2*n2)+1e-20
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                px=i+.5;py=j+.5;w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/s;w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/s
                if w1<-1e-4 or w2<-1e-4 or w1+w2>1.0001: continue
                z=1/((1-w1-w2)/z0+w1/z1+w2/z2)
                if z<Z[j,i]: Z[j,i]=z; I[j,i]=G[a]; N[j,i,0]=n0/q;N[j,i,1]=n1/q;N[j,i,2]=n2/q
    return Z,I,N
@nb.njit(fastmath=True)
def croise(Z,I,N,Vm,mod,cam,R,f,L,H,dt,seuil,K):
    """Vm[g] : vitesse affine (3x4) de la pièce g dans le monde. Accumule K[a,b] en m2/s ; rend une carte."""
    C=np.zeros((H,L),np.float32)
    for j in range(H-1):
        for i in range(L-1):
            a=I[j,i]
            if a<0: continue
            for q in range(2):
                jj=j+(q==1); ii=i+(q==0); b=I[jj,ii]
                if b<0 or mod[a]==mod[b]: continue
                za=Z[j,i]; zb=Z[jj,ii]; pix=za/f
                # profondeur de A prolongée d'un pixel par son plan, et de B d'un pixel en arrière : elles doivent se croiser entre les deux
                u0=(i+.5-L/2)/f; v0=(H/2-j-.5)/f; u1=(ii+.5-L/2)/f; v1=(H/2-jj-.5)/f
                d0=R[0]*np.float32(u0)+R[1]*np.float32(v0)+R[2]; d1=R[0]*np.float32(u1)+R[1]*np.float32(v1)+R[2]; na=N[j,i]; nbb=N[jj,ii]
                ca=na[0]*d0[0]+na[1]*d0[1]+na[2]*d0[2]; ca1=na[0]*d1[0]+na[1]*d1[1]+na[2]*d1[2]; cb=nbb[0]*d1[0]+nbb[1]*d1[1]+nbb[2]*d1[2]; cb0=nbb[0]*d0[0]+nbb[1]*d0[1]+nbb[2]*d0[2]
                if abs(ca1)<.12 or abs(cb0)<.12: continue
                za1=za*ca/ca1; zb0=zb*cb/cb0
                if (za-zb0)*(za1-zb)>2e-6 : continue      # pas de croisement réel entre les deux pixels
                p=cam+d0*np.float32(za); va=Vm[a]; vb=Vm[b]; v=np.empty(3)
                for k in range(3): v[k]=(va[k,0]-vb[k,0])*p[0]+(va[k,1]-vb[k,1])*p[1]+(va[k,2]-vb[k,2])*p[2]+va[k,3]-vb[k,3]
                s=min(abs(v[0]*na[0]+v[1]*na[1]+v[2]*na[2]),abs(v[0]*nbb[0]+v[1]*nbb[1]+v[2]*nbb[2]))
                if s<seuil: continue
                K[min(a,b),max(a,b)]+=s*pix; C[j,i]=max(C[j,i],s)
    return C
class Det(Vue):
    def __init__(s,mod):
        super().__init__(mod); G=s.R.G; cle={}; s.mod=np.array([cle.setdefault(g['os'] if 'verin' not in g and 'os2' not in g else '~'+g['nom'],len(cle)) for g in G],np.int32); s.verin=np.array(['verin' in g for g in G]); s.os=[g.get('os','') for g in G]
    def pose(s,t): return s.R.evaluer(X.corps(t/X.DUREE),t/X.DUREE)
    def cam(s,az,h,W):
        a=np.radians(az); d=30.; q=(W['bassin']@np.r_[Q.pivot('bassin'),1])[:3]; tt=(W['torse']@np.r_[Q.pivot('torse'),1])[:3]; c=(q+tt)/2000; c=np.array([c[0],2.35,-c[1]]); p=c+[-d*np.cos(a)*np.cos(h),d*np.sin(h),-d*np.sin(a)*np.cos(h)]; z=(c-p)/d; x=np.cross(z,[0,1.,0]); x/=np.linalg.norm(x); return p.astype(np.float32),np.stack([x,np.cross(x,z),z]).astype(np.float32)
    def mesure(s,t,az,h=0.,L=600,H=660,K=None,pose=None,dt=.02,seuil=.06,image=False):
        A0,A1=pose if pose else (s.pose(t),s.pose(min(t+dt,X.DUREE))); W=X.corps(t/X.DUREE); p,R=s.cam(az,h,W); f=H/2/(3.3/30.); f4=lambda A: np.concatenate([A[:,:12].reshape(-1,3,4),np.tile([[[0,0,0,1.]]],(len(A),1,1))],1).astype(float)
        m0,m1=f4(A0),f4(A1); V=((m1@np.linalg.inv(m0))-np.eye(4))[:,:3]/dt; K=np.zeros((len(s.nom),)*2) if K is None else K; Z,I,N=trace_id(s.V,s.F,s.G,m0[:,:3].astype(np.float32),s.souple,p,R,f,L,H); C=croise(Z,I,N,V.astype(np.float32),s.mod,p,R,f,L,H,dt,seuil,K)
        if not image: return K
        im=trace(s.V,s.F,s.G,m0[:,:3].astype(np.float32),s.souple,s.C,p,R,f,L,H); y,x=np.nonzero(C>0)
        for a in (-1,0,1):
            for b in (-1,0,1): im[(y+a).clip(0,H-1),(x+b).clip(0,L-1)]=(255,30,30)
        return Image.fromarray(im),K
VUES=((0,.05),(50,.35),(90,.05),(135,.3),(180,.1),(225,.3),(270,.05),(310,.35))
if __name__=='__main__':
    D=Det(sys.argv[1]); t0,t1,pas=map(float,sys.argv[2:5]); n=int(sys.argv[5]) if len(sys.argv)>5 else 8; T=np.arange(t0,t1+1e-6,pas); H={}; tot=[]
    for t in T:
        P=(D.pose(t),D.pose(min(t+.02,X.DUREE))); K=np.zeros((len(D.nom),)*2)
        for az,h in VUES[::8//n]: D.mesure(t,az,h,K=K,pose=P)
        K/=n; tot.append(K.sum())
        for a,b in zip(*np.nonzero(K>2e-4)): H.setdefault((a,b),[]).append((t,K[a,b]))
    r=lambda n: n[:-2] if 0 else n
    E={}; import re; cg=lambda n: re.sub(r'_[dg]$','',n)
    for (a,b),L in H.items(): E.setdefault(tuple(sorted((cg(D.os[a] or D.nom[a]),cg(D.os[b] or D.nom[b])))),[]).append((sum(v for _,v in L)*pas,D.nom[a],D.nom[b],L))
    print('surface balayée visible par vue :',round(sum(tot)*pas*1e4),'cm2 ;', 'par seconde :',' '.join(f'{t:.1f}:{v*1e4:.0f}' for t,v in zip(T,tot)))
    for k,L in sorted(E.items(),key=lambda x:-sum(l[0] for l in x[1]))[:int(os.environ.get('N','45'))]:
        s=sum(l[0] for l in L); ts=[t for l in L for t,_ in l[3]]; g=max((v,t) for l in L for t,v in l[3]); L.sort(key=lambda l:-l[0]); print(f'{s*1e4:6.0f} cm2  {k[0]:>18} / {k[1]:18} {min(ts):5.1f}-{max(ts):5.1f} s pire {g[1]:5.1f} | '+' ; '.join(f'{l[1]}×{l[2]}' for l in L[:3]))
