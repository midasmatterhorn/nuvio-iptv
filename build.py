import hashlib,json,os,re,shutil,time,datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from collections import defaultdict

BASE='https://midasmatterhorn.github.io/nuvio-iptv/'
ID='org.iptvorg.nuvio.live'
OUT=Path('site')
def safe(url):
 try:
  p=urlsplit(url)
  return bool(p.scheme in ('http','https') and p.port!=0 and re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}',p.hostname or '') and not p.hostname.endswith(('.local','.internal','.workers.dev','.localhost')) and not re.search(r'(?i)([a-z0-9_-]{35,}|/proxy/|/auth/|/key/|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})',p.path) and not (p.username or p.password or p.query or p.fragment) and not re.search(r'[\s\\]|token|password|secret|authorization|/live/[^/]+/[^/]+/\d+',url,re.I))
 except (ValueError,TypeError,AttributeError):return False

def fetch(url):
 for n in range(4):
  try:
   with urlopen(url,timeout=35) as r:return json.load(r)
  except Exception:
   if n==3:raise
   time.sleep(2**n)

def dataset(name,fields):
 folder=os.getenv('DATA')
 rows=json.loads((Path(folder)/(name+'.json')).read_text()) if folder else fetch('https://iptv-org.github.io/api/'+name+'.json')
 if not rows or not all(isinstance(x,dict) and set(fields.split())<=x.keys() for x in rows):raise ValueError(name)
 return rows

def write(path,obj):
 p=OUT/(path+'.json');p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))

def language_groups(rows,languages,preferred):
 groups=defaultdict(list)
 for row in rows:
  for code in languages[row['id']] or {'und'}:
   groups[code].append(row)
 return dict(sorted(groups.items(),key=lambda kv:(kv[0]=='und',kv[0] not in preferred,-len(kv[1]),kv[0])))

def language_names(codes):
 import subprocess
 script="""const codes=JSON.parse(process.argv[1])
 const names={}
 for(const locale of ['en','tr']){
  const dn=new Intl.DisplayNames([locale],{type:'language'})
  names[locale]=Object.fromEntries(codes.map(c=>[c,c==='und'?(locale==='tr'?'Belirsiz':'Unknown'):dn.of(c)]))
 }
 console.log(JSON.stringify(names))"""
 return json.loads(subprocess.check_output(['node','-e',script,json.dumps(sorted(codes))]))

def main():
 cfg=json.loads(Path('config.json').read_text())
 if cfg['excludeAdult'] is not True or not cfg['deduplicate'] or cfg['health']!='passive' or cfg['sort'] not in ['name','reverse']:raise ValueError('Unsupported policy')
 if not 0<=cfg['pageSize']<=1000:raise ValueError('Invalid page size')
 regions=dataset('countries','name code')
 preferred={x['code']:x.get('languages',[]) for x in regions}
 countries={x['code']:x['name'] for x in regions if re.fullmatch('[A-Z]{2}',x['code'])}
 countries['TR']='Türkiye'
 cats={x['id']:x['name'] for x in dataset('categories','id name')}
 logos={x['channel']:x['url'] for x in dataset('logos','channel in_use url') if x['in_use'] and safe(x['url'])}
 feeds={(x['channel'],x['id']):x for x in dataset('feeds','channel id languages broadcast_area')}
 sources=defaultdict(dict)
 for s in dataset('streams','channel url quality labels feed user_agent referrer'):
  u=s['url']
  if not s['channel'] or not safe(u) or not urlsplit(u).path.lower().endswith(('.m3u8','.mpd','.ts','.mp4')):continue
  if re.search('drm|paid|subscription|login|adult|xxx',' '.join(s['labels'] or [])+' '+str(s.get('title')),re.I):continue
  if not s['channel'] or re.search(r'(?i)github_pat_|ghp_|bearer |/users/|api_key=|token=',u):continue
  if s['referrer'] and not safe(s['referrer']):continue
  if s['user_agent'] and not re.fullmatch('[ -~]{1,250}',s['user_agent']):continue
  sources[s['channel']][u]=s
 languages={};data=defaultdict(list);entries={};count=0
 for x in dataset('channels','id name country is_nsfw categories closed'):
  k=x['id'];cc=x['country'];tags=x['categories'] or []
  if not k or not x['name'] or cc not in countries or not sources[k] or x['closed'] or k in cfg['excludeChannels']:continue
  if cfg['pilot'] and k not in ['24TV.tr','TRT1.tr','TRTHaber.tr','TRTWorld.tr','TRTCocuk.tr','NTV.tr']:continue
  if cc in cfg['exclude'] or (cfg['countries'] and cc not in cfg['countries']):continue
  if re.search(r'(?i)\b(adult|xxx|porn|erotic|playboy)\b',x['name']):continue
  if x['is_nsfw'] is not False or 'xxx' in tags or set(tags)&set(cfg['excludeCategories']) or (cfg['categories'] and not set(tags)&set(cfg['categories'])):continue
  ident='iptvorg'+hashlib.sha256(k.encode()).hexdigest()[:20]
  if ident in entries:continue
  streams=[];langs=set();areas=set()
  for u,s in sorted(sources[k].items(),key=lambda t:(not t[0].startswith('https'),bool(t[1]['labels']),t[0])):
   f=feeds.get((k,s['feed']),{})
   langs.update(f.get('languages') or []);areas.update(f.get('broadcast_area') or [])
   headers={key:v for key,v in [('User-Agent',s['user_agent']),('Referer',s['referrer'])] if v}
   hints={'notWebReady':True}
   if headers:hints['proxyHeaders']={'request':headers}
   streams.append(dict(name='Live TV '+(s['quality'] or ''),title=' · '.join([urlsplit(u).hostname]+(s['labels'] or [])),url=u,behaviorHints=hints))
  name=' '.join(x['name'].split())
  genres=[cats[t] for t in tags if t in cats]
  meta=dict(id=ident,type='channel',name=name,poster=logos.get(k,'https://flagcdn.com/w320/'+('gb' if cc=='UK' else cc.lower())+'.png'),posterShape='square',genres=genres,country=countries[cc],description=' · '.join([countries[cc]]+genres+sorted(langs)))
  artfile='artwork/'+ident+'.webp'
  if Path(artfile).exists():meta['poster']=BASE+artfile
  meta['logo']=logos.get(k,meta['poster'])
  languages[ident]={v for v in langs if re.fullmatch('[a-z]{3}',v)}
  entries[ident]=(meta,streams);count+=len(streams);data[cc].append(meta)
  if any(a.startswith('r/') for a in areas) or len({a for a in areas if a.startswith('c/')})>1:data['INT'].append(meta)
  for t in set(tags)&set(cfg['optional']):data[t].append(meta)
 assert entries and (not cfg['pilot'] or len(entries)>=4)
 if OUT.exists():shutil.rmtree(OUT)
 shutil.copytree('artwork',OUT/'artwork')
 for ident,(meta,streams) in entries.items():
  write('meta/channel/'+ident,{'meta':meta});write('stream/channel/'+ident,{'streams':streams})
 names=language_names({'und'}.union(*languages.values()))
 tabmap={}
 priority=cfg['priority'];catalogs=[];folders=[];summary=[]
 for cc in sorted(data,key=lambda c:(c=='INT',priority.index(c) if c in priority else len(priority),countries.get(c,c).casefold())):
  label=countries.get(cc,cats.get(cc,'International'));cid='live-'+cc.lower()
  art='https://flagcdn.com/w640/'+('gb' if cc=='UK' else cc.lower())+'.png' if cc in countries else 'https://flagcdn.com/w640/un.png'
  rows=sorted(data[cc],key=lambda m:(m['name'].casefold(),m['id']))
  if cfg['sort']=='reverse':rows.reverse()
  path='catalog/channel/'+cid;write(path,{'metas':rows})
  step=cfg['pageSize']
  if step:
   for skip in range(step,len(rows)+step,step):write(path+'/skip='+str(skip),{'metas':rows[skip:skip+step]})
  catalogs.append(dict(id=cid,type='channel',name=label,showInHome=False,extra=[dict(name='genre',isRequired=True,options=['Live'])]))
  groups=language_groups(rows,languages,preferred.get(cc,[]))
  tabmap[cid]={}
  aliases={}
  for locale,labels in names.items():
   ordered=[]
   for code,batch in groups.items():
    title=re.sub(r'[^\w -]','',labels[code]).strip() or code
    if title in aliases and aliases[title]!=batch:title+='-'+code
    aliases[title]=batch
    if title not in ordered:ordered.append(title)
   tabmap[cid][locale]=ordered
  for title,batch in aliases.items():
   write(path+'/genre='+title,{'metas':batch})
  catalogs[-1]['extra'][0]['options'].extend(aliases)
  write(path+'/genre=Live',{'metas':rows})
  folders.append(dict(id='folder-'+cid,title=label,coverImageUrl=art,heroBackdropUrl=art,hideTitle=False,tileShape='LANDSCAPE',focusGifEnabled=False,catalogSources=[],sources=[dict(provider='addon',addonId=ID,catalogId=cid,type='channel',genre=None,title=label)]))
  summary.append(dict(code=cc,name=label,count=len(rows)))
  if len(groups)>1:
   src=folders[-1]['sources'][0]
   folders[-1]['sources']=[dict(src,genre=g,title=g) for g in tabmap[cid]['en']]
 write('languages',tabmap)
 write('collection',dict(id='collection-iptvorg-live',title='Live TV',viewMode='TABBED_GRID',showAllTab=True,folders=folders,focusGlowEnabled=True,pinToTop=False))
 write('manifest',dict(id=ID,version='1.2.0',name='Live TV · IPTV-org',description='Public live channels by country',types=['channel'],resources=['catalog','meta','stream'],idPrefixes=['iptvorg'],catalogs=catalogs))
 stats=dict(updated=datetime.datetime.now(datetime.timezone.utc).isoformat(),channels=len(entries),streams=count,countries=sum(c in countries for c in data),catalogs=summary)
 if os.getenv('GITHUB_ACTIONS'):
  old=fetch(BASE+'stats.json')
  if not cfg.get('allowReduction',False) and any(stats[k]<old[k]*.8 for k in ['channels','streams','countries']):raise ValueError('Large inventory reduction')
 write('options',dict(countries=countries,categories=cats));write('stats',stats);write('config',cfg)
 if Path('index.html').exists():shutil.copy('index.html',OUT)
 for p in OUT.rglob('*.json'):
  doc=json.loads(p.read_text())
  if 'metas' in doc:assert (doc['metas'] or p.name.startswith('skip=')) and all(m['id'] in entries for m in doc['metas'])
 print(stats['channels'],count,len(data))
if __name__=='__main__':main()
