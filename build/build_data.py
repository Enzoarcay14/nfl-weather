#!/usr/bin/env python3
"""Pull NFL schedule (ESPN) + game-window weather (Open-Meteo) and write data.json."""
import json, sys, os, hashlib, urllib.request, urllib.parse, datetime as dt, time

YEAR = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
OUT = sys.argv[1] if len(sys.argv) > 1 else 'data.json'
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard'

# venue id -> (lat, lon, roof)  roof: open | dome | retractable | canopy
VENUES = {
 '11930':(48.2188,11.6247,'open'),'11931':(-22.9122,-43.2302,'open'),'11938':(42.7738,-78.7870,'open'),
 '1353':(40.4531,-3.6883,'retractable'),'1781':(48.9245,2.3602,'open'),'2455':(51.5560,-0.2796,'open'),
 '3493':(29.9511,-90.0812,'dome'),'3622':(39.0489,-94.4839,'open'),'3628':(35.2258,-80.8528,'open'),
 '3673':(47.5952,-122.3316,'open'),'3679':(41.5061,-81.6995,'open'),'3687':(32.7473,-97.0945,'retractable'),
 '3712':(30.3239,-81.6373,'open'),'3719':(38.9078,-76.8645,'open'),'3727':(42.3400,-83.0456,'dome'),
 '3738':(42.0909,-71.2643,'open'),'3752':(40.4468,-80.0158,'open'),'3798':(44.5013,-88.0622,'open'),
 '3806':(39.9008,-75.1675,'open'),'3810':(36.1665,-86.7713,'open'),'3812':(39.7601,-86.1639,'retractable'),
 '3814':(39.2780,-76.6227,'open'),'3839':(40.8135,-74.0745,'open'),'3874':(39.0955,-84.5160,'open'),
 '3886':(27.9759,-82.5033,'open'),'3891':(29.6847,-95.4107,'retractable'),'3933':(41.8623,-87.6167,'open'),
 '3937':(39.7439,-105.0201,'open'),'3948':(25.9580,-80.2389,'open'),'3970':(33.5276,-112.2626,'retractable'),
 '4738':(37.4030,-121.9700,'open'),'5239':(44.9737,-93.2577,'dome'),'5348':(33.7554,-84.4008,'retractable'),
 '5534':(51.6043,-0.0664,'open'),'6501':(36.0909,-115.1833,'dome'),'7065':(33.9535,-118.3392,'canopy'),
 '8219':(19.3029,-99.1505,'open'),'9119':(-37.8200,144.9834,'open'),
}

def get(url, tries=6):
    for i in range(tries):
        try:
            if 'open-meteo' in url: time.sleep(1.5)
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'nfl-weather-page'}), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if '429' in str(e) and 'open-meteo' in url: raise
            if i == tries-1: raise
            time.sleep(3*(i+1))

def geocode(city, country):
    q = urllib.parse.urlencode({'name': city, 'count': 5})
    res = get('https://geocoding-api.open-meteo.com/v1/search?' + q).get('results') or []
    for r in res:
        if not country or country.lower() in (r.get('country','').lower(), 'usa' if r.get('country_code')=='US' else ''):
            return r['latitude'], r['longitude']
    return (res[0]['latitude'], res[0]['longitude']) if res else None

now = dt.datetime.now(dt.timezone.utc)
today = now.date()
cur = get(ESPN)
cur_type, cur_week = cur['season']['type'], (cur.get('week') or {}).get('number')
cal = cur['leagues'][0]['calendar']

weeks, games, venues = [], [], {}
for st in cal:
    stype = int(st['value'])
    if stype not in (2, 3): continue
    for ent in st.get('entries', []):
        wk = int(ent['value'])
        d = get(f'{ESPN}?dates={YEAR}&seasontype={stype}&week={wk}')
        key = f'{"w" if stype==2 else "p"}{wk}'
        weeks.append({'key': key, 'label': ent['label'], 'start': ent['startDate'], 'end': ent['endDate'],
                      'current': stype == cur_type and wk == cur_week})
        for e in d.get('events', []):
            c = e['competitions'][0]
            v = c.get('venue') or {}
            a = v.get('address') or {}
            teams = {}
            for t in c.get('competitors', []):
                tm = t.get('team', {})
                teams[t.get('homeAway')] = {'abbr': tm.get('abbreviation','TBD'), 'name': tm.get('displayName','TBD'),
                    'short': tm.get('shortDisplayName') or tm.get('name') or 'TBD', 'color': tm.get('color') or '666666',
                    'score': t.get('score'), 'winner': t.get('winner'),
                    'record': next((r['summary'] for r in t.get('records', []) if r.get('type')=='total'), None)}
            stt = (e.get('status') or {}).get('type', {})
            bc = [n for b in c.get('broadcasts', []) for n in b.get('names', [])]
            vid = v.get('id')
            if vid and vid not in venues:
                if vid in VENUES:
                    lat, lon, roof = VENUES[vid]
                else:
                    g = geocode(a.get('city',''), a.get('country',''))
                    lat, lon = g if g else (None, None)
                    roof = 'retractable' if v.get('indoor') else 'open'
                venues[vid] = {'name': v.get('fullName'), 'city': ', '.join(x for x in [a.get('city'), a.get('state') or a.get('country')] if x),
                               'lat': lat, 'lon': lon, 'roof': roof}
            games.append({'id': e['id'], 'week': key, 'date': e['date'], 'tbd': not c.get('timeValid', True),
                          'state': stt.get('state'), 'detail': stt.get('shortDetail'), 'venue': vid,
                          'neutral': c.get('neutralSite'), 'note': next((n.get('headline') for n in c.get('notes', [])), None),
                          'tv': bc[:2], 'home': teams.get('home'), 'away': teams.get('away')})

# ---- weather ----
HV = 'temperature_2m,apparent_temperature,precipitation,snowfall,weather_code,wind_speed_10m,wind_gusts_10m,relative_humidity_2m'
UNITS = '&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=GMT'
arch_end = today - dt.timedelta(days=6)
fc_start, fc_end = today - dt.timedelta(days=7), today + dt.timedelta(days=15)

def kick(g): return dt.datetime.fromisoformat(g['date'].replace('Z', '+00:00'))

hourly = {}  # (venue, 'YYYY-MM-DDTHH:00') -> dict
CACHE = os.environ.get('NFLWX_CACHE', os.path.join(os.path.dirname(os.path.abspath(OUT)), 'wxcache'))
os.makedirs(CACHE, exist_ok=True)
OM_DOWN = False
def load(vid, url, src):
    global OM_DOWN
    f = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + '.json')
    if src == 'observed' and os.path.exists(f):
        h = json.load(open(f))
    else:
        if OM_DOWN: return
        try: h = get(url).get('hourly') or {}
        except Exception as ex:
            if '429' in str(ex): OM_DOWN = True
            print('weather failed', vid, src, ex, file=sys.stderr); return
        if src == 'observed': json.dump(h, open(f, 'w'))
    for i, t in enumerate(h.get('time', [])):
        hourly[(vid, t)] = {k: h[k][i] for k in h if k != 'time'} | {'src': src}

by_venue = {}
for g in games:
    if g['venue'] and venues[g['venue']]['lat'] is not None: by_venue.setdefault(g['venue'], []).append(g)
for vid, gs in by_venue.items():
    v = venues[vid]; base = f"latitude={v['lat']}&longitude={v['lon']}"
    days = [kick(g).date() for g in gs]
    old = [d for d in days if d <= arch_end]
    if old:
        load(vid, f"https://archive-api.open-meteo.com/v1/archive?{base}&start_date={min(old)}&end_date={max(old)+dt.timedelta(days=1)}&hourly={HV}{UNITS}", 'observed')
    near = [d for d in days if fc_start <= d <= fc_end]
    if near:
        s, e = max(min(near) - dt.timedelta(days=0), fc_start), min(max(near) + dt.timedelta(days=1), fc_end)
        load(vid, f"https://api.open-meteo.com/v1/forecast?{base}&start_date={s}&end_date={e}&hourly={HV},precipitation_probability{UNITS}", 'forecast')

# ---- NWS fallback for upcoming US games Open-Meteo could not cover ----
import re
def nws_get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'nfl-weather-page (personal project)', 'Accept': 'application/geo+json'})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
        except Exception:
            if i == 3: raise
            time.sleep(3*(i+1))
def dur_hours(p):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?', p); return int(m.group(1) or 0)*24 + int(m.group(2) or 0) or 1
def expand(series, per_hour_total=False):
    out = {}
    for v in (series or {}).get('values', []):
        st, du = v['validTime'].split('/'); n = dur_hours(du)
        t0 = dt.datetime.fromisoformat(st).astimezone(dt.timezone.utc)
        for i in range(n):
            val = v['value']
            if per_hour_total and val is not None: val = val / n
            out[(t0 + dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00')] = val
    return out
WXC = [('thunder', 95), ('freezing', 66), ('snow', 73), ('sleet', 73), ('rain_showers', 81), ('drizzle', 53), ('rain', 63), ('fog', 45)]
def nws_load(vid):
    v = venues[vid]
    pt = nws_get(f"https://api.weather.gov/points/{v['lat']:.4f},{v['lon']:.4f}")['properties']
    gd = nws_get(pt['forecastGridData'])['properties']
    c2f = lambda x: None if x is None else x * 9 / 5 + 32
    k2m = lambda x: None if x is None else x / 1.609344
    T, A, W, G = expand(gd.get('temperature')), expand(gd.get('apparentTemperature')), expand(gd.get('windSpeed')), expand(gd.get('windGust'))
    P, Q, S = expand(gd.get('probabilityOfPrecipitation')), expand(gd.get('quantitativePrecipitation'), True), expand(gd.get('snowfallAmount'), True)
    H, SK = expand(gd.get('relativeHumidity')), expand(gd.get('skyCover'))
    WX = {}
    for val in (gd.get('weather') or {}).get('values', []):
        st, du = val['validTime'].split('/'); t0 = dt.datetime.fromisoformat(st).astimezone(dt.timezone.utc)
        kinds = ' '.join((w or {}).get('weather') or '' for w in val['value'] or [])
        for i in range(dur_hours(du)): WX[(t0 + dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00')] = kinds
    for t in T:
        code = next((c for key, c in WXC if key in WX.get(t, '')), None)
        if code is None or (P.get(t) or 0) < 30:
            sk = SK.get(t) or 0; code = 3 if sk >= 88 else 2 if sk >= 50 else 1 if sk >= 20 else 0
        hourly[(vid, t)] = {'temperature_2m': c2f(T[t]), 'apparent_temperature': c2f(A.get(t)), 'wind_speed_10m': k2m(W.get(t)),
            'wind_gusts_10m': k2m(G.get(t)), 'precipitation_probability': P.get(t), 'precipitation': (Q.get(t) or 0) / 25.4,
            'snowfall': (S.get(t) or 0) / 25.4, 'relative_humidity_2m': H.get(t), 'weather_code': code, 'src': 'forecast'}
need = set()
for g in games:
    k = kick(g)
    if g['venue'] and venues[g['venue']]['lat'] is not None and now - dt.timedelta(hours=4) < k < now + dt.timedelta(days=7) \
       and (g['venue'], k.strftime('%Y-%m-%dT%H:00')) not in hourly and 'USA' in (venues[g['venue']]['city'] + ' USA' if len(venues[g['venue']]['city'].split(', ')[-1]) == 2 else ''):
        need.add(g['venue'])
for vid in sorted(need):
    try: nws_load(vid)
    except Exception as ex: print('nws failed', vid, ex, file=sys.stderr)
print('nws venues', len(need), 'open-meteo down' if OM_DOWN else '', file=sys.stderr)

for g in games:
    k = kick(g); g['wx'] = None
    if not g['venue'] or g['tbd'] and g['state'] == 'pre' and k.date() > fc_end: continue
    end = k + dt.timedelta(hours=3, minutes=15)
    rows = []
    t = k.replace(minute=0)
    while t <= end:
        r = hourly.get((g['venue'], t.strftime('%Y-%m-%dT%H:00')))
        if r: rows.append(r)
        t += dt.timedelta(hours=1)
    if not rows: continue
    def col(n): return [r[n] for r in rows if r.get(n) is not None]
    first = rows[0]
    observed = k < now - dt.timedelta(hours=1) and first['src'] == 'observed' or (k + dt.timedelta(hours=4) < now)
    g['wx'] = {
        'kind': 'observed' if observed else 'forecast',
        'temp': first.get('temperature_2m'), 'feels': first.get('apparent_temperature'),
        'tmin': min(col('temperature_2m'), default=None), 'tmax': max(col('temperature_2m'), default=None),
        'wind': max(col('wind_speed_10m'), default=None), 'gust': max(col('wind_gusts_10m'), default=None),
        'precip': round(sum(col('precipitation')), 2), 'snow': round(sum(col('snowfall')), 2),
        'pop': max(col('precipitation_probability'), default=None),
        'code': max(col('weather_code'), default=None), 'hum': first.get('relative_humidity_2m'),
    }

# ---- injury reports (offense) for upcoming games ----
OFF = {'QB','RB','FB','WR','TE','OT','G','C','OL','T'}
RANK = {'Out':0,'Injured Reserve':1,'Physically Unable to Perform':1,'Suspension':2,'Doubtful':3,'Questionable':4,'Day-To-Day':5}
for g in games:
    k = kick(g)
    if g['state'] == 'post' or k > now + dt.timedelta(days=14) or not g['home'] or g['home']['abbr'] == 'TBD': continue
    try: sm = get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={g['id']}")
    except Exception as ex:
        print('injuries failed', g['id'], ex, file=sys.stderr); continue
    out = []
    for t in sm.get('injuries', []):
        ab = (t.get('team') or {}).get('abbreviation')
        for i in t.get('injuries', []):
            a = i.get('athlete') or {}; pos = (a.get('position') or {}).get('abbreviation')
            if pos not in OFF: continue
            det = i.get('details') or {}
            out.append({'team': ab, 'name': a.get('displayName'), 'pos': pos, 'status': i.get('status'),
                        'inj': det.get('type') if det.get('type') not in (None, 'Not Specified') else None})
    out.sort(key=lambda x: (x['team'] != g['away']['abbr'], RANK.get(x['status'], 6), x['name'] or ''))
    g['inj'] = out

# ---- fantasy D/ST scoring from box scores of finished games (ESPN standard scoring) ----
def pa_pts(pa):
    return 5 if pa == 0 else 4 if pa <= 6 else 3 if pa <= 13 else 1 if pa <= 17 else 0 if pa <= 27 else -1 if pa <= 34 else -3 if pa <= 45 else -5
def tot(cat, key):
    try: return float(cat['totals'][cat['keys'].index(key)])
    except Exception: return 0.0
def dst_for(g):
    f = os.path.join(CACHE, f"box3-{g['id']}.json")
    if os.path.exists(f): return json.load(open(f))
    sm = get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={g['id']}")
    bx = sm.get('boxscore') or {}
    per = {}
    for p in bx.get('players', []):
        ab = p['team']['abbreviation']; c = {x['name']: x for x in p.get('statistics', [])}
        per[ab] = {'sacks': tot(c.get('defensive', {}), 'sacks'), 'int': tot(c.get('interceptions', {}), 'interceptions'),
                   'td': tot(c.get('defensive', {}), 'defensiveTouchdowns') + tot(c.get('kickReturns', {}), 'kickReturnTouchdowns') + tot(c.get('puntReturns', {}), 'puntReturnTouchdowns'),
                   'fl': tot(c.get('fumbles', {}), 'fumblesLost')}
    offy = {}
    for tm in bx.get('teams', []):
        st = {x['name']: x.get('displayValue') for x in tm.get('statistics', [])}
        num = lambda k: float(str(st.get(k) or 0).replace(',', '') or 0)
        sk = str(st.get('sacksYardsLost') or '0-0').split('-')[0]
        att = str(st.get('completionAttempts') or '0/0').replace('-', '/').split('/')[-1]
        offy[tm['team']['abbreviation']] = {'tot': num('totalYards'), 'rush': num('rushingYards'), 'pass': num('netPassingYards'),
            'sk': float(sk or 0), 'pa': float(att or 0), 'ra': num('rushingAttempts')}
    sf = {}
    for sp in sm.get('scoringPlays', []):
        if (sp.get('type') or {}).get('abbreviation') == 'SF': ab = (sp.get('team') or {}).get('abbreviation'); sf[ab] = sf.get(ab, 0) + 1
    out = {}
    h, a = g['home'], g['away']
    for me, op in ((h, a), (a, h)):
        m, o = per.get(me['abbr']), per.get(op['abbr'])
        if not m or not o: return None
        pa = int(op['score'] or 0)
        st = {'sacks': m['sacks'], 'int': m['int'], 'fr': o['fl'], 'td': m['td'], 'sf': sf.get(me['abbr'], 0), 'pa': pa}
        st['pts'] = st['sacks'] + 2*st['int'] + 2*st['fr'] + 6*st['td'] + 2*st['sf'] + pa_pts(pa)
        st['off'] = offy.get(me['abbr'])
        out[me['abbr']] = st
    json.dump(out, open(f, 'w'))
    return out
dst = {}  # team -> list of (weekkey, pts)
order = [w['key'] for w in weeks]
for g in games:
    if g['state'] != 'post' or not g['home'] or not g['away']: continue
    try: r = dst_for(g)
    except Exception as ex:
        print('dst failed', g['id'], ex, file=sys.stderr); continue
    if not r: continue
    g['dst'] = r
    for ab, st in r.items(): dst.setdefault(ab, []).append((g['week'], st['pts']))
def rank(vals):  # dict team->value, higher better -> dict team->rank
    srt = sorted(vals.items(), key=lambda x: -x[1]); out = {}
    for i, (t, v) in enumerate(srt): out[t] = next(j for j, (_, v2) in enumerate(srt) if v2 == v) + 1
    return out
for g in games:
    if 'dst' in g:
        wk = {t: p for t, lst in dst.items() for k, p in lst if k == g['week']}
        rk = rank(wk)
        for ab in g['dst']: g['dst'][ab]['wrank'] = rk.get(ab)
# season-to-date (entering each week) averages and ranks
seasonrank = {}
for wkey in order:
    idx = order.index(wkey)
    avgs = {t: sum(p for k, p in lst if order.index(k) < idx) / n for t, lst in dst.items()
            if (n := sum(1 for k, _ in lst if order.index(k) < idx))}
    rk = rank(avgs)
    seasonrank[wkey] = {t: {'avg': round(avgs[t], 1), 'rank': rk[t]} for t in avgs}
# offensive line: season-to-date entering each week. Rank = average of sack-rate rank (sacks / (pass att + sacks), lower better)
# and rushing yards-per-carry rank (higher better).
olraw = {}  # team -> list of (week, sk, pa, ra, ry)
for g in games:
    for ab, st in (g.get('dst') or {}).items():
        o = st.get('off')
        if o and 'sk' in o: olraw.setdefault(ab, []).append((g['week'], o['sk'], o['pa'], o['ra'], o['rush']))
olrank = {}
for wkey in order:
    idx = order.index(wkey); agg = {}
    for t, lst in olraw.items():
        rows = [r for r in lst if order.index(r[0]) < idx]
        sk, pa, ra, ry = (sum(r[i] for r in rows) for i in (1, 2, 3, 4))
        if rows and pa + sk and ra: agg[t] = {'sr': sk / (pa + sk), 'ypc': ry / ra}
    if not agg: continue
    r1 = rank({t: -a['sr'] for t, a in agg.items()}); r2 = rank({t: a['ypc'] for t, a in agg.items()})
    comb = rank({t: -(r1[t] + r2[t]) for t in agg})
    olrank[wkey] = {t: {'rank': comb[t], 'sr': round(100 * agg[t]['sr'], 1), 'ypc': round(agg[t]['ypc'], 2), 'srk': r1[t], 'yrk': r2[t]} for t in agg}
for g in games:
    o = olrank.get(g['week'], {})
    g['olrank'] = {x['abbr']: o.get(x['abbr']) for x in (g['home'], g['away']) if x}
for g in games:
    sr = seasonrank.get(g['week'], {})
    g['defrank'] = {s['abbr']: sr.get(s['abbr']) for s in (g['home'], g['away']) if s}

# season offense per game from finished games
offs = {}
for g in games:
    for ab, st in (g.get('dst') or {}).items():
        o = st.get('off')
        if not o: continue
        a = offs.setdefault(ab, {'g': 0, 'tot': 0, 'rush': 0, 'pass': 0}); a['g'] += 1
        for k in ('tot', 'rush', 'pass'): a[k] += o[k]
names = {}
for g in games:
    for t in (g['home'], g['away']):
        if t and t['abbr'] != 'TBD': names[t['abbr']] = t['short']
offense = [{'team': ab, 'name': names.get(ab, ab), 'g': a['g'], 'tot': round(a['tot']/a['g'], 1), 'rush': round(a['rush']/a['g'], 1), 'pass': round(a['pass']/a['g'], 1)} for ab, a in offs.items() if a['g']]
for g in games:
    for st in (g.get('dst') or {}).values(): st.pop('off', None)

# ---- the owner's fantasy rosters (rosters.json at repo root) -> players per NFL team ----
import re as _re
def norm(n): return _re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', _re.sub(r"[^a-z ]", '', (n or '').lower().replace('-', ' '))).split() 
RPATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rosters.json')
mine, unmatched = {}, []
try: rosters = json.load(open(RPATH))
except Exception: rosters = []

def yahoo_rosters():
    cid, sec, rt = (os.environ.get(k) for k in ('YAHOO_CLIENT_ID', 'YAHOO_CLIENT_SECRET', 'YAHOO_REFRESH_TOKEN'))
    if not (cid and sec and rt): return []
    import base64
    body = urllib.parse.urlencode({'grant_type': 'refresh_token', 'refresh_token': rt, 'redirect_uri': 'oob'}).encode()
    req = urllib.request.Request('https://api.login.yahoo.com/oauth2/get_token', data=body, headers={
        'Authorization': 'Basic ' + base64.b64encode(f'{cid}:{sec}'.encode()).decode(), 'Content-Type': 'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(req, timeout=30) as r: tok = json.load(r)['access_token']
    def yget(path):
        rq = urllib.request.Request('https://fantasysports.yahooapis.com/fantasy/v2/' + path + ('&' if '?' in path else '?') + 'format=json',
                                    headers={'Authorization': 'Bearer ' + tok})
        with urllib.request.urlopen(rq, timeout=30) as r: return json.load(r)
    def find(o, key):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == key: yield v
                else: yield from find(v, key)
        elif isinstance(o, list):
            for v in o: yield from find(v, key)
    def props(v):  # Yahoo's [ [ {a:..},{b:..} ], {...} ] -> merged dict of the first block
        out = {}
        blk = v[0] if isinstance(v, list) and v else v
        for d in (blk if isinstance(blk, list) else [blk]):
            if isinstance(d, dict): out.update(d)
        return out
    out = []
    for t in find(yget('users;use_login=1/games;game_keys=nfl/teams'), 'team'):
        tp = props(t)
        if 'team_key' not in tp: continue
        players = []
        for pv in find(yget(f"team/{tp['team_key']}/roster"), 'player'):
            pp = props(pv)
            nm = (pp.get('name') or {}).get('full')
            if not nm: continue
            ab = (pp.get('editorial_team_abbr') or '').upper()
            ab = {'WAS': 'WSH', 'JAC': 'JAX', 'LA': 'LAR'}.get(ab, ab)
            players.append({'name': nm, 'team': ab or None})
        out.append({'team': tp.get('name') or tp['team_key'], 'players': players})
    print('yahoo teams', [(r['team'], len(r['players'])) for r in out], file=sys.stderr)
    return out
try:
    yr = yahoo_rosters()
    if yr: rosters = yr
except Exception as ex:
    print('yahoo failed', ex, file=sys.stderr)
if any(r.get('players') for r in rosters):
    teams = get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']
    idx, tnames = {}, {}
    for t in teams:
        t = t['team']; ab = t['abbreviation']
        for k in (t.get('displayName'), t.get('shortDisplayName'), t.get('name'), t.get('location'), ab):
            if k: tnames[' '.join(norm(k))] = ab
        try: ro = get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{t['id']}/roster")
        except Exception as ex:
            print('roster failed', ab, ex, file=sys.stderr); continue
        for grp in ro.get('athletes', []):
            for a in grp.get('items', []):
                idx.setdefault(' '.join(norm(a.get('displayName'))), []).append((ab, (a.get('position') or {}).get('abbreviation')))
    for r in rosters:
        for pl in r.get('players', []):
            name = pl if isinstance(pl, str) else pl.get('name')
            hint = None if isinstance(pl, str) else pl.get('team')
            key = ' '.join(norm(name))
            dst_key = ' '.join(w for w in key.split() if w not in ('dst', 'def', 'defense', 'd'))
            hits = idx.get(key, [])
            if hint: hits = [h for h in hits if h[0] == hint.upper()] or ([(hint.upper(), None)] if not hits else hits)
            if not hits and dst_key in tnames: hits = [(tnames[dst_key], 'DEF')]
            if not hits: unmatched.append(name); continue
            ab, pos = hits[0]
            if not isinstance(pl, str) and pl.get('team'): ab = pl['team'].upper()
            if not isinstance(pl, str) and pl.get('pos'): pos = pl['pos']
            mine.setdefault(ab, []).append({'name': name, 'pos': pos, 'fteam': r.get('team', 'My team'),
                                            'slot': None if isinstance(pl, str) else pl.get('slot')})
    print('fantasy players matched', sum(len(v) for v in mine.values()), 'unmatched', unmatched, file=sys.stderr)

compare = []
# ---- % started (ESPN public fantasy data) for the owner's players, with change vs last week ----
if True:
    try:
        flt = json.dumps({"players": {"filterActive": {"value": True}, "sortPercOwned": {"sortPriority": 1, "sortAsc": False}, "limit": 1500}})
        cur_key = next((w['key'] for w in weeks if w['current']), None)
        spid = int(cur_key[1:]) if cur_key and cur_key[0] == 'w' else None
        rq = urllib.request.Request(f'https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{YEAR}/segments/0/leaguedefaults/3?view=kona_player_info' + (f'&scoringPeriodId={spid}' if spid else ''),
                                    headers={'x-fantasy-filter': flt, 'User-Agent': 'nfl-weather-page'})
        with urllib.request.urlopen(rq, timeout=60) as r: fp = json.load(r).get('players', [])
        started = {' '.join(norm(x['player'].get('fullName'))): round(x['player'].get('ownership', {}).get('percentStarted') or 0, 1) for x in fp}
        info = {}
        POS = {1: 'QB', 2: 'RB', 3: 'WR', 4: 'TE', 5: 'K', 16: 'DEF'}
        tid = {}
        for t in get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']:
            tid[int(t['team']['id'])] = t['team']['abbreviation']
        for x in fp:
            pl = x['player']; pos = POS.get(pl.get('defaultPositionId'))
            pst = next((st for st in pl.get('stats', []) if st.get('statSourceId') == 1 and st.get('statSplitTypeId') == 1
                         and st.get('scoringPeriodId') == spid and st.get('seasonId') == YEAR), None)
            # half-PPR = ESPN's PPR projection minus half a point per projected reception (stat 53)
            proj = None if pst is None else (pst.get('appliedTotal') or 0) - 0.5 * ((pst.get('stats') or {}).get('53') or 0)
            # expert rank: average of ESPN experts' PPR and standard ranks, the closest proxy for half-PPR
            rk = [r['rank'] for r in (pl.get('rankings') or {}).get(str(spid), []) if r.get('rankType') in ('PPR', 'STANDARD') and r.get('rankSourceId') and r.get('rank')]
            if pos and proj is not None and len(compare) < 600:
                compare.append({'n': pl.get('fullName'), 'p': pos, 't': tid.get(pl.get('proTeamId'), ''), 'pr': round(proj, 1),
                                'r': round(sum(rk) / len(rk), 1) if rk else None, 'i': pl.get('injuryStatus') if pl.get('injuryStatus') not in (None, 'ACTIVE', 'NORMAL') else None,
                                's': round((pl.get('ownership') or {}).get('percentStarted') or 0, 1)})
        for x in fp:
            pl = x['player']; k = ' '.join(norm(pl.get('fullName')))
            proj = next((st.get('appliedTotal') for st in pl.get('stats', []) if st.get('statSourceId') == 1 and st.get('statSplitTypeId') == 1
                         and st.get('scoringPeriodId') == spid and st.get('seasonId') == YEAR), None)
            rk = [r['rank'] for r in (pl.get('rankings') or {}).get(str(spid), []) if r.get('rankType') == 'PPR' and r.get('rankSourceId') and r.get('rank')]
            info[k] = {'proj': round(proj, 1) if proj is not None else None, 'ecr': round(sum(rk) / len(rk), 1) if rk else None,
                       'experts': len(rk), 'inj': pl.get('injuryStatus')}
        prev_key = order[order.index(cur_key) - 1] if cur_key in order and order.index(cur_key) > 0 else None
        snapf = lambda k: os.path.join(CACHE, f'started-{YEAR}-{k}.json')
        prev = json.load(open(snapf(prev_key))) if prev_key and os.path.exists(snapf(prev_key)) else {}
        if cur_key: json.dump(started, open(snapf(cur_key), 'w'))
        for lst in mine.values():
            for p in lst:
                k = ' '.join(norm(p['name']))
                if p.get('pos') == 'DEF':
                    k = next((n for n in started if n.endswith(' dst') and n.split()[0] == k.split()[0]), k)
                if k in info: p.update({kk: v for kk, v in info[k].items() if v is not None})
                if k in started:
                    p['started'] = started[k]
                    if k in prev: p['startedChg'] = round(started[k] - prev[k], 1)
        print('pct started matched', sum(1 for l in mine.values() for p in l if 'started' in p), 'prev week snapshot', bool(prev), file=sys.stderr)
    except Exception as ex:
        print('pct started failed', ex, file=sys.stderr)

# ---- season fantasy points leaders at RB and WR (half-PPR, from ESPN's season stat totals) ----
leaders = {}
try:
    tid = {int(t['team']['id']): t['team']['abbreviation'] for t in get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']}
    for pos, slot, pid in (('RB', 2, 2), ('WR', 4, 3)):
        flt = json.dumps({"players": {"filterSlotIds": {"value": [slot]}, "limit": 150,
                          "sortAppliedStatTotal": {"sortAsc": False, "sortPriority": 1, "value": f"00{YEAR}"}}})
        rq = urllib.request.Request(f'https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{YEAR}/segments/0/leaguedefaults/3?view=kona_player_info',
                                    headers={'x-fantasy-filter': flt, 'User-Agent': 'nfl-weather-page'})
        with urllib.request.urlopen(rq, timeout=60) as r: fp = json.load(r).get('players', [])
        rows = []
        for x in fp:
            pl = x['player']
            if pl.get('defaultPositionId') != pid: continue
            st = next((s for s in pl.get('stats', []) if s.get('statSourceId') == 0 and s.get('statSplitTypeId') == 0
                       and s.get('seasonId') == YEAR and s.get('scoringPeriodId') == 0), None)
            if not st: continue
            v = st.get('stats') or {}
            # leaguedefaults/3 scores PPR; half-PPR takes back half a point per catch (stat 53)
            pts = (st.get('appliedTotal') or 0) - 0.5 * (v.get('53') or 0)
            gp = int(v.get('210') or 0)
            if gp <= 0: continue
            rows.append({'n': pl.get('fullName'), 't': tid.get(pl.get('proTeamId'), 'FA'), 'g': gp, 'pts': round(pts, 1),
                         'ppg': round(pts / gp, 1), 'ry': int(v.get('24') or 0), 'rec': int(v.get('53') or 0),
                         'recy': int(v.get('42') or 0), 'rtd': int(v.get('25') or 0), 'ctd': int(v.get('43') or 0),
                         'td': int((v.get('25') or 0) + (v.get('43') or 0))})
        rows.sort(key=lambda r: -r['pts'])
        leaders[pos] = rows[:50]
    print('fantasy leaders', {k: len(v) for k, v in leaders.items()}, file=sys.stderr)
except Exception as ex:
    print('fantasy leaders failed', ex, file=sys.stderr)

json.dump({'season': YEAR, 'updated': now.strftime('%Y-%m-%dT%H:%MZ'), 'injThrough': str(today + dt.timedelta(days=14)), 'forecastThrough': str(fc_end),
           'weeks': weeks, 'venues': venues, 'offense': offense, 'mine': mine, 'compare': compare, 'leaders': leaders, 'ssWeek': next((w['key'] for w in weeks if w['current']), None), 'games': games}, open(OUT, 'w'), separators=(',', ':'))
print(f'{len(games)} games, {len(venues)} venues, {sum(1 for g in games if g["wx"])} with weather -> {OUT}', file=sys.stderr)
