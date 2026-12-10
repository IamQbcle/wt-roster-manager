"""Persistent, reviewed BR option catalogue. Never replace it with an incomplete API response."""
import json
from pathlib import Path
MODES={'ab','rb','sb','ground_rb','ground_sb','naval_ab','naval_rb'}
STATUS={
 'us_pce_842_class':('Акционная','available','Tradable Coastal Defender coupon'),
 'f2a-1_nvidia':('Акционная','unavailable','GeForce NOW promotion reward, 2026-11-26'),
 'us_m3a1_stuart_nvidia':('Акционная','unavailable','GeForce NOW promotion reward, 2026-11-26'),
 'nf_5a_netherlands':('Премиум','available','Permanent Golden Eagles sale since 2026-11-20'),
}
NAMES={'f2a-1_nvidia':'F2A-1 TD','us_m3a1_stuart_nvidia':'M3A1 TD'}
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):
 t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
def valid_option(o):
 return isinstance(o,dict) and isinstance(o.get('id'),str) and bool(o['id']) and isinstance(o.get('br'),dict) and bool(o['br']) and all(k in MODES and type(v) in (float,int) and 1<=v<=20 and abs(v-round(round(v*3)/3,1))<.001 for k,v in o['br'].items())
def load_catalogue(data):
 path=data/'br_variants.json'; cat=read(path)
 if cat.get('schema')!='wt-roster-br-variants-v1' or not isinstance(cat.get('items'),dict): raise ValueError('Invalid BR catalogue')
 # Optional reviewed incremental import. Unmentioned units, options and modes are retained.
 updates=data/'br_variants_updates.json'
 if updates.exists():
  patch=read(updates)
  if patch.get('schema')!=cat['schema'] or not isinstance(patch.get('items'),dict): raise ValueError('Invalid BR update catalogue')
  for vid,incoming in patch['items'].items():
   if not isinstance(incoming,dict) or not incoming.get('source') or not incoming.get('date') or not all(valid_option(o) for o in incoming.get('options',[])): raise ValueError('Invalid reviewed BR update: '+vid)
   current=cat['items'].get(vid,{})
   if incoming['date']<current.get('date',''): continue
   options={o['id']:o for o in current.get('options',[])}
   for o in incoming.get('options',[]):
    prev=options.get(o['id'],{});options[o['id']]={**prev,**o,'br':{**prev.get('br',{}),**o['br']}}
   if 'base' not in options: raise ValueError('Missing base BR: '+vid)
   cat['items'][vid]={**current,**incoming,'options':list(options.values()),'base_corrections':{**current.get('base_corrections',{}),**incoming.get('base_corrections',{})}}
 for vid,entry in cat['items'].items():
  opts=entry.get('options',[])
  if not opts or opts[0]['id']!='base' or len({o['id'] for o in opts})!=len(opts) or not all(valid_option(o) for o in opts): raise ValueError('Invalid BR entry '+vid)
 if updates.exists() and cat!=read(path):
  cat['updated']=max([cat.get('updated','')]+[entry.get('date','') for entry in cat['items'].values()])
  write(path,cat)
 return cat

def apply_catalogue(data):
 data=Path(data);cat=load_catalogue(data); path=data/'vehicles.json'; vs=read(path); warnings=[]; count=0
 for v in vs:
  vid=v.get('id'); entry=cat['items'].get(vid)
  if entry:
   br=v.setdefault('br',{}); opts=json.loads(json.dumps(entry['options'])); base=opts[0]['br']
   for mode,pair in entry.get('base_corrections',{}).items():
    current=br.get(mode)
    if current is None or current==pair.get('old') or current==pair['new']: br[mode]=pair['new']
    else: warnings.append(f'{vid}/{mode}: upstream {current} differs from reviewed {pair["new"]}; check options')
   for mode,value in base.items():
    if mode not in br: br[mode]=value
    elif br[mode]!=value: warnings.append(f'{vid}/{mode}: upstream {br[mode]} differs from catalogue {value}; check options')
   # Keep base in sync with ordinary BR; retain higher variants unchanged and flag disagreement.
   opts[0]['br']=dict(br); v['br_before_variants']=entry.get('previous_br',{}); v['br_variants']=opts; v['br_variants_source']=entry['source'];v['br_variants_basis']=entry.get('basis','');count+=1
  # 24 Nov game-data diff, corroborated by live player report on 27 Nov. Wiki/API still stale.
  if vid=='us_pce_842_class':
   for mode in ('ab','rb'):
    if v.get('br',{}).get(mode)==4.0: v['br'][mode]=3.0
  if vid in STATUS:
   status,av,reason=STATUS[vid];v.update(status=status,availability=av,availability_reason=reason,treePlacement='right',treePlacementSource='reviewed-2026-11-27');v.pop('market_available',None)
  if vid == 'us_pce_842_class':
   v['market_available'] = True
  if vid in NAMES:
   n=NAMES[vid];v.update(name=n,nameRu=n,nameEn=n,search=' '.join(dict.fromkeys((v.get('search','')+' '+n).split())))
 write(path,vs)
 for filename in ['display_names.json','display_names_ru.json','display_names_en.json']:
  p=data/filename
  if p.exists():
   names=read(p);names.update(NAMES);write(p,names)
 p=data/'availability_overrides.json'; av=read(p)
 for vid,(status,val,reason) in STATUS.items(): av['items'][vid]={'availability':val,'en':reason,'ru':reason}
 write(p,av)
 print(f'BR catalogue: {count} vehicles; {len(warnings)} upstream differences; reviewed options retained.')
 for w in dict.fromkeys(warnings): print('WARNING:',w)
 return count,warnings
