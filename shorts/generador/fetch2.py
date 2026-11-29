import json,urllib.request,urllib.parse,time,os,re,sys
SP=os.path.dirname(os.path.abspath(__file__)); UA="FootballFactsShorts/1.0 (video project)"
Q={"01":"Neymar PSG","02":"Lionel Messi Barcelona","03":"Hakan Şükür","04":"Gerd Müller",
"05":"Cristiano Ronaldo Portugal","06":"Pelé","07":"Zinedine Zidane Real Madrid","08":"Archie Thompson",
"09":"Leicester City Ranieri","10":"Rogério Ceni","11":"Maracanã 1950","12":"Lamine Yamal",
"01b":"Kylian Mbappé","02b":"Camp Nou","04b":"Lionel Messi 2012","05b":"Cristiano Ronaldo 2022","07b":"Champions League trophy","08b":"Socceroos","09b":"Jamie Vardy","11b":"Uruguay 1950"}
def get(url,tries=8):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=60).read()
        except Exception as e: print("retry",i,str(e)[:60],flush=True); time.sleep(min(30*(i+1),120))
meta=json.load(open(f"{SP}/img/meta.json")) if os.path.exists(f"{SP}/img/meta.json") else {}
for key,q in Q.items():
  vid=key[:2]; d0=f"{SP}/img/{vid}"; os.makedirs(d0,exist_ok=True)
  if any(m["q"]==q for m in meta.values()): continue
  p={"action":"query","format":"json","generator":"search","gsrnamespace":"6","gsrsearch":q+" filetype:bitmap","gsrlimit":"6",
     "prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":"1280","maxlag":"5"}
  r=get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(p))
  if not r: continue
  pages=sorted(json.loads(r).get("query",{}).get("pages",{}).values(),key=lambda x:x.get("index",0))
  for pg in pages:
    if not re.search(r"\.(jpe?g|png)$",pg["title"],re.I): continue
    ii=pg["imageinfo"][0]; em=ii.get("extmetadata",{})
    n=len(os.listdir(d0))+1; fn=f"{d0}/{n:02d}.jpg"
    b=get(ii.get("thumburl") or ii["url"],4)
    if not b: continue
    open(fn,"wb").write(b)
    meta[f"{vid}/{n:02d}"]={"title":pg["title"],"q":q,"artist":re.sub("<[^>]+>","",em.get("Artist",{}).get("value","")).strip()[:120],
      "license":em.get("LicenseShortName",{}).get("value",""),"page":ii.get("descriptionurl")}
    time.sleep(3)
  json.dump(meta,open(f"{SP}/img/meta.json","w"),ensure_ascii=False,indent=0); print("OK",key,flush=True)
  time.sleep(15)
print("ALLDONE")
