"""Balistique exterieure simplifiee (tir a plat) : vitesse et energie selon la distance, lois G1 / G7."""
import math,numpy as np
_t=lambda s:np.array([float(x) for x in s.split()]).reshape(-1,2).T
G1=_t("""0 .2629 .05 .2558 .1 .2487 .15 .2413 .2 .2344 .25 .2278 .3 .2214 .35 .2155 .4 .2104 .45 .2061 .5 .2032 .55 .2020 .6 .2034 .7 .2165 .725 .2230 .75 .2313 .775 .2417 .8 .2546 .825 .2706 .85 .2901 .875 .3136 .9 .3415 .925 .3734 .95 .4084 .975 .4448 1 .4805 1.025 .5136 1.05 .5427 1.075 .5677 1.1 .5883 1.125 .6053 1.15 .6191 1.2 .6393 1.25 .6518 1.3 .6589 1.35 .6621 1.4 .6625 1.45 .6607 1.5 .6573 1.55 .6528 1.6 .6474 1.65 .6413 1.7 .6347 1.75 .6280 1.8 .6210 1.85 .6141 1.9 .6072 1.95 .6003 2 .5934 2.05 .5867 2.1 .5804 2.15 .5743 2.2 .5685 2.25 .5630 2.3 .5577 2.35 .5527 2.4 .5481 2.45 .5438 2.5 .5397 2.6 .5325 2.7 .5264 2.8 .5211 2.9 .5168 3 .5133 3.1 .5105 3.2 .5084 3.3 .5067 3.4 .5054 3.5 .5040 3.6 .5030 3.7 .5022 3.8 .5016 3.9 .5010 4 .5006""")
G7=_t("""0 .1198 .05 .1197 .1 .1196 .15 .1194 .2 .1193 .25 .1194 .3 .1194 .35 .1194 .4 .1193 .45 .1193 .5 .1194 .55 .1193 .6 .1194 .65 .1197 .7 .1202 .725 .1207 .75 .1215 .775 .1226 .8 .1242 .825 .1266 .85 .1306 .875 .1368 .9 .1464 .925 .1660 .95 .2054 .975 .2993 1 .3803 1.025 .4015 1.05 .4043 1.075 .4034 1.1 .4014 1.125 .3987 1.15 .3955 1.2 .3884 1.25 .3810 1.3 .3732 1.35 .3657 1.4 .3580 1.5 .3440 1.55 .3376 1.6 .3315 1.65 .3260 1.7 .3209 1.75 .3160 1.8 .3117 1.85 .3078 1.9 .3042 1.95 .3010 2 .2980 2.05 .2951 2.1 .2922 2.15 .2892 2.2 .2864 2.25 .2835 2.3 .2807 2.35 .2779 2.4 .2752 2.45 .2725 2.5 .2697 2.55 .2670 2.6 .2643 2.65 .2615 2.7 .2588 2.75 .2561 2.8 .2533 2.85 .2506 2.9 .2479 2.95 .2451 3 .2424 3.1 .2368 3.2 .2313 3.3 .2258 3.4 .2205 3.5 .2154 3.6 .2106 3.7 .2060 3.8 .2017 3.9 .1975 4 .1935""")
def pression_std(alt=0.,mer=1013.25): return mer*(1-2.25577e-5*alt)**5.25588      # hPa ; mer : pression ramenee au niveau de la mer
def air(temp=15.,alt=0.,hpa=None):
    '''Vitesse du son (m/s) et masse volumique (kg/m3) de l'air sec. hpa : pression mesuree sur place ; sinon pression standard a l'altitude donnee.'''
    T=temp+273.15; p=100*(hpa or pression_std(alt)); return 331.3*math.sqrt(T/273.15),p/(287.05*T)
def vol(v0,bc,loi='G1',dist=300,temp=15.,alt=0.,pas=1.):
    '''Vitesses aux distances 0, pas, 2 pas... ; v0 : scalaire ou tableau. dv/dx = -rho v Cd pi / (8 BC), BC en lb/in2.'''
    a,rho=air(temp,alt); T=G1 if loi=='G1' else G7; k=rho*math.pi/(8*bc*703.0696); f=lambda v:-k*v*np.interp(v/a,T[0],T[1])
    v=np.atleast_1d(np.array(v0,float)); n=int(round(dist/pas)); o=[v]
    for _ in range(n): k1=f(v); k2=f(v+pas*k1/2); v=v+pas*k2; o.append(v)
    return np.arange(n+1)*pas,np.array(o)
def trajectoire(v0,bc,loi='G1',dist=300,zero=100.,hauteur=.045,temp=15.,alt=0.,vent=0.,pas=1.,face=0.,hpa=None,air_zero=None):
    '''Trajectoire point-masse avec gravite. hauteur : lunette au-dessus du canon (m). vent : composante de travers (m/s), positive si elle vient de la gauche. face : vent venant de la cible (m/s), negatif s'il vient de dos.
    hpa : pression sur place. air_zero : (temp, alt, hpa) du jour ou la lunette a ete reglee, sans vent ; sinon le meme air.
    Rend x (m), y (m, au-dessus de la ligne de visee), z (m, derive vers la droite), v (m/s), t (s). Tir horizontal, sans derive gyroscopique.'''
    T=G1 if loi=='G1' else G7; X,C=T[0].tolist(),T[1].tolist(); from bisect import bisect_right
    def cd(m):
        i=min(max(bisect_right(X,m)-1,0),len(X)-2); return C[i]+(C[i+1]-C[i])*min(1.,max(0.,(m-X[i])/(X[i+1]-X[i])))
    def regle(x): a,rho=air(*x); return a,rho*math.pi/(8*bc*703.0696)
    def f(s):      # derivees par rapport a x de (y, z, vx, vy, vz, t)
        _,_,u,v,w,_=s; q=w-vent; h=u+face; r=math.sqrt(h*h+v*v+q*q); k=K*cd(r/a)*r; return(v/u,w/u,-k*h/u,(-k*v-9.80665)/u,-k*q/u,1/u)
    def tire(th,D,h):
        s=(-hauteur,0.,v0*math.cos(th),v0*math.sin(th),0.,0.); o=[s]
        for _ in range(int(round(D/h))):
            k1=f(s); k2=f(tuple(p+h*q/2 for p,q in zip(s,k1))); s=tuple(p+h*q for p,q in zip(s,k2))
            if s[2]<30: break
            o.append(s)
        return o
    th=hauteur/zero; h0=zero/max(20,round(zero/pas))
    V=vent,face; vent=face=0.; a,K=regle(air_zero or (temp,alt,hpa))
    for _ in range(5): o=tire(th,zero,h0); th-=o[-1][0]/zero
    (vent,face),(a,K)=V,regle((temp,alt,hpa)); o=np.array(tire(th,dist,pas)); return np.arange(len(o))*pas,o[:,0],o[:,1],np.sqrt((o[:,2:5]**2).sum(1)),o[:,5]
