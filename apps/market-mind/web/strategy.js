/* All comparisons use integer cents. Inputs describe one matched evaluation period. */
const Lab = ((book,tape)=>{
  function money(s,label){
    const v=String(s).trim(),sign=v.startsWith("-")?-1:1;
    return sign*book.cents(v.replace(/^[+-]/,""),label);
  }
  function compare(form){
    const base=book.cents(form.base,"Shared costs"),ai=book.cents(form.ai,"Model costs");
    const fee=book.cents(form.fee,"Cost per trade",1000000),capital=book.cents(form.capital,"Starting value");
    if(capital<100)throw Error("Starting value must be at least $1.");
    const count=(s,label)=>{
      if(!/^\d{1,6}$/.test(s))throw Error(label+" needs a whole number from 0 to 999,999.");
      return Number(s);
    };
    const nA=count(form.nA,"Rules trades"),nB=count(form.nB,"AI trades");
    const execA=fee*nA,execB=fee*nB,costA=base+execA,costB=base+ai+execB;
    const partial=(form.resultA.trim()==="")!==(form.resultB.trim()==="");
    if(partial)throw Error("Enter both gross results, or leave both blank to see break-even costs.");
    const out={execA,execB,costA,costB,capital,extra:costB-costA};
    if(form.resultA.trim()!==""){
      const a=money(form.resultA,"Rules result")-costA,b=money(form.resultB,"AI result")-costB;
      Object.assign(out,{a,b,delta:b-a,stressA:a-execA,stressB:b-execB,stressD:b-execB-a+execA});
    }
    return out;
  }
  // A historical illustration, separate from the order ledger. Never read a bar past the account clock.
  function sample(a,id){
    if(!tape.universe(a).some(s=>s.id===id))throw Error("Choose an available symbol.");
    const ticks=[];
    if(a.csv){
      for(let i=0;i<=a.tick;i++)ticks.push(i);
    }else{
      const end=Math.floor(a.tick/tape.N)*tape.N;
      for(let i=end-251*tape.N;i<=end;i+=tape.N)ticks.push(i);
    }
    return ticks.map(t=>[t,tape.price(a,id,t)]);
  }
  function replay(series,short,long,cash,fee){
    if(![short,long,cash,fee].every(Number.isSafeInteger)||short<2||long<=short||long>200||
      cash<100||cash>1e9||fee<0||fee>10000)throw Error("Use a fast window of at least 2 and a larger slow window of up to 200.");
    if(series.length<long+2)throw Error("Advance the clock to at least "+(long+2)+" completed bars first.");
    const sums=[0];
    for(const [,p] of series)sums.push(sums.at(-1)+p);
    const avg=(at,n)=>(sums[at+1]-sums[at+1-n])/n;
    function run(hold){
      let funds=cash,qty=0,fills=0,peak=cash,drawdown=0;
      const log=[];
      for(let i=long;i<series.length;i++){
        // Decide only from the prior close. Execute at this close for both versions.
        const want=hold||avg(i-1,short)>avg(i-1,long);
        const [tick,p]=series[i];
        if(want&&!qty&&funds>fee){
          const size=Math.floor((funds-fee)/p);
          if(size>0){
            funds-=size*p+fee;qty=size;fills++;log.push({tick,side:"Buy",price:p,size});
          }
        }else if(!want&&qty){
          funds+=qty*p-fee;fills++;log.push({tick,side:"Sell",price:p,size:qty});qty=0;
        }
        const equity=funds+p*qty;peak=Math.max(peak,equity);drawdown=Math.max(drawdown,100*(1-equity/peak));
      }
      const value=funds+qty*series.at(-1)[1];
      return {value,profit:value-cash,drawdown,fills,log,qty};
    }
    return {hold:run(true),rule:run(false),start:series[long][0],end:series.at(-1)[0],bars:series.length-long};
  }
  return {compare,sample,replay};
})(typeof Book!=="undefined"?Book:require("./ledger.js"),typeof Tape!=="undefined"?Tape:require("./prices.js"));
if(typeof module!=="undefined")module.exports=Lab;
