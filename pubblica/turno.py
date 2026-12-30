# Turno di pubblicazione LocaFast. Si esegue nel Composio remote workbench:
#   exec(requests.get(RAW+'pubblica/turno.py').text); print(turno())
# Lo stato sta in calendario.json (campi "instagram" e "facebook"): chi lancia il turno
# deve poi scrivere nel calendario gli id restituiti e fare push.
import json,os,re,time,requests
RAW='https://raw.githubusercontent.com/putignanoolga-cloud/locafast-social-gennaio-2027/main/'
PAGE='1434458393080656'; IG='42644811525117864'; IGA='instagram_mao-toddy'; FBA='facebook_okia-mesore'
G='https://graph.facebook.com/v21.0'
GUARD='/mnt/files/ig_done.json'
def get(p): return requests.get(RAW+p,params={'t':int(time.time())},timeout=60)
def cap(x): return get('contenuti/'+x['cartella']+'/testo.txt').content.decode().strip()
def fbcap(t):
    t=t.replace('il canone concordato, link in bio.','il canone concordato su locafast.it/calcolo')
    return re.sub(r' \(link in bio\)','',t).strip()
def tool(slug,args,acc):
    r,e=run_composio_tool(slug,args,account=acc)
    if e: raise Exception(str(e)[:300])
    return r['data']
def ig_publish(x):
    B=RAW+'contenuti/'+x['cartella']+'/'; t=x['tipo']; c=cap(x)
    if t=='post':
        cid=tool('INSTAGRAM_POST_IG_USER_MEDIA',{'ig_user_id':IG,'image_url':B+'immagine.jpg','caption':c},IGA)['id']
    elif t=='reel':
        cid=tool('INSTAGRAM_POST_IG_USER_MEDIA',{'ig_user_id':IG,'video_url':B+'reel.mp4','cover_url':B+'copertina.jpg','media_type':'REELS','share_to_feed':True,'caption':c},IGA)['id']
    else:
        ch=[tool('INSTAGRAM_POST_IG_USER_MEDIA',{'ig_user_id':IG,'image_url':B+s,'is_carousel_item':True},IGA)['id'] for s in x['file']['slide']]
        cid=tool('INSTAGRAM_CREATE_CAROUSEL_CONTAINER',{'ig_user_id':IG,'children':ch,'caption':c},IGA)['id']
    d=tool('INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH',{'ig_user_id':IG,'creation_id':cid,'max_wait_seconds':150,'poll_interval_seconds':5},IGA)
    return str(d.get('id') or d.get('ig_media_id') or json.dumps(d)[:100])
def page_token():
    d=tool('FACEBOOK_LIST_MANAGED_PAGES',{'fields':'id,access_token'},FBA)
    return [p for p in d['data'] if p['id']==PAGE][0]['access_token']
def fb_schedule(x,tok):
    B=RAW+'contenuti/'+x['cartella']+'/'; m=fbcap(cap(x)); t=x['tipo']
    def post(path,data,files=None):
        data=dict(data); data['access_token']=tok
        j=requests.post(G+path,data=data,files=files,timeout=120).json()
        if 'error' in j: raise Exception(j['error'].get('message'))
        return j
    img=lambda u:{'source':('i.jpg',requests.get(u,timeout=60).content,'image/jpeg')}
    if t=='reel':
        return str(tool('FACEBOOK_PUBLISH_PAGE_REEL',{'page_id':PAGE,'file_url':B+'reel.mp4','video_state':'SCHEDULED','scheduled_publish_time':x['utc'],'description':m},FBA).get('video_id'))
    if t=='post':
        return str(post(f'/{PAGE}/photos',{'caption':m,'published':'false','scheduled_publish_time':str(x['utc'])},img(B+'immagine.jpg')).get('post_id','ok'))
    ids=[post(f'/{PAGE}/photos',{'published':'false','temporary':'true'},img(B+s))['id'] for s in x['file']['slide']]
    d={'message':m,'published':'false','scheduled_publish_time':str(x['utc'])}
    for i,p in enumerate(ids): d[f'attached_media[{i}]']=json.dumps({'media_fbid':p})
    return str(post(f'/{PAGE}/feed',d)['id'])
def turno(dry=False, now=None):
    now=now or time.time(); cal=get('calendario.json').json()
    guard=json.load(open(GUARD)) if os.path.exists(GUARD) else {}
    out={'instagram':{},'facebook':{},'errori':[],'saltati':[]}
    for x in cal:
        if x['tipo']=='storie': continue
        k=x['cartella']
        if 'pubblicato' in x['instagram'] or k in guard: continue
        if now-6*3600 <= x['utc'] <= now+180:
            if dry: out['instagram'][k]='(prova)'; continue
            try:
                guard[k]=ig_publish(x); out['instagram'][k]=guard[k]
                os.makedirs('/mnt/files',exist_ok=True); json.dump(guard,open(GUARD,'w'))
            except Exception as ex: out['errori'].append(('instagram',k,str(ex)[:300]))
        elif x['utc']<now-6*3600: out['saltati'].append(k)
    pend=[x for x in cal if x['tipo']!='storie' and x['facebook']!='programmato' and x['utc']>now+1200 and x['utc']-now<27*86400]
    if pend and not dry:
        tok=page_token()
        for x in pend:
            try: out['facebook'][x['cartella']]=fb_schedule(x,tok)
            except Exception as ex: out['errori'].append(('facebook',x['cartella'],str(ex)[:200]))
    elif dry: out['facebook']={x['cartella']:'(prova)' for x in pend}
    return out
