import json, base64, urllib.request, os, sys
S=os.path.dirname(os.path.abspath(__file__))+"/audio"
G=json.load(open("/home/user/Transfers-Joga/shorts/guiones.json"))
VOICE="y6WtESLj18d0diFRruBs"
for g in G:
    out=f"{S}/{g['id']}.json"
    if os.path.exists(out): continue
    body=json.dumps({"text":g["texto"],"model_id":"eleven_multilingual_v2",
        "voice_settings":{"stability":0.4,"similarity_boost":0.8,"style":0.35,"speed":1.08}}).encode()
    req=urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps",data=body,
        headers={"xi-api-key":"dummy","Content-Type":"application/json"})
    d=json.load(urllib.request.urlopen(req,timeout=180))
    open(f"{S}/{g['id']}.mp3","wb").write(base64.b64decode(d["audio_base64"]))
    json.dump(d["alignment"],open(out,"w"))
    print(g["id"],"ok",d["alignment"]["character_end_times_seconds"][-1])
