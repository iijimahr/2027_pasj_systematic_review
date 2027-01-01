import yaml, glob, os, re, sys, collections
TXT, OUT = sys.argv[1], sys.argv[2]
n = lambda s: re.sub(r'[^a-z0-9]+', '', str(s).lower())
V = open('work/2026-11-27_card_run/vocab.md').read().split('\n## ')
sec = {s.split('\n')[0].split('（')[0].strip('# '): {m for m in re.findall(r'^- ([a-z0-9_]+):', s, re.M)} for s in V}
LAY, FORM, ARR = sec['layer'], sec['form'], sec['arrow']
def walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == 'quote' and isinstance(v, str): yield v
            else: yield from walk(v)
    elif isinstance(x, list):
        for v in x: yield from walk(v)
err=[]; bad=[]; q=ok=0; nh=0; ncl=[]; inf=steps=0
for f in sorted(glob.glob(OUT+'/*.yaml')):
    b=os.path.basename(f)[:-5]
    try: d=yaml.safe_load(open(f))
    except Exception as e: err.append((b,str(e)[:80])); continue
    if d.get('card_id','').replace('&','_')!=b: err.append((b,'card_id '+str(d.get('card_id'))))
    t=n(open(f'{TXT}/{b}.txt',errors='ignore').read())
    for s in walk(d):
        q+=1; ok+= n(s)[:40] in t
    cl=d.get('claims') or []; ncl.append(len(cl))
    for c in cl:
        if not (c.get('scope') or {}).get('height'): nh+=1
        for p in c.get('process') or []:
            steps+=1; inf+= c.get('stated')=='inferred'
            for k in ('from','to'):
                v=str(p.get(k,''))
                if '@' not in v or v.split('@')[0] not in FORM or v.split('@')[1] not in LAY: bad.append((b,v))
            if p.get('arrow') not in ARR: bad.append((b,p.get('arrow')))
print('cards',len(ncl),'errors',err)
print('quote',q,'own text',ok,f'{ok/q:.1%}')
print('claims mean',sum(ncl)/len(ncl),'dist',sorted(collections.Counter(ncl).items()),'no height',nh)
print('steps',steps,'inferred',inf)
print('not in vocab',bad)
