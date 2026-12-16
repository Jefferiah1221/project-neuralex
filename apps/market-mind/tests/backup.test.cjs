const test=require("node:test"),assert=require("node:assert/strict");
const Tape=require("../web/prices"),Book=require("../web/ledger");
test("account checks reject corrupt reservations, prices, keys, cost and journal entries",()=>{
  const ok=Book.init(),a=ok.accounts.demo;
  Book.place(a,Book.preview(a,{id:"AAPL",mode:"shares",size:"1",limit:"600",side:"sell",type:"limit"}));
  Book.validate(ok);
  for(const corrupt of [
    acc=>acc.orders[0].key++,
    acc=>acc.orders[0].price--,
    acc=>acc.orders[0].filled=acc.tick+1,
    acc=>acc.orders[0].units=0,
    acc=>acc.orders.at(-1).limit=0,
    acc=>{const last=acc.orders.at(-1);last.units=23*Book.UNIT;last.gross=Book.value(last.units,last.limit);},
    acc=>acc.positions.AAPL.cost++,
    acc=>acc.notes.push({id:"X",source:"test"}),
    acc=>acc.watch.push("V","V"),
    acc=>acc.feeTotal++,
    acc=>acc.cash--
  ]){
    const copy=structuredClone(ok);
    corrupt(copy.accounts.demo);assert.throws(()=>Book.validate(copy));
  }
});
test("backups with malformed symbols, dates or OHLC ranges fail",()=>{
  const data=Book.init();
  data.active="replay";data.accounts.replay=Book.newAccount("replay",5000,Tape.parseCSV("X",
    "date,open,high,low,close\n2026-01-01,10,11,10,10\n2026-01-02,12,13,11,12\n2026-01-03,10,11,10,10"));
  Book.validate(data);
  for(const corrupt of [csv=>csv.id="<b>",csv=>csv.bars[2][0]=0,csv=>csv.bars[0][2]=20,csv=>csv.bars[1][3]=NaN]){
    const copy=structuredClone(data);
    corrupt(copy.accounts.replay.csv);assert.throws(()=>Book.validate(copy));
  }
  assert.deepEqual(Tape.candle(data.accounts.replay,"X",0,1),{open:1200,hi:1300,lo:1100,last:1200});
});
