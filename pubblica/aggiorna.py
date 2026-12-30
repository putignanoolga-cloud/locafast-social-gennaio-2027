# Uso: python3 pubblica/aggiorna.py '<json restituito da turno()>'
import json,sys
r=json.loads(sys.argv[1]); p='calendario.json'; c=json.load(open(p))
for x in c:
    k=x['cartella']
    if k in r.get('instagram',{}): x['instagram']='pubblicato · '+r['instagram'][k]
    if k in r.get('facebook',{}): x['facebook']='programmato'
json.dump(c,open(p,'w'),ensure_ascii=False,indent=1)
print(len(r.get('instagram',{})),'instagram,',len(r.get('facebook',{})),'facebook')
