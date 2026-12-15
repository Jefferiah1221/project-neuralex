"use strict";
function spark(id,range="1D"){
  const a=account(),seq=Tape.sequence(a,range);
  const ys=seq.filter((v,i)=>i%Math.ceil(seq.length/52)===0||i===seq.length-1).map(t=>Tape.price(a,id,t));
  const min=Math.min(...ys),top=Math.max(...ys),rangeY=top-min||1;
  const xy=ys.map((v,i)=>[2+92*i/Math.max(1,ys.length-1),top===min?17:3+28*(top-v)/rangeY]);
  if(xy.length===1)xy.push([94,17]);
  const curve="M"+xy.map(p=>p.map(n=>n.toFixed(2)).join(",")).join(" L");
  const color=tint(ys.at(-1)-ys[0]);
  return `<svg class="spark" viewBox="0 0 96 35" preserveAspectRatio="none" aria-hidden="true"><path d="${curve}" stroke="${color}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke" stroke-width="1.7" fill="none"/></svg>`;
}
function graphBlock(id=""){
  const a=account(),symbol=id?asset(id):null;
  const label=id?`<div class="instrument-name">${logo(id)}<div><h1>${safe(symbol.name)}</h1><span>${safe(id)}${symbol.venue?" · "+symbol.venue:""}</span></div></div>`:
    `<div class="value-title"><h1>${a.kind==="demo"?"Demo portfolio":"Portfolio value"}</h1>${ib("privacy",state.privacy?"Show balances":"Hide balances",state.privacy?"eye-off":"eye","",19)}</div>`;
  return `<section class="graph ${id?"instrument":""}" aria-label="${id?"Instrument price":"Portfolio performance"}">
    <div class="graphhead"><div class="headline">${label}<div id="amount" class="figure"></div><div id="movement" class="movement"></div></div>
      <div class="graph-actions">${id?star(id)+btn("trade","Trade","primary mobile-trade",id,"arrow-down-up"):btn("chooseTrade","Trade","primary trade","", "arrow-down-up")}</div>
    ${id?"":replayControl(true)}</div>
    <div id="plot" data-symbol="${safe(id)}" tabindex="0" role="slider" aria-label="${id?"Price":"Balance"} history. Use the arrow keys to explore" aria-valuemin="0" aria-valuemax="1" aria-valuenow="1"></div>
    <div class="graph-tools">
      <div class="periods" role="group" aria-label="Performance period">
      ${Object.keys(Tape.ranges).map(r=>`<button type="button" aria-pressed="${ui.range===r}" ${command("period",r)}>${r==="ALL"?"All":r}</button>`).join("")}</div>
      <div class="switches" role="group" aria-label="Chart display">${id?
        ib("type","Line chart","chart-line","line",17,ui.type==="line"?"selected":"")+ib("type","Candlestick chart","chart-candlestick","candles",17,ui.type==="candles"?"selected":""):
        `<button type="button" class="display-type" aria-pressed="${!ui.showPercent}" aria-label="Chart in dollars" ${command("scale","usd")}>$</button><button type="button" class="display-type" aria-pressed="${ui.showPercent}" aria-label="Chart in percent" ${command("scale","pct")}>%</button>`}
      </div>
    </div>
  </section>`;
}
function renderGraph(){
  const el=$("#plot");
  if(!el)return;
  const a=account(),id=el.dataset.symbol,solo=!!id;
  const candles=solo&&ui.type==="candles";
  const ticks=Tape.sequence(a,ui.range,!solo,candles);
  const data=solo?ticks.map(t=>Tape.price(a,id,t)):Book.history(a,ticks);
  if(!solo&&ticks[0]===a.born&&data[0]!==a.initial){
    ticks.unshift(a.born);data.unshift(a.initial);
  }
  if(ticks.length===1){ticks.unshift(ticks[0]);data.unshift(data[0]);}
  const first=data[0],last=data.at(-1),diff=last-first,privateChart=!solo&&state.privacy;
  const toPercent=v=>first===0?0:(v/first-1)*100;
  const pctMode=!solo && ui.showPercent;
  const details=candles?ticks.slice(1).map((t,i)=>Tape.candle(a,id,ticks[i],t)):[];
  const width=el.clientWidth,h=el.clientHeight,compact=width<480;
  if(width<10||h<10)return;
  const rich=Math.max(...data)>9999999;
  const inset=privateChart?10:rich?82:compact?(solo?56:60):solo?65:72;
  const w=width-inset, base=h-36,top=12;
  const color=tint(diff);
  const min=Math.min(...data,...details.map(d=>d.lo));
  const max=Math.max(...data,...details.map(d=>d.hi));
  const span=Math.max(max-min,Math.max(1,max*.004));
  const raw=span/3.9;
  const mag=10**Math.floor(Math.log10(raw));
  const step=Math.max(1,([1,1.25,1.5,2,2.5,3,4,5,6,7.5,10].find(f=>f*mag>=raw)||10)*mag);
  const lower=Math.floor((min-(min===max?span/2:0))/step)*step;
  const upper=Math.ceil((max+(min===max?span/2:0))/step)*step;
  const y=v=>top+(base-top)*(upper-v)/(upper-lower||1);
  const x=i=>4+i*(w-11)/(data.length-1);
  const dots=data.map((v,i)=>[x(i),y(v)]);
  const line="M"+dots.map(pair=>pair.map(n=>n.toFixed(2)).join(" ")).join(" L");
  const rules=[];
  const axis=v=>{
    if(privateChart)return "";
    if(pctMode)return percent(toPercent(v),false);
    if(Math.abs(v)>=1e8)return "$"+(v/1e8).toLocaleString("en-US",{maximumFractionDigits:3})+"M";
    const digits=step%100===0?0:step%10===0?1:2;
    return "$"+(v/100).toLocaleString("en-US",{minimumFractionDigits:digits,maximumFractionDigits:digits});
  };
  for(let v=upper;v>lower-step*.1;v-=step){
    rules.push(`<line x1="3" x2="${w}" y1="${y(v)}" y2="${y(v)}" class="gridline"/>
      <text x="${width-2}" y="${y(v)+4}" text-anchor="end">${axis(v)}</text>`);
  }
  const dateFormat=ticks[0]===ticks.at(-1)?"long":
    (Tape.timestamp(a,ticks.at(-1))-Tape.timestamp(a,ticks[0])<=864e5?"time":"short");
  const stamps=[];
  const count=Math.min(ticks.length,w<270?3:w<465?4:w<545?5:6);
  const flatTime=ticks[0]===ticks.at(-1);
  for(let i=0;i<(flatTime?1:count);i++){
    const idx=Math.round((ticks.length-1)*i/(count-1));
    const t=ticks[idx];
    let label=at(t,dateFormat);
    if(!a.csv&&ui.range==="1D"&&i===0&&t%Tape.N===0&&!flatTime)label="9:30 AM";
    if(!a.csv&&ui.range==="1D"&&!flatTime&&a.tick%Tape.N===0){
      const minutes=({3:[570,765,960],4:[570,690,840,960],5:[570,660,765,870,960],6:[570,630,720,810,900,960]})[count][i];
      label=clock(minutes*60000,"time");
      stamps.push([4+(w-11)*(minutes-570)/390,label]);
    }else if(!stamps.some(s=>s[1]===label))stamps.push([x(idx),label]);
  }
  const axes=stamps.map(([p,s],i)=>`<text x="${p}" y="${h-8}" text-anchor="${!i?"start":i===stamps.length-1?"end":"middle"}">${s}</text>`).join("");
  const curve=`<defs><linearGradient id="chartwash" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".17"/><stop offset="1" stop-color="${color}" stop-opacity=".006"/></linearGradient></defs>
    <path d="${line} L ${x(data.length-1)} ${base} L 4 ${base} Z" fill="url(#chartwash)"/>
    <path d="${line}" stroke="${color}" stroke-width="2.6" fill="none" stroke-linejoin="round" stroke-linecap="round"/>
    <circle cx="${x(data.length-1)}" cy="${y(last)}" r="8" fill="${color}" opacity=".16"/>
    <circle cx="${x(data.length-1)}" cy="${y(last)}" r="4.2" fill="${color}" stroke="var(--bg)" stroke-width="1.7"/>`;
  const bars=details.map(({open,hi,lo,last:close},i)=>{
    const cx=(x(i)+x(i+1))/2,bw=Math.max(2,.65*(x(1)-x(0))),col=tint(close-open);
    return `<line x1="${cx}" y1="${y(lo)}" x2="${cx}" y2="${y(hi)}" stroke="${col}"/>
      <rect x="${cx-bw/2}" y="${y(Math.max(close,open))}" width="${bw}" height="${Math.max(1,Math.abs(y(open)-y(close)))}" fill="${col}" rx=".7"/>`;
  }).join("");
  el.innerHTML=`<svg viewBox="0 0 ${width} ${h}" aria-hidden="true">${rules.join("")}${axes}
    ${candles?bars:curve}
    <g id="pointer" visibility="hidden"><line y1="${top}" y2="${base}" stroke="var(--muted)" stroke-dasharray="4 4"/>
    <circle r="5" stroke="var(--bg)" stroke-width="2" fill="${color}"/></g>
    </svg><div class="graph-hint" hidden></div>`;
  const pointer=$("#pointer"),hint=$(".graph-hint");
  let current=data.length-1;
  function select(idx,tracking=true) {
    current=Math.max(0,Math.min(data.length-1,idx));
    const value=data[current],delta=value-first,pct=toPercent(value);
    const txt=privateChart?"••••••":priceText(value);
    const stamp=at(ticks[current],dateFormat==="time"?"time":ui.range==="1W"?"long":"date");
    const date=!a.csv&&!current&&ticks[0]%Tape.N===0&&ui.range==="1D"&&!flatTime?"9:30 AM":stamp;
    const title=tracking?date:(flatTime?"Since opening":Tape.descriptions[ui.range]);
    $("#amount").textContent=txt;
    $("#amount").classList.toggle("large-sum",txt.length>12);
    $("#amount").classList.toggle("wide-sum",txt.length>14);
    $("#movement").innerHTML=`<span class="pchange ${shade(delta)}">${ico(delta<0?"trending-down":"trending-up",18)}${privateChart?"••••":signed(delta)} (${percent(pct)})</span><span>${title}</span>`;
    el.setAttribute("aria-valuemax",String(data.length-1));
    el.setAttribute("aria-valuenow",String(current));
    el.setAttribute("aria-valuetext",date+" "+txt);
    pointer.setAttribute("visibility",tracking?"visible":"hidden");
    pointer.setAttribute("transform",`translate(${x(current)},0)`);
    pointer.lastElementChild.setAttribute("cy",y(value));
    hint.hidden=!tracking;
    if(tracking){
      const bar=details[current-1];
      hint.textContent=bar?`O ${priceText(bar.open)}  H ${priceText(bar.hi)}  L ${priceText(bar.lo)}  C ${priceText(bar.last)}`:date;
      hint.style.left=Math.max(1,Math.min(width-hint.offsetWidth,x(current)-hint.offsetWidth/2))+"px";
    }
  }
  select(data.length-1,false);
  el.onpointermove=e=>select(Math.round((e.clientX-el.getBoundingClientRect().left-4)/(w-11)*(data.length-1)));
  el.onpointerdown=el.onpointermove;
  el.onpointerleave=el.onblur=()=>select(data.length-1,false);
  el.onkeydown=e=>{
    const steps={ArrowLeft:current-1,ArrowDown:current-1,ArrowRight:current+1,ArrowUp:current+1,
      Home:0,End:data.length-1,Escape:data.length-1};
    if(Object.hasOwn(steps,e.key)){e.preventDefault();select(steps[e.key],e.key!=="Escape");}
  };
}
