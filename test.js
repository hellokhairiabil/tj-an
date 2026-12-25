const fs=require('fs'),test=require('node:test'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/public/index.html','utf8').match(/<script id="logic">([\s\S]*?)<\/script>/)[1];
const G=new Function(src+';return{VERSI,newGame,go,tick,press,aim,holdStart,holdEnd,holdCancel,slip,choose,pilih,topUp,punya,pola,silau,sinyal,dilirik,ending,nextStop,RUTE,MENIT,ARUS,nama,ujung,ngebut,menit,arus,CFG,bukaKantong,bawa,isiSaldo,hias,bacaKantong,tulisKantong,mudah,DOMPET}')();
const C=G.CFG;

// acak yang bisa diulang, biar test yang gagal bisa dicari sebabnya
const seeded=n=>()=>{n=n+0x6D2B79F5|0;let t=Math.imul(n^n>>>15,1|n);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const run=(s,ms)=>{for(let i=0;i<ms;i+=10)G.tick(s,10)};
const until=(s,ok,max=60000)=>{for(let i=0;!ok(s);i+=10){assert.ok(i<max,'nggak kelar-kelar di fase '+s.phase);G.tick(s,10)}};
const at=(phase,extra)=>{const s=G.newGame();G.go(s,phase);return Object.assign(s,extra)};
// di halte, ronde kedua, dengan bus yang ditentuin: halte(1,['6D','padat'],['5F','lega'])
const halte=(seed,...buses)=>{
  const s=G.newGame(2,seeded(seed));G.go(s,'wait');
  s.wave=buses.map(([code,kind],i)=>({...s.wave[0],code,kind,room:C[kind].room,line:C[kind].line,next:C[kind].every[0]+i*30}));
  run(s,C.seeMs);s.ev.length=0;return s;
};
const sampe=s=>until(s,s=>s.phase!=='wait');
// ngetuk sekian kali per detik sampai war-nya kelar
const ketuk=(s,perSec)=>{for(let t=0,n=0;s.phase==='war';t+=10){if(t>=n*1000/perSec){n++;G.press(s)}G.tick(s,10)}return s.phase};
// di dalam bus, ronde kedua, dengan bus yang ditentuin
const naik=(code='6D',kind='padat',extra)=>{const s=G.newGame(2,seeded(7));G.go(s,'wait');Object.assign(s,{on:Object.assign(s.wave[0],{code,kind})},extra);G.go(s,'tap');return s};
// maju sampai kondisinya pas mulai, bukan di tengah-tengah
const pas=(s,fn,mau)=>{while(fn(s.polaT)===mau)G.tick(s,10);while(fn(s.polaT)!==mau)G.tick(s,10)};
const bagus=t=>G.sinyal(t)>=3;
const bayar=(s,alat='kartu')=>{G.pilih(s,alat);if(alat==='hp')pas(s,bagus,true);if(alat==='qr')pas(s,G.silau,false);G.holdStart(s);until(s,s=>!s.holding);return s};

/* ---------- nunggu ---------- */
test('nomor versi di halaman sama dengan di README',()=>{
  assert.match(G.VERSI,/^\d+\.\d+\.\d+$/);assert.ok(fs.readFileSync(__dirname+'/README.md','utf8').includes(`\nVersi: ${G.VERSI}\n`));
});
test('mulai: langsung nunggu, busnya nongol dari jauh',()=>{
  const s=G.newGame();G.press(s);
  assert.equal(s.phase,'wait');assert.ok(s.wave.length>=1);
  run(s,C.comeMs-50);assert.equal(s.phase,'wait');
  run(s,60);assert.equal(s.phase,'pass');
});
test('ronde pertama gampang: bus satu-satu, selalu 6D',()=>{
  for(let seed=0;seed<300;seed++){
    const s=G.newGame(1,seeded(seed));
    for(let i=0;i<5;i++){G.go(s,'wait');assert.deepEqual(s.wave.map(b=>b.code),['6D'])}
  }
});
test('6D paling lama dateng di bus ketiga, dua bus kadang muncul, kodenya beda',()=>{
  let pairs=0,waves=0;const seen=new Set();
  for(let seed=0;seed<400;seed++){
    const s=G.newGame(2,seeded(seed));let miss=0;
    for(let i=0;i<30;i++){
      G.go(s,'wait');waves++;if(s.wave.length===2){pairs++;assert.notEqual(s.wave[0].code,s.wave[1].code)}
      for(const{code}of s.wave){seen.add(code);miss=code==='6D'?0:miss+1;assert.ok(miss<=2,`seed ${seed}: ${miss} bus tanpa 6D`)}
    }
  }
  assert.deepEqual([...seen].sort(),['5F','6D','6K']);
  assert.ok(pairs/waves>.2&&pairs/waves<.4,pairs/waves);
});
test('maju, batal, dan ngebiarin bus lewat nggak dihukum',()=>{
  const s=halte(1,['6K','padat']);
  G.aim(s,0);assert.equal(s.pick,0);run(s,C.dobelMs);G.aim(s,0);assert.equal(s.pick,null);
  sampe(s);assert.equal(s.phase,'pass');
  until(s,s=>s.phase==='gone');run(s,C.beat.gone[1]);
  assert.deepEqual([s.phase,s.patience,s.bus],['wait',3,2]);
});
test('nggak mencet Maju berarti nggak ikut war, walau jarinya kepencet dobel di tombol sebelumnya',()=>{
  // dobel di "Berangkat"
  const a=G.newGame(1,seeded(1));G.press(a);
  for(let t=0;t<C.seeMs-10;t+=10){G.aim(a,0);assert.equal(a.pick,null);G.tick(a,10)}
  // sisa ketukan abis ketinggalan bus
  const b=halte(3,['6D','padat']);G.aim(b,0);sampe(b);until(b,b=>b.phase==='wait');
  G.aim(b,0);run(b,C.seeMs-20);G.aim(b,0);assert.equal(b.pick,null);
  // ujungnya: busnya dateng dan pergi, kamu tetep di tempat
  for(const s of[a,b]){const sabar=s.patience,fase=new Set();until(s,s=>{fase.add(s.phase);return s.phase==='gone'});assert.ok(!fase.has('war'));assert.equal(s.patience,sabar)}
});
test('Maju atau Batal yang kepencet dobel cuma dihitung sekali',()=>{
  const s=halte(1,['6D','padat']);
  G.aim(s,0);run(s,120);G.aim(s,0);assert.equal(s.pick,0,'maju, jangan langsung batal');
  run(s,C.dobelMs);G.aim(s,0);run(s,120);G.aim(s,0);assert.equal(s.pick,null,'batal, jangan maju lagi');
  // pindah ke tombol lain bukan dobel
  const d=halte(1,['5F','lega'],['6D','padat']);G.aim(d,0);run(d,50);G.aim(d,1);assert.equal(d.pick,1);
});
test('dua bus lewat dihitung dua',()=>{
  const s=halte(1,['5F','lega'],['6D','padat']);sampe(s);
  until(s,s=>s.phase==='gone');until(s,s=>s.phase==='wait');assert.equal(s.bus,3);
});
test('makin cepet maju, makin depan posisi awalnya',()=>{
  const start=at=>{const s=halte(1,['6D','padat']);run(s,at-s.t);G.aim(s,0);sampe(s);assert.equal(s.phase,'war');return s.power};
  const [awal,tengah,mepet]=[start(C.seeMs+100),start(C.comeMs-1300),start(C.comeMs-100)];
  assert.ok(awal>tengah&&tengah>mepet,`${awal} ${tengah} ${mepet}`);
  assert.ok(Math.abs(awal-C.head[0])<1);assert.ok(mepet<3);
});
test('ganti pilihan ke bus lain: hitungan majunya mulai lagi',()=>{
  const s=halte(1,['5F','lega'],['6D','padat']);
  G.aim(s,0);run(s,2000);G.aim(s,1);assert.deepEqual([s.pick,s.pickT],[1,0]);
});

/* ---------- war pintu ---------- */
test('orang lain masuk dan ngabisin tempat, nggak pernah minus',()=>{
  const s=halte(3,['6D','padat']);G.aim(s,0);sampe(s);s.ev.length=0;
  const rooms=[s.wave[0].room];
  while(s.phase==='war'){G.tick(s,10);if(rooms.at(-1)!==s.wave[0].room)rooms.push(s.wave[0].room)}
  assert.deepEqual(rooms,[4,3,2,1,0]);assert.equal(s.ev.filter(e=>e==='npc').length,4);
});
test('tempat abis: pintunya masih kebuka, ngetuk terus pun nggak masuk, baru ditutup',()=>{
  for(const perDetik of[0,12]){
    const s=halte(3,['6D','padat']);G.aim(s,0);sampe(s);until(s,s=>!s.wave[0].room);const mulai=s.openT;
    assert.deepEqual([s.phase,s.wave[0].shut,s.patience],['war',false,2],'sabarnya kurang pas penuh, tapi pintunya belum nutup');
    s.ev.length=0;let maks=0,lama=0;
    for(let n=0;s.phase==='war';lama+=10){if(perDetik&&lama>=n*1000/perDetik){n++;G.press(s)}G.tick(s,10);maks=Math.max(maks,s.power)}
    assert.ok(Math.abs(lama-C.penuhMs)<=20,lama);assert.ok(maks<100);assert.deepEqual([s.phase,s.note,s.patience,s.on],['shut','full',2,null]);
    assert.equal(s.ev.includes('mentok'),perDetik>0);assert.ok(!s.ev.includes('shove'));
    run(s,C.beat.shut[1]);assert.deepEqual([s.phase,s.bus,s.patience],['wait',2,2]);
  }
});
test('udah penuh terus nggak jadi: sabarnya tetep kurang satu, nggak dobel',()=>{
  const s=halte(3,['6D','padat']);G.aim(s,0);sampe(s);until(s,s=>!s.wave[0].room);run(s,300);G.aim(s,null);assert.equal(s.phase,'pass');
  G.aim(s,0);assert.equal(s.phase,'pass','bus yang udah penuh nggak bisa disusul');until(s,s=>s.phase==='wait');assert.equal(s.patience,2);
});
test('supirnya nungguin selama kamu masih ngetuk',()=>{
  const s=halte(3,['6D','lega']);G.aim(s,0);sampe(s);
  for(let i=0;i<20;i++){G.press(s);run(s,1000);assert.deepEqual([s.phase,s.wave[0].shut],['war',false],'detik ke-'+i)}
  // berhenti ngetuk: bunyi, terus ditutup. ngetuk lagi pas bunyi, supirnya nungguin lagi
  G.press(s);s.ev.length=0;run(s,C.sepiMs-200);assert.ok(s.ev.includes('warn')&&!s.wave[0].shut);G.press(s);run(s,C.sepiMs-C.warnMs-50);assert.deepEqual([s.phase,s.wave[0].warned],['war',false]);
  until(s,s=>s.phase!=='war');assert.deepEqual([s.phase,s.note,s.patience],['shut','',2]);assert.ok(s.wave[0].room>0);
});
test('pintu nggak pernah ditutup selama masih muat dan masih ada yang antre, dan selalu bunyi dulu',()=>{
  const lama=new Set();
  for(let seed=0;seed<60;seed++){
    const s=G.newGame(2+seed%3,seeded(seed));G.go(s,'wait');sampe(s);s.ev.length=0;let warn=0,slam=0;
    for(let t=0;s.phase==='pass';t+=10){G.tick(s,10);if(s.ev.includes('warn')&&!warn)warn=t;if(s.ev.includes('slam')&&!slam)slam=t;for(const b of s.wave)if(b.shut)assert.ok(!b.room||!b.line,'masih ada yang mau naik')}
    assert.ok(Math.abs(slam-warn-C.warnMs)<=20,`${warn} ${slam}`);lama.add(Math.round(slam/100));
  }
  assert.ok(lama.size>=6,'nutupnya ketebak');
});
test('ngetuk santai tetep bisa naik bus padat kalau maju duluan, kalau nyusul hampir pasti telat',()=>{
  let duluan=0,nyusul=0;const n=300;
  for(let seed=0;seed<n;seed++){
    const a=halte(seed,['6D','padat']);run(a,1200);G.aim(a,0);sampe(a);if(ketuk(a,5)==='aboard')duluan++;
    const b=halte(seed,['6D','padat']);sampe(b);run(b,600);G.aim(b,0);if(ketuk(b,5)==='aboard')nyusul++;
  }
  assert.equal(duluan,n);assert.ok(nyusul/n<.1,nyusul/n);
});
test('bus lega bisa dinaikin walau nyusul',()=>{
  for(let seed=0;seed<100;seed++){const s=halte(seed,['5F','lega']);sampe(s);run(s,900);G.aim(s,0);assert.equal(ketuk(s,4),'aboard')}
});
test('ronde pertama nggak nyekik: 5 ketukan per detik cukup asal maju',()=>{
  for(let seed=0;seed<200;seed++){const s=G.newGame(1,seeded(seed));G.go(s,'wait');run(s,C.comeMs-1500);G.aim(s,0);sampe(s);assert.equal(ketuk(s,5),'aboard',seed)}
});
test('nggak jadi di depan pintu: mundur tanpa hukuman',()=>{
  const s=halte(1,['6K','padat']);G.aim(s,0);sampe(s);run(s,C.lockMs);
  G.aim(s,null);assert.deepEqual([s.phase,s.pick,s.patience],['pass',null,3]);
  until(s,s=>s.phase==='wait');assert.equal(s.patience,3);
});
test('lagi ngetuk cepet terus kepencet "nggak jadi" tetep dihitung ketukan',()=>{
  const s=halte(1,['6D','padat']);G.aim(s,0);sampe(s);run(s,C.lockMs);
  G.press(s);run(s,60);const p=s.power;G.aim(s,null);assert.equal(s.phase,'war');assert.ok(s.power>p);
});
test('naik bus belakang: yang kecatet bus belakang',()=>{
  const s=halte(1,['5F','lega'],['6D','lega']);G.aim(s,1);sampe(s);assert.equal(ketuk(s,6),'aboard');
  assert.deepEqual([s.on.code,s.bus],['6D',2]);
});
test('naik bus belakang pas bus depan masih ada: nunggu dia jalan dulu',()=>{
  const lama=depanUdahPergi=>{const s=halte(1,['5F','lega'],['6D','lega']);G.aim(s,1);sampe(s);if(depanUdahPergi)s.wave[0].shut=true;ketuk(s,8);until(s,s=>s.phase==='ride');const t=s.wave[0];let n=0;while(s.phase==='ride'){G.tick(s,10);n+=10}return n};
  assert.equal(lama(true),C.beat.ride[1]);assert.equal(lama(false),C.beat.ride[1]+C.antreMs);
});
test('dua bus bubar: bus depan pergi, bus belakang ikut lewat, baru nunggu lagi',()=>{
  const lama=(s,fase)=>{until(s,s=>s.phase===fase);let n=0;while(s.phase===fase){G.tick(s,10);n+=10}return n};
  const lewat=(...bus)=>{const s=halte(1,...bus);sampe(s);return s},gagal=(i,...bus)=>{const s=halte(1,...bus);G.aim(s,i);sampe(s);return s};
  assert.ok(C.susulMs>=600);
  assert.equal(lama(lewat(['5F','lega']),'gone'),C.beat.gone[1]);
  assert.equal(lama(lewat(['5F','lega'],['6K','lega']),'gone'),C.beat.gone[1]+C.susulMs);
  assert.equal(lama(gagal(0,['6D','padat']),'shut'),C.beat.shut[1]);
  assert.equal(lama(gagal(0,['6D','padat'],['5F','lega']),'shut'),C.beat.shut[1]+C.susulMs);
});
test('top up abis naik dari dua bus: hitungan busnya tetep bener',()=>{
  for(const[i,kode]of[[0,['6D','6K']],[1,['6K','6D']]]){
    const s=halte(1,[kode[0],'lega'],[kode[1],'lega']);G.aim(s,i);sampe(s);ketuk(s,8);until(s,s=>s.phase==='tap');
    s.dompet.saldo=0;G.holdStart(s);until(s,s=>s.phase==='fail');until(s,s=>s.phase==='tap');run(s,C.lockMs);G.topUp(s);
    assert.equal(s.jeda,0,'busnya udah jauh, nggak ada yang nyusul');until(s,s=>s.phase==='wait');assert.equal(s.bus,3);
  }
});
test('urutan: masuk, pintu nutup, bus jalan, baru scene dalam bus',()=>{
  const s=halte(1,['6D','lega']);G.aim(s,0);sampe(s);ketuk(s,7);
  assert.equal(s.phase,'aboard');run(s,C.beat.aboard[1]);assert.equal(s.phase,'ride');run(s,C.beat.ride[1]);assert.equal(s.phase,'tap');
});

/* ---------- bayar ---------- */
test('kartu: tahan sampai bunyi, saldonya kepotong satu',()=>{
  const s=naik();const saldo=s.dompet.saldo;G.holdStart(s);run(s,C.alat.kartu-20);assert.equal(s.phase,'tap');run(s,30);
  assert.deepEqual([s.phase,s.paid,s.bayar,s.patience,s.dompet.saldo],['paid',true,'kartu',3,saldo-1]);
});
test('hp: cuma jalan pas sinyalnya bagus',()=>{
  const s=naik();G.pilih(s,'hp');pas(s,bagus,true);const t=s.t;G.holdStart(s);until(s,s=>!s.holding);
  assert.deepEqual([s.phase,s.bayar,s.patience],['paid','hp',3]);assert.ok(s.dompet.saldo===C.saldo);
  const g=naik();G.pilih(g,'hp');pas(g,bagus,false);G.holdStart(g);until(g,s=>!s.holding);
  assert.deepEqual([g.phase,g.note,g.patience],['fail','sinyal',2]);
});
test('qr: paling cepet, tapi kena silau langsung gagal',()=>{
  const s=naik();G.pilih(s,'qr');pas(s,G.silau,false);G.holdStart(s);run(s,C.alat.qr+20);
  assert.deepEqual([s.phase,s.bayar],['paid','qr']);
  const g=naik();G.pilih(g,'qr');pas(g,G.silau,true);G.holdStart(g);run(g,C.graceMs+20);
  assert.deepEqual([g.phase,g.note,g.patience],['fail','silau',2]);
  // silau yang dateng di tengah jalan juga gagal
  const m=naik();G.pilih(m,'qr');pas(m,G.silau,false);while(!G.silau(m.polaT+300))G.tick(m,10);G.holdStart(m);until(m,s=>!s.holding);assert.equal(m.note,'silau');
});
test('tiap alat selalu punya waktu yang cukup, dan nunggunya nggak lama',()=>{
  const lebar=(list,ok,butuh)=>{const l=list.filter(([v])=>ok(v)).map(([,ms])=>ms);assert.ok(l.length&&l.every(ms=>ms>=butuh+500),l+' vs '+butuh)};
  lebar(C.sinyal,v=>v>=3,C.alat.hp);lebar(C.silau,v=>!v,C.alat.qr);
  for(const[list,ok]of[[C.sinyal,v=>v<3],[C.silau,v=>v]])assert.ok(list.filter(([v])=>ok(v)).every(([,ms])=>ms<=1500));
  assert.ok(C.alat.qr<C.alat.hp&&C.alat.hp<C.alat.kartu);
});
test('saldo abis: ketauan, sabar turun, dan selalu ada jalan keluar',()=>{
  const kosong=()=>{const s=naik('6D','padat',{dompet:{saldo:0,alat:['kartu']}});G.holdStart(s);until(s,s=>!s.holding);assert.deepEqual([s.phase,s.note,s.patience],['fail','saldo',2]);run(s,C.beat.fail[1]+C.lockMs);return s};
  const a=kosong();G.holdStart(a);assert.equal(a.holding,false,'kartu kosong nggak usah ditempel lagi');
  G.topUp(a);assert.deepEqual([a.phase,a.note,a.on],['gone','topup',null]);run(a,C.beat.gone[1]);
  assert.deepEqual([a.phase,a.bus,a.patience,a.dompet.saldo],['wait',2,2,C.saldo]);
  const b=kosong();while(G.dilirik(b.polaT))G.tick(b,10);G.slip(b);assert.equal(b.phase,'slip');
  const c=kosong();c.dompet.alat.push('hp');bayar(c,'hp');assert.equal(c.phase,'paid');
});
test('gagal atau diingetin supir: alatnya udah bisa diganti tanpa nunggu',()=>{
  const s=naik('6D','padat',{dompet:{saldo:0,alat:['kartu','hp','qr']}});G.holdStart(s);until(s,s=>s.phase==='fail');
  G.pilih(s,'qr');assert.deepEqual([s.phase,s.alat,s.note],['fail','qr','saldo']);
  until(s,s=>s.phase==='tap');assert.equal(s.alat,'qr');pas(s,G.dilirik,true);while(s.t<C.lockMs||!G.dilirik(s.polaT))G.tick(s,10);
  G.slip(s);assert.equal(s.phase,'caught');G.pilih(s,'hp');assert.equal(s.alat,'hp');
  G.go(s,'paid');G.pilih(s,'kartu');assert.equal(s.alat,'hp','udah bayar, nggak usah ganti');
});
test('top up cuma bisa pas ketauan saldonya abis',()=>{const s=naik();run(s,C.lockMs);G.topUp(s);assert.equal(s.phase,'tap')});
test('lepas kecepetan = gagal, sabar turun, bisa ulang',()=>{
  const s=naik();G.holdStart(s);run(s,C.alat.kartu-100);G.holdEnd(s);
  assert.deepEqual([s.phase,s.note,s.patience,s.paid],['fail','lepas',2,null]);
  run(s,C.beat.fail[1]);assert.equal(s.phase,'tap');assert.equal(bayar(s).phase,'paid');
});
test('cuma kesentuh nggak dihukum, alat apa pun, silau sekalipun',()=>{
  for(const alat of['kartu','hp','qr']){
    const s=naik();G.pilih(s,alat);if(alat==='qr')pas(s,G.silau,true);G.holdStart(s);run(s,C.graceMs-50);G.holdEnd(s);
    assert.deepEqual([s.phase,s.patience,s.note],['tap',3,'short'],alat);
  }
});
test('pindah app pas lagi nahan nggak dihukum',()=>{
  const s=naik();G.holdStart(s);run(s,900);G.holdCancel(s);G.holdEnd(s);
  assert.deepEqual([s.phase,s.patience,s.holding],['tap',3,false]);
});
test('ganti alat nggak bisa sambil nahan, dan cuma alat yang dipunya',()=>{
  const s=naik();G.holdStart(s);run(s,300);G.pilih(s,'qr');assert.equal(s.alat,'kartu');G.holdCancel(s);
  G.pilih(s,'qr');assert.equal(s.alat,'qr');G.pilih(s,'sendok');assert.equal(s.alat,'qr');
  const p=G.newGame(1,seeded(1));assert.deepEqual(G.punya(p),['kartu'],'ronde pertama kartu doang');assert.ok(p.dompet.saldo>0);
});

/* ---------- nyelonong ---------- */
test('nyelonong pas supir liat jalan = lolos tanpa bayar',()=>{
  const s=naik();run(s,C.lockMs);while(G.dilirik(s.polaT))G.tick(s,10);G.slip(s);
  assert.deepEqual([s.phase,s.paid,s.patience,s.ketauan],['slip',false,3,0]);
});
test('diingetin supir cukup sekali. nekat lagi? ya udah',()=>{
  for(const dilirik of[true,false]){
    const s=naik();run(s,C.lockMs);while(!G.dilirik(s.polaT))G.tick(s,10);G.slip(s);assert.equal(s.phase,'caught');
    until(s,s=>s.phase==='tap');run(s,C.lockMs);while(G.dilirik(s.polaT)!==dilirik)G.tick(s,10);
    G.slip(s);assert.deepEqual([s.phase,s.paid,s.patience,s.ketauan],['slip',false,3,1]);
  }
});
test('ketauan di spion cuma diingetin: sabar utuh, balik ke mesin',()=>{
  const s=naik();run(s,C.lockMs);while(!G.dilirik(s.polaT))G.tick(s,10);G.slip(s);
  assert.deepEqual([s.phase,s.paid,s.patience,s.ketauan],['caught',null,3,1]);
  run(s,C.beat.caught[1]);assert.equal(s.phase,'tap');
});
test('pas gagal atau lagi diingetin, nyelonong dan top up langsung bisa',()=>{
  const g=naik();G.holdStart(g);run(g,C.graceMs+200);G.holdEnd(g);assert.equal(g.phase,'fail');G.slip(g);assert.equal(g.phase,'fail','sisa ketukan nggak dihitung');
  run(g,C.lockMs);while(G.dilirik(g.polaT))g.polaT+=10;G.slip(g);assert.deepEqual([g.phase,g.paid],['slip',false]);
  const c=naik();run(c,C.lockMs);while(!G.dilirik(c.polaT))G.tick(c,10);G.slip(c);assert.equal(c.phase,'caught');run(c,C.lockMs);G.slip(c);assert.deepEqual([c.phase,c.ketauan],['slip',1]);
  const k=naik('6D','padat',{dompet:{saldo:0,alat:['kartu']}});G.holdStart(k);until(k,s=>s.phase==='fail');run(k,C.lockMs);G.topUp(k);assert.deepEqual([k.phase,k.note],['gone','topup']);
});
test('supirnya jauh lebih sering liat jalan daripada spion',()=>{
  const total=C.supir.reduce((n,[,ms])=>n+ms,0),lirik=C.supir.filter(([v])=>v).reduce((n,[,ms])=>n+ms,0);
  assert.ok(lirik/total<.3,lirik/total);assert.ok(C.supir.filter(([v])=>!v).every(([,ms])=>ms>=1800));
  assert.equal(G.dilirik(0),true,'mulai dengan ngelirik, biar spionnya kebaca');
});

/* ---------- berdiri, duduk, turun ---------- */
test('padat berdiri, lega duduk, habis bayar maupun nyelonong',()=>{
  for(const[kind,fase]of[['padat','desak'],['lega','seat']]){
    const a=bayar(naik('6D',kind));run(a,C.beat.paid[1]);assert.equal(a.phase,fase);
    const b=naik('6D',kind);G.go(b,'slip');run(b,C.beat.slip[1]);assert.equal(b.phase,fase);
  }
});
test('desak-desakan: pilihannya baru bisa habis pintunya kebuka',()=>{
  for(const what of['mundur','diem']){
    const s=naik();G.go(s,'desak');G.choose(s,what);run(s,C.pintuMs-20);G.choose(s,what);assert.equal(s.phase,'desak');
    run(s,20);G.choose(s,what);assert.deepEqual([s.phase,s.desak,s.seat],['settle',what,null]);
    run(s,C.beat.settle[1]);assert.equal(s.phase,'lewat');until(s,s=>s.phase==='result');
  }
});
test('5F: turun di Sawo Kecik Raya atau ikut muter, muter makan sabar',()=>{
  const sampeTurun=(what,extra)=>{
    const s=naik('5F','lega',extra);G.go(s,'seat');run(s,C.lockMs);G.choose(s,'give');until(s,s=>s.phase==='turun');
    run(s,C.pintuMs);G.choose(s,what);assert.equal(s.phase,'pamit');until(s,s=>s.phase==='result');return s};
  const jalan=sampeTurun('jalan'),muter=sampeTurun('muter');
  assert.deepEqual([jalan.patience,muter.patience],[3,2]);assert.notEqual(G.ending(jalan).title,G.ending(muter).title);
  assert.match(G.ending(sampeTurun('muter',{patience:1})).title,/Nyerah/);
});
const giliran=s=>until(s,s=>s.phase!=='tapout'||s.t>=s.jeda),tapout=s=>{giliran(s);G.holdStart(s);until(s,s=>s.phase!=='tapout')};
const mauTurun=(code,extra)=>{const s=naik(code,'lega',{paid:true,bayar:'kartu',seat:'give',...extra});if(code==='5F'){G.go(s,'turun');run(s,C.pintuMs);G.choose(s,'jalan')}else{G.go(s,'sadar');until(s,s=>s.phase!=='sadar')}return s};
test('turun = tap out dulu: nunggu giliran, tahan sampai bunyi, baru keluar pintu',()=>{
  for(const code of['5F','6K']){
    const s=mauTurun(code);assert.equal(s.phase,'tapout');
    if(s.jeda){G.holdStart(s);assert.equal(s.holding,false,'masih ada yang antre di depan')}
    giliran(s);G.holdStart(s);run(s,C.graceMs+200);G.holdEnd(s);assert.deepEqual([s.phase,s.note,s.isi,s.patience],['tapout','short',0,3],'kecepetan: ulang, nggak dihukum');
    s.ev.length=0;G.holdStart(s);run(s,C.tapoutMs-20);assert.equal(s.phase,'tapout');run(s,20);assert.deepEqual([s.phase,s.turun,s.patience],['pamit','jalan',3]);assert.ok(s.ev.includes('keluar'));
    until(s,s=>s.phase==='result');assert.equal(G.ending(s).title,code==='5F'?'Anak Trotoar':'Salah Bus');
  }
});
test('milih turun secepet apa pun, yang antre duluan tetep selesai dulu',()=>{
  const s=mauTurun('5F'),{dateng,tap,antre}=C.tertib;assert.ok(C.pintuMs+s.jeda>=dateng+tap+antre*(G.arus(s)[0]-1)+200);assert.ok(s.jeda<1500,'nunggunya kelamaan');
  const b=naik('5F','lega',{paid:true,bayar:'kartu'});G.go(b,'turun');run(b,5000);G.choose(b,'jalan');assert.deepEqual([b.phase,b.jeda],['tapout',0]);
});
test('yang nyelonong nggak tap in, jadi turunnya nggak tap out',()=>{
  for(const code of['5F','6K']){const s=mauTurun(code,{paid:false,bayar:null});assert.deepEqual([s.phase,s.turun],['pamit','jalan']);until(s,s=>s.phase==='result');assert.equal(s.patience,3)}
});
test('udah giliranmu tapi 5 detik nggak tap: pintunya nutup, kamu kebawa muter. lagi nempel nggak ditutup',()=>{
  const s=mauTurun('5F');giliran(s);run(s,C.mikir.tapout[0]-20);assert.equal(s.phase,'tapout');run(s,40);assert.deepEqual([s.phase,s.turun,s.patience],['pamit','muter',2]);assert.deepEqual(catat(s,'result'),MUTER);
  const b=mauTurun('5F');giliran(b);run(b,C.mikir.tapout[0]-200);G.holdStart(b);run(b,C.tapoutMs);assert.deepEqual([b.phase,b.turun],['pamit','jalan']);
  const k=mauTurun('6K');run(k,60000);assert.equal(k.phase,'tapout','salah bus: supirnya nungguin');tapout(k);assert.equal(k.phase,'pamit');
});
test('6K: nggak ada pilihan, sadarnya di Plaza Festival',()=>{
  const s=naik('6K','lega');G.go(s,'seat');run(s,C.lockMs);G.choose(s,'sleep');until(s,s=>s.phase==='sadar');
  assert.equal(G.nextStop(s),'Plaza Festival');until(s,s=>{assert.equal(G.nextStop(s),'Plaza Festival');return s.phase==='result'});
 assert.match(G.ending(s).title,/Salah Bus/);
});

/* ---------- perjalanan: posisi bus dihitung dari halte, bukan dari waktu ---------- */
const AWAL=['Kuningan 18','UPT LLHD 2'];
const DAFTAR={ // [halte sebelum kamu harus mutusin, tempat mutusin, fasenya]
  '6D':[[...AWAL,'Puri Casablanca','Kota Kasablanka','Telkom Tebet','Sawo Kecik Raya'],'Stasiun Tebet','result'],
  '5F':[[...AWAL,'Puri Casablanca','Kota Kasablanka','Casablanca','Telkom Tebet'],'Sawo Kecik Raya','turun'], // Kota Kasablanka dan Casablanca itu dua halte
  '6K':[AWAL,'Plaza Festival','sadar'],
};
const MUTER=['Kp. Melayu Kecil','Flyover Kp. Melayu','Kp. Melayu Besar'];
const posisi=s=>s.di+s.maju;
// jalanin sampai fasenya ganti ke salah satu yang dituju, catat halte yang disinggahin. posisinya nggak boleh mundur
const catat=(s,...tuju)=>{
  const singgah=[];let p=posisi(s);s.ev.length=0;
  until(s,s=>{for(const e of s.ev.splice(0))if(e==='stop')singgah.push(G.nextStop(s));assert.ok(posisi(s)>=p-1e-9||tuju.includes(s.phase),`mundur di ${s.phase}: ${p} ke ${posisi(s)}`);p=posisi(s);return tuju.includes(s.phase)});
  return singgah;
};
const duduk=(code,extra)=>{const s=naik(code,'lega',{paid:true,bayar:'kartu',...extra});G.go(s,'seat');return s};
const berdiri=code=>{const s=naik(code,'padat',{paid:true,bayar:'kartu'});G.go(s,'desak');run(s,C.pintuMs);G.choose(s,'mundur');return s};
test('tiap bus punya haltenya sendiri: berhenti di semuanya, urut, pas duduk maupun berdiri',()=>{
  for(const[code,[halte,akhir,fase]]of Object.entries(DAFTAR)){
    const a=duduk(code);assert.equal(G.nextStop(a),'Kuningan 18');assert.deepEqual(catat(a,fase),halte,code+' duduk');assert.equal(G.nextStop(a),akhir);
    const b=berdiri(code);assert.deepEqual(catat(b,fase),halte.slice(1),code+' berdiri');assert.equal(G.nextStop(b),akhir);
  }
});
test('5F ikut muter: lewat Kampung Melayu dulu, baru Stasiun Tebet. turun: nggak ke mana-mana lagi',()=>{
  for(const mulai of[duduk,berdiri]){
    const s=mulai('5F');catat(s,'turun');run(s,C.pintuMs);G.choose(s,'muter');assert.deepEqual(catat(s,'result'),MUTER);assert.equal(G.nextStop(s),'Stasiun Tebet');
    const j=mulai('5F');catat(j,'turun');run(j,C.pintuMs);G.choose(j,'jalan');tapout(j);assert.deepEqual(catat(j,'result'),[]);assert.equal(G.nextStop(j),'Sawo Kecik Raya');
  }
});
test('selama belum dipilih, busnya nggak pernah nyelonong ngelewatin halte tujuan',()=>{
  for(const[code,[halte,,fase]]of Object.entries(DAFTAR)){
    const s=duduk(code);let lama=0;
    while(s.phase==='seat'){G.tick(s,10);lama+=10;assert.ok(posisi(s)<=halte.length+1)}
    assert.equal(s.phase,fase);assert.equal(s.di,halte.length+1);
    assert.ok(lama>halte.length*4000&&lama<60000,`${code}: ${lama} ms`); // cukup lama buat mikir, tapi nggak sampai ngantuk
  }
  // urusan bayar selama apa pun, busnya belum nyampe halte pertama
  const t=naik('6D','padat');run(t,60000);assert.deepEqual([t.phase,t.di,G.nextStop(t)],['tap',0,'Kuningan 18']);
});
test('ibunya didiemin sampai tujuan: tetep nyampe, sabar utuh, struknya sendiri',()=>{
  const judul=[true,false].map(paid=>{const s=duduk('6D',{paid});until(s,s=>s.phase==='result');assert.deepEqual([s.seat,s.patience],['cuek',3]);return G.ending(s).title});
  assert.equal(new Set(judul).size,2);
  for(const[code,fase]of[['5F','turun'],['6K','sadar']]){const s=duduk(code);until(s,s=>s.phase===fase);assert.equal(s.seat,'cuek')}
});
test('milih kapan pun di tengah jalan: sisa haltenya tetep dilewatin semua',()=>{
  for(const[code,[halte,,fase]]of Object.entries(DAFTAR))for(const what of['give','sleep'])for(let ms=C.lockMs;ms<44000;ms+=1700){
    const s=duduk(code),singgah=[];
    for(let i=0;i<ms&&s.phase==='seat';i+=10){G.tick(s,10);for(const e of s.ev.splice(0))if(e==='stop')singgah.push(G.nextStop(s))}
    if(s.phase!=='seat')break;
    G.choose(s,what);assert.equal(s.phase,'settle');assert.deepEqual([...singgah,...catat(s,fase)],halte,`${code} ${what} ${ms}`);
  }
});
test('lama jalan antar halte ngikut menit di Google Maps: menit + 1 = detik',()=>{
  for(const code in G.RUTE)assert.equal(G.MENIT[code].length,G.RUTE[code].length-1,code);
  // [menit ke halte berikutnya, lama jalannya di game]
  const ukur=mulai=>code=>{const s=mulai(code),hasil=[];s.ev.length=0;let ms=0,m=0;until(s,s=>{ms+=10;for(const e of s.ev.splice(0)){if(e==='gas'){ms=0;m=G.menit(s)}if(e==='stop'&&m)hasil.push([m,ms])}return['turun','sadar','result'].includes(s.phase)});return hasil};
  for(const mulai of[duduk,berdiri])for(const code of['5F','6D'])for(const[m,ms]of ukur(mulai)(code))assert.ok(Math.abs(ms-(m+1)*1000)<=30,`${code}: ${m} menit jadi ${ms} ms`);
  assert.deepEqual(ukur(berdiri)('6D').map(x=>x[0]),[2,3,5,2]);
});
test('pas berdiri: tiap halte minimal dua orang yang turun dan yang naik, dan berhentinya cukup lama buat antre tap out dan tap in',()=>{
  for(const code in G.RUTE)for(let i=1;i<G.RUTE[code].length;i++){const[turun,naik]=G.arus({on:{code},di:i});assert.ok(turun>=2&&turun<=3&&naik>=2&&naik<=3,`${code} ${i}`)}
  for(const h in G.ARUS)assert.ok(Object.values(G.RUTE).some(r=>r.includes(h)),h);
  const s=berdiri('6D');s.ev.length=0;
  until(s,s=>{for(const e of s.ev.splice(0))if(e==='stop'){const[turun,naik]=G.arus(s),{tap,antre,keluar,masuk,tutup}=C.tertib;assert.equal(s.henti,tap+antre*(turun-1)+keluar+antre*(naik-1)+masuk+tutup);assert.ok(s.henti>=3000&&s.henti<=5000,s.henti)}return s.phase==='result'});
});
test('cepetin: haltenya tetep lengkap, waktunya jauh lebih pendek, dan cuma pas lagi lewat',()=>{
  const waktu=cepet=>{const s=berdiri('6D');G.ngebut(s);assert.equal(s.cepet,false);until(s,s=>s.phase==='lewat');run(s,C.lockMs);if(cepet)G.ngebut(s);let ms=0;const n=[];until(s,s=>{ms+=10;for(const e of s.ev.splice(0))if(e==='stop')n.push(G.nextStop(s));return s.phase==='result'});assert.equal(s.cepet,false);return[ms,n.length]};
  const[biasa,a]=waktu(false),[cepet,b]=waktu(true);assert.deepEqual([a,b],[5,5]);assert.ok(cepet<biasa/3,`${cepet} vs ${biasa}`);assert.ok(biasa>25000&&biasa<45000,`${biasa}`); // sebelumnya 11 detik, kata Abil kecepetan
});
test('kelamaan mikir di pintu: pintunya nutup sendiri, busnya jalan',()=>{
  const a=naik('6D','padat',{paid:true});G.go(a,'desak');run(a,C.mikir.desak[0]-20);assert.equal(a.phase,'desak');run(a,40);assert.deepEqual([a.phase,a.desak],['settle','diem']);
  const b=naik('5F','lega',{paid:true,seat:'give'});G.go(b,'turun');run(b,C.mikir.turun[0]-20);assert.equal(b.phase,'turun');run(b,40);assert.deepEqual([b.phase,b.turun,b.patience],['pamit','muter',2]);
});
test('papan halte nyebut bus yang emang berhenti di situ',()=>{
  const bus=h=>Object.keys(G.RUTE).filter(c=>G.RUTE[c].map(G.nama).includes(h)).join();
  assert.deepEqual(['Kuningan 18','UPT LLHD 2','Puri Casablanca','Kota Kasablanka','Casablanca','Sawo Kecik Raya','Kp. Melayu Besar','Stasiun Tebet','Plaza Festival'].map(bus),['5F,6D,6K','5F,6D,6K','5F,6D','5F,6D','5F','5F,6D','5F','5F,6D','6K']);
});

/* ---------- akhir cerita ---------- */
test('tiap jalan cerita punya akhir sendiri',()=>{
  const E=x=>G.ending({patience:3,on:{code:'6D'},paid:true,ketauan:0,seat:null,desak:null,turun:null,...x}).title,t=[];
  for(const paid of[true,false])for(const x of[{seat:'give'},{seat:'sleep'},{seat:'cuek'},{desak:'mundur'},{desak:'diem'}])t.push(E({paid,...x}));
  t.push(E({ketauan:1,seat:'give'}),E({ketauan:1,paid:false,desak:'diem'})); // ketauan terus bayar, ketauan terus nekat
  t.push(E({on:{code:'5F'},turun:'jalan'}),E({on:{code:'5F'},turun:'muter'}),E({on:{code:'6K'}}),E({patience:0}));
  assert.equal(new Set(t).size,16,t.join(', '));
});
test('sabar abis = nyerah, dari pintu maupun dari bayar',()=>{
  const a=halte(3,['6D','padat']);a.patience=1;G.aim(a,0);sampe(a);until(a,s=>s.phase==='shut');run(a,C.beat.shut[1]);
  const b=naik('6D','padat',{patience:1});G.holdStart(b);run(b,800);G.holdEnd(b);run(b,C.beat.fail[1]);
  for(const s of[a,b]){assert.equal(s.phase,'result');assert.match(G.ending(s).title,/Nyerah/)}
});
test('main lagi mulai dari nol, tapi rondenya nambah dan saldonya kebawa',()=>{
  const s=bayar(naik());run(s,C.beat.paid[1]+C.pintuMs);G.choose(s,'mundur');until(s,s=>s.phase==='result');run(s,C.lockMs);G.press(s);
  assert.deepEqual([s.phase,s.patience,s.bus,s.seat,s.desak,s.turun,s.paid,s.bayar,s.ketauan,s.on,s.round,s.dompet.saldo,s.di,s.maju],['wait',3,1,null,null,null,null,null,0,null,3,C.saldo-1,0,0]);
});

/* ---------- tahan banting ---------- */
test('spam nggak bikin loncat fase',()=>{
  const s=halte(1,['6D','lega']);for(let i=0;i<20;i++)G.press(s);assert.equal(s.phase,'wait');
  G.aim(s,0);sampe(s);for(let i=0;i<80;i++)G.press(s);
  assert.equal(s.phase,'aboard');
  run(s,C.beat.aboard[1]+C.beat.ride[1]);for(let i=0;i<20;i++){G.press(s);G.slip(s);G.topUp(s);G.choose(s,'give')}
  assert.deepEqual([s.phase,s.patience],['tap',3]);
  const r=at('result');for(let i=0;i<20;i++)G.press(r);assert.equal(r.phase,'result');
});
test('pindah app: game diam, bukan loncat',()=>{
  const s=halte(1,['6D','padat']);G.aim(s,0);sampe(s);const t=s.t;G.tick(s,60000);assert.deepEqual([s.phase,s.t],['war',t+50]);
});
test('2000 ronde dimainin ngasal, semuanya nyampe struk',()=>{
  for(let seed=0;seed<2000;seed++){
    const r=seeded(seed),s=G.newGame(1+seed%3,r,{saldo:seed%3,alat:[['kartu'],['kartu','hp','qr'],['qr','hp']][seed>>2&1?1:seed%2*2]}),pilih=[()=>G.press(s),()=>G.press(s),()=>G.aim(s,0),()=>G.aim(s,Math.min(1,s.wave.length-1)),()=>G.aim(s,null),
      ()=>G.holdStart(s),()=>G.holdEnd(s),()=>G.slip(s),()=>G.topUp(s),()=>G.ngebut(s),()=>G.pilih(s,['kartu','hp','qr'][r()*3|0]),()=>G.choose(s,{seat:['give','sleep'],desak:['mundur','diem'],turun:['jalan','muter']}[s.phase]?.[r()*2|0])];
    for(let i=0;s.phase!=='result';i++){
      assert.ok(i<60000,`seed ${seed} mentok di ${s.phase}`);
      if(r()<.12)pilih[r()*pilih.length|0]();G.tick(s,20);
      assert.ok(s.patience>=0&&s.wave.every(b=>b.room>=0));
    }
    assert.ok(G.ending(s).title);
  }
});
test('semua akhir cerita beneran bisa kejadian: keputusannya acak, jarinya waras',()=>{
  const akhir={};
  for(let seed=0;seed<1500;seed++){
    const r=seeded(seed),s=G.newGame(2,r,{saldo:seed%3,alat:['kartu','hp','qr']});G.go(s,'wait');let niat=r()<.4,ngasal=r()<.15;const cuek=r()<.3;if(seed%6===0)s.patience=1;
    for(let i=0;s.phase!=='result';i++){
      assert.ok(i<60000,`seed ${seed} mentok di ${s.phase}`);
      if(s.phase==='wait'&&s.t>2000&&s.pick===null&&r()<.02)G.aim(s,r()*s.wave.length|0);
      else if(s.phase==='war'&&i%8===0)G.press(s);
      else if(s.phase==='tap'&&!s.holding&&s.t>500){
        if(niat){if(r()<.03){G.slip(s);niat=r()<.5}}
        else if(s.kosong&&s.alat==='kartu')r()<.5?G.topUp(s):G.pilih(s,'hp');
        else if(ngasal||s.alat==='kartu'||s.alat==='hp'&&bagus(s.polaT)&&!bagus(s.polaT-30)||s.alat==='qr'&&!G.silau(s.polaT)&&G.silau(s.polaT-30))G.holdStart(s);
        if(r()<.004)G.pilih(s,['kartu','hp','qr'][r()*3|0]);
      }else if(s.phase==='tapout'&&!s.holding)G.holdStart(s);
      else if(['seat','desak','turun'].includes(s.phase)&&s.t>1600&&!(cuek&&s.phase==='seat'))G.choose(s,{seat:['give','sleep'],desak:['mundur','diem'],turun:['jalan','muter']}[s.phase][r()*2|0]);
      G.tick(s,20);
    }
    const{title}=G.ending(s);akhir[title]=(akhir[title]||0)+1;
  }
  assert.equal(Object.keys(akhir).length,16,JSON.stringify(akhir));
  // berdiri harus lebih sering daripada duduk di 6D
  const berdiri=akhir['Ikan Sarden']+akhir['Tiang Bus'],duduk=akhir['Pahlawan 6D']+akhir['Aktor Terbaik']+akhir['Patung Pancoran'];assert.ok(berdiri>duduk*1.4,`${berdiri} vs ${duduk}`);
});

/* ---------- isi kantong ---------- */
const FOTO='data:image/jpeg;base64,/9j/4AAQSkZJRg==';
const kantong=()=>{const s=G.newGame();G.bukaKantong(s);run(s,C.lockMs);return s};
test('kantong: kebuka dari layar awal atau struk, terus langsung berangkat',()=>{
  const s=G.newGame();G.bukaKantong(s);assert.equal(s.phase,'kantong');G.press(s);assert.equal(s.phase,'kantong','ketukan dobel nggak dihitung');
  run(s,C.lockMs);G.press(s);assert.deepEqual([s.phase,s.round],['wait',1]);
  const r=naik();G.go(r,'result');G.bukaKantong(r);assert.equal(r.phase,'result');run(r,C.lockMs);G.bukaKantong(r);
  assert.deepEqual([r.phase,r.round,r.patience,r.on],['kantong',3,3,null]);
  const w=naik();G.bukaKantong(w);assert.equal(w.phase,'tap','lagi di bus nggak bisa buka kantong');
});
test('kantong: alat bisa dipilih, minimal bawa satu',()=>{
  const s=kantong();G.bawa(s,'kartu');G.bawa(s,'qr');assert.deepEqual(s.dompet.alat,['hp']);
  s.ev.length=0;G.bawa(s,'hp');assert.deepEqual([s.dompet.alat,s.ev],[['hp'],['tolak']]);
  G.bawa(s,'kartu');assert.deepEqual(s.dompet.alat,['kartu','hp'],'urutannya tetep');G.bawa(s,'kartu');
  G.press(s);assert.equal(s.alat,'hp');assert.deepEqual(G.punya(s),['hp'],'nggak bawa kartu ya nggak disuruh pakai kartu');
});
test('kantong: top up nambah satu-satu sampai penuh, dan kepake di bus',()=>{
  const s=kantong();s.dompet.saldo=0;for(let i=1;i<=C.saldoMaks;i++){G.isiSaldo(s);assert.equal(s.dompet.saldo,i)}
  s.ev.length=0;G.isiSaldo(s);assert.deepEqual([s.dompet.saldo,s.ev],[C.saldoMaks,['tolak']]);
});
test('kantong: hias depan dan belakang nggak ketuker, nama dibersihin',()=>{
  const s=kantong(),d=s.dompet;G.hias(s,'depan',{w:3});G.hias(s,'belakang',{p:4,foto:FOTO});
  assert.deepEqual([d.depan.w,d.depan.foto,d.belakang.p,d.belakang.foto],[3,'',4,FOTO]);
  G.hias(s,'nama','  <b>Abil & Co\'s kartu');assert.equal(d.nama,'bAbil Cos ka');G.hias(s,'nama','Abil');assert.equal(d.nama,'Abil');
});
test('simpanan: yang disimpen sama dengan yang dibaca, dan nggak ada yang ketinggalan',()=>{
  const s=kantong();G.bawa(s,'qr');G.isiSaldo(s);G.hias(s,'depan',{w:2,p:3});G.hias(s,'belakang',{foto:FOTO});G.hias(s,'nama','Abil');
  const b=G.bacaKantong(G.tulisKantong(s.dompet));assert.deepEqual({...b,lama:false},s.dompet);assert.equal(b.lama,true);
  assert.equal(JSON.parse(G.tulisKantong(s.dompet)).v,1,'ada nomor versinya');
});
test('simpanan rusak atau diutak-atik: selalu jadi kantong yang bener',()=>{
  const polos=G.DOMPET();
  for(const x of[null,'','{','[]','5','{"v":99,"saldo":4}'])assert.deepEqual(G.bacaKantong(x),polos,x);
  const d=G.bacaKantong(JSON.stringify({v:1,saldo:-7,alat:['emas','qr','qr'],nama:'<img onerror=1>',depan:{w:99,p:'x',foto:'https://jahat.example/a.png'},belakang:null}));
  assert.deepEqual([d.saldo,d.alat,d.depan,d.belakang],[0,['qr'],polos.depan,polos.belakang]);assert.ok(!/[<>]/.test(d.nama)&&d.nama.length<=12);
  assert.deepEqual(G.bacaKantong('{"v":1,"alat":[],"saldo":999}').alat,['kartu','hp','qr']);assert.equal(G.bacaKantong('{"v":1,"saldo":999}').saldo,C.saldoMaks);
  assert.equal(G.bacaKantong('{"v":1,"depan":{"foto":"data:image/svg+xml;base64,PHN2Zz4="}}').depan.foto,'','cuma foto biasa');
});
test('yang pernah main nggak usah ngulang ronde gampang. pemain baru tetep dapet',()=>{
  const baru=G.newGame(1,seeded(1)),lama=G.newGame(1,seeded(1),G.bacaKantong(G.tulisKantong(G.DOMPET())));
  assert.deepEqual([G.mudah(baru),G.punya(baru)],[true,['kartu']]);assert.deepEqual([G.mudah(lama),G.punya(lama)],[false,['kartu','hp','qr']]);
  const kode=new Set();for(let i=0;i<60;i++){const s=G.newGame(1,seeded(i),G.bacaKantong('{"v":1}'));G.go(s,'wait');s.wave.forEach(b=>kode.add(b.code))}assert.equal(kode.size,3);
});
