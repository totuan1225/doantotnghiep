"""Local CDP review with a dedicated headless profile; prints no credentials."""
from __future__ import annotations

import asyncio
import base64
import json
from pathlib import Path
import urllib.request

import websockets

from app import db,security


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/debug/x32/browser-review'
VID='90ab745f4a46448e8b777a815a262de1'


async def main():
    OUT.mkdir(parents=True,exist_ok=True)
    port=int((ROOT/'data/debug/x32/browser-profile/DevToolsActivePort').read_text().splitlines()[0])
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list') as response:
        pages=json.load(response)
    page=next(p for p in pages if p['type']=='page')
    with db.connect() as con:
        user=dict(con.execute('SELECT u.id,u.role,u.auth_version FROM users u JOIN videos v ON v.user_id=u.id WHERE v.id=?',(VID,)).fetchone())
    token=security.create_access_token(user)
    async with websockets.connect(page['webSocketDebuggerUrl'],max_size=20*1024**2) as ws:
        seq=0
        async def call(method,params=None):
            nonlocal seq
            seq+=1
            await ws.send(json.dumps({'id':seq,'method':method,'params':params or {}}))
            while True:
                message=json.loads(await ws.recv())
                if message.get('id')==seq:
                    if 'error' in message:raise RuntimeError(message['error']['message'])
                    return message.get('result',{})
        async def evaluate(expression):
            result=await call('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
            if 'exceptionDetails' in result:
                raise RuntimeError('Browser evaluation failed: '+result['exceptionDetails'].get('text',''))
            return result.get('result',{}).get('value')
        async def until(expression,timeout=40):
            for _ in range(timeout*2):
                if await evaluate('!!('+expression+')'):return
                await asyncio.sleep(.5)
            raise TimeoutError('Browser condition did not become ready')
        await call('Page.enable')
        await call('Network.enable')
        await call('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1100,'deviceScaleFactor':1,'mobile':False})
        await call('Network.setCookie',{'name':security.COOKIE_NAME,'value':token,'url':'http://localhost:5173/','httpOnly':True,'sameSite':'Lax'})
        script="""if(location.origin==='http://localhost:5173')localStorage.setItem('pickleiq_access_token',TOKEN);
window.__trackingLabels=[];
const originalFillText=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,...args){
  if(/^P[1-4?]$/.test(String(t))){window.__trackingLabels.push(String(t));if(window.__trackingLabels.length>1000)window.__trackingLabels.shift();}
  return originalFillText.call(this,t,...args);
};""".replace('TOKEN',json.dumps(token))
        await call('Page.addScriptToEvaluateOnNewDocument',{'source':script})
        await call('Page.navigate',{'url':'http://localhost:5173/'})
        await until("document.querySelector('.studio-video-card') || document.querySelector('.studio-clip-select')")
        await until("!!document.querySelector('.studio-clip-select')")
        await evaluate("(()=>{const s=document.querySelector('.studio-clip-select');s.value="+json.dumps(VID)+";s.dispatchEvent(new Event('change',{bubbles:true}));return true})()")
        await evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Phân tích trận đấu'));if(b)b.click();return !!b})()")
        await until("!!document.querySelector('video') && document.querySelector('video').currentSrc.includes("+json.dumps(VID)+") && document.querySelector('video').readyState>=2")
        evidence=[]
        for frame in (3455,3539,1390,14755):
            await evaluate(f"(()=>{{const v=document.querySelector('video');v.pause();window.__trackingLabels=[];v.currentTime={frame}/30;return true}})()")
            await until(f"!document.querySelector('video').seeking && Math.abs(document.querySelector('video').currentTime-{frame}/30)<.04")
            wanted=['P1','P3','P4'] if frame==14755 else ['P1','P2','P3','P4']
            await until(json.dumps(wanted)+'.every(x=>window.__trackingLabels.includes(x))',timeout=25)
            state=await evaluate("({time:document.querySelector('video').currentTime,labels:[...new Set(window.__trackingLabels)].sort(),canvases:document.querySelectorAll('canvas').length})")
            shot=await call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
            (OUT/f'frame-{frame}.png').write_bytes(base64.b64decode(shot['data']))
            state['frame']=frame
            assert 'P?' not in state['labels']
            evidence.append(state)
        await call('Page.reload',{'ignoreCache':True})
        await until("!!document.querySelector('.studio-video-card') || document.querySelector('.studio-clip-select')")
        reloaded=await evaluate("fetch('/api/videos/"+VID+"/overlays?source=pass2&start=3455&end=3455').then(r=>r.json()).then(r=>({revision:r.entries[0].identity_version,players:r.entries[0].players.map(p=>p.num)}))")
        assert set(reloaded['players'])=={1,2,3,4}
        evidence.append({'after_reload':reloaded})
        (OUT/'evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
        print(json.dumps(evidence))


if __name__=='__main__':asyncio.run(main())
