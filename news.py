import os,json,datetime as dt, re, html, hashlib, time, sys
from urllib.parse import urlencode,urlparse
import requests,feedparser
from zoneinfo import ZoneInfo
from pathlib import Path
TOPICS={'NFL':('🏈 NFL','NFL football'),'BASKETBALL':('🏀 Basketball','NBA OR WNBA OR college basketball'),'BASEBALL':('⚾ Baseball','MLB baseball'),'RUGBY':('🏉 Rugby','rugby union OR rugby league'),'GOLF':('⛳ Golf & Bikini Golf','PGA OR LPGA OR "bikini golf"'),'MMA':('🥋 MMA & UFC','UFC OR MMA fighting'),'BOXING':('🥊 Boxing','professional boxing fight'),'WRESTLING':('🤼 Wrestling & WWE','WWE OR AEW wrestling'),'BKFC':('👊 BKFC','BKFC bare knuckle fighting'),'FITNESS':('💪 Fitness','strength training fitness research'),'FOOD':('🥗 Healthy Foods','healthy nutrition food research'),'PETS':('🐶 Pets','pet health animal welfare'),'OUTDOORS':('🏕️ Outdoor Activities','hiking camping outdoor recreation'),'HOUSE':('🏡 Dream House','housing market mortgage home design'),'MUSIC':('🎵 Music','music album releases artists'),'POSITIVE':('❤️ Positive Thoughts & Quotes',''),'GAMING':('🎮 Gaming News','video game releases gaming news')}
QUOTES=['Progress is still progress when nobody is watching.','Make room for the things that make ordinary days better.','You can change direction without giving up on yourself.','Small promises kept to yourself can build lasting confidence.','Give yourself time to grow without comparing your timeline.','A difficult day does not erase the work you have done.','Enjoy the life you are building, not just the destination.']
STATE=Path('state.json'); now=dt.datetime.now(dt.timezone.utc); local=now.astimezone(ZoneInfo('America/New_York')); mode=os.getenv('MODE','daily'); preview=mode=='preview'; test=mode=='test'; weekly=mode=='weekly'
state=json.loads(STATE.read_text()) if STATE.exists() else {}; hooks=json.loads(os.getenv('DISCORD_WEBHOOKS') or '{}')
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s))).strip().replace('@','＠')
def save(): STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2))
def send(key,msg):
 if preview: print(msg); return
 url=hooks.get(key)
 if not url: return
 p=urlparse(url)
 if p.scheme!='https' or p.hostname!='discord.com' or not re.fullmatch(r'/api/webhooks/\d+/[\w.-]+',p.path) or p.query or p.fragment: raise ValueError('Invalid webhook for '+key)
 for _ in range(4):
  try: r=requests.post(url,json={'username':'The Lounge News','content':msg,'allowed_mentions':{'parse':[]},'flags':4},timeout=20)
  except requests.RequestException: raise RuntimeError('Webhook request failed: '+key) from None
  if r.status_code==429: time.sleep(min(30,float(r.json().get('retry_after',2)))); continue
  if not r.ok: raise RuntimeError(f'Webhook failed for {key}: HTTP {r.status_code}')
  return
 raise RuntimeError('Rate limit: '+key)
def fetch(query):
 url='https://news.google.com/rss/search?'+urlencode({'q':query+' when:8d','hl':'en-US','gl':'US','ceid':'US:en'})
 r=requests.get(url,timeout=20,headers={'User-Agent':'LoungeNews/1.0'}); r.raise_for_status(); f=feedparser.parse(r.content)
 if f.bozo and not f.entries: raise RuntimeError('Invalid feed')
 out=[]
 for e in f.entries:
  if not e.get('published_parsed'): continue
  stamp=dt.datetime(*e.published_parsed[:6],tzinfo=dt.timezone.utc); age=(now-stamp).total_seconds()/86400
  if not 0<=age<=7: continue
  title=clean(e.get('title','')); source=clean(e.get('source',{}).get('title','Unknown source')); link=e.get('link','')
  if not title or not link.startswith('https://'): continue
  if title.endswith(' - '+source): title=title[:-len(source)-3]
  ident=hashlib.sha256(re.sub(r'\W+','',title.lower()).encode()).hexdigest()
  out.append({'id':ident,'title':title,'source':source,'link':link,'date':stamp.isoformat()})
 return out
errors=[]
for key,(label,query) in TOPICS.items():
 if not preview and key not in hooks: continue
 try:
  if test: send(key,'🤖 **The Lounge News** — connection successful! '+label); continue
  rec=state.setdefault(key,{'seen':{},'archive':{},'runs':[]}); period=('weekly:'+str(local.date()-dt.timedelta(days=local.weekday()))) if weekly else 'daily:'+str(local.date())
  if period in rec['runs'] and not preview: continue
  if key=='POSITIVE':
   msg=f'**{label} — {"Weekly reflection" if weekly else "Daily thought"}**\n'+QUOTES[(local.toordinal()+int(weekly))%len(QUOTES)]+'\n💬 What is one thing you are looking forward to?'
  else:
   fresh=fetch(query); archive=rec['archive']; archive.update({a['id']:a for a in fresh}); archive={i:a for i,a in archive.items() if (now-dt.datetime.fromisoformat(a['date'])).days<7}; rec['archive']=archive
   candidates=sorted(archive.values(),key=lambda a:a['date'],reverse=True)
   if not weekly: candidates=[a for a in candidates if a['id'] not in rec['seen'] and (now-dt.datetime.fromisoformat(a['date'])).total_seconds()<48*3600]
   msg=f'**{label} — {"Weekly recap" if weekly else "Daily headlines"} | {local:%b %d, %Y}**'; selected=[]
   for a in candidates[:(8 if weekly else 4)]:
    headline=a['title'][:180].replace('[','\\[').replace(']','\\]').replace('*','\\*')
    source=a['source'][:65].replace('*','\\*')
    line=f"\n• **{headline}** — {source} · [Read Article]({a['link']})"
    if len(msg)+len(line)>1750: break
    msg+=line; selected.append(a)
   if not selected: msg+='\nNo new qualifying headlines found in the available feed.'
   else: msg+=f'\n📰 {len(selected)} selected reports. See linked sources for full details.\n💬 Which story caught your attention?'
  send(key,msg)
  if key!='POSITIVE' and not weekly: rec['seen'].update({a['id']:now.isoformat() for a in selected})
  rec['seen']={i:d for i,d in rec['seen'].items() if (now-dt.datetime.fromisoformat(d)).days<30}; rec['runs']=(rec['runs']+[period])[-40:]
  if not preview: save()
 except Exception as e: errors.append(key); print(key, type(e).__name__,file=sys.stderr)
if errors: sys.exit(1)
