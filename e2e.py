# Main beneran pakai sentuhan di browser ukuran HP. Butuh: pip install playwright && playwright install chromium
import base64,json,pathlib
from playwright.sync_api import sync_playwright

URL=pathlib.Path(__file__).with_name('public').joinpath('index.html').resolve().as_uri()
SIZES=[(320,568),(360,560),(390,760),(412,915),(740,340),(1280,800)]

# bantu: taruh pemain di halte ronde kedua dengan bus pilihan, atau langsung di satu fase
HELP="""
window.halte=(...b)=>{Object.assign(s,newGame(2));go(s,'wait');s.wave=b.map(([code,kind],i)=>({...s.wave[0],code,kind,room:CFG[kind].room,line:CFG[kind].line,openMs:4600,next:700,warned:false,shut:false}))};
window.sampe=()=>{s.t=CFG.comeMs-20};
window.loncat=f=>{halte(['5F','lega'],['6D','padat']);if(f==='start')return Object.assign(s,newGame());if(f==='kantong')return Object.assign(s,newGame()),bukaKantong(s);if(f==='wait1')return void(s.wave.length=1);if(f==='wait2')return void(s.t=3000);
  if(f==='siap')return s.t=3000,aim(s,1);s.pick=1;s.on=s.wave[1];Object.assign(s,{seat:'give',paid:false});if(f==='pass')s.pick=null;if(f==='war'||f==='pass')s.on=null;
  if(['desak','settle','turun','sadar','pamit'].includes(f))Object.assign(s,{seat:null,desak:'mundur'});if(['turun','sadar','pamit'].includes(f))s.on.code=f==='sadar'?'6K':'5F';if(f==='pamit')s.turun='jalan';
  if(f==='paid')Object.assign(s,{paid:true,bayar:'qr'});go(s,f);if(f==='fail')s.note='sinyal'};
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

def shove(pg): # ketuk panggungnya, bukan tombolnya
    for i in range(60):
        if pg.st()[0]!='war': break
        pg.touchscreen.tap(120+i%3*50,380)

def full_round(b):
    pg=open_page(b)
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
    pg.tap('#a'); pg.until("s.phase==='result'&&s.t>1200")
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
    assert pg.evaluate("[...document.querySelectorAll('.tujuan')].map(e=>e.textContent)")==['Karet']
    pg.until("s.t>500"); pg.tap('#a'); pg.until("s.phase==='sadar'&&led.text==='PLAZA FESTIVAL'"); assert 'Plaza Festival' in pg.inner_text('#title')
    pg.until("s.phase==='result'&&s.t>1200")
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
    pg.until("s.phase==='desak'&&s.t>CFG.pintuMs+60"); pg.tap('#b')
    pg.until("s.phase==='result'&&s.t>1200")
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
        pg.tap(tombol); pg.until("s.phase==='settle'&&s.t>1300"); assert pg.evaluate("[D.masuk,D.buka,el.ibuLuar.parentNode.id]")==[masuk,0,'slotDalam' if masuk else 'slotLuar']
        # sampe: pintunya kebuka di Stasiun Tebet
        pg.until("s.phase==='result'&&s.t>1600"); assert judul in pg.inner_text('#slot') and pg.evaluate("[D.henti,D.buka,led.text]")==['result',1,'STASIUN TEBET']; assert not pg.errs,pg.errs

def wrong_way_round(b): # 5F: turun di Sawo Kecik Raya terus jalan, atau ikut muter
    for tombol,sabar,judul in [('#a',3,'Anak Trotoar'),('#b',2,'Wisata Kampung Melayu')]:
        pg=open_page(b); pg.evaluate("loncat('turun');s.paid=true;s.bayar='qr'"); pg.wait_for_timeout(600); assert 'Sawo Kecik' in pg.evaluate("$('papanD').textContent")
        pg.until("s.t>CFG.pintuMs+60"); assert [pg.inner_text('#a'),pg.inner_text('#b')]==['Turun, jalan','Ikut muter']
        pg.tap(tombol); assert pg.st()[:2]==['pamit',sabar],pg.st()
        pg.until("s.phase==='result'&&s.t>1600"); assert judul in pg.inner_text('#slot') and pg.evaluate("[D.henti,D.buka]")==['turun' if sabar==3 else 'result',1]; assert not pg.errs,pg.errs

def front_bus_first(b): # dua bus: yang depan selalu pergi duluan, dan nggak pernah ketabrak
    pg=open_page(b); pg.evaluate("halte(['5F','padat'],['6D','lega']);s.t=CFG.seeMs;aim(s,1);sampe()"); pg.until("s.phase==='war'"); pg.evaluate("rekam('[ekorX,busX,s.phase]')")
    shove(pg); pg.until("s.phase==='tap'"); log=[(e,x) for e,x,f in pg.evaluate("catatan") if f in('aboard','ride')]
    assert all(x>=e-.5 for e,x in log if e>-760),('busnya nabrak',log)
    depan=next(i for i,(e,_) in enumerate(log) if e<-5); belakang=next(i for i,(_,x) in enumerate(log) if x<-5); assert belakang-depan>=10,(depan,belakang)
    assert log[belakang][0]<-300,('bus depannya belum jauh',log[belakang])
    assert min(x for _,x in log)<-852,'buntutnya masih keliatan pas ganti scene'
    # dua-duanya bukan busku: bus depan lewat, bus belakang nyusul
    pg.evaluate("halte(['5F','lega'],['6K','lega']);sampe();s.wave.forEach(b=>b.openMs=900)"); pg.until("s.phase==='pass'"); pg.evaluate("rekam('[tampil.code,busX,s.phase]')")
    pg.until("s.phase==='wait'&&s.t>200"); log=[(k,x) for k,x,f in pg.evaluate("catatan") if f=='gone']; kode=[k for k,_ in log]; ganti=kode.index('6K')
    assert set(kode[:ganti])=={'5F'} and set(kode[ganti:])=={'6K'} and log[ganti-1][1]<-600 and log[ganti][1]>300 and log[-1][1]<-832,(ganti,log[ganti-1:ganti+1],log[-1])
    assert not pg.errs,pg.errs

def clean_buttons(b): # isi oranye cuma ada pas rebutan pintu dan pas nahan kartu. dulu sisanya kebawa ke "Maju"
    pg=open_page(b); isi=lambda:pg.evaluate("+$('a').style.getPropertyValue('--p')||0")
    for akhir in ['jeblak','batal']:
        pg.evaluate("halte(['6D','padat']);s.t=CFG.seeMs;aim(s,0);sampe()"); pg.until("s.phase==='war'&&s.t>500"); pg.evaluate("s.power=70"); pg.wait_for_timeout(60); assert isi()>.5
        pg.evaluate("rekam('[s.phase,s.holding,$(\"a\").hidden,+$(\"a\").style.getPropertyValue(\"--p\")||0]')")
        if akhir=='batal': pg.tap('#b'); pg.until("s.phase==='pass'"); pg.wait_for_timeout(80)
        else: pg.evaluate("s.wave[0].openMs=s.openT"); pg.until("s.phase==='wait'&&!$('a').hidden"); pg.wait_for_timeout(80)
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
    ev("s.wave=nextWave(s);s.on=s.wave[0];go(s,'tap')"); pg.wait_for_timeout(250); assert ev("[...$('gKartu').children].map(e=>e.getAttribute('display'))")==['inline','none'] and 'Abil 3' in ev("$('gKartu').textContent") and ev("$('gKartu').children[1].querySelector('image').getAttribute('href')===s.dompet.belakang.foto")
    ev("holdStart(s)"); pg.wait_for_function("s.phase==='paid'&&s.t>540"); assert ev("[...$('gKartu').children].map(e=>e.getAttribute('display'))")==['none','inline']; assert json.loads(ev("localStorage.getItem('tjan-kantong')"))['saldo']==4
    ev("s.desak='mundur';go(s,'result')"); pg.wait_for_function("s.t>1200"); assert 'Abil 3' in pg.inner_text('#slot')
    # dari struk balik ke kantong, foto dihapus beneran, terus berangkat
    buka(); assert ev("[s.phase,s.round]")==['kantong',2] and not pg.query_selector('.struk'); pg.tap('#balik'); pg.wait_for_timeout(100); pg.tap('#pola button:nth-child(6)'); pg.wait_for_timeout(80); assert dompet()['belakang']['foto']=='' and 'data:image' not in ev("localStorage.getItem('tjan-kantong')")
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
    pg.until("s.phase==='result'&&s.t>800"); pg.keyboard.press('Enter'); assert pg.st()[0]=='wait',pg.st()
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
        for phase in ['start','kantong','wait1','wait2','siap','pass','war','shut','gone','ride','tap','tap:hp','tap:qr','tap:kosong','fail','paid','slip','caught','seat','desak','settle','turun','pamit','sadar','result']:
            pg.evaluate("f=>{const[a,x]=f.split(':');loncat(a);if(x==='kosong')s.kosong=true;else if(x)pilih(s,x);if(a==='desak'||a==='turun')s.t=CFG.pintuMs}",phase); pg.wait_for_timeout(550)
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
              return out}""",phase)
            assert not bad,(size,phase,bad)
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
    for check in [full_round,pick_a_bus,sit_it_out,door_slams,front_bus_first,naughty_round,three_ways_to_pay,clean_buttons,calm_tap_screen,squeezed_in,wrong_way_round,pocket,keyboard,calm_mode,layout]:
        check(b); print('ok',check.__name__)
    b.close()
