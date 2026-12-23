# Main beneran pakai sentuhan di browser ukuran HP. Butuh: pip install playwright && playwright install chromium
import pathlib
from playwright.sync_api import sync_playwright

URL=pathlib.Path(__file__).with_name('public').joinpath('index.html').resolve().as_uri()
SIZES=[(320,568),(360,560),(390,760),(412,915),(740,340),(1280,800)]

def open_page(b,size=(390,760),**kw):
    ctx=b.new_context(viewport={'width':size[0],'height':size[1]},has_touch=True,**kw)
    pg=ctx.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    pg.on('console',lambda m:pg.errs.append(m.text) if m.type=='error' else None)
    cdp=ctx.new_cdp_session(pg)
    pg.down=lambda x,y:cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    pg.up=lambda:cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    pg.until=lambda js,ms=9000:pg.wait_for_function(js,timeout=ms,polling=20)
    pg.st=lambda:pg.evaluate('[s.phase,s.patience,s.note]')
    pg.goto(URL); return pg

def full_round(b):
    pg=open_page(b)
    pg.tap('#a'); assert pg.st()[0]=='wait'
    pg.until("s.phase==='war'")
    for i in range(40): # ketuk panggungnya, bukan tombolnya
        if pg.st()[0]!='war': break
        pg.touchscreen.tap(120+i%3*50,380)
    pg.until("s.phase==='tap'")
    pg.down(200,420); pg.wait_for_timeout(500)
    assert pg.inner_text('#a')=='Jangan dilepas…'
    pg.until("s.phase==='paid'"); pg.up()
    pg.until("s.phase==='seat'&&s.t>500"); pg.tap('#a')
    pg.until("s.phase==='result'&&s.t>1200")
    assert 'Pahlawan Koridor' in pg.inner_text('#slot') and 'dibayar' in pg.inner_text('#slot')
    assert pg.evaluate("ac&&ac.state")=='running'
    pg.tap('#a'); assert pg.st()[:2]==['wait',3]
    assert not pg.errs,pg.errs

def naughty_round(b):
    pg=open_page(b); pg.tap('#a'); pg.evaluate("go(s,'tap')"); pg.wait_for_timeout(120)
    pg.down(200,420); pg.wait_for_timeout(70); pg.up(); pg.wait_for_timeout(60)
    assert pg.st()==['tap',3,'short'],pg.st()
    pg.down(200,420); pg.wait_for_timeout(700); pg.up(); pg.wait_for_timeout(60)
    assert pg.st()[:2]==['fail',2],pg.st()
    pg.until("s.phase==='tap'")
    # pindah app pas lagi nahan
    pg.down(200,420); pg.wait_for_timeout(500)
    pg.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    pg.up(); pg.wait_for_timeout(60); assert pg.st()[:2]==['tap',2],pg.st()
    pg.evaluate("Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
    # ketahuan, lalu lolos
    pg.until("s.phase==='tap'&&s.t>500&&guardLooks(s.guardT)"); pg.tap('#b'); assert pg.st()[:2]==['caught',1],pg.st()
    pg.until("s.phase==='tap'&&!guardLooks(s.guardT)&&!guardLooks(s.guardT+500)"); pg.tap('#b'); assert pg.st()[0]=='slip',pg.st()
    pg.until("s.phase==='seat'&&s.t>500"); pg.tap('#b')
    pg.until("s.phase==='result'&&s.t>1200")
    assert 'Buronan Koridor' in pg.inner_text('#slot') and 'nyelonong' in pg.inner_text('#slot')
    assert not pg.errs,pg.errs

def keyboard(b):
    pg=open_page(b); pg.focus('#a'); pg.keyboard.press('Enter'); assert pg.st()[0]=='wait'
    pg.until("s.phase==='war'")
    for _ in range(40):
        if pg.st()[0]!='war': break
        pg.keyboard.press('Space')
    pg.until("s.phase==='tap'"); pg.keyboard.down('Space'); pg.until("s.phase==='paid'"); pg.keyboard.up('Space')
    assert not pg.errs,pg.errs

def calm_mode(b):
    pg=open_page(b,reduced_motion='reduce'); pg.tap('#a'); pg.evaluate("go(s,'war')")
    for _ in range(8): pg.touchscreen.tap(180,380)
    pg.wait_for_timeout(50)
    assert pg.evaluate("Math.abs(cam.x.x)+Math.abs(cam.y.x)+Math.abs(cam.r.x)")==0
    assert pg.evaluate("s.power")>0 and not pg.errs

def layout(b):
    for size in SIZES:
        pg=open_page(b,size)
        for phase in ['start','wait','war','tap','caught','seat','result']:
            pg.evaluate("p=>{Object.assign(s,newGame(),{seat:'give',paid:false});go(s,p)}",phase); pg.wait_for_timeout(550)
            bad=pg.evaluate("""()=>{const out=[],box=e=>e.getBoundingClientRect(),c=box($('copy'));
              for(const id of['title','text']){const r=box($(id));if(r.top<c.top-1||r.bottom>c.bottom+1)out.push(id+' keluar kotak')}
              for(const b of document.querySelectorAll('.btn:not([hidden])')){const r=document.createRange();r.selectNodeContents(b.firstChild);if(box(r).width>b.clientWidth-10)out.push(b.innerText+' kepanjangan');if(box(b).bottom>innerHeight)out.push('tombol kepotong')}
              if(document.documentElement.scrollWidth>innerWidth)out.push('bisa digeser ke samping');return out}""")
            assert not bad,(size,phase,bad)
        pg.wait_for_timeout(1100)
        gap=pg.evaluate("$('a').getBoundingClientRect().top-document.querySelector('.struk').getBoundingClientRect().bottom")
        assert gap>=0,(size,'struk ketutup tombol',gap)
        assert not pg.errs,pg.errs
        pg.context.close()

with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=user-gesture-required'])
    for check in [full_round,naughty_round,keyboard,calm_mode,layout]:
        check(b); print('ok',check.__name__)
    b.close()
