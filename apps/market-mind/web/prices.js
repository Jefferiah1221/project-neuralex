/* Prices are entirely synthetic unless the user opens an independent CSV replay. */
const Tape = (() => {
  const list = [
    ["NVDA","NVIDIA",142.62,3.42,"nvidia","Semiconductors",0.66],
    ["AAPL","Apple",232.84,1.26,"apple","Technology",0.79],
    ["MSFT","Microsoft",423.15,0.94,"microsoft","Technology",0.84],
    ["TSLA","Tesla",267.39,-2.18,"tesla","Automotive",1.06],
    ["AMZN","Amazon",211.48,1.72,"amazon","Retail",0.80],
    ["GOOGL","Alphabet",191.24,-0.85,"google","Communication",0.88],
    ["META","Meta Platforms",588.31,2.31,"meta","Communication",0.75],
    ["AMD","AMD",153.57,-1.23,"amd","Semiconductors",1.03],
    ["NFLX","Netflix",118.65,1.38,"netflix","Entertainment",0.74],
    ["SPOT","Spotify",548.23,1.29,"spotify","Entertainment",0.68],
    ["V","Visa",344.17,0.85,"visa","Financials",0.90],
    ["INTC","Intel",32.57,-0.91,"intel","Semiconductors",0.94],
    ["COIN","Coinbase",212.42,-2.45,"coinbase","Financials",0.73],
    ["KO","Coca-Cola",68.52,0.32,"cocacola","Consumer goods",0.95],
    ["SBUX","Starbucks",93.85,-0.68,"starbucks","Restaurants",1.06],
    ["AVGO","Broadcom",234.92,2.16,"broadcom","Semiconductors",0.69],
    ["PYPL","PayPal",88.41,1.09,"paypal","Financials",0.78]
  ];
  const stocks = list.map(([id,name,price,gain,logo,sector,start],i) => ({
    id,name,price: Math.round(price*100),gain,logo,sector,start,seed:i+1,venue:["V","KO"].includes(id)?"NYSE":"NASDAQ"
  }));
  const items = Object.fromEntries(stocks.map(s=>[s.id,s]));
  const ranges = {"1D":1,"1W":5,"1M":21,"3M":63,"1Y":252,"ALL":360};
  const descriptions = {"1D":"Today","1W":"Past week","1M":"Past month","3M":"Past 3 months","1Y":"Past year","ALL":"All time"};
  // One session is 156 intervals, 2.5 minutes each. The replay moves only on request.
  const N = 156;
  const beginning = -360*N;
  const epoch = Date.UTC(2026,11,14,16,0);
  const day = 864e5;
  const sessionDays = new Map([[0,epoch]]);
  function dateAt(d) {
    if (sessionDays.has(d)) return sessionDays.get(d);
    const dir = Math.sign(d);
    let date = epoch + Math.trunc(d/5) * 7 * day;
    for (let left=Math.abs(d%5);left>0;) {
      date+=dir*day;
      if (![0,6].includes(new Date(date).getUTCDay())) left--;
    }
    sessionDays.set(d,date);
    return date;
  }
  function timestamp(account,t) {
    if (account.csv) return account.csv.bars[t][0];
    const d=Math.ceil(t/N);
    return dateAt(d) - (d*N-t)*150000;
  }
  // Fixed sessions give every local installation the same practice starting point.
  function noise(seed) {
    const x = Math.sin(seed*83.2214 + 46.451) * 12345.3711;
    return (x-Math.floor(x))*2-1;
  }
  function interpolate(series,t) {
    const x=Math.min(series.length-1,Math.max(0,t*(series.length-1)));
    const j=Math.floor(x);
    return series[j]+(series[Math.min(series.length-1,j+1)]-series[j])*(x-j);
  }
  const mainMove = [0,.06,.02,.10,.19,.18,.25,.12,.07,.14,.08,.21,.23,.37,.35,.46,.4,.54,.43,.39,.48,.43,.52,.35,.39,.29,.32,.24,.42,.43,.51,.46,.55,.6,.56,.73,.76,.69,.82,.78,.88,.76,.62,.65,.57,.72,.68,.81,.78,.9,.89,.94,1];
  const market = [0,.17,.29,.25,.44,.16,.08,.27,.32,.53,.41,.62,.59,.49,.64,.46,.41,.57,.74,.69,.84,.76,.81,.72,.87,.83,.96,1];
  const history = {}, future = {};
  function close(s,d) {
    const base=Math.round(s.price/(1+s.gain/100));
    if (d===0) return s.price;
    if (d===-1) return base;
    if (d>0) {
      const path=future[s.id] ||= [s.price];
      for(let i=path.length;i<=d;i++) {
        const ret=noise(34+i)*0.013+noise(s.seed*717+i)*0.021;
        path.push(Math.max(10,Math.round(path[i-1]*(1+ret))));
      }
      return path[d];
    }
    const cache=history[s.id] ||= {};
    if (cache[d]) return cache[d];
    const u=1+(d+1)/359, k=s.seed*117;
    const jag = (noise(k+d)*0.011+noise(d*5)*.008+(Math.sin(d*.36+k)+Math.sin(.15*d))*0.024+
      Math.sin(d*.091+k)*.043+Math.cos(d*.04)*.038) * Math.min(1,(1-u)*100,u*200);
    return cache[d]=Math.round(base*(s.start+(1-s.start)*interpolate(market,u)+jag));
  }
  function quote(s,t) {
    if (t%N===0) return close(s,t/N);
    const d=Math.ceil(t/N), u=1+(t-d*N)/N;
    const a=close(s,d-1),b=close(s,d);
    const k=s.seed*1000;
    const curve=d===0?interpolate(mainMove,u):u;
    const movement=(Math.sin(u*18+k)*.0027+Math.sin(u*36+k)*.0016+
      noise(t*53+k)*.0013+noise(t)*.00083+Math.cos(t*.71)*.0004)*Math.min(1,u*18,(1-u)*18);
    return Math.max(1,Math.round(a+(b-a)*curve+a*movement));
  }
  function stock(a,id) {
    if (a.csv && id===a.csv.id) return items[id] || {id,name:id,sector:"Imported",logo:"",venue:""};
    if (a.csv) return;
    return items[id];
  }
  function universe(a) {return a.csv ? [stock(a,a.csv.id)] : stocks;}
  function price(a,id,t=a.tick) {
    if (a.csv) {
      if (id!==a.csv.id || !a.csv.bars[t]) throw Error("No price for this symbol and bar.");
      return a.csv.bars[t][4];
    }
    return quote(items[id],t);
  }
  function first(a,range,portfolio=false) {
    const min=portfolio?a.born:a.csv?0:beginning;
    if (range==="ALL") return min;
    if (a.csv) {
      const now=timestamp(a,a.tick);
      const period={"1D":1,"1W":7,"1M":30,"3M":90,"1Y":365}[range];
      let result=a.tick;
      while(result>min && timestamp(a,result)>now-period*day) result--;
      return result;
    }
    if (range==="1D") return Math.max(min,(Math.ceil(a.tick/N)-1)*N);
    return Math.max(min,a.tick-ranges[range]*N);
  }
  function change(a,id,range="1D"){
    const start=price(a,id,first(a,range)),last=price(a,id);
    return {last,delta:last-start,pct:(last/start-1)*100};
  }
  function sequence(a,range,portfolio=false,candles=false) {
    const start=first(a,range,portfolio),span=a.tick-start;
    const density=candles?60:range==="1D"?N:230;
    let step=a.csv?1:range==="1D"?1:range==="1W"?5:range==="1M"?18:N;
    if(candles || a.csv) step=Math.max(1,Math.ceil(span/density));
    const ticks=[];
    for(let i=start;i<a.tick;i+=step) ticks.push(i);
    ticks.push(a.tick);
    return ticks;
  }
  function candle(a,id,start,end) {
    const open=a.csv?a.csv.bars[Math.min(start+1,end)][1]:price(a,id,start), last=price(a,id,end);
    let hi=Math.max(open,last),lo=Math.min(open,last);
    for(let j=start+1;j<=end;j++){
      if(a.csv){hi=Math.max(hi,a.csv.bars[j][2]);lo=Math.min(lo,a.csv.bars[j][3]);}
      else {const p=price(a,id,j);hi=Math.max(hi,p);lo=Math.min(lo,p);}
    }
    return {open,hi,lo,last};
  }
  function parseCSV(id, text) {
    id=id.trim().toUpperCase();
    if(!/^[A-Z][A-Z0-9.-]{0,9}$/.test(id)) throw Error("Enter a symbol of 1 to 10 letters, digits, dots or dashes.");
    const rows=text.trim().split(/\r?\n/);
    const columns=rows.shift().toLowerCase().split(',').map(s=>s.trim());
    if (!["date","time","timestamp"].includes(columns[0]) || columns.slice(1,5).join()!=="open,high,low,close")
      throw Error("Use a header of date,open,high,low,close followed by one row per bar.");
    if(rows.length<3 || rows.length>20000) throw Error("Choose a file with 3 to 20,000 bars.");
    const bars=[];
    for (const [i,line] of rows.entries()) {
      const [raw,...fields]=line.split(",").map(v=>v.trim());
      const d=Date.parse(raw);
      const date=/^\d{4}-\d{2}-\d{2}$/.test(raw);
      const utc=/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?Z$/.test(raw);
      if ((!date && !utc)||!Number.isFinite(d)||new Date(d).toISOString().slice(0,10)!==raw.slice(0,10)||
          (i && d<=bars[i-1][0])) throw Error(`Row ${i+2} needs an increasing date (YYYY-MM-DD) or UTC timestamp.`);
      const prices=fields.slice(0,4);
      if(prices.length!==4 || prices.some(v=>!/^\d{1,6}(\.\d{1,2})?$/.test(v)||Number(v)<=0))
        throw Error(`Row ${i+2} needs four positive prices in dollars, with up to two decimal places.`);
      const [o,h,l,c]=prices.map(p=>Math.round(Number(p)*100));
      if(h<Math.max(o,c,l)||l>Math.min(o,c)) throw Error(`Check the high and low in row ${i+2}.`);
      bars.push([d,o,h,l,c]);
    }
    return {id,bars};
  }
  return {stocks,items,ranges,descriptions,stock,universe,price,change,first,sequence,candle,
    timestamp,N,beginning,parseCSV};
})();
if(typeof module!=="undefined") module.exports=Tape;
