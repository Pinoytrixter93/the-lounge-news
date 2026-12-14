import os,json,datetime as dt, re, html, hashlib, time, sys
from urllib.parse import urlencode,urlparse
import requests,feedparser
from zoneinfo import ZoneInfo
from pathlib import Path
TOPICS={'NFL':('🏈 NFL','NFL football'),'BASKETBALL':('🏀 Basketball','NBA OR WNBA OR college basketball'),'BASEBALL':('⚾ Baseball','MLB baseball'),'RUGBY':('🏉 Rugby','rugby union OR rugby league'),'GOLF':('⛳ Golf & Bikini Golf','PGA OR LPGA OR "bikini golf"'),'MMA':('🥋 MMA & UFC','UFC OR MMA fighting'),'BOXING':('🥊 Boxing','professional boxing fight'),'WRESTLING':('🤼 Wrestling & WWE','WWE OR AEW wrestling'),'BKFC':('👊 BKFC','BKFC bare knuckle fighting'),'FITNESS':('💪 Fitness','strength training fitness research'),'FOOD':('🥗 Healthy Foods','healthy nutrition food research'),'PETS':('🐶 Pets','pet health animal welfare'),'OUTDOORS':('🏕️ Outdoor Activities','hiking camping outdoor recreation'),'HOUSE':('🏡 Dream House','housing market mortgage home design'),'MUSIC':('🎵 Music','music album releases artists'),'POSITIVE':('❤️ Positive Thoughts & Quotes',''),'GAMING':('🎮 Gaming News','video game releases gaming news'),'COD':('🎮 Call of Duty','"Call of Duty" Warzone OR "Modern Warfare" OR "Black Ops" OR Zombies OR "Call of Duty Mobile" OR "Call of Duty League"'),'LIVE_FIGHTS':('🥊 Live Fight Alerts','')}
QUOTES=['Progress is still progress when nobody is watching.','Make room for the things that make ordinary days better.','You can change direction without giving up on yourself.','Small promises kept to yourself can build lasting confidence.','Give yourself time to grow without comparing your timeline.','A difficult day does not erase the work you have done.','Enjoy the life you are building, not just the destination.']
STATE=Path('state.json'); now=dt.datetime.now(dt.timezone.utc); local=now.astimezone(ZoneInfo('America/New_York')); mode=os.getenv('MODE','daily'); preview=mode=='preview'; test=mode=='test'; weekly=mode=='weekly'; nfl_scores_mode=mode=='nfl_scores'; cod_events_mode=mode=='cod_events'; live_fights_mode=mode=='live_fights'
# Re-enable only weekly community posts. Other automatic modes were failing
# before this change, and are intentionally not resumed here.
if os.getenv('GITHUB_EVENT_NAME') != 'workflow_dispatch' or not weekly or local.date() != dt.date(2026,12,13):
 raise SystemExit('This branch only sends the requested Dec. 13 Eastern weekly replacement batch.')
REPOST_KEYS = set('BASKETBALL BASEBALL RUGBY GOLF MMA BOXING WRESTLING BKFC FITNESS FOOD PETS OUTDOORS HOUSE MUSIC POSITIVE COD'.split())
WEEKLY_EDITORIAL = {
 "BASKETBALL": [
  "THE LITTLE PLAYS THAT WIN GAMES",
  "A late three gets replayed all night. A clean box-out, an extra pass, or someone hustling back on defense usually doesn’t. Watch one possession without following the ball and see what you notice.",
  "THE PLAYER YOU TRUST",
  "Every fan has a player they want holding the ball when a game gets tight. Sometimes it’s the star. Sometimes it’s the role player who makes the right read every time.",
  "Who would you trust with the last possession, and why?"
 ],
 "BASEBALL": [
  "THE AT-BAT YOU REMEMBER",
  "A long at-bat can turn into its own little game. The hitter fouls off a tough pitch, the crowd starts leaning forward, and suddenly everyone wants to see what comes next.",
  "THE PART BETWEEN THE BIG HITS",
  "Next time you watch, pick one batter and follow how they work the count. Watching the choices pitch by pitch makes even a quiet inning more interesting.",
  "Would you rather see a walk-off homer or a pitcher finish a no-hitter?"
 ],
 "RUGBY": [
  "THE WORK BEFORE THE TRY",
  "The player who crosses the line gets the picture, but watch the support runs and quick decisions that made the space. A move looks obvious in the replay because several people did their jobs at once.",
  "A SMALL THING TO WATCH",
  "Pick one phase next match and follow the player arriving just behind the ball carrier. You can learn a lot about the shape of the attack before the pass is thrown.",
  "What hooked you on rugby: a team, a player, or a match?"
 ],
 "GOLF": [
  "ONE SHOT WORTH REMEMBERING",
  "You can have a rough round and still walk off thinking about the one shot that felt exactly right. Sometimes it’s a solid drive. Sometimes it’s just getting out of trouble without making it worse.",
  "PLAY THE SHOT YOU HAVE",
  "Before swinging, pick a spot you’d be happy to play from next. That small decision can make an awkward lie feel a lot less dramatic.",
  "What feels better to you: a clean drive or sinking a long putt?"
 ],
 "MMA": [
  "WHAT HAPPENS BEFORE THE FINISH",
  "A finish can make a fight look simple in hindsight. Watch the feints, the changes in distance, and the moments when someone starts reacting early. That’s often where the story is.",
  "A DIFFERENT WAY TO WATCH",
  "Pick one round and watch how the fighters reset after an exchange. The next decision is sometimes more interesting than the exchange itself.",
  "What makes a fight memorable for you: the finish or the back-and-forth?"
 ],
 "BOXING": [
  "THE PUNCH THAT SETS THE PACE",
  "It’s easy to wait for the clean power shot. Try watching the jab for a round instead. Sometimes it’s there to score, sometimes to buy space, and sometimes just to see how the other boxer reacts.",
  "WATCH THE FEET",
  "Notice who can step away and still be ready to throw. That little reset tells you a lot about who’s comfortable at that distance.",
  "Which boxer made you appreciate the finer points of the sport?"
 ],
 "WRESTLING": [
  "THE CROWD TELLS YOU SOMETHING",
  "A match can look straightforward on paper and still have the whole room standing by the end. Listen for the moment when the crowd stops waiting for the next move and starts caring who wins.",
  "A FEUD YOU CAN EXPLAIN IN ONE SENTENCE",
  "The best stories give you someone to pull for and a reason to keep showing up. You don’t need a complicated backstory if the audience understands what each person wants.",
  "What rivalry would you show someone who’s never watched wrestling?"
 ],
 "BKFC": [
  "THE MOMENT A ROUND TURNS",
  "Sometimes the biggest change in a round is quiet: one fighter stops chasing, settles down, and starts making better choices about distance. Watch for that shift when you catch a replay.",
  "PACE VS. PRESSURE",
  "Instead of just counting exchanges, notice who decides when they happen. There’s a difference between moving forward and making the other fighter uncomfortable.",
  "Do you enjoy a patient matchup or a fast-paced one more?"
 ],
 "FITNESS": [
  "THE WORKOUT YOU CAN REPEAT",
  "A big session feels good, but an ordinary workout you can fit in on a busy week is worth keeping. Pick one movement you enjoy and give yourself a simple reason to come back to it.",
  "MAKE NEXT WEEK EASIER",
  "Write down what you did and how it felt. Next time you won’t have to guess where to start, and a small improvement is easier to spot.",
  "What’s one small gym win you’re proud of this week?"
 ],
 "FOOD": [
  "THE MEAL YOU ACTUALLY WANT TO MAKE",
  "The useful meal ideas are the ones that sound good when you’re tired. Start with a dish you already love, then find one easy add-on you’ll actually eat: a side of fruit, vegetables you like, or leftovers you can heat up.",
  "MAKE A LITTLE EXTRA",
  "If you’re already chopping or cooking, make enough for one more lunch. That second portion is a lot easier to grab when the work is already done.",
  "What’s your go-to meal when you want something good without a whole project?"
 ],
 "PETS": [
  "THE HABIT THAT MAKES YOU LAUGH",
  "Maybe your pet patrols the hallway at the same time every night or waits until you sit down to ask for attention. The tiny habits are usually the ones you miss when you’re away.",
  "THE LITTLE DETAILS",
  "Take a picture of something ordinary this week: a favorite nap spot, a toy they won’t give up, or the face they make when they hear dinner coming.",
  "What’s the most oddly specific thing your pet does every day?"
 ],
 "OUTDOORS": [
  "A LITTLE TIME OUTSIDE",
  "You don’t need a full day free to get outdoors. A familiar trail, a short walk somewhere green, or coffee on a bench can be enough to change how the rest of your day feels.",
  "GO SOMEWHERE YOU CAN TAKE YOUR TIME",
  "Pick a spot you can reach without a big plan. Leave yourself enough time to stop when you find a good view instead of trying to beat the clock.",
  "Where’s your favorite place to go when you need some fresh air?"
 ],
 "HOUSE": [
  "THE ROOM YOU’D USE EVERY DAY",
  "Picture coming home and heading straight for your favorite spot. Maybe it’s the kitchen when everyone’s around, or a chair by the window when you finally get five minutes to yourself. Start there when you imagine what you’d want in a home.",
  "MAKE ONE CORNER FEEL LIKE YOURS",
  "You don’t have to redo the whole room to enjoy it more. Move the lamp where you actually read, hang something you like looking at, or clear the spot where you want to put your coffee in the morning.",
  "What’s one detail you’d build your dream house around?"
 ],
 "MUSIC": [
  "THE SONG THAT TAKES YOU BACK",
  "Some songs put you right back in a car, at a party, or in somebody’s kitchen. You might not have played the whole album in years, but the opening seconds still bring the room back.",
  "GIVE SOMEBODY A FIRST LISTEN",
  "Pick a song you love and say what to listen for: the bass line, a lyric, or the moment the beat changes. A little context makes a recommendation feel personal.",
  "What song takes you back somewhere specific?"
 ],
 "POSITIVE": [
  "THE WIN THAT DIDN’T GET ANNOUNCED",
  "Not every good thing has an audience. Maybe you made the call you were putting off, cleaned up a corner you’d been ignoring, or gave yourself a proper break. It counts even if nobody saw it.",
  "TAKE ONE THING INTO NEXT WEEK",
  "Think about what made a hard day a little easier. If it helped once, you can make room for it again instead of waiting for everything to settle down.",
  "What’s one thing you’re glad you did this week?"
 ],
 "GAMING": [
  "THE GAME YOU KEEP COMING BACK TO",
  "Some games are worth opening just to spend time in the world. You know the route, you remember the soundtrack, and you don’t need a new quest to have a good night.",
  "MAKE ROOM FOR A NEW PLAYER",
  "If someone wants to join a game you know well, let them take the lead for a bit. Leave room for a wrong turn or a ridiculous plan. That’s often the part everybody remembers.",
  "What game would you happily start over with a friend?"
 ],
 "COD": [
  "THE MATCH YOU STILL TALK ABOUT",
  "The games that stick aren’t always the ones on top of the scoreboard. Sometimes it’s a ridiculous comeback, a friend laughing through comms, or a plan that had no business working.",
  "A DIFFERENT KIND OF SESSION",
  "Pick one thing to try next time: a loadout you usually ignore, a quieter landing spot, or a few rounds with a teammate who plays differently than you.",
  "What’s your favorite Call of Duty moment with your squad?"
 ]
}
WEEKLY_OPEN_QUESTIONS = ('What part of this would you pick?', 'Where would you start?', 'What do you look for first?', 'What would you add?')
def weekly_editorial(key, label, day):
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
 'LIVE_FIGHTS':['sports']
}
BOT_TOKEN=os.getenv('DISCORD_BOT_TOKEN','').strip()
if not BOT_TOKEN:
 raise SystemExit('Bot access is required to verify destinations and avoid duplicate reposts.')
GUILD_ID=os.getenv('DISCORD_GUILD_ID','').strip()
CHANNEL_OVERRIDES={'FITNESS':'1496734848059047946','FOOD':'1500250221454561351','COD':'1562191339011969035'}
CHANNEL_OVERRIDES.update(json.loads(os.getenv('DISCORD_CHANNEL_IDS') or '{}'))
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
  first_line=msg.splitlines()[0]
  recent=api('GET','/channels/'+channel_id+'/messages',params={'limit':50})
  if any(m.get('author',{}).get('bot') and m.get('content','').splitlines()[:1]==[first_line] and m.get('timestamp','').startswith(('2026-12-13','2026-12-14')) for m in recent):
   print('WEEKLY REPOST ALREADY PRESENT: '+key,flush=True)
   return True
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

  if key not in REPOST_KEYS: continue
  if not preview and key not in CHANNELS and (BOT_TOKEN or key not in hooks): continue
  try:
   if test: send(key,'🤖 **The Lounge News** — connection successful! '+label); continue
   rec=state.setdefault(key,{'seen':{},'archive':{},'runs':[]}); period=('weekly:'+str(local.date()-dt.timedelta(days=local.weekday()))) if weekly else 'daily:'+str(local.date())
   if weekly:
    destination=CHANNELS.get(key) if BOT_TOKEN else hooks.get(key)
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
