# Main beneran pakai sentuhan di browser ukuran HP. Satu cek aja: python3 e2e.py nama_cek Butuh: pip install playwright && playwright install chromium
import re,base64,json,pathlib,sys
from playwright.sync_api import sync_playwright

URL=pathlib.Path(__file__).with_name('public').joinpath('index.html').resolve().as_uri()
SIZES=[(320,568),(360,560),(390,760),(412,915),(740,340),(1280,800)]

# bantu: taruh pemain di halte ronde kedua dengan bus pilihan, atau langsung di satu fase
HELP="""
window.halte=(...b)=>{Object.assign(s,newGame(2));go(s,'wait');s.wave=b.map(([code,kind],i)=>({...s.wave[0],code,kind,room:CFG[kind].room,line:CFG[kind].line,next:700,sibuk:0,warned:false,shut:false}))};
window.sampe=()=>{s.t=CFG.comeMs-20};
window.loncat=f=>{halte(['5F','lega'],['6D','padat']);if(f==='start')return Object.assign(s,newGame());if(f==='kantong')return Object.assign(s,newGame()),bukaKantong(s);if(f==='wait1')return void(s.wave.length=1);if(f==='wait2')return void(s.t=3000);
  if(f==='siap')return s.t=3000,aim(s,1);s.pick=1;s.on=s.wave[1];Object.assign(s,{seat:'give',paid:false});if(f==='pass')s.pick=null;if(f==='war'||f==='pass')s.on=null;
  if(['desak','settle','lewat','turun','sadar','tapout','pamit'].includes(f))Object.assign(s,{seat:null,desak:'mundur',di:1,dari:1});if(['turun','sadar','tapout','pamit'].includes(f)){s.on.code=f==='sadar'?'6K':'5F';s.di=ujung(s)}if(f==='pamit'||f==='tapout')s.turun='jalan';if(f==='tapout')Object.assign(s,{paid:true,bayar:'kartu'});
  if(f==='paid')Object.assign(s,{paid:true,bayar:'qr'});go(s,f);if(f==='fail')s.note='sinyal'};
window.cepat=()=>{CFG.detik=()=>1000;CFG.singgah=900}; // perjalanannya dipendekin, biar ngeceknya nggak lama
window.rekam=js=>{const f=new Function('return '+js),log=[];(function l(){log.push(f());if(log.length<900)requestAnimationFrame(l)})();return window.catatan=log};0"""

def open_page(b,size=(390,760),**kw):
    ctx=b.new_context(viewport={'width':size[0],'height':size[1]},has_touch=True,**kw)
    pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e)))
    pg.on('console',lambda m:pg.errs.append(m.text) if m.type=='error' else None)
    pg.on('request',lambda r:pg.reqs.append(r.url) if not r.url.startswith(('data:','blob:')) else None)
    cdp=ctx.new_cdp_session(pg)
    pg.down=lambda x,y:cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    pg.up=lambda:cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    pg.until=lambda js,ms=12000:pg.wait_for_function(js,timeout=ms,polling=20)
    pg.st=lambda:pg.evaluate('[s.phase,s.patience,s.note]')
    pg.goto(URL); pg.until("!$('a').hidden"); pg.evaluate(HELP); return pg

def tahan(pg,y=420): # giliranmu tap out: tahan sampai bunyi
    pg.until("s.phase==='tapout'&&s.t>=s.jeda+80"); pg.down(200,y); pg.until("s.phase==='pamit'"); pg.up()

def shove(pg): # ketuk panggungnya, bukan tombolnya
    for i in range(60):
        if pg.st()[0]!='war': break
        pg.touchscreen.tap(120+i%3*50,380)

def full_round(b):
    pg=open_page(b)
    assert pg.inner_text('#busno')=='v'+pg.evaluate('VERSI') # versinya keliatan di layar awal
    pg.tap('#a'); assert pg.st()[0]=='wait'
    assert 'Stasiun Tebet' in pg.inner_text('#papan') and '6D' in pg.inner_text('#papan')
    pg.until("s.t>2400"); assert pg.inner_text('#a')=='Maju'
    pg.tap('#a'); pg.wait_for_timeout(60); assert pg.inner_text('#a')=='Batal'
    pg.until("s.phase==='war'"); assert pg.evaluate("s.power")>25
    shove(pg); assert pg.st()[0]=='aboard',pg.st()
    pg.until("s.phase==='tap'")
    pg.down(200,420); pg.wait_for_timeout(500)
    assert pg.inner_text('#a')=='Jangan dilepas…'
    assert not pg.is_visible('#alat'),'ronde pertama kartu doang'
    pg.until("s.phase==='paid'"); pg.up()
    pg.until("s.phase==='desak'"); pg.wait_for_timeout(700); assert not pg.is_visible('#a'),'pintunya belum kebuka'
    pg.until("s.t>CFG.pintuMs+60"); assert pg.evaluate("D.buka")==1 and [pg.inner_text('#a'),pg.inner_text('#b')]==['Mundur','Diem aja']
    pg.tap('#a'); pg.until("s.phase==='lewat'&&s.t>CFG.lockMs+60"); assert pg.inner_text('#a')=='Cepetin' and not pg.is_visible('#b')
    pg.tap('#a'); pg.wait_for_timeout(60); assert pg.evaluate("s.cepet") and pg.inner_text('#a')=='Ngebut…' and pg.is_disabled('#a')
    pg.until("s.phase==='result'&&s.t>1200",30000)
    slip=pg.inner_text('#slot'); assert 'Ikan Sarden' in slip and 'pakai kartu' in slip and '6D, bus ke-1' in slip and 'mundur terus' in slip,slip
    assert pg.evaluate("ac&&ac.state")=='running'
    pg.tap('#a'); assert pg.st()[:2]==['wait',3] and pg.evaluate("s.round")==2
    assert not pg.errs,pg.errs
    assert len(pg.reqs)==1,('nggak boleh ada yang diambil atau dikirim',pg.reqs)

def pick_a_bus(b):
    pg=open_page(b)
    # bukan busku: biarin lewat, nggak dihukum
    pg.evaluate("halte(['6K','lega']);sampe()"); pg.until("s.phase==='pass'"); pg.until("s.phase==='gone'"); pg.until("s.phase==='wait'")
    assert pg.st()[1]==3 and pg.inner_text('#busno')=='Bus ke-2'
    # dua bus: pilih yang belakang, batal, pilih lagi
    pg.evaluate("halte(['5F','padat'],['6D','lega'])"); pg.until("s.t>CFG.seeMs+60")
    assert [pg.inner_text('#a'),pg.inner_text('#b')]==['Bus depan','Bus belakang']
    pg.tap('#b'); pg.wait_for_timeout(60); assert pg.inner_text('#b')=='Batal' and pg.evaluate("s.pick")==1
    pg.wait_for_timeout(400); pg.tap('#b'); pg.wait_for_timeout(60); assert pg.evaluate("s.pick")is None
    pg.wait_for_timeout(400); pg.tap('#b'); pg.evaluate("sampe()"); pg.until("s.phase==='war'&&s.t>500")
    assert pg.evaluate("tampil===s.wave[1]") and pg.is_visible('#ekor')
    # nggak jadi, lalu naik beneran
    pg.tap('#b'); pg.wait_for_timeout(60); assert pg.st()[:2]==['pass',3],pg.st()
    pg.tap('#b'); pg.until("s.phase==='war'"); shove(pg); assert pg.st()[0]=='aboard'
    assert pg.evaluate("[s.on.code,s.bus]")==['6D',2]
    # salah naik 6K
    pg.evaluate("halte(['6K','lega']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'"); shove(pg); pg.until("s.phase==='tap'")
    pg.down(200,420); pg.until("s.phase==='paid'"); pg.up(); pg.until("s.phase==='seat'")
    assert pg.evaluate("[...document.querySelectorAll('.tujuan')].map(e=>e.textContent)")==['Karet','Karet']
    pg.until("s.t>500"); pg.tap('#a'); pg.until("s.phase==='sadar'&&led.text==='PLAZA FESTIVAL'",30000); assert 'Plaza Festival' in pg.inner_text('#title')
    tahan(pg); pg.until("s.phase==='result'&&s.t>1200")
    assert 'Salah Bus' in pg.inner_text('#slot') and '6K' in pg.inner_text('#slot') and 'Plaza Festival' in pg.inner_text('#title')
    assert not pg.errs,pg.errs

def sit_it_out(b): # nggak mencet Maju = nggak ikut war, walau "Berangkat"-nya kepencet dobel
    pg=open_page(b); x,y=pg.evaluate("(()=>{const r=$('a').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    pg.evaluate("window.fase=[];(function f(){if(fase.at(-1)!==s.phase)fase.push(s.phase);requestAnimationFrame(f)})()")
    for jeda in (90,160,250,300): pg.touchscreen.tap(x,y); pg.wait_for_timeout(jeda)
    assert pg.evaluate("s.pick") is None and pg.st()[0]=='wait' and not pg.is_visible('#a')
    pg.until("s.t>CFG.seeMs+80"); assert pg.inner_text('#a')=='Maju' and pg.evaluate("[kamuDuduk,kamu].map(o=>o.el.getAttribute('display'))")==['inline','none']
    pg.until("s.phase==='pass'&&s.t>900"); assert pg.inner_text('#a')=='Naik!'
    assert pg.evaluate("Math.abs(me.y.x-DUDUK)<3&&people.every(o=>o===people[4]||o===people[7]||o.y.x<me.y.x-60)"),'harusnya masih duduk di belakang kerumunan'
    pg.until("s.phase==='gone'"); pg.until("s.phase==='wait'"); assert pg.evaluate("fase")==['start','wait','pass','gone','wait'] and pg.st()[1]==3
    assert not pg.errs,pg.errs

def door_slams(b):
    pg=open_page(b); pg.evaluate("halte(['6D','padat']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'&&pintu===1")
    # catat posisi pintu tiap frame
    pg.evaluate("window.rekam=[];(function f(){rekam.push([performance.now(),pintu,tampil.warned,s.phase]);if(rekam.length<900)requestAnimationFrame(f)})()")
    pg.until("s.phase==='shut'&&s.t>400"); log=pg.evaluate("rekam")
    warn=next(t for t,_,w,_ in log if w); mulai=max(t for t,p,_,_ in log if p==1); rapet=next(t for t,p,_,_ in log if p==0)
    assert mulai-warn>380,('harusnya bunyi dulu baru nutup',mulai-warn)
    assert rapet-mulai<=170,('nutupnya kelamaan',rapet-mulai)
    assert pg.st()[1]==2 and not pg.errs,pg.errs

def driver_waits(b): # supirnya nungguin selama masih ada yang naik. penuh: pintunya masih kebuka, ngetuk terus pun nggak masuk, baru jeblak
    pg=open_page(b); pg.evaluate("halte(['6D','padat']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'"); pg.evaluate("s.wave[0].room=1"); pg.until("!s.wave[0].room"); pg.wait_for_timeout(60)
    assert pg.st()[:2]==['war',2] and pg.inner_text('#title')=='Penuh.' and pg.evaluate("[el.muat.lastChild.textContent,s.wave[0].shut]")==['Penuh',False],pg.st()
    pg.evaluate("rekam('[s.phase,pintu,performance.now(),+$(\"a\").style.getPropertyValue(\"--p\")||0]')")
    for i in range(40):
        if pg.st()[0]!='war': break
        pg.touchscreen.tap(120+i%3*50,380); pg.wait_for_timeout(40)
    log=pg.evaluate("catatan"); buka=[r[2] for r in log if r[0]=='war' and r[1]==1]; assert buka[-1]-buka[0]>1500 and not any(r[3] for r in log),('pintunya keburu nutup',buka[-1]-buka[0])
    assert pg.st()==['shut',2,'full'] and pg.evaluate("s.on")is None; pg.until("pintu===0"); assert pg.inner_text('#title')=='Nggak kebagian.'
    # masih muat, orang lain udah masuk semua: selama kamu ngetuk, pintunya kebuka terus
    pg.evaluate("halte(['6D','lega']);s.wave[0].line=0;s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'"); pg.evaluate("s.power=0")
    for _ in range(5): pg.wait_for_timeout(900); assert pg.st()[0]=='war' and pg.evaluate("pintu")==1; pg.touchscreen.tap(180,380)
    pg.until("s.phase==='shut'",4000); assert pg.st()==['shut',2,''] and not pg.errs,pg.errs

def let_go(b): # dikasih kursi: tangannya lepas dari gantungan dan turun ke pangkuan. gantungannya tetep di atas
    pg=open_page(b,(395,721)); pg.evaluate("halte(['6D','lega']);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu',seat:null});go(s,'seat')"); pg.until("s.t>700")
    LETAK="(()=>{const t=e=>{const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]},g=$('gantungIbu').children[1].getBoundingClientRect();return{tangan:t(el.iLengan.children[1]),gagang:[g.left+g.width/2,g.bottom],rel:$('gantungIbu').getAttribute('transform')}})()"
    m=pg.evaluate(LETAK); k=pg.evaluate("box.k"); assert abs(m['tangan'][0]-m['gagang'][0])<6*k and abs(m['tangan'][1]-m['gagang'][1])<12*k,('tangannya nggak megang gagangnya',m)
    pg.tap('#a'); pg.until("s.phase==='settle'&&s.t>1500"); n=pg.evaluate(LETAK); assert n['rel'].startswith('translate(253 8)') and n['tangan'][1]-n['gagang'][1]>120*k,('masih nyangkut',n); assert not pg.errs,pg.errs

def naughty_round(b):
    pg=open_page(b); pg.evaluate("loncat('tap');Object.assign(s,{seat:null,paid:null})"); pg.wait_for_timeout(120)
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
    # keliatan supir: cuma diingetin, sabar nggak turun, nggak ada peluit. abis itu lolos
    pg.until("s.phase==='tap'&&s.t>500&&dilirik(s.polaT)&&dilirik(s.polaT+250)"); pg.tap('#b'); assert pg.st()[:2]==['caught',2],pg.st()
    pg.wait_for_timeout(80); pops=pg.inner_text('#pops'); assert 'Ehem.' in pops and 'Priiit' not in pops,pops
    pg.until("s.phase==='tap'&&s.t>500&&!dilirik(s.polaT)&&!dilirik(s.polaT+500)"); pg.tap('#b'); assert pg.st()[0]=='slip',pg.st()
    pg.until("s.phase==='desak'&&s.t>CFG.pintuMs+60"); pg.tap('#b'); pg.until("s.phase==='lewat'&&s.t>CFG.lockMs+60"); pg.tap('#a')
    pg.until("s.phase==='result'&&s.t>1200",30000)
    assert 'Muka Tembok' in pg.inner_text('#slot') and 'nyelonong' in pg.inner_text('#slot')
    assert not pg.errs,pg.errs

def three_ways_to_pay(b):
    pg=open_page(b); mulai=lambda saldo=2:(pg.evaluate("n=>{loncat('tap');Object.assign(s,{seat:null,paid:null});s.dompet.saldo=n}",saldo),pg.until("s.phase==='tap'&&s.t>100"))
    def nahan(js): pg.until(js); pg.down(200,420); pg.until("s.phase!=='tap'"); pg.up()
    pilih=lambda a:(pg.tap(f'[data-alat={a}]'),pg.wait_for_timeout(60))
    # hp: ganti alat bukan berarti nahan. sinyal jelek muter-muter terus gagal, sinyal bagus kebayar
    mulai(); assert pg.is_visible('#alat') and pg.get_attribute('[data-alat=kartu]','aria-pressed')=='true'
    pilih('hp'); assert pg.evaluate("[s.alat,s.holding]")==['hp',False] and pg.get_attribute('[data-alat=hp]','aria-pressed')=='true' and pg.inner_text('#title')=='Tap HP'
    nahan("sinyal(s.polaT)===2&&s.t>1000"); assert pg.st()==['fail',2,'sinyal'],pg.st()
    pg.until("s.phase==='tap'"); assert pg.evaluate("s.alat")=='hp'
    nahan("sinyal(s.polaT)>=3&&sinyal(s.polaT+1100)>=3"); assert pg.evaluate("[s.phase,s.bayar,s.dompet.saldo]")==['paid','hp',2]
    # qr: silau gagal, jelas kebayar
    mulai(); pilih('qr'); nahan("silau(s.polaT)&&silau(s.polaT+400)"); assert pg.st()==['fail',2,'silau'],pg.st()
    pg.until("s.phase==='tap'"); nahan("!silau(s.polaT)&&!silau(s.polaT+800)"); assert pg.evaluate("[s.phase,s.bayar]")==['paid','qr']
    # saldo kurang: tombolnya jadi top up, nahan layar nggak ngaruh, ganti alat boleh
    mulai(0); pg.wait_for_timeout(60); assert pg.evaluate("$('lcd2').textContent")=='SISA 0X NAIK'
    nahan("s.t>200"); assert pg.st()==['fail',2,'saldo'],pg.st()
    pg.wait_for_timeout(60); assert 'Saldo kurang!' in pg.inner_text('#pops')
    assert pg.inner_text('#a')=='Turun, top up'; pg.until("s.phase==='tap'&&s.t>500")
    pg.down(200,420); pg.wait_for_timeout(300); assert pg.evaluate("s.holding") is False; pg.up()
    pilih('qr'); assert pg.inner_text('#a')=='Tahan'; pilih('kartu'); assert pg.inner_text('#a')=='Turun, top up'
    pg.tap('#a'); assert pg.st()==['gone',2,'topup'],pg.st()
    pg.wait_for_timeout(80); assert pg.inner_text('#title')=='Turun dulu.'
    pg.until("s.phase==='wait'"); assert pg.evaluate("[s.dompet.saldo,s.patience,s.kosong]")==[2,2,False]
    assert not pg.errs,pg.errs

def squeezed_in(b): # ribut di pintu: yang satu maksa masuk, yang satu nahan
    for tombol,masuk,judul in [('#a',True,'Ikan Sarden'),('#b',False,'Tiang Bus')]:
        pg=open_page(b); pg.evaluate("loncat('desak');Object.assign(s,{desak:null,paid:true,bayar:'kartu'})")
        pg.evaluate("window.kata=[];new MutationObserver(l=>l.forEach(m=>m.addedNodes.forEach(n=>kata.push(n.textContent)))).observe($('pops'),{childList:true})")
        pg.until("s.t>3600"); kata=set(pg.evaluate("kata")); luar,dalam=map(set,pg.evaluate("[OMEL.luar,OMEL.dalam]")); assert kata&luar and kata&dalam,('harusnya sahut-sahutan',kata)
        pg.evaluate("rekam('[s.phase,$(\"layarD\").getAttribute(\"fill\")===\"#2c9a5b\",D.buka,emak.luar.y.x]')")
        pg.tap(tombol); pg.until("s.phase==='settle'&&s.t>1300"); ijo=[r for r in pg.evaluate('catatan') if r[0]=='settle' and r[1]]; assert bool(ijo)==masuk and all(r[2]==1 and r[3]<360 for r in ijo[:3]),('tap in ibu yang maksa masuk',ijo[:3]); assert pg.evaluate("[D.masuk,D.buka,el.ibuLuar.parentNode.id]")==[masuk,0,'slotDalam' if masuk else 'slotLuar']
        # sampe: pintunya kebuka di Stasiun Tebet
        pg.until("s.phase==='lewat'&&s.t>CFG.lockMs+60"); pg.tap('#a'); pg.until("s.phase==='result'&&s.t>1600",30000); assert judul in pg.inner_text('#slot') and pg.evaluate("[D.henti,D.buka,led.text]")==['result',1,'STASIUN TEBET']; assert not pg.errs,pg.errs
    # kelamaan mikir: bunyi dulu, terus pintunya nutup sendiri
    pg=open_page(b); pg.evaluate("CFG.mikir.desak[0]=3000;loncat('desak');s.desak=null"); pg.until("cues.has('bip')"); assert pg.st()[0]=='desak'; pg.until("s.phase==='settle'"); assert pg.evaluate("s.desak")=='diem' and not pg.errs,pg.errs

def wrong_way_round(b): # 5F: turun di Sawo Kecik Raya terus jalan, atau ikut muter
    # 5 detik nggak dijawab: ada tulisan dulu, terus pintunya nutup, dan kamu ikut muter
    pg=open_page(b); pg.evaluate("loncat('turun')"); pg.until("s.t>=CFG.pintuMs&&!$('a').hidden"); pg.evaluate("window.mulai=performance.now();window.kata=[];new MutationObserver(l=>l.forEach(m=>m.addedNodes.forEach(n=>kata.push(n.textContent)))).observe($('pops'),{childList:true})"); pg.until("s.phase==='pamit'",8000)
    lama=pg.evaluate("performance.now()-mulai"); assert 4700<lama<5500 and pg.evaluate("[s.turun,s.patience]")==['muter',2] and 'Pintunya ditutup, ya!' in pg.evaluate("kata"),lama
    for tombol,sabar,judul in [('#a',3,'Anak Trotoar'),('#b',2,'Wisata Kampung Melayu')]:
        pg=open_page(b); pg.evaluate("loncat('turun');s.paid=true;s.bayar='qr'"); pg.wait_for_timeout(600); assert 'Sawo Kecik' in pg.evaluate("$('papanD').textContent")
        pg.until("s.t>CFG.pintuMs+60"); assert [pg.inner_text('#a'),pg.inner_text('#b')]==['Turun, jalan','Ikut muter']
        pg.tap(tombol)
        if sabar==3: tahan(pg)
        assert pg.st()[:2]==['pamit',sabar],pg.st(); pg.evaluate("window.halteku=new Set();(function f(){if(s.henti>0&&D.buka===1)halteku.add(nama(D.papan));if(s.phase!=='result')requestAnimationFrame(f)})()")
        pg.until("s.phase==='result'&&s.t>1600",45000); assert pg.evaluate("[...halteku]")==([] if sabar==3 else ['Kp. Melayu Kecil','Flyover Kp. Melayu','Kp. Melayu Besar'])
        assert judul in pg.inner_text('#slot') and pg.evaluate("[D.henti,D.buka]")==['turun' if sabar==3 else 'result',1]; assert not pg.errs,pg.errs

def route_board(b): # papan rute, LED, papan halte, dan teks selalu nyebut halte yang sama. nggak ada yang jalan sendiri
    for kode,ujungnya,titik,fase in [('5F','Kp. Melayu',11,'turun'),('6K','Karet',17,'sadar'),('6D','St. Tebet',8,'result')]:
        pg=open_page(b,(395,737)); pg.evaluate("k=>{cepat();halte([k,'lega']);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu'});go(s,'seat')}",kode); pg.wait_for_timeout(120)
        assert pg.evaluate("['C','D'].map(i=>[document.querySelector(`#${i} .tujuan`).textContent,document.querySelectorAll(`#${i} .jalur circle`).length])")==[[ujungnya,titik]]*2,kode
        pg.evaluate("""window.log=[];(function f(){if(s.phase!=='seat')return;const x=+document.querySelector('#C .posisi').getAttribute('cx'),c=[...document.querySelectorAll('#C .jalur circle')].map(e=>+e.getAttribute('cx'));
          log.push({di:s.di,stop:s.henti>0,sisa:s.henti/s.lama,x,titik:c[s.di],batas:c[ujung(s)],led:led.text,papan:luarC,teks:$('text').textContent,halte:nama(RUTE[s.on.code][s.di]),
            kota:document.querySelector('#C .lewat').getAttribute('transform'),naik:naik.filter(o=>Math.abs(o.gx.x-o.x)<2).length,isi:[...document.querySelectorAll('#C .jalur circle')].filter(e=>e.getAttribute('fill')!=='#fffaf0').length});requestAnimationFrame(f)})()""")
        pg.until(f"s.phase==={json.dumps(fase)}",40000); log=pg.evaluate("log"); n=pg.evaluate("ujung(s)")
        assert [r['di'] for r in log if r['stop']] and sorted({r['di'] for r in log if r['stop']})==list(range(1,n)),(kode,'ada halte yang kelewat')
        for a,z in zip(log,log[1:]):
            assert z['x']>=a['x']-.05 and z['x']<=z['batas'],(kode,'titiknya mundur atau kebablasan',a,z)
            if a['stop'] and z['stop'] and a['di']==z['di']: assert a['kota']==z['kota'],(kode,'busnya berhenti tapi kotanya jalan')
        for r in log:
            if not r['stop'] or r['sisa']>.95: continue
            assert abs(r['x']-r['titik'])<.2 and r['led']==r['halte'].upper() and r['papan'].replace('|',' ')==r['halte'] and r['teks'].startswith(r['halte']+'. '),(kode,r)
            assert r['isi']==r['di'],(kode,r)
        for i in range(1,n): assert max(r['naik'] for r in log if r['di']==i)==i,(kode,'harusnya nambah satu orang tiap halte',i)
        pg.until("s.t>1300"); assert pg.evaluate("[nama(D.papan),D.buka,s.seat,s.patience]")==[pg.evaluate("nama(RUTE[s.on.code][s.di])"),1,'cuek',3]
        if fase=='result': pg.until("s.t>1500"); assert 'Patung Pancoran' in pg.inner_text('#slot') and 'nggak dilepas' in pg.inner_text('#slot')
        assert not pg.errs,pg.errs

def every_stop(b): # berdiri: berhenti di tiap halte, yang turun antre tap out, baru yang naik masuk dan tap in, yang di depanmu nambah terus, dan nggak ada badan yang nembus
    CATAT="""window.log=[];(function f(){const kotak=e=>{const r=e.getBoundingClientRect();return[r.left,r.top,r.right,r.bottom]};if(s.phase==='lewat')log.push({halte:nama(D.papan),x:D.x,buka:D.buka,henti:s.henti>0,di:s.di,led:led.text,judul:$('title').textContent,sisa:s.henti/s.lama,
      titik:+document.querySelector('#D .posisi').getAttribute('cx'),mestinya:titik(s.on.code,Math.min(s.di,JALUR[s.on.code][2]-1)),papan:kotak(document.querySelector('#D .rute')),atas:$('stage').getBoundingClientRect().top,
      orang:orang.map(o=>({id:'orang'+o.no,rupa:o.rupa??'ibu',x:o.x+o.geser,y:o.y,tempat:o.tempat,jalan:o.gerak,keluar:!!o.pergi,udah:!!o.udah,duduk:o.tempat>=0&&!o.jalan,luar:o.y<SILL,pegang:o.angkat>.95,meleset:(()=>{if(o.angkat<.95)return 0;const a=o.lengan.lastChild.getBoundingClientRect(),g=document.querySelector(`.gantungJauh[data-x="${o.gx}"]`).children[1].getBoundingClientRect();return Math.hypot(a.left+a.width/2-g.left-g.width/2,(a.top+a.height/2-g.bottom))/box.k})(),tipis:+o.e.getAttribute('transform').match(/scale\\(([\\d.]+) ([\\d.]+)/)?.slice(1).reduce((a,b)=>a/b)})),
      tetap:s.on.kind==='padat'?[...sesak.map(o=>[o.x+o.dx.x,o.home]),[emak.dalam.x+(emak.dalam.geser||0),emak.dalam.y]]:[],hijau:$('layarD').getAttribute('fill')==='#2c9a5b'});if(s.phase!=='result')requestAnimationFrame(f)})()"""
    for kode,mulai,tombol,mau in [('6D','desak','#a',['UPT LLHD 2','Puri Casablanca','Kota Kasablanka','Telkom Tebet','Sawo Kecik Raya']),('5F','turun','#b',['Kp. Melayu Kecil','Flyover Kp. Melayu','Kp. Melayu Besar'])]:
        pg=open_page(b,(395,721)); pg.evaluate("([k,f])=>{halte([k,f==='desak'?'padat':'lega']);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu'});if(f==='turun')s.di=ujung(s);go(s,f)}",[kode,mulai]); pg.until("s.t>CFG.pintuMs+60"); pg.tap(tombol); pg.until("s.phase==='lewat'"); pg.evaluate(CATAT)
        pg.until("s.phase==='result'&&s.t>1300",60000); log=pg.evaluate("log"); buka=[r for r in log if r['buka']==1]
        assert list(dict.fromkeys(r['halte'] for r in buka))==mau,('pintunya nggak kebuka di semua halte',list(dict.fromkeys(r['halte'] for r in buka)))
        assert all(abs(r['x'])<1 and r['henti'] and r['led']==r['halte'].upper() and r['judul']==r['halte'] for r in buka if .05<r['sisa']<.95),kode
        assert all(r['buka']==0 for r in log if abs(r['x'])>60),'pintunya kebuka pas busnya jalan'
        # papan rutenya ada, utuh, dan titiknya pas di halte yang disebut
        assert all(a['titik']<=z['titik']+.05 for a,z in zip(log,log[1:])),(kode,'titiknya mundur')
        for r in log: assert not r['henti'] or r['sisa']>.95 or abs(r['titik']-r['mestinya'])<.2,(kode,r['halte'],r['titik'],r['mestinya']); assert r['papan'][0]>=0 and r['papan'][2]<=395 and r['papan'][1]>=r['atas']-1,(kode,r['papan'],r['atas'])
        rame=[]
        for h in mau:
            ini=[r for r in log if r['halte']==h and r['henti']]; semua=[(i,o) for i,r in enumerate(ini) for o in r['orang'] if not o['rupa']=='ibu' or o['keluar']]
            naik={o['id'] for _,o in semua if o['jalan'] and not o['keluar']}; turun={o['id'] for _,o in semua if o['keluar']}; assert len(naik)>=2 and len(turun)>=2,(h,'jangan sendirian',len(naik),len(turun))
            # turun: antre, tap satu-satu, baru keluar. yang naik nunggu semuanya keluar, tap in, baru dapet tempat. tiap tap mesinnya hijau sekali
            for k in turun: pas=[(i,o) for i,o in semua if o['id']==k]; tap=next((i for i,o in pas if o['udah']),None); keluar=next((i for i,o in pas if o['luar']),None); assert tap is not None and keluar is not None and tap<keluar,(h,'keluar tanpa tap out')
            for k in naik: pas=[(i,o) for i,o in semua if o['id']==k]; tap=next((i for i,o in pas if o['udah']),None); duduk=next((i for i,o in pas if o['duduk']),9e9); o=dict(pas).get(tap); assert tap is not None and tap<duduk and abs(o['x']-160)<9 and abs(o['y']-338)<9,(h,'dapet tempat tanpa tap in',o)
            hijau=sum(1 for a,z in zip(ini,ini[1:]) if z['hijau'] and not a['hijau']); assert hijau==len(turun)+len(naik),(h,'mesinnya nyala',hijau,'kali, yang turun',len(turun),'yang naik',len(naik))
            assert max(i for i,o in semua if o['keluar'] and not o['luar'])<=min(i for i,o in semua if o['jalan'] and not o['keluar'] and not o['luar']),(h,'belum abis yang turun, udah ada yang masuk'); rame.append(sum(o['tempat']>=0 for o in ini[-1]['orang']))
        # di kiri kanan pintu ada yang megang gantungan, dan tangannya beneran di gantungannya
        assert max(sum(o['pegang'] for o in r['orang']) for r in log)>=2 and max(o['meleset'] for r in log for o in r['orang'])<14,('pegangannya meleset',max(o['meleset'] for r in log for o in r['orang']))
        assert max(rame)==rame[-1] or rame[-1]>=5,rame; assert mulai=='turun' or rame[0]<rame[-1] and rame[-1]>=5,('harusnya makin penuh',rame)
        dulu=None
        for r in log:
            semua=[(o['x'],o['y'],o['jalan'],o['luar'],o['id']) for o in r['orang']]+[(x,y,False,False,i) for i,(x,y) in enumerate(r['tetap'])]
            for i,m in enumerate(semua):
                for n in semua[i+1:]: dx,dy=abs(m[0]-n[0]),abs(m[1]-n[1]); assert m[3]!=n[3] or max(len(str(m[4])),len(str(n[4])))<=3 or (dx>=44 or dy>=18 if m[2] or n[2] else dx>=30 or dy>=13),(kode,r['halte'],'badannya nembus',m,n)
            for o in r['orang']: assert not(o['tipis']<.8),('gepeng pas muter badan',o)
            ada={o['id']:o for o in r['orang']}; assert len({o['rupa'] for o in r['orang']})==len(r['orang']),(kode,r['halte'],'ada yang kembar',[o['rupa'] for o in r['orang']])
            for i in set(ada)^set(dulu if dulu is not None else ada): o=ada.get(i)or dulu[i]; assert abs(r['x'])>420 or o['x']>560 if o['luar'] else not -45<o['x']<405,(kode,r['halte'],'ada yang nongol atau ilang di depan mata',r['x'],o)
            dulu=ada
        assert not pg.errs,pg.errs; pg.context.close()

def last_stop(b): # Stasiun Tebet: didiemin aja, semua orang tap out dan turun sampai busnya kosong. Main lagi di tengah-tengah tetep bersih. salah bus: yang lain turun dulu, baru kamu
    CATAT="""window.log=[];(function f(){if(['sadar','tapout','result'].includes(s.phase))log.push({fase:s.phase,hijau:$('layarD').getAttribute('fill')==='#2c9a5b',orang:orang.map(o=>({id:o.no,x:o.x+o.geser,y:o.y,jalan:o.gerak,pergi:!!o.pergi,udah:!!o.udah,luar:o.y<SILL}))});requestAnimationFrame(f)})()"""
    ADA="[...$('sesakD').children].filter(e=>e.getAttribute('display')!=='none').length"
    for kind in ['padat','lega']:
        pg=open_page(b,(395,721)); SAMPE="k=>{halte(['6D',k]);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu',desak:k==='padat'?'mundur':null,seat:k==='lega'?'give':null});go(s,'lewat');Object.assign(s,{di:6,maju:.1})}"; pg.evaluate(SAMPE,kind); pg.wait_for_timeout(200); assert pg.st()[0]=='lewat'; awal=pg.evaluate(ADA); pg.evaluate(CATAT)
        pg.until("s.phase==='result'&&!orang.length",25000); pg.wait_for_timeout(300); log=[r for r in pg.evaluate("log") if r['fase']=='result']; semua={o['id'] for r in log for o in r['orang']}
        assert len(semua)>=awal>=7 and pg.evaluate(ADA)==0 and pg.evaluate("[s.phase,D.henti,D.buka,document.querySelectorAll('.struk').length]")==['result','result',1,1],(kind,awal,len(semua),pg.evaluate(ADA))
        hijau=sum(1 for a,z in zip(log,log[1:]) if z['hijau'] and not a['hijau']); assert hijau==len(semua),(kind,'mesinnya nyala',hijau,'kali, orangnya',len(semua))
        dulu={}
        for r in log:
            ada={o['id']:o for o in r['orang']}
            for o in r['orang']: assert not o['luar'] or o['udah'],(kind,'keluar tanpa tap out',o)
            for i in set(dulu)-set(ada): assert dulu[i]['x']>560,(kind,'ilang di depan mata',dulu[i])
            for i,m in enumerate(r['orang']):
                for n in r['orang'][i+1:]: dx,dy=abs(m['x']-n['x']),abs(m['y']-n['y']); assert m['luar']!=n['luar'] or not(m['jalan'] or n['jalan']) or dx>=44 or dy>=16,(kind,'badannya nembus',m,n)
            dulu=ada
        # main lagi pas orangnya masih antre: ronde berikutnya nggak kebawa apa-apa
        assert not pg.errs,pg.errs; pg.context.close(); pg=open_page(b,(395,721)); pg.evaluate(SAMPE,kind); pg.until("s.phase==='result'&&s.t>3000"); assert pg.evaluate("orang.length&&D.bubar"); pg.tap('#a'); assert pg.st()[0]=='wait'
        pg.evaluate("halte(['6D','padat']);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu'});go(s,'desak')"); pg.until("s.t>CFG.pintuMs+60"); assert pg.evaluate("[orang.length,D.bubar,"+ADA+",el.ibuDalam.getAttribute('display')]")==[0,False,pg.evaluate("sesak.length")+1,'inline'],pg.evaluate("[orang.length,D.bubar,"+ADA+"]")
        assert not pg.errs,pg.errs; pg.context.close()
    pg=open_page(b,(395,721)); pg.evaluate("halte(['6K','lega']);Object.assign(s,{on:s.wave[0],paid:true,bayar:'kartu',seat:'give'});go(s,'lewat');Object.assign(s,{di:2,maju:.8})"); pg.evaluate(CATAT)
    pg.until("s.phase==='sadar'"); tahan(pg); pg.until("s.phase==='result'&&s.t>900"); log=[r for r in pg.evaluate("log") if r['fase'] in('sadar','tapout')]; turun={o['id'] for r in log for o in r['orang'] if o['pergi']}
    assert len(turun)==2 and sum(1 for a,z in zip(log,log[1:]) if z['hijau'] and not a['hijau'])==2 and all(o['luar'] for o in log[-1]['orang'] if o['pergi']),turun
    assert float(re.search(r'\(([-\d.]+)',pg.get_attribute('#nungguLuar','transform')).group(1))<60 and pg.inner_text('#title')=='Turun di Plaza Festival.' and not pg.errs,pg.errs

def tap_out(b): # kamu turun: antre dulu, tempelin alat yang tadi dipakai bayar, TIT, baru keluar pintu
    KOTAK="id=>{const r=$(id).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}"; MULAI="([k,x])=>{halte([k,'padat']);Object.assign(s,{on:s.wave[0],paid:true,desak:'mundur'},x);s.di=ujung(s);go(s,k==='5F'?'turun':'sadar')}"
    for size,bayar,alat,kode in [((395,721),'kartu','gKartu','5F'),((320,568),'hp','gHp','5F'),((412,915),'qr','gQr','6K')]:
        pg=open_page(b,size); pg.evaluate(MULAI,[kode,{'bayar':bayar}]); bawah=size[1]-230
        if kode=='5F':
            pg.until("s.t>=CFG.pintuMs"); pg.evaluate("$('a').click()"); pg.wait_for_timeout(50); assert pg.st()[0]=='tapout' and pg.inner_text('#title')=='Antre dulu' and not pg.is_visible('#a'),pg.st()
        pg.until("s.phase==='tapout'&&s.t>=s.jeda+1000"); assert pg.inner_text('#a')=='Tahan' and not pg.is_visible('#b') and pg.inner_text('#title')=='Tap out dulu'
        # mesinnya gede, di tengah, dan nggak ada orang di depannya. alat yang dipegang cuma yang tadi dipakai naik
        x1,y1,x2,y2=pg.evaluate(KOTAK,'cincinD'); cx,cy=(x1+x2)/2,(y1+y2)/2; assert x2-x1>36 and .3*size[0]<cx<.7*size[0] and cy<bawah,(size,x1,y1,x2,y2)
        halang=pg.evaluate("([x,y])=>[...$('sesakD').children].filter(e=>e.getAttribute('display')!=='none').map(e=>e.getBoundingClientRect()).filter(r=>r.left<x&&r.right>x&&r.top<y&&r.bottom>y).length",[cx,cy]); assert halang==0,(size,halang)
        assert pg.evaluate("['gKartu','gHp','gQr'].filter(i=>$(i).getAttribute('display')!=='none')")==[alat] and pg.evaluate("el.tangan.parentNode.id")=='slotTangan'
        # cuma kesentuh: ulang, nggak dihukum
        pg.down(200,bawah); pg.wait_for_timeout(350); pg.up(); pg.wait_for_timeout(60); assert pg.st()==['tapout',3,'short'] and pg.inner_text('#title')=='Ditahan, ya',pg.st()
        pg.down(200,bawah); pg.wait_for_timeout(560); assert pg.inner_text('#a')=='Jangan dilepas…' and not pg.inner_text('#title').startswith('Jalan'); a1,b1,a2,b2=pg.evaluate(KOTAK,alat); assert a1<cx+14 and a2>cx-14 and b1<cy+26 and b2>cy-26,(size,'alatnya nggak nempel',(a1,b1,a2,b2),(cx,cy))
        pg.until("s.phase==='pamit'"); pg.up(); pg.wait_for_timeout(60); assert pg.evaluate("[$('layarD').getAttribute('fill'),$('tulisanD').textContent]")==['#2c9a5b','OK']
        pg.until("s.phase==='result'&&s.t>900"); assert ('Anak Trotoar' if kode=='5F' else 'Salah Bus') in pg.inner_text('#slot') and pg.st()[1]==3 and pg.evaluate("el.slotTangan.getAttribute('display')")=='none'
        # ronde berikutnya: tangannya udah balik ke mesin deket supir
        pg.evaluate("halte(['6D','padat'])"); pg.wait_for_timeout(60); pg.evaluate("s.on=s.wave[0];go(s,'tap')"); pg.wait_for_timeout(900); a1,b1,a2,b2=pg.evaluate(KOTAK,'tangan'); assert pg.evaluate("el.tangan.parentNode===el.B") and 0<a1<size[0] and b1<size[1]; assert not pg.errs,pg.errs; pg.context.close()
    # udah nahan dari pas masih antre: begitu giliranmu langsung kebaca. pakai keyboard juga bisa
    pg=open_page(b); pg.evaluate(MULAI,['5F',{'bayar':'kartu'}]); pg.until("s.t>=CFG.pintuMs"); pg.evaluate("$('a').click()"); pg.down(200,420); assert pg.evaluate("s.t<s.jeda&&!s.holding"); pg.until("s.phase==='pamit'",4000); pg.up(); assert pg.evaluate("[s.turun,s.patience]")==['jalan',3]
    pg.evaluate(MULAI,['5F',{'bayar':'kartu'}]); pg.until("s.t>CFG.pintuMs+40"); pg.tap('#a'); pg.until("s.phase==='tapout'&&s.t>=s.jeda+60"); pg.keyboard.down(' '); pg.until("s.phase==='pamit'",3000); pg.keyboard.up(' '); assert pg.evaluate("s.turun")=='jalan' and not pg.errs,pg.errs
    # nyelonong: langsung jalan, tangannya nggak keluar
    pg=open_page(b); pg.evaluate(MULAI,['5F',{'paid':False,'bayar':None}]); pg.until("s.t>CFG.pintuMs+40"); pg.tap('#a'); pg.wait_for_timeout(300); assert pg.st()[0]=='pamit' and 'nggak tap out' in pg.inner_text('#text') and pg.evaluate("el.slotTangan.getAttribute('display')")=='none'
    # udah giliranmu tapi didiemin: diingetin, pintunya nutup, terus kebawa muter
    pg.evaluate(MULAI,['5F',{'bayar':'hp'}]); pg.evaluate("window.kata=[];new MutationObserver(l=>l.forEach(m=>m.addedNodes.forEach(n=>kata.push(n.textContent)))).observe($('pops'),{childList:true})"); pg.until("s.t>CFG.pintuMs+40"); pg.tap('#a'); pg.until("s.phase==='tapout'&&s.t>=s.jeda"); pg.evaluate("window.mulai=performance.now()"); pg.until("s.phase==='pamit'",8000)
    lama=pg.evaluate("performance.now()-mulai"); assert 4700<lama<5500 and pg.evaluate("[s.turun,s.patience]")==['muter',2] and 'Pintunya ditutup, ya!' in pg.evaluate("kata"),lama; pg.until("s.phase==='lewat'"); assert pg.evaluate("D.buka")==0 and pg.evaluate("Math.abs(zoomD.x-1)<.25&&keMesin.x<.05") and not pg.errs,pg.errs

def pretend_sleep(b): # merem: matanya nutup, ngintip tiap berhenti, dan nggak pindah scene di tengah jalan
    pg=open_page(b,(395,721)); pg.evaluate("halte(['6D','lega']);Object.assign(s,{on:s.wave[0],desak:null,seat:null});go(s,'seat')"); pg.until("s.t>500"); pg.tap('#b'); pg.until("s.phase==='lewat'"); pg.evaluate("rekam('[s.phase,s.di,s.henti>0,lids.x,Math.abs(kamar.C.x)<1]')")
    pg.evaluate("catatan.length"); pg.until("s.phase==='result'",45000); log=[r for r in pg.evaluate("catatan") if r[0]=='lewat']; assert all(r[4] for r in log),'pindah scene di tengah jalan'
    for i in sorted({r[1] for r in log if r[2]})[1:-1]: assert min(r[3] for r in log if r[1]==i and r[2])<.6,('nggak ngintip',i)
    assert max(r[3] for r in log)>1.05 and not pg.errs,pg.errs

def front_bus_first(b): # dua bus: yang depan selalu pergi duluan, dan nggak pernah ketabrak
    pg=open_page(b); pg.evaluate("halte(['5F','padat'],['6D','lega']);s.t=CFG.seeMs;aim(s,1);sampe()"); pg.until("s.phase==='war'"); pg.evaluate("rekam('[ekorX,busX,s.phase]')")
    shove(pg); pg.until("s.phase==='tap'"); log=[(e,x) for e,x,f in pg.evaluate("catatan") if f in('aboard','ride')]
    assert all(x>=e-.5 for e,x in log if e>-760),('busnya nabrak',log)
    depan=next(i for i,(e,_) in enumerate(log) if e<-5); belakang=next(i for i,(_,x) in enumerate(log) if x<-5); assert belakang-depan>=10,(depan,belakang)
    assert log[belakang][0]<-300,('bus depannya belum jauh',log[belakang])
    assert min(x for _,x in log)<-852,'buntutnya masih keliatan pas ganti scene'
    # dua-duanya bukan busku: bus depan lewat, bus belakang nyusul
    pg.evaluate("halte(['5F','lega'],['6K','lega']);sampe();s.wave.forEach(b=>Object.assign(b,{line:0,sibuk:900-CFG.sepiMs}))"); pg.until("s.phase==='pass'"); pg.evaluate("rekam('[tampil.code,busX,s.phase]')")
    pg.until("s.phase==='wait'&&s.t>200"); log=[(k,x) for k,x,f in pg.evaluate("catatan") if f=='gone']; kode=[k for k,_ in log]; ganti=kode.index('6K')
    assert set(kode[:ganti])=={'5F'} and set(kode[ganti:])=={'6K'} and log[ganti-1][1]<-600 and log[ganti][1]>300 and log[-1][1]<-832,(ganti,log[ganti-1:ganti+1],log[-1])
    assert not pg.errs,pg.errs

def clean_buttons(b): # isi oranye cuma ada pas rebutan pintu dan pas nahan kartu. dulu sisanya kebawa ke "Maju"
    pg=open_page(b); isi=lambda:pg.evaluate("+$('a').style.getPropertyValue('--p')||0")
    for akhir in ['jeblak','batal']:
        pg.evaluate("halte(['6D','padat']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'&&s.t>500"); pg.until("s.power=70,+$('a').style.getPropertyValue('--p')>.5") # ditunggu sampai digambar; di mesin lemot 60 md belum tentu dapet satu frame
        pg.evaluate("rekam('[s.phase,s.holding,$(\"a\").hidden,+$(\"a\").style.getPropertyValue(\"--p\")||0]')")
        if akhir=='batal': pg.tap('#b'); pg.until("s.phase==='pass'"); pg.wait_for_timeout(80)
        else: pg.evaluate("Object.assign(s.wave[0],{room:0,sibuk:-9e9})"); pg.until("s.phase==='wait'&&!$('a').hidden"); pg.wait_for_timeout(80)
        assert isi()==0,(akhir,pg.inner_text('#a'),isi()); assert not [x for x in pg.evaluate("catatan") if x[0] not in('war','tap') and not x[2] and x[3]]
    # tombol yang munculnya telat tetep masuk pakai animasi, bukan nongol tiba-tiba
    pg.evaluate("loncat('desak')"); pg.until("!$('a').hidden"); assert pg.evaluate("$('a').getAnimations().length")>0
    assert not pg.errs,pg.errs

def calm_tap_screen(b): # layar tap nggak boleh kedip atau geser sendiri
    pg=open_page(b,(395,722))
    for alat in ['kartu','hp','qr']:
        pg.evaluate("a=>{loncat('tap');Object.assign(s,{seat:null,paid:null,alat:a})}",alat); pg.wait_for_timeout(700)
        n=pg.evaluate("""()=>new Promise(ok=>{const A={},n={},liat=(k,v)=>{if(k in A&&A[k]!==v)n[k]=(n[k]||0)+1;A[k]=v},t0=performance.now();let y;
          (function f(){const R=document.createRange();for(const x of document.querySelectorAll('#alat button')){R.selectNodeContents(x);const r=R.getBoundingClientRect();liat('tab',(A.tab=A.tab,x.dataset.alat)+'');liat('letak '+x.dataset.alat,Math.round(r.left)+','+Math.round(r.top)+x.textContent)}
            for(const i of['title','text','lcd1','lcd2'])liat(i,$(i).textContent);liat('led',led.text);liat('tombol',['a','b'].map(i=>$(i).hidden+$(i).textContent+$(i).disabled).join());
            liat('silau',+$('cahaya').getAttribute('opacity')>.3);const m=$('tangan').getAttribute('transform').match(/translate\\(([-\\d.]+) ([-\\d.]+)/);if(y!==undefined&&Math.abs(m[2]-y)>2.2)n.tangan=(n.tangan||0)+1;y=+m[2];
            if(performance.now()-t0<6500)requestAnimationFrame(f);else{delete n.tab;ok(n)}})()})""")
        boleh={'silau'} if alat=='qr' else set(); assert set(n)<=boleh,(alat,'berubah sendiri',n)
    # gagal atau diingetin supir: tombolnya tetep di tempat dan tetep bisa dipencet
    for js,fase in [("gagal(s,'lepas')",'fail'),("s.ketauan=1;go(s,'caught')",'caught')]:
        pg.evaluate("loncat('tap');Object.assign(s,{seat:null,paid:null})"); pg.wait_for_timeout(300); pg.evaluate(f"rekam('$(\"a\").hidden||$(\"b\").hidden||$(\"b\").disabled||$(\"alat\").hidden');{js}"); pg.until("s.phase==='tap'"); pg.wait_for_timeout(100); assert not any(pg.evaluate("catatan")),fase
    # kepeleset di sela tombol alat: jangan dianggep nempel kartu
    x,y=pg.evaluate("(()=>{const r=$('alat').getBoundingClientRect();return [r.left+r.width/2,r.top-5]})()"); pg.down(x,y); pg.wait_for_timeout(120); assert pg.evaluate("s.holding") is False; pg.up()
    assert not pg.errs,pg.errs

PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAACCAIAAADwyuo0AAAAEElEQVR4nGP4z8AARwzEcQCukw/x0F8jngAAAABJRU5ErkJggg==') # gambar merah kecil
def pocket(b): # isi kantong: kebuka dari awal, dihias, kebawa ke tangan, dan masih ada besoknya
    ctx=b.new_context(viewport={'width':395,'height':722},has_touch=True); pg=ctx.new_page(); errs=[];reqs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None); pg.on('request',lambda r:reqs.append(r.url))
    ev=pg.evaluate; dompet=lambda:ev("JSON.parse(JSON.stringify(s.dompet))"); buka=lambda:(pg.tap('#b'),pg.wait_for_timeout(700))
    pg.goto(URL); pg.wait_for_selector('#b'); assert pg.inner_text('#b')=='Isi kantong' and not pg.is_visible('#kantong'); buka(); assert ev("s.phase")=='kantong' and pg.is_visible('#kantong')
    pg.tap('#warna button:nth-child(3)'); pg.tap('#pola button:nth-child(4)'); pg.tap('#nama'); pg.keyboard.type('Abil <3'); pg.keyboard.press('Enter'); assert pg.input_value('#nama')=='Abil 3'
    pg.tap('#balik'); pg.wait_for_timeout(100); pg.tap('#warna button:nth-child(5)'); d=dompet(); assert [d['depan']['w'],d['depan']['p'],d['belakang']['w'],d['nama']]==[2,3,4,'Abil 3'],d
    # foto dari galeri: dikecilin, cuma buat sisi yang lagi keliatan, nggak dikirim ke mana-mana
    with pg.expect_file_chooser() as fc: pg.tap('#pola button:nth-child(6)')
    fc.value.set_files({'name':'a.png','mimeType':'image/png','buffer':PNG}); pg.wait_for_function("s.dompet.belakang.foto"); pg.wait_for_timeout(150)
    d=dompet(); assert d['belakang']['foto'].startswith('data:image/jpeg') and d['depan']['foto']=='' and 'cuma disimpen di HP' in pg.inner_text('#text')
    with pg.expect_file_chooser() as fc: pg.evaluate("$('foto').click()")
    fc.value.set_files({'name':'b.jpg','mimeType':'image/jpeg','buffer':b'bukan gambar'}); pg.wait_for_timeout(300); assert 'nggak kebaca' in pg.inner_text('#text') and dompet()['belakang']['foto']==d['belakang']['foto']
    # alat minimal satu, top up ada batasnya
    for i in (2,3,4): pg.tap(f'#bawa button:nth-child({i})')
    pg.wait_for_timeout(80); assert dompet()['alat']==['qr'] and pg.inner_text('#text')=='Minimal bawa satu.'
    pg.tap('#bawa button:nth-child(2)')
    for _ in range(4): pg.tap('#topup')
    pg.wait_for_timeout(80); assert dompet()['saldo']==5 and 'Udah penuh' in pg.inner_text('#text') and pg.inner_text('#saldo')=='Saldo cukup 5x naik'
    # tutup, buka lagi: masih sama. yang udah pernah main nggak ngulang ronde gampang
    lama=dompet(); pg.reload(); pg.wait_for_selector('#a'); baru=dompet(); assert {**baru,'lama':0}=={**lama,'lama':0} and baru['lama'] and ev("[mudah(s),s.alat,punya(s).join()]")==[False,'kartu','kartu,qr']
    # kartunya kebawa ke tangan, dan abis TIT keliatan belakangnya
    ev("s.wave=nextWave(s);s.on=Object.assign(s.wave[0],{code:'6D',kind:'padat'});go(s,'tap')"); pg.wait_for_timeout(250); assert ev("[...$('gKartu').children].map(e=>e.getAttribute('display'))")==['inline','none'] and 'Abil 3' in ev("$('gKartu').textContent") and ev("$('gKartu').children[1].querySelector('image').getAttribute('href')===s.dompet.belakang.foto")
    ev("holdStart(s)"); pg.wait_for_function("s.phase==='paid'&&s.t>540"); assert ev("[...$('gKartu').children].map(e=>e.getAttribute('display'))")==['none','inline']; assert json.loads(ev("localStorage.getItem('tjan-kantong')"))['saldo']==4
    ev("s.desak='mundur';go(s,'result')"); pg.wait_for_function("s.t>1200"); assert 'Abil 3' in pg.inner_text('#slot')
    # dari struk balik ke kantong, foto dihapus beneran, terus berangkat
    buka(); pg.wait_for_function("!document.querySelector('.struk')",timeout=3000); assert ev("[s.phase,s.round]")==['kantong',2]; pg.tap('#balik'); pg.wait_for_timeout(100); pg.tap('#pola button:nth-child(6)'); pg.wait_for_timeout(80); assert dompet()['belakang']['foto']=='' and 'data:image' not in ev("localStorage.getItem('tjan-kantong')")
    pg.tap('#a'); assert ev("s.phase")=='wait'
    assert not errs,errs; assert not [r for r in reqs if not r.startswith(('file:','data:','blob:'))],reqs; ctx.close()
    # HP yang nggak ngizinin nyimpen, atau simpanannya rusak: tetep bisa main
    for js in ["for(const k of['getItem','setItem'])Storage.prototype[k]=()=>{throw new Error('diblokir')}","localStorage.setItem('tjan-kantong','{rusak')"]:
        ctx=b.new_context(viewport={'width':360,'height':560},has_touch=True); ctx.add_init_script(js); pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.goto(URL); pg.tap('#b'); pg.wait_for_timeout(600); pg.tap('#warna button:nth-child(2)'); pg.wait_for_timeout(60)
        assert ('nggak ngizinin' in pg.inner_text('#text'))==('blokir' in js); assert pg.evaluate("s.dompet.depan.w")==1; pg.tap('#a'); assert pg.evaluate("s.phase")=='wait' and not errs,errs; ctx.close()

def keyboard(b):
    pg=open_page(b); pg.focus('#a'); pg.keyboard.press('Enter'); assert pg.st()[0]=='wait'
    pg.until("s.t>1500"); pg.keyboard.press('Enter'); assert pg.evaluate("s.pick")==0
    pg.until("s.phase==='war'")
    for _ in range(60):
        if pg.st()[0]!='war': break
        pg.keyboard.press('Space')
    assert pg.st()[0]=='aboard',pg.st()
    pg.until("s.phase==='tap'"); pg.keyboard.down('Space'); pg.until("s.phase==='paid'"); pg.keyboard.up('Space')
    # tombol yang ilang terus muncul lagi: fokusnya balik, jadi Enter aja cukup
    pg.until("s.phase==='desak'&&s.t>CFG.pintuMs+80"); pg.keyboard.press('Enter'); assert pg.evaluate('[s.phase,s.desak]')==['settle','mundur']
    pg.until("s.phase==='lewat'&&s.t>CFG.lockMs+80"); pg.keyboard.press('Enter'); assert pg.evaluate('s.cepet')
    pg.until("s.phase==='result'&&s.t>800",30000); pg.keyboard.press('Enter'); assert pg.st()[0]=='wait',pg.st()
    # ganti alat bayar lewat keyboard: Enter di tab bukan nahan kartu
    pg.evaluate("loncat('tap')"); pg.wait_for_timeout(120); pg.focus('[data-alat=qr]'); pg.keyboard.press('Enter'); assert pg.evaluate('[s.alat,s.holding]')==['qr',False]
    assert not pg.errs,pg.errs

def calm_mode(b):
    pg=open_page(b,reduced_motion='reduce'); pg.evaluate("halte(['6D','lega']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'")
    for _ in range(4): pg.touchscreen.tap(180,380)
    pg.wait_for_timeout(50)
    assert pg.evaluate("Math.abs(cam.x.x)+Math.abs(cam.y.x)+Math.abs(cam.r.x)")==0
    assert pg.evaluate("s.power")>0 and not pg.errs

def layout(b):
    for size in SIZES:
        pg=open_page(b,size)
        for phase in ['start','kantong','wait1','wait2','siap','pass','war','war:penuh','shut','shut:penuh','gone','ride','tap','tap:hp','tap:qr','tap:kosong','fail','paid','slip','caught','seat','desak','settle','lewat','turun','tapout','pamit','sadar','result']:
            pg.evaluate("f=>{const[a,x]=f.split(':');loncat(a);if(x==='kosong')s.kosong=true;else if(x==='penuh'){s.pick=0;s.wave[0].room=0;if(a==='shut')s.note='full'}else if(x)pilih(s,x);if(a==='desak'||a==='turun')s.t=CFG.pintuMs}",phase); pg.wait_for_timeout(550)
            if phase in('seat','desak','settle','lewat','turun'): pg.until("Math.min(Math.abs(kamar.C.x),Math.abs(kamar.D.x))<3")
            bad=pg.evaluate("""phase=>{const out=[],box=e=>e.getBoundingClientRect(),c=box($('copy')),luar=LUAR.includes(s.phase);
              for(const id of['title','text']){const r=box($(id));if(r.top<c.top-1||r.bottom>c.bottom+1)out.push(id+' keluar kotak')}
              for(const b of document.querySelectorAll('.btn:not([hidden])')){const r=document.createRange();r.selectNodeContents(b.firstChild);if(box(r).width>b.clientWidth-10)out.push(b.innerText+' kepanjangan');if(box(b).bottom>innerHeight)out.push('tombol kepotong')}
              const tab=[...document.querySelectorAll('#alat:not([hidden]) button')];if(tab.length!==(['tap','fail','caught'].includes(s.phase)?3:0))out.push('tab alat bayar: '+tab.length);
              for(const b of tab){const r=box(b);if(r.height<(innerHeight>620?44:32)||r.bottom>box($('a')).top+2&&!$('a').hidden||b.scrollWidth>b.clientWidth)out.push(b.innerText+' kekecilan, kepanjangan, atau ketutup')}
              if(s.phase==='kantong'){ // semua pilihan keliatan utuh, nggak ketutup tombol, dan kartunya nggak kekecilan
                const dasar=box($('a')).top,atas=c.bottom;for(const e of document.querySelectorAll('#saku button,#saku b,#kartuku')){const r=box(e);if(r.bottom>dasar||r.top<atas-1||r.left<0||r.right>innerWidth||e.scrollWidth>e.clientWidth+1&&e.id!=='kartuku')out.push((e.id||e.textContent||e.ariaLabel)+' nggak muat')}
                for(const e of document.querySelectorAll('#saku button')){const r=box(e);if(r.height<(innerHeight>620?44:innerHeight>430?38:28)||r.width<28)out.push('kekecilan '+(e.ariaLabel||e.textContent))}
                if(box($('kartuku')).width<150||box($('nama')).bottom>box($('saku')).top&&innerHeight>430)out.push('kartu kekecilan atau namanya ketutup saku')}
              if(document.documentElement.scrollWidth>innerWidth)out.push('bisa digeser ke samping');
              if(luar&&s.phase!=='start'&&s.phase!=='kantong'){ // tujuan selalu keliatan, nggak numpuk sama tulisan lain
                const p=box($('papan'));if(getComputedStyle($('papan')).visibility!=='visible'||p.left<0||p.right>innerWidth||p.height<20)out.push('papan tujuan nggak keliatan');
                for(const id of['sabar','fine','busno','mute']){const r=box($(id));if(r.width&&r.left<p.right&&r.right>p.left&&r.top<p.bottom-1&&r.bottom>p.top+1)out.push('papan nabrak '+id)}
              }
              if(['seat','desak','settle','lewat','turun'].includes(s.phase)&&s.t>400){ // papan rute selalu ada, duduk maupun berdiri, di layar sekecil apa pun
                const id=Math.abs(kamar.C.x)<Math.abs(kamar.D.x)?'C':'D',r=box(document.querySelector('#'+id+' .rute')),p=box($('stage'));if(!r.height||r.top<p.top-1||r.left<0||r.right>innerWidth||r.width<120)out.push('papan rutenya nggak keliatan utuh: '+[r.top,p.top,r.left,r.right].map(Math.round))}
              const animasi=document.getAnimations().filter(a=>$('stage').contains(a.effect?.target)).length;if(animasi)out.push(animasi+' animasi CSS di dalam panggung: di HP bikin satu layar ngedip');
              return out}""",phase)
            assert not bad,(size,phase,bad)
        # semua omongan sepanjang jalan muat di kotaknya, dan di HP muat satu baris biar judulnya nggak naik turun
        pg.evaluate("loncat('seat')"); pg.wait_for_timeout(120)
        luber=pg.evaluate("""()=>{const out=[],c=$('copy').getBoundingClientRect(),kata=[];
          for(const k in RUTE)NATAP.forEach((n,i)=>{if(i+1<ujung({on:{code:k},turun:null}))kata.push(['Ada ibu sepuh',nama(RUTE[k][i+1])+'. '+n])});
          for(const m in OBROL)for(const n of OBROL[m])kata.push(['Flyover Kp. Melayu',n]);
          for(const k in RUTE)for(const h of RUTE[k].slice(2)){if(!LEWAT[h]&&!['Stasiun|Tebet','Plaza|Festival'].includes(h))out.push('belum ada omongannya: '+h);kata.push([nama(h),LEWAT[h]||'']);for(const e of ETA)kata.push(['Jalan lagi.',nama(h)+', 5 menit lagi. '+e])}
          const t=$('title').textContent,x=$('text').textContent;let tinggi=0;
          for(const[a,b]of kata){$('title').textContent=a;$('text').textContent=b;const r=$('title').getBoundingClientRect(),q=$('text').getBoundingClientRect();tinggi||=q.height;if(r.top<c.top-1||q.bottom>c.bottom+1)out.push(b+' keluar kotak');if(innerWidth>=360&&q.height>tinggi+2)out.push(b+' jadi dua baris')}
          $('title').textContent=t;$('text').textContent=x;return out}"""); assert not luber,(size,luber)
        # kode bus: kebaca sebelum pintunya kebuka, dan di samping pintu
        pg.evaluate("halte(['6D','padat']);s.t=CFG.comeMs*.62"); pg.wait_for_timeout(450)
        q="el=>{const r=el.querySelector('[data-led=kode]').getBoundingClientRect();return [r.height,r.left,r.right,innerWidth]}"
        h,l,r,w=pg.evaluate(f'({q})(datang[0].el)'); assert h>=(9 if size[1]>430 else 5) and l>=0 and r<=w,(size,'kode dari jauh',h,l,r)
        pg.evaluate("sampe()"); pg.until("s.phase==='pass'&&s.t>500")
        h,l,r,w=pg.evaluate(f'({q})(el.bus)'); assert h>=(16 if size[1]>430 else 9) and l>=0 and r<=w,(size,'kode samping',h,l,r)
        pg.evaluate("s.dompet.nama='Abil Kuningan';loncat('result');s.dompet.nama='Abil Kuninga';printReceipt()"); pg.wait_for_timeout(1500)
        gap=pg.evaluate("$('a').getBoundingClientRect().top-document.querySelector('.struk').getBoundingClientRect().bottom")
        assert gap>=0,(size,'struk ketutup tombol',gap)
        assert not pg.errs,pg.errs
        pg.context.close()

with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=user-gesture-required'])
    semua=[full_round,pick_a_bus,sit_it_out,door_slams,driver_waits,let_go,front_bus_first,naughty_round,three_ways_to_pay,clean_buttons,calm_tap_screen,squeezed_in,wrong_way_round,route_board,every_stop,last_stop,tap_out,pretend_sleep,pocket,keyboard,calm_mode,layout]
    for check in [c for c in semua if not sys.argv[1:] or c.__name__ in sys.argv[1:]]:
        check(b); print('ok',check.__name__)
    b.close()
