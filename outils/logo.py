"""Fabrique toutes les images du logo (« Le B en vol ») dans app/static/logo/. Demande Chrome pour les PNG."""
import pathlib,shutil,subprocess,tempfile
D=pathlib.Path(__file__).resolve().parent.parent/'app/static/logo'; D.mkdir(exist_ok=True); H=23.5
SOMBRE,CLAIR=('#d9b45e','#e08a4c'),('#a67c1e','#a5450d'); FOND='#17201f'
def nez(y,n): m=y+H/2; return f'M25.5 {y}H32C{n-9} {y} {n-2} {m-4.5} {n} {m}C{n-2} {m+4.5} {n-9} {y+H} 32 {y+H}H25.5Z'
def traits(y,petit): return ''.join(f'M{x} {y+d}H22.5V{y+d+h}H{x}Z' for x,d,h in(((10,0,9),(4,14.5,9)) if petit else((10,0,5.5),(4,9,5.5),(10,18,5.5))))
def formes(petit=False): return ''.join(traits(y,petit) for y in(7,33.5)),nez(7,53)+nez(33.5,58)
def dessin(c,petit=False): a,b=formes(petit); return f'<path fill="{c[0]}" d="{a}"/><path fill="{c[1]}" d="{b}"/>'
def svg(corps): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{corps}</svg>'
def tuile(k,rayon,petit=False): e=32*(1-k); return svg(f'<rect width="64" height="64" rx="{rayon}" fill="{FOND}"/><g transform="translate({e+k:.2f} {e:.2f}) scale({k})">{dessin(SOMBRE,petit)}</g>')
if __name__=='__main__':
    S={'logo-sombre':svg(dessin(SOMBRE)),'logo-clair':svg(dessin(CLAIR)),'icone':tuile(.9,12,True)}
    for n,s in S.items(): (D/f'{n}.svg').write_text(s)
    C=next(filter(None,map(shutil.which,('google-chrome','chromium','chromium-browser'))))
    with tempfile.TemporaryDirectory() as T:
        for n,s,w in(('icone-32',S['icone'],32),('icone-180',tuile(.72,0),180),('icone-192',tuile(.66,0),192),('icone-512',tuile(.66,0),512),('logo-pdf',S['logo-clair'],400)):
            f=pathlib.Path(T)/'p.html'; f.write_text(f'<style>body{{margin:0}}svg{{display:block;width:{w}px;height:{w}px}}</style>{s}')
            subprocess.run([C,'--headless=new',f'--user-data-dir={T}/c','--hide-scrollbars','--default-background-color=00000000',f'--window-size={w},{w}',f'--screenshot={D}/{n}.png',f'file://{f}'],check=True,capture_output=True,timeout=30)
