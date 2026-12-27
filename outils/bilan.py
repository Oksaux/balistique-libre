import sqlite3
from pathlib import Path
c=sqlite3.connect(Path(__file__).resolve().parent.parent/'base/balistique.db')
def q(s): print('>>',s[:120]); [print('  ',*r,sep=' | ') for r in c.execute(s)]
q('select source,statut,count(*),count(pression),count(distinct calibre),count(distinct poudre) from charges group by 1,2')
q('select source,raison,count(*),min(ligne) from rejets group by 1,2 order by 3 desc')
