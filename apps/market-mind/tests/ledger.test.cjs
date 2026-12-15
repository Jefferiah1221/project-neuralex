const test=require("node:test"),assert=require("node:assert/strict");
const Tape=require("../web/prices"),Book=require("../web/ledger");
const csv=()=>Tape.parseCSV("xyz",`date,open,high,low,close
2026-01-01,100,110,95,100
2026-01-02,100,104,92,95
2026-01-03,95,110,93,105
2026-01-04,105,112,100,110
2026-01-05,110,121,99,101`);
const start=()=>Book.newAccount("replay",100000,csv());
const payload=a=>({version:1,theme:"light",privacy:false,active:a.kind,accounts:{[a.kind]:a}});
const prepare=(a,side,size,limit=null,mode="shares")=>Book.preview(a,{id:"XYZ",side,size,limit,type:limit==null?"market":"limit",mode});
const send=(a,...args)=>Book.place(a,prepare(a,...args));
test("opening example reconciles with the exact prices and the chart",()=>{
  const state=Book.init(),a=state.accounts.demo;
  assert.equal(Book.validate(state),state);
  assert.equal(Book.equity(a),2493306);
  assert.equal(Book.available(a),377238);
  assert.deepEqual(Book.history(a,[a.born,-Tape.N,0]),[2000000,2460274,2493306]);
  assert.equal(Book.positions(a).length,5);
  assert.equal(Book.positions(a).reduce((d,p)=>d+p.profit,0),Book.equity(a)-a.initial);
});
test("fractional market buys and partial sells account for both fees",()=>{
  const a=start();a.fee=25;
  const buy=send(a,"buy","125.00",null,"dollars");
  assert.equal(buy.units,1250000);assert.equal(a.cash,87475);assert.equal(Book.equity(a),99975);
  Book.advance(a,2);
  const sell=send(a,"sell","0.25");
  assert.equal(sell.gross,2625);assert.equal(sell.realized,95);assert.equal(a.positions.XYZ.cost,10020);
  assert.equal(a.feeTotal,50);assert.equal(Book.equity(a),100575);
  assert.deepEqual(Book.history(a,[0,1,2]),[99975,99350,100575]);
  Book.advance(a,1);send(a,"sell","1");
  assert.equal(a.realized,1050);assert.equal(a.cash,101050);
  assert.equal(Book.positions(a).length,0);Book.validate(payload(a));
});
test("a limit buy reserves cash, ignores an intrabar dip, and uses the first eligible close",()=>{
  const a=start();a.fee=10;
  const o=send(a,"buy","2","96");
  assert.equal(o.status,"pending");assert.equal(Book.heldCash(a),19210);
  assert.equal(Book.available(a),80790);
  assert.throws(()=>send(a,"buy","9"),/buying power/);
  const below=send(a,"buy","1","93");
  a.fee=75;
  const filled=Book.advance(a,3);
  assert.deepEqual(filled,[o]);assert.equal(o.fee,10);assert.equal(o.filled,1);assert.equal(o.price,9500);
  assert.equal(below.status,"pending");
  assert.equal(Book.equity(a),102990);assert.equal(Book.heldCash(a),9310);
  Book.cancel(a,below.key);assert.equal(Book.available(a),80990);
  assert.throws(()=>Book.cancel(a,below.key),/no longer/);Book.validate(payload(a));
});
test("a limit sell locks shares, handles cancellation, and cannot oversell",()=>{
  const a=start();send(a,"buy","5");
  const o=send(a,"sell","3","107");
  assert.equal(Book.sellable(a,"XYZ"),2*Book.UNIT);
  assert.throws(()=>send(a,"sell","2.1"),/available shares/);
  Book.cancel(a,o.key);assert.equal(Book.sellable(a,"XYZ"),5*Book.UNIT);
  const pending=send(a,"sell","4.5","107");
  Book.advance(a,4);assert.equal(pending.filled,3);assert.equal(pending.gross,49500);
  assert.equal(a.realized,4500);assert.equal(Book.sellable(a,"XYZ"),500000);
  assert.equal(Book.equity(a),104550);
  assert.throws(()=>send(a,"buy","1","98"),/No more/);assert.throws(()=>Book.advance(a,1),/End/);
  Book.validate(payload(a));
});
test("limits crossing today execute at the current price",()=>{
  const a=start();assert.equal(send(a,"buy","1","150").price,10000);
  assert.equal(send(a,"sell","1","50").price,10000);
  assert.equal(a.realized,0);
});
test("stale preview and malformed quantities never place orders",()=>{
  const a=start(),o=prepare(a,"buy","1");
  Book.advance(a,1);assert.throws(()=>Book.place(a,o),/changed/);
  for(const size of ["1e2","-1","NaN","","1,000","0","0.0000001","0x10","Infinity","1a"])assert.throws(()=>send(a,"buy",size));
  assert.throws(()=>send(a,"buy","1","0"));assert.throws(()=>send(a,"buy","1.123",null,"dollars"));
  assert.throws(()=>send(a,"sell","1"));assert.throws(()=>Book.advance(a,-1));
  assert.equal(a.orders.length,0);
});
test("watchlist and independent account mutations stay isolated",()=>{
  const d=Book.init();const before=structuredClone(d.accounts.demo);
  d.active="practice";const a=d.accounts.practice=Book.newAccount("practice");
  Book.toggleWatch(a,"AAPL");Book.toggleWatch(a,"V");Book.advance(a,Tape.N);
  assert(!a.watch.includes("AAPL"));assert(a.watch.includes("V"));
  assert.throws(()=>Book.toggleWatch(a,"UNKNOWN"));assert.deepEqual(before,d.accounts.demo);
  Book.validate(d);
});
test("strict CSV rejects wrong columns, duplicate dates, impossible candles and injected cells",()=>{
  const header="date,open,high,low,close\n";
  const suffix="\n2026-02-02,1,2,1,2\n2026-02-03,1,2,1,2";
  for(const row of ["2026-02-02,1,2,1,2","2026-01-40,1,1,1,1","2026-02-01,2,1,1,2",
    "2026-02-01,1,2,2,2","2026-02-01,1,2,1,1.345","2026-02-01,1,=2,1,2","2026-02-01,0,1,1,1"])
    assert.throws(()=>Tape.parseCSV("ABC",header+row+suffix));
  assert.throws(()=>Tape.parseCSV("<csv>",header+suffix));
  assert.throws(()=>Tape.parseCSV("ABC",header+suffix));
  assert.equal(csv().bars[0][4],10000);
});
test("portfolio paths always end at current equity across simulated actions",()=>{
  const a=Book.newAccount("practice",5000000);a.fee=17;
  for(let i=0;i<180;i++){
    const id=Tape.stocks[i%Tape.stocks.length].id;
    const side=Book.sellable(a,id)>0?"sell":"buy";
    const o=Book.preview(a,{id,side,mode:"shares",size:"0.21765",type:"market"});
    Book.place(a,o);Book.advance(a,i%10+1);
    assert.equal(Book.history(a,[a.tick])[0],Book.equity(a));
  }
  for(const range of Object.keys(Tape.ranges)){
    const ticks=Tape.sequence(a,range,true);
    assert.equal(Book.history(a,ticks).at(-1),Book.equity(a));
  }
  Book.validate(payload(a));
});
test("a damaged account does not reconcile",()=>{
  const a=start();send(a,"buy","2");a.cash+=1;
  assert.throws(()=>Book.validate(payload(a)),/reconcile/);
});
