from calibrer import *
if __name__=='__main__':
    o=reload_swiss(); t=time.time()
    q=sys.argv[1]
    if q=='calibre': e=croise(o,lambda x:x['cal']); print('CALIBRES JAMAIS VUS')
    else: e=croise(o,lambda x:(x['cal'],x['pou'],round(x['M'],6))); print('RECETTES JAMAIS VUES (calibre et poudre connus)')
    bilan('vitesse',e[0]); bilan('pression',e[1]); print('  pression sous-estimee de plus de 15 % :',f"{100*np.mean(e[1]<-.15):.0f} %",round(time.time()-t),'s')
