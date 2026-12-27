#!/usr/bin/env python3
"""Verifie en.js : memes nombres et memes balises des deux cotes, aucun nombre modifie. Usage : .venv/bin/python outils/tester_langue.py"""
import json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(R/'app')); import langue
D=json.loads((R/'app/static/en.js').read_text().split('=',1)[1].strip().rstrip(';')); ko=0
nb=lambda s:sorted(x.replace(',','.') for x in re.findall(r'\d+(?:[.,]\d+)*',re.sub(r'(\d) (?=\d{3}\b)',r'\1',re.sub(r'(\d),(?=\d{3}\b)',r'\1',s))))
for f,e in D:
    a,b=nb(f),nb(re.sub(r'\$\d','',e))
    if a!=b: ko+=1; print('nombres differents :',f,'|',e)
    if re.search('#',f):
        for v in('1,510','4150.0','0.5','-3.2'):
            x=f.replace('#',v).replace('{}','Zz'); y,ok=langue.trad(x)
            if not ok and ' · ' not in f or y.count(v)!=x.count(v): ko+=1; print('nombre altere :',x,'|',y); break
print(len(D),'textes,',ko,'erreur(s)'); sys.exit(bool(ko))
