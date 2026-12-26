# mouvement.py : contrôles chiffrés de l'animation : à-coups, pieds qui glissent, pièces sous le sol, allonge des membres
import sys, os, numpy as np; ICI = os.path.dirname(os.path.abspath(__file__)); D = ICI + '/../travail/'; sys.path[:0] = [ICI + '/..', ICI + '/../../generateur']
import animation as an, film, squelette as Q; from concurrent.futures import ProcessPoolExecutor
R=an.ouvrir(D+'m/robot.json')
def f(n):
    E=film.trames(n); G=R.G; o=[]; C=np.array([np.r_[R.c[g['nom']],1] for g in G]); P3=np.array([[1,0,0],[0,0,1],[0,-1,0.]]); c=(C[:,:3]@P3.T)/1000; T=np.stack([e['a'] for e in E]).reshape(len(E),len(G),26).astype(float); M=T[:,:,:12].reshape(len(E),len(G),3,4); p=np.einsum('tgij,gj->tgi',M[:,:,:,:3],c)+M[:,:,:,3]; vis=T[:,:,24]>0; os2=np.array(['os2' in g for g in G])
    v=np.linalg.norm(np.diff(p,axis=0),axis=2); a=np.linalg.norm(np.diff(p,2,axis=0),axis=2)*24*24; a[~(vis[1:-1]&vis[2:]&vis[:-2])]=0; a[:,os2]=0; m=a.max(0); L=[(G[i]['nom'],round(m[i]),round(float(E[int(a[:,i].argmax())+1]['t']),2)) for i in np.argsort(-m)[:9]]; o.append(f'{n}: accélérations max (m/s²) {L}')
    q=np.abs(np.degrees(np.arccos(np.clip((np.einsum('tgij,tgij->tg',M[1:,:,:,:3],M[:-1,:,:,:3])/np.maximum(np.einsum('tgij,tgij->tg',M[1:,:,:,:3],M[1:,:,:,:3]),1e-9)*3-1)/2,-1,1)))); q[~(vis[1:]&vis[:-1])]=0; q[:,os2]=0; q[:,[g['nom'].startswith('roue') for g in G]]=0; k=np.argsort(-q.max(0))[:5]; o.append('   rotation max par image (°) '+str([(G[i]['nom'],round(q[:,i].max()),round(float(E[int(q[:,i].argmax())]['t']),2)) for i in k]))
    if n in ('marche','pose','transfo'):
        for s in ('_d','_g'):
            z=np.array([(e['W']['pied'+s]@np.r_[an.CHEV[s][:2],0,1])[:3] for e in E]); d=np.linalg.norm(np.diff(z[:,:2],axis=0),axis=1); pose=(np.abs(z[1:,2])<4)&(np.abs(z[:-1,2])<4); o.append(f'   pied{s}: appuis {pose.sum()} images, glissement max {d[pose].max() if pose.any() else 0:.1f} mm, plus bas {z[:,2].min():.0f} mm')
        o.append('   jambe la plus tendue '+str(max(round(float(np.linalg.norm((e['W']['pied'+s]@np.r_[Q.pivot('pied'+s),1])[:3]-(e['W']['cuisse'+s]@np.r_[Q.pivot('cuisse'+s),1])[:3])/(np.linalg.norm(Q.pivot('tibia'+s)-Q.pivot('cuisse'+s))+np.linalg.norm(Q.pivot('pied'+s)-Q.pivot('tibia'+s)))),4) for e in E for s in ('_d','_g'))))
        dt=max(np.linalg.norm((e['W']['tibia'+s]@np.r_[Q.pivot('pied'+s),1])[:3]-(e['W']['pied'+s]@np.r_[Q.pivot('pied'+s),1])[:3]) for e in E for s in ('_d','_g')); o.append(f'   cheville décollée {dt:.2f} mm')
    return '\n'.join(o)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as x: print('\n'.join(x.map(f,[p[0] for p in film.PLANS])))
