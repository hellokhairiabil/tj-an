const fs=require('fs'),test=require('node:test'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/public/index.html','utf8').match(/<script id="logic">([\s\S]*?)<\/script>/)[1];
const G=new Function(src+';return{newGame,go,tick,press,holdStart,holdEnd,holdCancel,slip,choose,guardLooks,ending,CFG}')();

const run=(s,ms)=>{for(let i=0;i<ms;i+=10)G.tick(s,10)};
const at=(phase,extra)=>{const s=G.newGame();G.go(s,phase);return Object.assign(s,extra)};
// maju sampai petugas liat / meleng
const guard=(s,looks)=>{run(s,G.CFG.lockMs);while(G.guardLooks(s.guardT)!==looks)G.tick(s,10)};

test('mulai: nunggu, bus dateng, pintu kebuka',()=>{
  const s=G.newGame();G.press(s);assert.equal(s.phase,'wait');
  run(s,G.CFG.beat.wait[1]);assert.equal(s.phase,'arrive');
  run(s,G.CFG.beat.arrive[1]);assert.equal(s.phase,'war');
});
test('war menang',()=>{
  const s=at('war');for(let i=0;i<13;i++)G.press(s);
  assert.equal(s.phase,'aboard');run(s,G.CFG.beat.aboard[1]);assert.equal(s.phase,'tap');
});
test('war kalah: sabar turun, lanjut ke bus berikutnya',()=>{
  const s=at('war');run(s,G.CFG.doorMs);
  assert.deepEqual([s.phase,s.bus,s.patience],['shut',1,2]);
  run(s,G.CFG.beat.shut[1]);assert.deepEqual([s.phase,s.bus],['wait',2]);
});
test('war bisa dimenangin jempol biasa, nggak bisa asal pelan',()=>{
  const play=perSec=>{const s=at('war');for(let t=0;s.phase==='war';t++){if(t%Math.round(100/perSec)===0)G.press(s);G.tick(s,10)}return s.phase};
  assert.equal(play(6),'aboard');assert.equal(play(4),'shut');
});
test('tahan sampai bunyi = kebayar',()=>{
  const s=at('tap');G.holdStart(s);run(s,G.CFG.holdMs);
  assert.deepEqual([s.phase,s.paid,s.patience],['paid',true,3]);
  run(s,G.CFG.beat.paid[1]);assert.equal(s.phase,'seat');
});
test('lepas kecepetan = gagal, sabar turun, bisa ulang',()=>{
  const s=at('tap');G.holdStart(s);run(s,G.CFG.holdMs-100);G.holdEnd(s);
  assert.deepEqual([s.phase,s.patience,s.paid],['fail',2,null]);
  run(s,G.CFG.beat.fail[1]);assert.equal(s.phase,'tap');
  G.holdStart(s);run(s,G.CFG.holdMs);assert.equal(s.phase,'paid');
});
test('cuma kesentuh nggak dihukum',()=>{
  const s=at('tap');G.holdStart(s);run(s,G.CFG.graceMs-50);G.holdEnd(s);
  assert.deepEqual([s.phase,s.patience,s.note],['tap',3,'short']);
});
test('pindah app pas lagi nahan nggak dihukum',()=>{
  const s=at('tap');G.holdStart(s);run(s,900);G.holdCancel(s);G.holdEnd(s);
  assert.deepEqual([s.phase,s.patience,s.holding],['tap',3,false]);
});
test('nyelonong pas petugas meleng = lolos tanpa bayar',()=>{
  const s=at('tap');guard(s,false);G.slip(s);
  assert.deepEqual([s.phase,s.paid,s.patience],['slip',false,3]);
  run(s,G.CFG.beat.slip[1]);assert.equal(s.phase,'seat');
});
test('nyelonong pas diliatin = ketahuan, balik disuruh tap',()=>{
  const s=at('tap');guard(s,true);G.slip(s);
  assert.deepEqual([s.phase,s.paid,s.patience],['caught',null,2]);
  run(s,G.CFG.beat.caught[1]);assert.equal(s.phase,'tap');
});
test('petugas selalu mulai dengan ngeliatin, dan ada waktu melengnya',()=>{
  assert.equal(G.guardLooks(0),true);
  assert.ok(G.CFG.guard.filter(([looks])=>!looks).every(([,ms])=>ms>=700));
});
test('empat jalan cerita, empat akhir yang beda, plus nyerah',()=>{
  const titles=[];
  for(const paid of[true,false])for(const seat of['give','sleep']){
    const s=at('seat',{paid});run(s,G.CFG.lockMs);G.choose(s,seat);
    assert.equal(s.phase,'settle');run(s,G.CFG.beat.settle[1]);assert.equal(s.phase,'result');
    titles.push(G.ending(s).title);
  }
  titles.push(G.ending(at('result',{patience:0})).title);
  assert.equal(new Set(titles).size,5);
});
test('sabar abis = nyerah, dari pintu maupun dari tap',()=>{
  const a=at('war',{patience:1});run(a,G.CFG.doorMs+G.CFG.beat.shut[1]);
  const b=at('tap',{patience:1});G.holdStart(b);run(b,800);G.holdEnd(b);run(b,G.CFG.beat.fail[1]);
  const c=at('tap',{patience:1});guard(c,true);G.slip(c);run(c,G.CFG.beat.caught[1]);
  for(const s of[a,b,c]){assert.equal(s.phase,'result');assert.match(G.ending(s).title,/Nyerah/)}
});
test('main lagi mulai dari nol',()=>{
  const s=at('result',{patience:0,bus:4,seat:'give',paid:false,power:60});run(s,G.CFG.lockMs);G.press(s);
  assert.deepEqual([s.phase,s.patience,s.bus,s.seat,s.paid,s.power],['wait',3,1,null,null,0]);
});
test('spam nggak bikin loncat fase',()=>{
  const s=at('war');for(let i=0;i<80;i++)G.press(s);
  assert.equal(s.phase,'aboard');
  run(s,G.CFG.beat.aboard[1]);for(let i=0;i<20;i++){G.press(s);G.slip(s)}
  assert.deepEqual([s.phase,s.patience],['tap',3]);
  const r=at('result');for(let i=0;i<20;i++)G.press(r);assert.equal(r.phase,'result');
});
test('pindah app: game diam, bukan loncat',()=>{
  const s=at('war');G.tick(s,60000);assert.deepEqual([s.phase,s.t],['war',50]);
});
