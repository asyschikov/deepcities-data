"""Promo stats for Deep Cities, from the nightly backup.

Run `pnpm backup sync` in the code repo first, then:
  python3 research/stats/stats.py [path/to/deepcities.sqlite]
"""
import json,math,re,collections,os,sys,sqlite3
C=collections.Counter
DB=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/projects/deepcities/backups/deepcities.sqlite")
db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
J=lambda s,d=None: json.loads(s) if s else d
def place(r):
  return {"id":r["id"],"title":r["title"],"summary":r["summary"],"body":r["body"],"category":r["category"],
    "lat":r["lat"],"lng":r["lng"],"municipality":r["municipality"],"borough":r["borough"],
    "neighbourhood":r["neighbourhood"],"subNeighbourhood":r["sub_neighbourhood"],
    "links":J(r["links"],[]),"attributes":J(r["attributes"],{}),"photoIds":J(r["photo_ids"],[]),
    "translations":J(r["translations"],{}),"parentId":r["parent_id"],"detail":r["detail"]}
rows=[place(r) for r in db.execute("select * from place where status='published'")]
pool={p["id"]:p for p in rows}
cols=[dict(r) for r in db.execute("select id,slug,title,view from collection order by created_at")]
parents={p["parentId"] for p in rows if p["parentId"]}
per={}
for c in cols:
  v=J(c["view"])
  if not v:
    own=[p for p in rows if p["id"] in {r[0] for r in db.execute("select id from place where status='published' and collection_id=?",(c["id"],))}]
    # the source map itself shows only city-level places
    per[c["slug"]]=[p for p in own if (p["detail"] or "city")=="city"] if any(J(x["view"]) and J(x["view"]).get("source")==c["id"] for x in cols) else own
  elif v.get("list"):
    ov={r["place_id"]:r for r in db.execute("select * from place_override where collection_id=?",(c["id"],))}
    picked=[r[0] for r in db.execute("select place_id from collection_place where collection_id=?",(c["id"],))]
    per[c["slug"]]=[]
    for i in picked:
      if i not in pool: continue
      p=dict(pool[i]); o=ov.get(i)
      if o: p["attributes"]={**p["attributes"],**J(o["attributes"],{})}; p["category"]=o["category"] or p["category"]
      per[c["slug"]].append(p)
  else:
    w=v.get("where",{})
    per[c["slug"]]=[p for p in rows if p["id"] in {r[0] for r in db.execute("select id from place where status='published' and collection_id=?",(v["source"],))}
      and all(p.get(k if k!="sub_neighbourhood" else "subNeighbourhood") in vals for k,vals in w.items())
      and (p["detail"] or "city")!="theme" and p["id"] not in parents]
maps=cols
P=list(pool.values())
out=[]
def o(s): out.append(s)
o(f"MAPS: {len(maps)} maps")
for m in maps: o(f"  {m['title']}: {len(per[m['slug']])} places")
o(f"UNIQUE PLACES across all maps: {len(P)}")
o(f"Place appearances across maps (a place can be on several): {sum(len(v) for v in per.values())}")
multi=C(); 
for v in per.values():
  for p in v: multi[p['id']]+=1
o(f"Places on 3+ maps: {sum(1 for c in multi.values() if c>=3)}; on 5+ maps: {sum(1 for c in multi.values() if c>=5)}; most maps for one place: {max(multi.values())} ({pool[max(multi,key=multi.get)]['title'][:60]})")
o(f"Detail levels: {dict(C(p.get('detail') or 'city' for p in P))}")
o(f"Clusters (places that group others): {len({p.get('parentId') for p in P if p.get('parentId')})}")
cat=C(p.get('category') for p in per['sights']); o(f"Deep Amsterdam by category: {dict(cat.most_common())}")
o(f"All places by category: {dict(C(p.get('category') for p in P).most_common())}")
rk=C((p.get('attributes') or {}).get('rank') for p in per['sights']); o(f"Deep Amsterdam ranks: {dict(rk)}")
o(f"A-list places: {sum(1 for p in P if (p.get('attributes') or {}).get('a_list'))}")
hs=C((p.get('attributes') or {}).get('heritage_status') for p in P); o(f"Heritage status: {dict(hs)}")
mons=set()
for p in P:
  v=(p.get('attributes') or {}).get('monument_number')
  for n in re.findall(r"\d{3,7}",str(v or "")): mons.add(n)
o(f"Distinct monument numbers referenced: {len(mons)}")
gone=sum(1 for p in P if (p.get('attributes') or {}).get('status')=='Gone'); o(f"Gone places (with a trace today): {gone}")
o(f"By stadsdeel: {dict(C(p.get('borough') for p in P).most_common())}")
o(f"Municipalities: {dict(C(p.get('municipality') for p in P).most_common())}")
o(f"Distinct neighbourhoods (gebieden): {len({p.get('neighbourhood') for p in P if p.get('neighbourhood')})}; wijken: {len({p.get('subNeighbourhood') for p in P if p.get('subNeighbourhood')})}")
links=[l['url'] for p in P for l in (p.get('links') or [])]
o(f"Source links on places: {len(links)} (distinct URLs {len(set(links))})")
dom=C(re.sub(r'^www\.','',re.findall(r'https?://([^/]+)',u)[0]) for u in links if re.findall(r'https?://([^/]+)',u))
o(f"Distinct websites cited: {len(dom)}; top: {dom.most_common(15)}")
photos={ph for p in P for ph in (p.get('photoIds') or [])}
o(f"Photos on places: {len(photos)}; places with a photo: {sum(1 for p in P if p.get('photoIds'))} ({100*sum(1 for p in P if p.get('photoIds'))//len(P)}%)")
nl=sum(1 for p in P if (p.get('translations') or {}).get('nl',{}).get('body')); o(f"Places with a Dutch text: {nl} ({100*nl//len(P)}%)")
w=lambda s: len(re.findall(r"\w+",s or ""))
en=sum(w(p.get('summary'))+w(p.get('body')) for p in P); nlw=sum(w((p.get('translations') or {}).get('nl',{}).get('summary'))+w((p.get('translations') or {}).get('nl',{}).get('body')) for p in P)
ov=0
for v in per.values():
  for p in v:
    a=(p.get('attributes') or {}); ov+=w(a.get('extra_description'))+w(a.get('good_to_know'))
o(f"Words written on places: English {en:,}, Dutch {nlw:,}, theme-map extras ~{ov:,}; total ~{en+nlw+ov:,} (a novel is ~90,000)")
lf=sum(1 for p in P if 'Look for' in (p.get('body') or '')); o(f"Places with a 'Look for' list: {lf}")
bl=[];
for p in P:
  b=str((p.get('attributes') or {}).get('built') or '')
  y=re.findall(r"\b(1[0-9]{3}|20[0-2][0-9])\b",b)
  if y: bl.append((int(y[0]),p['title']))
bl.sort(); o(f"Places with a build year: {len(bl)}; oldest: {bl[:3]}; newest: {bl[-3:]}")
cent=C((y//100)*100 for y,_ in bl); o(f"By century built: {dict(sorted(cent.items()))}")
arch=C((p.get('attributes') or {}).get('architect') for p in P if (p.get('attributes') or {}).get('architect')); o(f"Architects named: {len(arch)}; most places: {arch.most_common(8)}")
art=C((p.get('attributes') or {}).get('artist') for p in P if (p.get('attributes') or {}).get('artist')); o(f"Artists named: {len(art)}; most: {art.most_common(5)}")
# extremes
lat=max(P,key=lambda p:p['lat']); lats=min(P,key=lambda p:p['lat']); lng=min(P,key=lambda p:p['lng']); lnge=max(P,key=lambda p:p['lng'])
o(f"Northernmost: {lat['title'][:60]}; southernmost: {lats['title'][:60]}; westernmost: {lng['title'][:60]}; easternmost: {lnge['title'][:60]}")
def hav(a,b,c,d):
  R=6371; x=math.radians
  return 2*R*math.asin(math.sqrt(math.sin(x(c-a)/2)**2+math.cos(x(a))*math.cos(x(c))*math.sin(x(d-b)/2)**2))
o(f"North-south span: {hav(lats['lat'],lats['lng'],lat['lat'],lats['lng']):.1f} km; east-west: {hav(lng['lat'],lng['lng'],lng['lat'],lnge['lng']):.1f} km")
dam=(52.373,4.8932); o(f"Places within 1 km of the Dam: {sum(1 for p in P if hav(dam[0],dam[1],p['lat'],p['lng'])<1)}; more than 10 km away: {sum(1 for p in P if hav(dam[0],dam[1],p['lat'],p['lng'])>10)}")
# densest wijk
o(f"Densest wijken: {C(p.get('subNeighbourhood') for p in P if p.get('subNeighbourhood')).most_common(5)}")
# theme map fields
for slug,key in [("alternative","kind"),("arrivals","kind"),("summer","kind"),("summer","swimming"),("bloom","bloom"),("bloom","peak")]:
  o(f"{slug} by {key}: {dict(C((p.get('attributes') or {}).get(key) for p in per[slug]).most_common())}")
bt=sum((p.get('attributes') or {}).get('trees') or 0 for p in per['bloom'] if isinstance((p.get('attributes') or {}).get('trees'),(int,float)))
o(f"Bloom: trees counted from the city tree register: {bt}")
# routes
R=[]
for r in db.execute("select * from route where status='published'"):
  R.append({"title":r["title"],"mode":r["mode"],"loop":r["loop"],"collectionId":r["collection_id"],"stops":J(r["stops"],[]),"legs":J(r["legs"],[]),"body":r["body"]})
def km(l):
  p=l.get("path") or []
  return sum(hav(a[1],a[0],b[1],b[0]) for a,b in zip(p,p[1:]))
tot=C(); stops=0; legs=0; per_map=C(); lens=[]; nar=0; loops=0
cid={m['id']:m['title'] for m in maps}
for r in R:
  k=sum(km(l) for l in r['legs']); tot[r['mode']]+=k; stops+=len(r['stops']); per_map[cid.get(r['collectionId'],r['collectionId'])]+=1; lens.append((k,r['title'],r['mode'])); loops+=bool(r.get('loop'))
  nar+=sum(w(s.get('narration')) for s in r['stops'])+w(r.get('body'))
lens.sort()
o(f"ROUTES: {len(R)} ({dict(C(r['mode'] for r in R))}), loops: {loops}")
o(f"Routes per map: {dict(per_map.most_common())}")
o(f"Total route length: {sum(tot.values()):.0f} km; walks {tot['walk']:.0f} km, rides {tot['bike']:.0f} km")
o(f"Walking all walks at 4.5 km/h: {tot['walk']/4.5:.0f} hours; riding all rides at 15 km/h: {tot['bike']/15:.0f} hours")
o(f"Stops on routes: {stops}; words of route narration: {nar:,}")
o(f"Longest route: {lens[-1][1][:60]} ({lens[-1][0]:.1f} km); shortest: {lens[0][1][:60]} ({lens[0][0]:.1f} km)")
o(f"All routes end to end vs Amsterdam to Paris (~500 km): x{sum(tot.values())/500:.1f}")
docs=list(db.execute("select id from document where status='published'"))
o(f"DOCUMENTS (long reads): {len(docs)}")
print("\n".join(out))
# distinct physical places: Amsterdamse School keeps its own records (repeats of the
# shared pool by monument number or < 25 m) and clusters group places already counted
src=next(c["id"] for c in cols if c["slug"]=="sights")
main=[p for p in rows if p["id"] in {r[0] for r in db.execute("select id from place where status='published' and collection_id=?",(src,))}]
other=[p for p in rows if p not in main]
d=lambda a,b: math.hypot((a["lat"]-b["lat"])*111200,(a["lng"]-b["lng"])*67800)
mon=lambda p: str(p["attributes"].get("monument_number") or "")
dup=sum(1 for a in other if any((mon(a) and mon(a)==mon(b)) or d(a,b)<25 for b in main))
cl=len(parents & set(pool))
print(f"DISTINCT PLACES: {len(rows)} records - {dup} repeated on the Amsterdamse School map - {cl} clusters = {len(rows)-dup-cl}")
print(f"Distinct photos: {len({x for p in rows for x in p['photoIds']})}; photo rows in the backup: {db.execute('select count(*) from photo').fetchone()[0]}")
