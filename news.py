import os,json,datetime as dt, re, html, hashlib, time, sys
from urllib.parse import urlencode,urlparse
import requests,feedparser
from zoneinfo import ZoneInfo
from pathlib import Path
TOPICS={'NFL':('🏈 NFL','NFL football'),'BASKETBALL':('🏀 Basketball','NBA OR WNBA OR college basketball'),'BASEBALL':('⚾ Baseball','MLB baseball'),'RUGBY':('🏉 Rugby','rugby union OR rugby league'),'GOLF':('⛳ Golf & Bikini Golf','PGA OR LPGA OR "bikini golf"'),'MMA':('🥋 MMA & UFC','UFC OR MMA fighting'),'BOXING':('🥊 Boxing','professional boxing fight'),'WRESTLING':('🤼 Wrestling & WWE','WWE OR AEW wrestling'),'BKFC':('👊 BKFC','BKFC bare knuckle fighting'),'FITNESS':('💪 Fitness','strength training fitness research'),'FOOD':('🥗 Healthy Foods','healthy nutrition food research'),'PETS':('🐶 Pets','pet health animal welfare'),'OUTDOORS':('🏕️ Outdoor Activities','hiking camping outdoor recreation'),'HOUSE':('🏡 Dream House','housing market mortgage home design'),'MUSIC':('🎵 Music','music album releases artists'),'POSITIVE':('❤️ Positive Thoughts & Quotes',''),'GAMING':('🎮 Gaming News','video game releases gaming news'),'COD':('🎮 Call of Duty','"Call of Duty" Warzone OR "Modern Warfare" OR "Black Ops" OR Zombies OR "Call of Duty Mobile" OR "Call of Duty League"'),'POE2':('🎮 Path of Exile 2',''),'LIVE_FIGHTS':('🥊 Live Fight Alerts','')}
QUOTES=['Progress is still progress when nobody is watching.','Make room for the things that make ordinary days better.','You can change direction without giving up on yourself.','Small promises kept to yourself can build lasting confidence.','Give yourself time to grow without comparing your timeline.','A difficult day does not erase the work you have done.','Enjoy the life you are building, not just the destination.']
STATE=Path('state.json'); now=dt.datetime.now(dt.timezone.utc); local=now.astimezone(ZoneInfo('America/New_York')); mode=os.getenv('MODE','daily'); preview=mode=='preview'; test=mode=='test'; weekly=mode=='weekly'; nfl_scores_mode=mode=='nfl_scores'; cod_events_mode=mode=='cod_events'; live_fights_mode=mode=='live_fights'
# Sunday community posts, Friday NFL and Monday NBA schedules requested Dec. 28.
# Reuse the existing daily 9:17 AM ET scheduled job; do not re-enable other modes.
nfl_schedule_mode = (os.getenv('GITHUB_EVENT_NAME') == 'schedule' and mode == 'daily'
                     and local.weekday() == 4 and local.date() >= dt.date(2027,1,1))
nba_schedule_mode = (os.getenv('GITHUB_EVENT_NAME') == 'schedule' and mode == 'daily'
                     and local.weekday() == 0 and local.date() >= dt.date(2027,1,4))
if os.getenv('GITHUB_EVENT_NAME') == 'schedule' and not ((weekly and local.date() >= dt.date(2026,12,20)) or nfl_schedule_mode or nba_schedule_mode):
 print('No post: only Sunday community announcements, Friday NFL and Monday NBA schedules are enabled.')
 raise SystemExit(0)
WEEKLY_EDITORIAL = {
 "BASKETBALL": [
  "YOUR PICKUP STARTING FIVE",
  "You’ve got first pick for a pickup game. Are you taking the best scorer or the person who makes everyone else better?",
  "THE PLAYER WHO GLUES IT TOGETHER",
  "A team with five shooters still needs somebody who remembers to set a screen. Give that player some love.",
  "Who’s your first pick for a five-on-five run?"
 ],
 "BASEBALL": [
  "BUILD YOUR BALLPARK DAY",
  "Day game or under the lights? Pick your seats, your snack, and the friend you’re taking.",
  "THE SOUND OF SUMMER",
  "Some people remember the score. Others remember hearing the crowd from the concourse before they even saw the field.",
  "What ballpark would you make a trip for?"
 ],
 "RUGBY": [
  "YOUR FIRST MATCH",
  "If you were bringing a friend to their first rugby match, what would you tell them to watch for?",
  "ONE TEAM TO FOLLOW",
  "Following one club for a few weeks makes a sport feel different. Suddenly you recognize the faces and care about the close calls.",
  "Which team would you give a new fan to root for?"
 ],
 "GOLF": [
  "NINE HOLES, NO SCORECARD",
  "A round feels different when you stop keeping score. Take in the course and see which hole you’d replay for fun.",
  "YOUR IDEAL FOURSOME",
  "Pick people you’d enjoy spending four hours with, even if none of you plays well.",
  "Who makes your dream foursome?"
 ],
 "MMA": [
  "BUILD YOUR WATCHLIST",
  "One fight can sell someone on an entire sport. Pick a matchup you’d queue up for a friend who’s never watched MMA.",
  "THE LIVE EXPERIENCE",
  "There’s a special feeling when a packed room goes quiet because nobody can predict what happens next.",
  "What fight would you replay for a first-time fan?"
 ],
 "BOXING": [
  "THE WALKOUT YOU REMEMBER",
  "The first thing you remember about a night of boxing might be the walkout, not the result. A great entrance can get the whole room paying attention.",
  "A CARD WORTH STAYING UP FOR",
  "Some matchups are worth getting everyone together for, even if it means a late night.",
  "Which boxer would get you to organize a watch party?"
 ],
 "WRESTLING": [
  "THE ENTRANCE THAT GETS YOU UP",
  "A familiar theme can turn a quiet room into a crowd in seconds. Everybody suddenly knows exactly who’s coming out.",
  "BOOK ONE DREAM MATCH",
  "Forget the era or promotion. Pick two wrestlers you’d want to see share a ring.",
  "Who gets the biggest pop in your dream card?"
 ],
 "BKFC": [
  "A CARD YOU’D WATCH WITH FRIENDS",
  "Some matchups sound intriguing on paper. Others are the ones you’d actually text the group chat about.",
  "WHAT MAKES YOU COME BACK",
  "Maybe it’s the personalities or the crowd. Whatever got you to tune in once isn’t always what keeps you watching.",
  "What would make you show up for a Lounge fight-night watch party?"
 ],
 "FITNESS": [
  "A SMALL WIN COUNTS",
  "Made it to the gym on a busy day? Took a walk instead of skipping movement altogether? Those are wins even if they don’t come with a personal record.",
  "MAKE IT EASY TO START",
  "Set your shoes by the door or put your first exercise in your notes. Pick one thing that makes it easier to get going.",
  "What makes it easier for you to show up?"
 ],
 "FOOD": [
  "THE LEFTOVER REMIX",
  "Last night’s chicken and rice can be today’s bowl. Add something crunchy or a sauce you like and it feels like a different lunch.",
  "LOW-EFFORT FAVORITE",
  "Think of the meal you’d still cook when you’re tired. A short ingredient list and easy cleanup go a long way.",
  "What’s one quick meal you’d happily eat twice?"
 ],
 "PETS": [
  "THE TOY THEY SHOULDN’T LOVE",
  "You buy something nice and they choose the cardboard box. Every pet seems to have one favorite that makes absolutely no sense.",
  "SHOW US THE EVIDENCE",
  "A blurry couch photo is fine. We want to see the toy, nap spot, or face that comes out when it’s dinner time.",
  "What’s your pet’s funniest favorite thing?"
 ],
 "OUTDOORS": [
  "YOUR SHORT WINTER ESCAPE",
  "If you’ve only got an hour, pick a place close by instead of planning the perfect hike. A quiet walk still counts.",
  "WHAT’S IN YOUR BAG?",
  "Everybody has one little thing they’re glad they brought, even on a quick outing.",
  "What’s the one thing you always bring for a chilly walk?"
 ],
 "HOUSE": [
  "THE LIGHTING UPGRADE",
  "One warm lamp can make a room feel completely different at night. Try lighting the corner you actually sit in instead of the whole room.",
  "DREAM HOUSE, ONE DETAIL",
  "Maybe it’s a window seat or a pantry you can walk into. The small daily luxuries are often more fun to plan than the square footage.",
  "What’s one feature you’d put in your dream home?"
 ],
 "MUSIC": [
  "THE VIDEO YOU NEVER SKIP",
  "Some music videos still stop you in your tracks, even when you know every shot. Drop the title and tell us what makes it stick.",
  "DEFJAM THROWBACK",
  "Let’s build a Lounge watchlist, one pick at a time. Old-school hip-hop, R&B, or a newer video with its own style all belong.",
  "What music video should open the playlist?"
 ],
 "POSITIVE": [
  "WHAT WENT BETTER THAN EXPECTED?",
  "It’s easy to remember what went wrong. Think of one thing this week that didn’t turn out as hard as you expected.",
  "MAKE ROOM FOR A GOOD MOMENT",
  "A favorite song, a hot shower, or ten quiet minutes can make a rough day a little softer. Save one of those for next week.",
  "What’s one small thing you’re looking forward to?"
 ],
 "GAMING": [
  "PICK A CO-OP NIGHT",
  "The funniest nights aren’t always the most competitive. Sometimes you just need a game where the squad can make a mess together.",
  "THE EASY INVITE",
  "One quick round is a better invitation than a four-hour commitment. Pick a game a friend can jump into without homework.",
  "What co-op game should The Lounge try together?"
 ],
 "COD": [
  "THE MAP YOU’D BRING BACK",
  "Every squad has a map it can still picture years later. Maybe it was balanced, maybe it wasn’t. You still knew where everybody would go.",
  "ONE ROUND FOR OLD TIMES",
  "Pick the mode you’d queue if the whole old squad showed up tonight. It doesn’t have to be the newest one.",
  "What classic map or mode would you bring back first?"
 ]
}
WEEKLY_OPEN_QUESTIONS = ('What part of this would you pick?', 'Where would you start?', 'What do you look for first?', 'What would you add?')
def poe2_weekly(label, day):
 title='I couldn’t verify a fresh official update this week.'
 try:
  response=requests.get('https://store.steampowered.com/feeds/news/app/2694490/?l=english',timeout=12)
  response.raise_for_status()
  releases=[]
  for entry in feedparser.parse(response.content).entries:
   published=entry.get('published_parsed')
   if not published: continue
   stamp=dt.datetime(*published[:6],tzinfo=dt.timezone.utc)
   if not now-dt.timedelta(days=7)<=stamp<=now: continue
   headline=clean(entry.get('title',''))
   if headline: releases.append((stamp,headline))
  if releases:
   headline=re.sub(r'[^\w\s.,:;!?()&/’–—+-]', '',max(releases)[1])[:180].strip()
   if headline: title=f'Latest from Grinding Gear Games: {headline}'
 except (requests.RequestException,ValueError,TypeError):
  print('POE2 official news feed unavailable',file=sys.stderr)
 questions=('What build are you playing right now?', 'Which boss gave you the most trouble this week?', 'What’s one tip you’d give a new player?', 'What loot drop made your week?')
 question=questions[(day.toordinal()//7)%len(questions)]
 return f'**{label.upper()} — THIS WEEK IN WRAECLAST**\n\n{title}\n\n💭 What change would you like to see next?\n\n**{label.upper()} — BUILD CHECK**\n\nCompare notes with another Exile. New players and veterans are welcome.\n\n💬 {question}'
def weekly_editorial(key, label, day):
 if key=='POE2': return poe2_weekly(label,day)
 first, body, second, follow, question = WEEKLY_EDITORIAL[key]
 prompt = WEEKLY_OPEN_QUESTIONS[(day.toordinal() // 7) % len(WEEKLY_OPEN_QUESTIONS)]
 return f'**{label.upper()} — {first}**\n\n{body}\n\n💭 {prompt}\n\n**{label.upper()} — {second}**\n\n{follow}\n\n💬 {question}'
state=json.loads(STATE.read_text()) if STATE.exists() else {}; hooks=json.loads(os.getenv('DISCORD_WEBHOOKS') or '{}')
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s))).strip().replace('@','＠')
def save(): STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2))
# Match existing Discord channels by their names. Unknown channels are never guessed.
CHANNEL_NAMES={
 'NFL':['football','nfl','nfl-news'],
 'BASKETBALL':['basketball','nba','nba-news'],
 'BASEBALL':['baseball','mlb'],
 'RUGBY':['rugby'],
 'GOLF':['golf','golf-and-bikini-golf','bikini-golf'],
 'MMA':['mma-wrestling-boxing','mma','ufc','mma-and-ufc'],
 'BOXING':['mma-wrestling-boxing','boxing'],
 'WRESTLING':['mma-wrestling-boxing','wrestling','wwe','wrestling-and-wwe'],
 'BKFC':['mma-wrestling-boxing','bkfc','bare-knuckle'],
 'FITNESS':['fitness','fitness-news'],
 'FOOD':['healthy-foodies','healthy-foods','healthy-food','nutrition'],
 'PETS':['pets','pet-news'],
 'OUTDOORS':['outdoor-activities','outdoors','outdoor-adventures'],
 'HOUSE':['dream-house','dream-home'],
 'MUSIC':['music','music-news'],
 'POSITIVE':['positive-thoughts-quotes','positive-thoughts-and-quotes','positive-thoughts','positive-quotes','motivation'],
 'GAMING':['gaming-news','gaming','video-games'],
 'COD':['call-of-duty','call-of-duty-news','cod','cod-news','callofduty'],
 'POE2':[],
 'LIVE_FIGHTS':['sports']
}
BOT_TOKEN=os.getenv('DISCORD_BOT_TOKEN','').strip()
GUILD_ID=os.getenv('DISCORD_GUILD_ID','').strip()
CHANNEL_OVERRIDES={'FITNESS':'1496734848059047946','FOOD':'1500250221454561351','COD':'1562191339011969035'}
CHANNEL_OVERRIDES.update(json.loads(os.getenv('DISCORD_CHANNEL_IDS') or '{}'))
CHANNEL_OVERRIDES['POE2']='1496732941726908456'
def normalize_channel(name):
 return re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
def api(method,path,**kw):
 headers={'Authorization':'Bot '+BOT_TOKEN,'User-Agent':'TheLoungeNews/1.1'}
 for attempt in range(4):
  r=requests.request(method,'https://discord.com/api/v10'+path,headers=headers,timeout=20,**kw)
  if r.status_code==429:
   time.sleep(min(30,float(r.json().get('retry_after',2)))); continue
  if not r.ok: raise RuntimeError('Discord API HTTP '+str(r.status_code)+' on '+path.split('?')[0])
  return r.json() if r.content else {}
 raise RuntimeError('Discord API rate limited')
def find_channels():
 if not BOT_TOKEN: return {}
 if not GUILD_ID.isdigit(): raise ValueError('Missing Discord guild ID')
 channels=api('GET','/guilds/'+GUILD_ID+'/channels')
 text_channels=[ch for ch in channels if ch.get('type') in (0,5)]
 index={}
 for ch in text_channels:
  index.setdefault(normalize_channel(ch['name']),[]).append(ch)
 found={}
 for key in TOPICS:
  override=str(CHANNEL_OVERRIDES.get(key,'')).strip()
  if override:
   # Resolve explicit IDs directly, including channels not returned in the guild listing.
   try:
    detail=api('GET','/channels/'+override)
    if str(detail.get('guild_id'))!=GUILD_ID:
     print('Skipping '+key+': channel belongs to a different server',file=sys.stderr)
    elif detail.get('type') not in (0,5):
     print('Skipping '+key+': ID is not a text or announcement channel',file=sys.stderr)
    else:
     found[key]=override
   except requests.RequestException:
    print('Skipping '+key+': channel lookup request failed',file=sys.stderr)
   except RuntimeError as err:
    print('Skipping '+key+': '+str(err),file=sys.stderr)
   continue
  for alias in CHANNEL_NAMES[key]:
   matches=index.get(alias,[])
   if len(matches)==1:
    found[key]=str(matches[0]['id']); break
   if len(matches)>1: print('Skipping ambiguous channel '+alias,file=sys.stderr)
  if key not in found: print('No matching channel found for '+key,file=sys.stderr)
 return found
CHANNELS=find_channels()
def send(key,msg):
 if preview: print(msg); return True
 if BOT_TOKEN:
  channel_id=CHANNELS.get(key)
  if not channel_id: return False
  result=api('POST','/channels/'+channel_id+'/messages',json={'content':msg,'allowed_mentions':{'parse':[]},'flags':4})
  if not result.get('id') or str(result.get('channel_id'))!=channel_id:
   raise RuntimeError('Discord receipt missing or destination mismatch: '+key)
  if weekly: print('WEEKLY DELIVERED: '+key,flush=True)
  return True
 url=hooks.get(key)
 if not url: return False
 p=urlparse(url)
 if p.scheme!='https' or p.hostname!='discord.com' or not re.fullmatch(r'/api/webhooks/\d+/[\w.-]+',p.path) or p.query or p.fragment: raise ValueError('Invalid webhook for '+key)
 for _ in range(4):
  try: r=requests.post(url,json={'username':'The Lounge News','content':msg,'allowed_mentions':{'parse':[]},'flags':4},timeout=20)
  except requests.RequestException: raise RuntimeError('Webhook request failed: '+key) from None
  if r.status_code==429: time.sleep(min(30,float(r.json().get('retry_after',2)))); continue
  if not r.ok: raise RuntimeError(f'Webhook failed for {key}: HTTP {r.status_code}')
  if weekly: print('WEEKLY WEBHOOK ACCEPTED: '+key,flush=True)
  return True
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
def espn_nfl_scoreboard(params):
 r=requests.get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard',
                params=params,headers={'User-Agent':'TheLoungeNews/1.2'},timeout=20)
 r.raise_for_status()
 return r.json()
def nfl_friday_schedule(test_only=False):
 # Thursday through Wednesday covers the Friday's NFL game week, including
 # Thursday night games and any flexed or rescheduled later games.
 if not BOT_TOKEN or 'NFL' not in CHANNELS:
  raise RuntimeError('NFL schedule: football channel unavailable; no post sent')
 friday=local.date()+dt.timedelta(days=(4-local.weekday())%7) if test_only else local.date()
 start=friday-dt.timedelta(days=1)
 end=start+dt.timedelta(days=6)
 key='nfl_schedule:'+start.isoformat()
 rec=state.setdefault('NFL',{'seen':{},'archive':{},'runs':[]})
 if not test_only and key in rec.get('runs',[]):
  print('NFL SCHEDULE ALREADY DELIVERED: '+key)
  return
 # ESPN rejects some multi-day date ranges across a calendar-year boundary.
 # Query each calendar day; discard duplicate game IDs before formatting.
 events=[]
 for offset in range(7):
  query_day=start+dt.timedelta(days=offset)
  board=espn_nfl_scoreboard({'dates':query_day.strftime('%Y%m%d'),'limit':100})
  if not isinstance(board.get('events'),list):
   raise ValueError('NFL schedule source unavailable or invalid for '+query_day.isoformat())
  events.extend(board['events'])
 eastern=ZoneInfo('America/New_York')
 rows=[]
 ids=set()
 for game in events:
  if game.get('season',{}).get('type') not in (1,2,3): continue
  eid=str(game.get('id') or '')
  if not eid or eid in ids: continue
  stamp=dt.datetime.fromisoformat(game['date'].replace('Z','+00:00')).astimezone(eastern)
  if not start<=stamp.date()<=end: continue
  comp=game.get('competitions',[{}])[0]
  teams=comp.get('competitors',[])
  away=next((x for x in teams if x.get('homeAway')=='away'),None)
  home=next((x for x in teams if x.get('homeAway')=='home'),None)
  if not away or not home: raise ValueError('NFL schedule team data incomplete')
  an=clean(away['team'].get('displayName') or away['team'].get('abbreviation') or '')
  hn=clean(home['team'].get('displayName') or home['team'].get('abbreviation') or '')
  if not an or not hn: raise ValueError('NFL schedule team names incomplete')
  status=game.get('status',{}).get('type',{})
  state_name=str(status.get('name','')).upper()
  detail=str(status.get('detail','')).lower()
  if 'CANCEL' in state_name: clock='Canceled'
  elif 'POSTPON' in state_name: clock='Postponed'
  elif status.get('completed'): clock=stamp.strftime('%I:%M %p').lstrip('0')+' · Final'
  elif status.get('state')=='in': clock=stamp.strftime('%I:%M %p').lstrip('0')+' · In progress'
  elif comp.get('timeValid') is False or 'TBD' in state_name or 'tbd' in detail: clock='Time TBD'
  else: clock=stamp.strftime('%I:%M %p').lstrip('0')
  rows.append((stamp, f'• {an} @ {hn} — {clock}'))
  ids.add(eid)
 if not rows:
  print('NFL SCHEDULE SKIPPED: no listed games in '+start.isoformat()+' to '+end.isoformat())
  return
 rows.sort(key=lambda row:row[0])
 lines=[f'🏈 **THE LOUNGE | NFL WEEKLY SCHEDULE**' if not test_only else '🧪 **TEST POST | THE LOUNGE NFL WEEKLY SCHEDULE**',
        f'📅 {start:%b %d} – {end:%b %d, %Y} • All times Eastern']
 prev=None
 for stamp,row in rows:
  if stamp.date()!=prev:
   lines.append(f'\n**{stamp:%A, %b %d}**')
   prev=stamp.date()
  lines.append(row)
 lines.extend(['','🗓️ Game times are subject to change. [ESPN NFL schedule](https://www.espn.com/nfl/schedule)','💬 Which matchup are you watching this week?'])
 msg='\n'.join(lines)
 if len(msg)>1950: raise ValueError('NFL schedule too long for one Discord post')
 if not send('NFL',msg): raise RuntimeError('NFL schedule not delivered')
 if not test_only:
  rec['runs']=(rec.get('runs',[])+[key])[-60:]
  save()
 print(('NFL SCHEDULE TEST DELIVERED: ' if test_only else 'NFL SCHEDULE DELIVERED: ')+key,flush=True)

def nba_weekly_schedule(test_only=False):
 # A complete Monday–Sunday calendar week, shown in Eastern Time.
 # Use the bot so Discord's receipt verifies the intended server channel.
 if not BOT_TOKEN or 'BASKETBALL' not in CHANNELS:
  raise RuntimeError('NBA schedule: basketball channel unavailable; no post sent')
 start=local.date()-dt.timedelta(days=local.weekday())
 end=start+dt.timedelta(days=6)
 key='nba_schedule:'+start.isoformat()
 rec=state.setdefault('BASKETBALL',{'seen':{},'archive':{},'runs':[]})
 if not test_only and key in rec.get('runs',[]):
  print('NBA SCHEDULE ALREADY DELIVERED: '+key,flush=True)
  return
 # One calendar date per request, including across New Year.
 events=[]
 for offset in range(7):
  query_day=start+dt.timedelta(days=offset)
  response=requests.get('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard',
       params={'dates':query_day.strftime('%Y%m%d'),'limit':100},
       headers={'User-Agent':'TheLoungeNews/1.3'},timeout=20)
  response.raise_for_status()
  board=response.json()
  if not isinstance(board,dict) or not isinstance(board.get('events'),list):
   raise ValueError('NBA schedule source unavailable or invalid for '+query_day.isoformat())
  events.extend(board['events'])
 eastern=ZoneInfo('America/New_York')
 rows={start+dt.timedelta(days=offset):[] for offset in range(7)}
 ids=set()
 for game in events:
  eid=str(game.get('id') or '')
  if not eid: raise ValueError('NBA schedule game ID missing')
  stamp=dt.datetime.fromisoformat(game['date'].replace('Z','+00:00'))
  if stamp.tzinfo is None: raise ValueError('NBA schedule timezone missing')
  stamp=stamp.astimezone(eastern)
  if not start<=stamp.date()<=end or eid in ids: continue
  comp=game.get('competitions',[{}])[0]
  teams=comp.get('competitors',[])
  away=next((x for x in teams if x.get('homeAway')=='away'),None)
  home=next((x for x in teams if x.get('homeAway')=='home'),None)
  if not away or not home: raise ValueError('NBA schedule team data incomplete')
  def team_name(team):
   return clean(team['team'].get('shortDisplayName') or team['team'].get('displayName') or team['team'].get('abbreviation') or '')
  an,hn=team_name(away),team_name(home)
  if not an or not hn: raise ValueError('NBA schedule team name missing')
  status=game.get('status',{}).get('type',{})
  if not status.get('name') and not status.get('state'):
   raise ValueError('NBA schedule game status missing')
  state_name=str(status.get('name','')).upper()
  detail=str(status.get('detail','')).lower()
  clock=stamp.strftime('%I:%M %p').lstrip('0')
  if 'CANCEL' in state_name: clock='Canceled'
  elif 'POSTPON' in state_name: clock='Postponed'
  elif status.get('completed'): clock+=' · Final'
  elif status.get('state')=='in': clock+=' · In progress'
  elif comp.get('timeValid') is False or 'TBD' in state_name or 'tbd' in detail: clock='Time TBD'
  rows[stamp.date()].append((stamp, f'{an} @ {hn}',clock))
  ids.add(eid)
 if not ids:
  print('NBA SCHEDULE SKIPPED: no listed games in '+start.isoformat()+' to '+end.isoformat(),flush=True)
  return
 # One self-contained mobile-friendly card; no split messages or partial delivery.
 fields=[]
 for day,games in rows.items():
  day_rows=[f'**{clock}** · {match}' for _,match,clock in sorted(games)]
  field='\n'.join(day_rows) if day_rows else 'No games listed.'
  if len(field)>1024: raise ValueError('NBA schedule too long for Discord day field')
  fields.append({'name':day.strftime('%A, %b %d'),'value':field,'inline':False})
 title='🏀 THE LOUNGE | NBA WEEKLY SCHEDULE'
 if test_only: title='🧪 TEST PREVIEW | THE LOUNGE NBA WEEKLY SCHEDULE'
 description=f'📅 {start:%b %d, %Y} – {end:%b %d, %Y}\n**{len(ids)} games listed • All times Eastern**'
 footer='ESPN schedule • Game times are subject to change.'
 total=len(title)+len(description)+len(footer)+sum(len(f['name'])+len(f['value']) for f in fields)
 if total>5900: raise ValueError('NBA schedule too long for Discord embed')
 embed={'title':title,'description':description,'color':0xF65A18,
        'url':'https://www.espn.com/nba/schedule','fields':fields,
        'footer':{'text':footer}}
 channel_id=CHANNELS['BASKETBALL']
 result=api('POST','/channels/'+channel_id+'/messages',json={
       'content':'🏀 Which matchup are you watching this week?',
       'allowed_mentions':{'parse':[]},'embeds':[embed]})
 if not result.get('id') or str(result.get('channel_id'))!=channel_id:
  raise RuntimeError('Discord receipt missing or basketball destination mismatch')
 if not test_only:
  rec['runs']=(rec.get('runs',[])+[key])[-60:]
  save()
 print(('NBA SCHEDULE TEST DELIVERED: ' if test_only else 'NBA SCHEDULE DELIVERED: ')+key+' | games='+str(len(ids)),flush=True)

def nfl_week_score_report():
 # Find the most recently completed regular-season or playoff matchup.
 # Do not guess results or publish an incomplete week.
 anchor=None
 for offset in range(1,9):
  day=local.date()-dt.timedelta(days=offset)
  board=espn_nfl_scoreboard({'dates':day.strftime('%Y%m%d'),'limit':100})
  for game in board.get('events',[]):
   stage=game.get('season',{}).get('type')
   wn=game.get('week',{}).get('number')
   if stage in (2,3) and wn and game.get('status',{}).get('type',{}).get('completed'):
    anchor=game
    break
  if anchor: break
 if not anchor:
  print('NFL: No completed games to recap; skipping.')
  return
 season=anchor['season']['year']
 stage=anchor['season']['type']
 week=anchor['week']['number']
 key=f'nfl_scores:{season}:{stage}:{week}'
 nfl_state=state.setdefault('NFL',{'seen':{},'archive':{},'runs':[]})
 if key in nfl_state.get('runs',[]) and not preview:
  print('NFL: Scores already posted for '+key)
  return
 board=espn_nfl_scoreboard({'dates':str(season),'seasontype':stage,'week':week,'limit':100})
 games=[g for g in board.get('events',[]) if g.get('season',{}).get('type')==stage
        and g.get('week',{}).get('number')==week]
 # Guard against partial/inaccurate data. Regular-season weeks have at least 10 games.
 if not games or (stage==2 and len(games)<10):
  print('NFL: Incomplete schedule returned; postponing recap for '+key)
  return
 if any(not g.get('status',{}).get('type',{}).get('completed') for g in games):
  print('NFL: Some games not final; postponing recap for '+key)
  return
 results=[]
 for game in sorted(games,key=lambda x:x.get('date','')):
  comp=game.get('competitions',[{}])[0].get('competitors',[])
  away=next((t for t in comp if t.get('homeAway')=='away'),None)
  home=next((t for t in comp if t.get('homeAway')=='home'),None)
  if not away or not home or away.get('score') is None or home.get('score') is None:
   print('NFL: Missing score data; postponing recap for '+key)
   return
  an=clean(away['team'].get('abbreviation') or away['team'].get('displayName','Away'))
  hn=clean(home['team'].get('abbreviation') or home['team'].get('displayName','Home'))
  results.append((game.get('date',''),f'{an} {away["score"]} — {hn} {home["score"]}'))
 stage_label='Playoffs' if stage==3 else 'Regular Season'
 header=f'🏈 **NFL {stage_label} — Week {week} | All Final Scores**'
 lines=[header,'✅ Every listed game is final.']
 lines.extend('• '+s for _,s in results)
 lines.append(f'🏟️ {len(results)} games | Scores: ESPN')
 lines.append('💬 Which result surprised you the most?')
 msg='\n'.join(lines)
 if len(msg)>1950: raise ValueError('NFL score report exceeded Discord length')
 if send('NFL',msg):
  nfl_state['runs']=(nfl_state.get('runs',[])+[key])[-60:]
  if not preview: save()
  print('NFL: Posted complete scoreboard for '+key)
def cod_event_alerts():
 if 'COD' not in CHANNELS and (BOT_TOKEN or 'COD' not in hooks):
  print('COD: Call of Duty channel not found; event check skipped.')
  return
 # Only send announcements published by official COD or CDL sources.
 query='("Call of Duty" OR "Call of Duty League") (livestream OR "live event" OR tournament OR showcase OR reveal OR "how to watch" OR broadcast) (site:callofduty.com OR site:callofdutyleague.com)'
 articles=fetch(query)
 official=('call of duty','call of duty league','activision')
 matches=[]
 for a in articles:
  if not any(name in a['source'].lower() for name in official): continue
  if not re.search(r'\b(live|livestream|stream|event|tournament|major|showcase|reveal|watch|broadcast|kickoff|championship)\b',a['title'],re.I): continue
  age=(now-dt.datetime.fromisoformat(a['date'])).total_seconds()
  if age<0 or age>72*3600: continue
  matches.append(a)
 rec=state.setdefault('COD_EVENTS',{'seen':{}})
 for a in sorted(matches,key=lambda x:x['date'])[:4]:
  if a['id'] in rec['seen']: continue
  esports='league' in (a['title']+' '+a['source']).lower() or 'cdl' in a['title'].lower()
  if esports:
   watch='https://www.twitch.tv/callofduty_esports'
   youtube='https://www.youtube.com/channel/UCbLIqv9Puhyp9_ZjVtfOy7w'
  else:
   watch='https://www.twitch.tv/callofduty'
   youtube='https://www.youtube.com/channel/UC9YydG57epLqxA9cTzZXSeQ'
  msg=('📢 **CALL OF DUTY — OFFICIAL EVENT ANNOUNCEMENT**\n'
       + '**'+a['title'][:165].replace('*','')+'**\n'
       + '📰 '+a['source'][:50]+' · [Event details]('+a['link']+')\n'
       + '📺 Official watch channels (check the announcement for the confirmed stream and start time):\n'
       + '[Twitch]('+watch+') · [YouTube]('+youtube+')\n'
       + '⏰ This is an event announcement, **not a verified live-now notification**.')
  if send('COD',msg):
   rec['seen'][a['id']]=now.isoformat()
   if not preview: save()
 rec['seen']={k:v for k,v in rec['seen'].items() if (now-dt.datetime.fromisoformat(v)).days<45}
 if not preview: save()
def live_fight_alerts():
 if 'LIVE_FIGHTS' not in CHANNELS:
  print('LIVE_FIGHTS: #sports unavailable; skipped')
  return
 record=state.setdefault('LIVE_FIGHTS',{'seen':{}})
 # Announce a card only after the provider marks it as actively in progress.
 # No schedules, previews, results, or general news in #sports.
 for league,display in (('ufc','UFC'),('pfl','PFL'),('bellator','Bellator')):
  try:
   r=requests.get('https://site.api.espn.com/apis/site/v2/sports/mma/'+league+'/scoreboard',
       params={'limit':100},timeout=20,headers={'User-Agent':'TheLoungeNews/1.2'})
   r.raise_for_status()
   data=r.json()
  except (requests.RequestException,ValueError) as exc:
   print('LIVE_FIGHTS: '+display+' feed unavailable: '+type(exc).__name__)
   continue
  for event in data.get('events',[]):
   if event.get('status',{}).get('type',{}).get('state')!='in': continue
   eid=str(event.get('id') or '')
   if not eid: continue
   key=league+':'+eid
   if key in record['seen']: continue
   name=clean(event.get('name') or event.get('shortName') or display+' Fight Night')[:150]
   links=event.get('links') or []
   source=next((x.get('href') for x in links if isinstance(x,dict) and
              str(x.get('href','')).startswith('https://www.espn.com/')),None)
   msg='🔴 **LIVE FIGHTS NOW — '+display+'**\n**'+name.replace('*','')+'**'
   if source: msg+='\n🥊 [Live event details]('+source+')'
   else: msg+='\n🥊 [ESPN MMA coverage](https://www.espn.com/mma/)'
   msg+='\n💬 Join the live fight discussion!'
   if send('LIVE_FIGHTS',msg):
    record['seen'][key]=now.isoformat()
    save()
    print('LIVE_FIGHTS: Announced '+key)
 record['seen']={k:v for k,v in record['seen'].items()
                 if (now-dt.datetime.fromisoformat(v)).days<35}
 save()
errors=[]
if mode=='nfl_schedule_test':
 # One-time test, restricted to this requested date and first workflow attempt.
 if os.getenv('GITHUB_EVENT_NAME') != 'push' or local.date() != dt.date(2026,12,28) or os.getenv('GITHUB_RUN_ATTEMPT','1') != '1':
  print('NFL SCHEDULE TEST SKIPPED: not the authorized one-time run')
  sys.exit(0)
 try: nfl_friday_schedule(test_only=True)
 except Exception as e:
  print(f'NFL SCHEDULE TEST FAILED: {type(e).__name__}: {e}',file=sys.stderr)
  sys.exit(1)
 sys.exit(0)
if mode=='nba_schedule_test':
 # One authorized preview on Dec. 28, separate from recurring state.
 if os.getenv('GITHUB_EVENT_NAME') != 'push' or local.date() != dt.date(2026,12,28) or os.getenv('GITHUB_RUN_ATTEMPT','1') != '1':
  print('NBA SCHEDULE TEST SKIPPED: not the authorized one-time run')
  sys.exit(0)
 try: nba_weekly_schedule(test_only=True)
 except Exception as e:
  print(f'NBA SCHEDULE TEST FAILED: {type(e).__name__}: {e}',file=sys.stderr)
  sys.exit(1)
 sys.exit(0)
if nba_schedule_mode:
 try: nba_weekly_schedule()
 except Exception as e:
  print(f'NBA SCHEDULE FAILED: {type(e).__name__}: {e}',file=sys.stderr)
  sys.exit(1)
 sys.exit(0)
if nfl_schedule_mode:
 try: nfl_friday_schedule()
 except Exception as e:
  print(f'NFL SCHEDULE FAILED: {type(e).__name__}: {e}',file=sys.stderr)
  sys.exit(1)
 sys.exit(0)
if live_fights_mode:
 try: live_fight_alerts()
 except Exception as e:
  errors.append('LIVE_FIGHTS')
  print(f'LIVE_FIGHTS: {type(e).__name__}: {e}',file=sys.stderr)
if cod_events_mode:
 try: cod_event_alerts()
 except Exception as e:
  errors.append('COD_EVENTS')
  print(f'COD event monitor: {type(e).__name__}: {e}',file=sys.stderr)
if nfl_scores_mode:
 try: nfl_week_score_report()
 except Exception as e:
  errors.append('NFL')
  print(f'NFL scores: {type(e).__name__}: {e}',file=sys.stderr)
weekly_destinations = set()
if not nfl_scores_mode and not cod_events_mode and not live_fights_mode:
 for key,(label,query) in TOPICS.items():

  if key=='LIVE_FIGHTS': continue
  if key=='POE2' and not weekly: continue
  if key=='POE2' and not BOT_TOKEN: continue
  if weekly and key=='NFL': continue
  if not preview and key not in CHANNELS and (BOT_TOKEN or key not in hooks): continue
  try:
   if test: send(key,'🤖 **The Lounge News** — connection successful! '+label); continue
   rec=state.setdefault(key,{'seen':{},'archive':{},'runs':[]}); period=('weekly:'+str(local.date()-dt.timedelta(days=local.weekday()))) if weekly else 'daily:'+str(local.date())
   if weekly:
    destination=CHANNELS.get(key) if BOT_TOKEN else hooks.get(key)
    if destination and destination in weekly_destinations: continue
   if period in rec['runs'] and not preview:
    if weekly and destination: weekly_destinations.add(destination)
    continue
   if weekly:
    msg=weekly_editorial(key,label,local.date())
   elif key=='POSITIVE':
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
   if not send(key,msg): continue
   if weekly and destination: weekly_destinations.add(destination)
   if key!='POSITIVE' and not weekly: rec['seen'].update({a['id']:now.isoformat() for a in selected})
   rec['seen']={i:d for i,d in rec['seen'].items() if (now-dt.datetime.fromisoformat(d)).days<30}; rec['runs']=(rec['runs']+[period])[-40:]
   if not preview: save()
  except Exception as e:
   errors.append(key)
   print(f'{key}: {type(e).__name__}: {e}',file=sys.stderr)
if errors: sys.exit(1)

