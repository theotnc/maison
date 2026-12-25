from kit import *
import time
def vol(m):
    p=m[0][m[1]]; return np.einsum('ij,ij->',p[:,0],np.cross(p[:,1],p[:,2]))/6
if __name__=='__main__':
    for n,m in dict(ext=extrude(rect(0,0,50,30,5).difference(circ(20,15,6)),10,1),rev=turn([(10,0),(10,20),(5,30)]),ring=ring([(5,0),(10,0),(10,4),(5,4)]),tube=tube([(0,0,0),(100,0,0),(100,80,0)],8,bend=30),tubei=tube([(0,0,0),(100,0,0),(100,80,0)],8,bend=30,ri=6),sp=spring((0,0,0),(0,0,300),50,7,6),cyl=cyl((0,0,0),(10,20,30),5),tor=torus((0,0,0),50,5),
        loft=loft([[(0,0,z),(10,0,z),(10,10,z),(0,10,z)] for z in (0,20)])).items(): print(n,len(m[1]),round(vol(m)))
    for a in ('x','-x','y','-y','z','-z'): m=extrude(rect(0,0,5,3),2,0,a); print(a,round(vol(m),2),m[0].min(0),m[0].max(0)); print(round(vol(cyl((0,0,0),{'x':(5,0,0),'y':(0,5,0),'z':(0,0,5)}[a[-1]],2))))
    t=time.time(); s=scut(3,su(12,sb2(0,0,0,300,200,150,8),scy((0,100,75),(400,100,75),60)),scy((-10,100,75),(410,100,75),40)); m=cast(s,3,5000); print(len(m[1]),vol(m),time.time()-t)
    t=time.time(); r=finish(m); print(len(r[0]),time.time()-t)
    m=panel(lambda p:np.c_[p[:,0],0*p[:,0],p[:,1]],rect(0,0,500,300,30).difference(rect(100,100,300,200,20)),sgn=-1);print(len(m[1]))
