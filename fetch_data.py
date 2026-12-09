#!/usr/bin/env python3
# Re-fetch content from the live WordPress REST proxy into data/. Run before build.py.
import json, urllib.request, time, os
BASE='https://albutana.edu.sd/call/wp/v2'
os.makedirs('data', exist_ok=True)
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    for a in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except Exception as e:
            print('retry', a, e); time.sleep(3)
    raise SystemExit('failed '+url)
json.dump(get(BASE+'/pages?per_page=100'), open('data/pages.json','w'))
posts=[]; page=1
while True:
    chunk=get(BASE+f'/posts?per_page=100&page={page}&_embed=1')
    if not chunk: break
    posts+=chunk
    if len(chunk)<100: break
    page+=1
json.dump(posts, open('data/posts.json','w'))
print('ok', len(posts))
