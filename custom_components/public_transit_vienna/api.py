"""Client for the unofficial ÖBB Scotty web interface."""
import re
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import aiohttp

VIENNA = ZoneInfo('Europe/Vienna')
URL = 'https://fahrplan.oebb.at/gate'

class TransitError(Exception):
    pass

def line_name(value):
    return re.sub(r'^(?:bus|tram|linie)\s+', '', str(value or '').strip(), flags=re.I).upper()

def parse_time(day, clock):
    try:
        day = datetime.strptime(day, '%Y%m%d').replace(tzinfo=VIENNA)
        clock = str(clock)
        if len(clock) not in (6, 8) or not clock.isdigit():
            return None
        offset = int(clock[:-6] or 0)
        h, m, s = int(clock[-6:-4]), int(clock[-4:-2]), int(clock[-2:])
        if m > 59 or s > 59:
            return None
        return day + timedelta(days=offset, hours=h, minutes=m, seconds=s)
    except (ValueError, TypeError):
        return None

def parse_board(result):
    if not isinstance(result.get('jnyL'), list):
        raise TransitError('Missing departure list')
    products = result.get('common', {}).get('prodL', [])
    rows = []
    for j in result['jnyL']:
        try:
            index = j['prodX']
            if not isinstance(index, int) or not 0 <= index < len(products):
                continue
            product = products[index]
            stop = j['stbStop']
            scheduled = parse_time(j['date'], stop.get('dTimeS') or stop.get('sTimeS'))
            actual = parse_time(j['date'], stop.get('dTimeR') or stop.get('sTimeR'))
            best = actual or scheduled
            line = line_name(product.get('line') or product.get('nameS') or product.get('name'))
            if not best or not line:
                continue
            rows.append({'line':line,'direction':str(j.get('dirTxt') or ''),'time':best.isoformat(), 'scheduled_time':scheduled.isoformat() if scheduled else None,'realtime':actual is not None,'cancelled':bool(j.get('isCncl') or stop.get('dCncl')),'delay':round((actual.astimezone(timezone.utc)-scheduled.astimezone(timezone.utc)).total_seconds()/60) if actual and scheduled else None})
        except (KeyError, TypeError, AttributeError):
            continue
    if result['jnyL'] and not rows:
        raise TransitError('Could not decode departure records')
    return sorted(rows, key=lambda x:datetime.fromisoformat(x['time']).timestamp())

def filter_rows(rows, lines='', direction='', now=None):
    now = now or datetime.now(timezone.utc)
    wanted = {line_name(x) for x in lines.split(',') if x.strip()}
    return [r for r in rows if (not wanted or r['line'] in wanted) and (not direction or direction.casefold() in r['direction'].casefold()) and datetime.fromisoformat(r['time']) >= now-timedelta(seconds=60)]

class Client:
    def __init__(self, session): self.session = session
    async def request(self, method, request):
        body = {'id':uuid.uuid4().hex[:16],'ver':'1.88','lang':'deu','auth':{'type':'AID','aid':'5vHavmuWPWIfetEe'},'client':{'id':'OEBB','type':'WEB','name':'webapp','l':'vs_webapp','v':21804},'formatted':False,'ext':'OEBB.14','svcReqL':[{'meth':method,'req':request,'id':'1|11|'}]}
        try:
            async with self.session.post(URL,json=body,headers={'Accept':'application/json','User-Agent':'AustriaTransit/1.0','x-correlation-id':str(uuid.uuid4())},timeout=aiohttp.ClientTimeout(total=20),allow_redirects=False) as response:
                response.raise_for_status()
                data=await response.json(content_type=None)
            result=data['svcResL'][0]
            if result.get('err','OK')!='OK' or data.get('err','OK')!='OK':
                raise TransitError('Scotty returned an API error')
            return result['res']
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise TransitError('Scotty request failed') from exc
    async def search(self, query):
        r=await self.request('LocMatch',{'input':{'field':'S','loc':{'type':'S','dist':1000,'name':query},'maxLoc':20}})
        locs=r.get('match',{}).get('locL',r.get('locL',[]))
        return [{k:x[k] for k in ('extId','name','lid','eteId') if x.get(k)} for x in locs if x.get('extId') and x.get('name') and x.get('type','S')=='S']
    async def departures(self, station):
        r=await self.request('StationBoard',{'jnyFltrL':[{'type':'PROD','mode':'INC','value':7167}],'pslMode':'IMP','stbLoc':station,'type':'DEP','sort':'PT','maxJny':100})
        return parse_board(r)
