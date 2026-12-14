import json,sys,urllib.request
from pathlib import Path
from build import safe,BASE

def load(path):return json.loads((Path('site')/path).read_bytes())
def validate():
 m=load('manifest.json');c=load('collection.json');stats=load('stats.json')
 assert len(m['catalogs'])==len(c['folders'])==len(set(f['id'] for f in c['folders']))
 ids=set();count=0
 for cat,folder in zip(m['catalogs'],c['folders']):
  assert folder['sources'][0]['catalogId']==cat['id']
  rows=load('catalog/channel/'+cat['id']+'.json')['metas']
  assert rows and len(set(r['id'] for r in rows))==len(rows)
  assert rows==sorted(rows,key=lambda x:(x['name'].casefold(),x['id']),reverse=load('config.json')['sort']=='reverse')
  for titles in load('languages.json')[cat['id']].values():
   assert len(titles)==len(set(titles))
   covered=set()
   for title in titles:
    batch=load('catalog/channel/'+cat['id']+'/genre='+title+'.json')['metas']
    assert batch and title in cat['extra'][0]['options']
    covered.update(x['id'] for x in batch)
   assert covered=={x['id'] for x in rows}
  for r in rows:
   k=r['id']
   if k in ids:continue
   ids.add(k)
   assert r==load('meta/channel/'+k+'.json')['meta']
   sources=load('stream/channel/'+k+'.json')['streams']
   assert sources and all(safe(x['url']) for x in sources)
   assert len(sources)==len(set(x['url'] for x in sources))
   count+=len(sources)
 assert len(ids)==stats['channels'] and count==stats['streams']
 print('Validated',len(ids),count,len(c['folders']))
def public():
 def get(path):
  with urllib.request.urlopen(BASE+path,timeout=25) as res:
   assert res.headers.get_content_type()=='application/json' and res.headers['Access-Control-Allow-Origin']=='*'
   return json.load(res)
 stats=get('stats.json');print(stats['countries'],stats['channels'],stats['streams'])
 assert stats['countries']>100
 for p in ['manifest.json','collection.json','catalog/channel/live-tr.json','catalog/channel/live-us/skip=100.json','catalog/channel/live-tr/genre=Live.json']:
  assert get(p)==load(p),p
 for r in get('catalog/channel/live-tr.json')['metas']:
  if r['name'] in ['TRT Haber','24 TV']:
   for name in ['meta','stream']:
    p=name+'/channel/'+r['id']+'.json';assert get(p)==load(p)
 try:get('meta/channel/doesnotexist.json')
 except urllib.error.HTTPError as e:assert e.code==404
 else:raise AssertionError()
 print('Public endpoint checks passed')
if __name__=='__main__':
 validate()
 if '--public' in sys.argv:public()
