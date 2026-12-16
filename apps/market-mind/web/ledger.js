/* Amounts are integer cents. Quantities are millionths of a share. */
const Book = ((tape)=>{
  const UNIT=1000000;
  function check(ok,msg){if(!ok) throw Error(msg);}
  const known = (a,id)=>tape.universe(a).some(s=>s.id===id);
  function decimal(v,places,max,label="Amount") {
    const s=String(v).trim();
    if(!places) check(/^\d+$/.test(s),`${label} needs a whole number.`);
    else check(new RegExp(`^(?:\\d+(?:\\.\\d{0,${places}})?|\\.\\d{1,${places}})$`).test(s),`${label} needs a number with at most ${places} decimal places.`);
    const n=Math.round(Number(s)*10**places);
    check(Number.isSafeInteger(n) && n<=max,`${label} is too large.`);
    return n;
  }
  const cents=(value,label="Amount",max=1e9)=>decimal(value,2,max,label);
  function proportional(n,m,d,round=true){
    return Number((BigInt(n)*BigInt(m)+(round?BigInt(Math.floor(d/2)):0n))/BigInt(d));
  }
  const value=(units,price)=>proportional(units,price,UNIT);
  function newAccount(kind,initial=2000000,csv=null) {
    const demo=kind==="demo";
    const a={kind,initial,cash:initial,positions:{},orders:[],seq:0,fee:0,feeTotal:0,
      realized:0,born:demo?tape.beginning:0,tick:0,csv,
      watch:csv?[csv.id]:["NVDA","TSLA","AAPL","MSFT","AMZN","GOOGL"],notes:[]};
    if(demo) {
      a.tick=a.born;
      for(const [id,shares] of Object.entries({NVDA:40,AAPL:22,MSFT:12,AMZN:14,GOOGL:12})) {
        const order=preview(a,{id,side:"buy",type:"market",mode:"shares",size:String(shares)});
        place(a,order,"Opening sample holding");
      }
      a.tick=0;
    }
    return a;
  }
  function init(){return {version:1,active:"demo",accounts:{demo:newAccount("demo")},privacy:false,theme:"light"};}
  function position(a,id){return a.positions[id] || {units:0,cost:0};}
  const pending=a=>a.orders.filter(o=>o.status==="pending");
  const heldCash=a=>pending(a).reduce((sum,o)=>sum+(o.side==="buy"?o.gross+o.fee:0),0);
  const available=a=>a.cash-heldCash(a);
  const sellable=(a,id)=>position(a,id).units-pending(a).reduce((sum,o)=>sum+(o.id===id&&o.side==="sell"?o.units:0),0);
  const equity=a=>a.cash+Object.entries(a.positions).reduce((n,[id,p])=>n+value(p.units,tape.price(a,id)),0);
  function positions(a){
    return Object.entries(a.positions).map(([id,p])=>{
      const q=tape.change(a,id);
      const now=value(p.units,q.last);
      return {...p,id,price:q.last,worth:now,profit:now-p.cost,pct:p.cost?(now/p.cost-1)*100:0,
        day:q.pct,dayMoney:now-value(p.units,q.last-q.delta),avg:proportional(p.cost,UNIT,p.units)};
    });
  }
  // Value the actual holdings at each bar, including the cash leg of every fill.
  function history(a,ticks) {
    const units={}; let cash=a.initial,j=0;
    const filled=a.orders.filter(o=>o.status==="filled").sort((p,q)=>p.filled-q.filled||p.key-q.key);
    return ticks.map(t=>{
      while (j<filled.length && filled[j].filled<=t){
        const f=filled[j++],sign=f.side==="buy"?1:-1;
        cash-=f.gross*sign+f.fee;
        units[f.id]=(units[f.id]||0)+sign*f.units;
      }
      return cash+Object.entries(units).reduce((sum,[id,n])=>sum+value(n,tape.price(a,id,t)),0);
    });
  }
  function preview(a,input) {
    const {id,side,type,mode,size}=input;
    check(known(a,id),"Choose a listed symbol.");
    check(["buy","sell"].includes(side) && ["market","limit"].includes(type) &&
      ["shares","dollars"].includes(mode),"Choose an order type.");
    const current=tape.price(a,id);
    const limit=type==="limit"?cents(input.limit,"Limit price",99999999):null;
    check(limit===null||limit>0,"Enter a positive limit price.");
    const ready=limit===null || (side==="buy"?limit>=current:limit<=current);
    const price=ready?current:limit;
    check(size!=="" && size!=null, "Enter an amount.");
    const units=mode==="dollars"?proportional(cents(size),UNIT,price,false):decimal(size,6,1e15,"Share quantity");
    const gross=value(units,price);
    check(Number.isSafeInteger(units)&&Number.isSafeInteger(gross)&&units>0&&gross>0,"Enter a quantity worth at least $0.01.");
    const fee=a.fee;
    if(side==="buy") {
      check(gross+fee<=available(a),"This exceeds your available buying power.");
      check(position(a,id).units+units<=1e15,"This would exceed the simulator’s share limit.");
    }
    if(side==="sell"){
      check(units<=sellable(a,id),"There aren’t enough available shares to sell.");
      check(gross>fee,"The proceeds must exceed the fee.");
    }
    check(ready || a.tick<end(a),"No more bars remain to fill this limit order.");
    return {id,side,type,mode,units,limit,price,fee,gross,ready,
      input:{id,side,type,mode,size:String(size),limit:input.limit==null?null:String(input.limit)},tick:a.tick};
  }
  function fill(a,o,price) {
    const p=position(a,o.id),gross=value(o.units,price);
    if(o.side==="buy"){
      check(a.cash>=gross+o.fee && gross>0,"Insufficient cash for this fill.");
      p.units+=o.units;
      p.cost+=gross+o.fee;
      a.cash-=gross+o.fee;
    } else {
      check(p.units>=o.units,"Insufficient shares for this fill.");
      const basis=proportional(p.cost,o.units,p.units);
      p.units-=o.units;p.cost-=basis;a.cash+=gross-o.fee;
      a.realized+=gross-o.fee-basis;
      o.realized=gross-o.fee-basis;
    }
    if(p.units>0) a.positions[o.id]=p;
    else delete a.positions[o.id];
    a.feeTotal+=o.fee;
    Object.assign(o,{status:"filled",gross,price,filled:a.tick});
  }
  function place(a,order,note="") {
    const fresh=preview(a,order.input);
    check(JSON.stringify(fresh)===JSON.stringify(order),"Quote changed. Review the order again.");
    check(a.orders.length<5000,"This account has 5,000 orders. Export the activity before starting over.");
    const {input,ready,...o}=fresh;
    Object.assign(o,{key:++a.seq,status:"pending",note:String(note).trim().slice(0,240)});
    if(ready) fill(a,o,o.price);
    a.orders.push(o);
    return o;
  }
  function cancel(a,key){
    const o=pending(a).find(o=>o.key===key);
    check(o,"This order is no longer pending.");
    o.status="canceled";o.canceled=a.tick;
  }
  const end=a=>a.csv?a.csv.bars.length-1:tape.N*1250;
  function advance(a,amount) {
    check(Number.isSafeInteger(amount)&&amount>0&&amount<=tape.N*5,"Choose a valid interval.");
    const last=Math.min(a.tick+amount,end(a)),updates=[];
    check(a.tick<last,"End of price history.");
    let left=pending(a);
    while(a.tick<last){
      if(!left.length){a.tick=last;break;}
      a.tick++;
      for (const o of left) {
        const p=tape.price(a,o.id);
        if (o.side==="buy"?p<=o.limit:p>=o.limit) {
          if(value(o.units,p)>0){fill(a,o,p);updates.push(o);}
          else cancel(a,o.key);
        }
      }
      left=left.filter(o=>o.status==="pending");
    }
    return updates;
  }
  function toggleWatch(a,id) {
    check(known(a,id),"Unknown symbol.");
    const i=a.watch.indexOf(id);
    if(i<0)a.watch.push(id);else a.watch.splice(i,1);
  }

  const integer=(n,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
  function verifyCsv(csv){
    check(csv && typeof csv.id==="string" && /^[A-Z][A-Z0-9.-]{0,9}$/.test(csv.id) &&
      Array.isArray(csv.bars)&&integer(csv.bars.length,3,20000),"Unsupported CSV backup.");
    let prev=-Infinity;
    for(const row of csv.bars){
      check(Array.isArray(row)&&row.length===5,"Invalid saved price.");
      const [time,o,h,l,c]=row;
      check(integer(time,-62167219200000,253402300799999)&&time>prev&&[o,h,l,c].every(p=>integer(p,1,99999999))&&
        h>=Math.max(o,c,l)&&l<=Math.min(o,c),"Invalid saved price.");
      prev=time;
    }
  }
  function verifyHistory(a){
    const tick=t=>integer(t,a.born,a.tick);
    for(const [i,o] of a.orders.entries()){
      const open=o.status==="pending",filled=o.status==="filled",limit=o.type==="limit";
      check(known(a,o.id) && ["filled","canceled","pending"].includes(o.status)&&
        ["buy","sell"].includes(o.side)&&["market","limit"].includes(o.type)&&["dollars","shares"].includes(o.mode)&&
        o.key===i+1&&tick(o.tick)&&o.tick>=(a.orders[i-1]?.tick??a.born)&&integer(o.fee,0,10000)&&
        integer(o.units,1)&&integer(o.price,1,99999999)&&integer(o.gross,1)&&o.gross===value(o.units,o.price)&&
        typeof o.note==="string"&&o.note.length<=240&&
        (limit?integer(o.limit,1,99999999):o.limit===null)&&
        (filled?tick(o.filled)&&o.filled>=o.tick&&o.canceled==null&&
          o.price===tape.price(a,o.id,o.filled)&&
          (limit?(o.side==="buy"?o.price<=o.limit:o.price>=o.limit):o.filled===o.tick):
          limit&&o.filled==null&&o.limit===o.price&&(open?o.canceled==null:tick(o.canceled)&&o.canceled>=o.tick)),
        "Invalid order history.");
    }
    const copy={positions:{},feeTotal:0,realized:0,cash:a.initial};
    const filled=a.orders.filter(o=>o.status==="filled").sort((p,q)=>p.filled-q.filled||p.key-q.key);
    for(const o of filled){
      const f={...o};copy.tick=o.filled;
      fill(copy,f,o.price);
      check(f.realized===o.realized,"Invalid realized return.");
    }
    const ids=Object.keys(copy.positions);
    const total=equity(a);
    check(a.cash===copy.cash&&a.feeTotal===copy.feeTotal&&a.realized===copy.realized&&
      integer(total)&&integer(available(a))&&ids.length===Object.keys(a.positions).length&&
      ids.every(id=>a.positions[id]?.units===copy.positions[id].units&&integer(a.positions[id].units,1)&&
        a.positions[id]?.cost===copy.positions[id].cost&&integer(a.positions[id].cost))&&
      tape.universe(a).every(({id})=>sellable(a,id)>=0)&&history(a,[a.tick])[0]===total,
      "Account balances do not reconcile.");
  }
  function validate(data) {
    const kinds=["demo","practice","replay"];
    check(data?.version===1&&kinds.includes(data.active)&&data.accounts?.[data.active]&&
      typeof data.privacy==="boolean"&&["light","dark"].includes(data.theme),"Account data is unsupported.");
    for(const [kind,a] of Object.entries(data.accounts)){
      check(kinds.includes(kind)&&kind===a.kind,"Invalid account type.");
      if(kind==="replay")verifyCsv(a.csv);else check(a.csv===null,"Unexpected price data.");
      check(integer(a.initial,100,1e9)&&integer(a.cash)&&a.born===(kind==="demo"?tape.beginning:0)&&
        integer(a.tick,0,end(a))&&integer(a.fee,0,10000)&&integer(a.feeTotal)&&Number.isSafeInteger(a.realized)&&
        Array.isArray(a.orders)&&a.orders.length<=5000&&a.seq===a.orders.length&&
        Array.isArray(a.notes)&&a.notes.length<=500&&a.notes.every(n=>known(a,n.id)&&integer(n.tick,0,a.tick)&&
          n.price===tape.price(a,n.id,n.tick)&&["Hold","Buy","Sell","Skip"].includes(n.choice)&&
          typeof n.source==="string"&&n.source.length<=60&&typeof n.text==="string"&&n.text.length<=600)&&
        Array.isArray(a.watch)&&new Set(a.watch).size===a.watch.length&&a.watch.every(id=>known(a,id))&&
        a.positions&&Object.getPrototypeOf(a.positions)===Object.prototype&&Object.keys(a.positions).every(id=>known(a,id)),
        "This account could not be verified.");
      if(a.costs!==undefined)check(["capital","base","ai","fee","nA","nB","resultA","resultB"].every(k=>
        typeof a.costs[k]==="string"&&a.costs[k].length<=18&&/^[+\-.\d]*$/.test(a.costs[k])),"Invalid comparison.");
      verifyHistory(a);
    }
    return data;
  }
  return {UNIT,newAccount,init,decimal,cents,value,position,positions,history,pending,heldCash,available,
    sellable,equity,preview,place,cancel,advance,toggleWatch,end,validate};
})(typeof Tape!=="undefined"?Tape:require("./prices.js"));
if(typeof module!=="undefined")module.exports=Book;
