"use strict";
function botPlot(name){
  return `<div id="botChart" tabindex="0" role="slider" aria-label="${name}. Use arrow keys for close details" aria-valuemin="0" aria-valuemax="1" aria-valuenow="0"></div>`;
}
function botStamp(ts,full=false){
  const date=clock(ts,full?"long":"short");
  return full?date+" UTC":date;
}
function renderBotChart(){
  const el=$("#botChart");
  if(!el)return;
  const v=Bot.view,preview=Bot.configuring(),r=v.session?.run;
  const price=preview||v.series==="price";
  const c=preview?v.draft:r.config;
  const bars=preview?(c.source==="sample"?Bot.sample(c.symbol):v.csv?.bars):r.bars.slice(19,r.at+1);
  if(!bars?.length)return;
  const n=bars.length,last=n-1;
  const points=price?bars.map(b=>b[1]):[c.capital,...r.history.map(x=>x.equity)];
  const hold=price?[]:[c.capital,...r.history.map(x=>x.hold)];
  const rules=price||c.engine==="rules"?[]:[c.capital,...r.history.map(x=>x.rules)];
  const values=points.concat(hold,rules);
  const hi=Math.max(...values),lo=Math.min(...values),net=points[last]-points[0];
  const color=net<0?"var(--coral)":"var(--line)";
  const W=el.clientWidth,H=el.clientHeight;
  if(W<40||H<60)return;
  const hide=state.privacy&&!price;
  const mini=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",notation:"compact",maximumFractionDigits:2});
  const money=v=>Math.abs(v)>1e7?mini.format(v/100):priceText(v);
  const pad=hide?5:W<400?70:82;
  const width=W-pad-12,base=H-34,top=14;
  const raw=Math.max(1,hi-lo),room=Math.max(2,Math.round(raw*.1));
  const min=lo-room,max=hi+room;
  const x=i=>8+(n===1?width*.5:i*width/last);
  const y=p=>top+(base-top)*(max-p)/(max-min);
  const axis=Array.from({length:5},(_,i)=>{
    const p=Math.round(min+(max-min)*i/4);
    return `<line class="gridline" x1="4" y1="${y(p)}" x2="${W-pad+1}" y2="${y(p)}"/><text x="${W-1}" y="${y(p)+4}" text-anchor="end">${hide?"":money(p)}</text>`;
  }).join("");
  const length=bars.at(-1)[0]-bars[0][0];
  const date=i=>clock(bars[i][0],length<=86400000?"time":"short");
  const count=Math.min(n,W<440?3:W<600?4:6);
  const dates=Array.from({length:count},(_,i)=>{
    const j=Math.round(last*i/Math.max(1,count-1));
    const anchor=n===1?"middle":i===0?"start":i===count-1?"end":"middle";
    return `<text x="${x(j)}" y="${H-6}" text-anchor="${anchor}">${date(j)}</text>`;
  }).join("");
  const path=a=>"M"+a.map((p,i)=>x(i).toFixed(1)+","+y(p).toFixed(1)).join("L");
  const series=(a,col,dash)=>a.length?`<path d="${path(a)}" fill="none" stroke="${col}" stroke-dasharray="${dash}" stroke-width="1.7" stroke-linejoin="round"/>`:"";
  const markers=!preview&&price&&r.bot.fills<=50?r.history.map((h,i)=>{
    if(!h.fill.side)return "";
    const buy=h.fill.side==="buy",cy=y(points[i+1]);
    return `<g transform="translate(${x(i+1)} ${cy})"><circle r="5" fill="${buy?"var(--green)":"var(--red)"}" stroke="var(--bg)" stroke-width="2"/><title>${buy?"Buy":"Sell"} · ${botStamp(bars[i+1][0],true)}</title></g>`;
  }).join(""):"";
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${axis}${dates}
    <defs><linearGradient id="botFill" x1="0" x2="0" y1="0" y2="1">
      <stop offset="0" stop-color="${color}" stop-opacity=".14"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>
    <path d="${path(points)} L${x(last)} ${base} L${x(0)} ${base} Z" fill="url(#botFill)"/>
    ${series(hold,"var(--muted)","5 4")}${series(rules,"var(--benchmark)","2 3")}
    <path d="${path(points)}" stroke="${color}" fill="none" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>
    <circle cx="${x(last)}" cy="${y(points[last])}" r="4.5" stroke="var(--bg)" stroke-width="1.5" fill="${color}"/>${markers}
    <g id="botCursor" visibility="hidden"><line y1="${top}" y2="${base}" stroke="var(--muted)" stroke-dasharray="4 3"/>
    <circle r="5" stroke="var(--bg)" stroke-width="2" fill="${color}"/></g></svg><div class="graph-hint" hidden></div>`;
  const pointer=$("#botCursor"),hint=$("#botChart .graph-hint");
  let index=last;
  function focus(i,track=true){
    index=Math.min(last,Math.max(0,i));
    const ts=bars[index][0],p=points[index];
    const kind=preview?"":r.history[index-1]?.fill.side;
    const label=botStamp(ts,true)+" · "+(hide?"Hidden":priceText(p))+(kind?" · "+titleCase(kind):"");
    el.setAttribute("aria-valuemax",last);
    el.setAttribute("aria-valuenow",index);
    el.setAttribute("aria-valuetext",label);
    pointer.setAttribute("visibility",track?"visible":"hidden");
    pointer.setAttribute("transform","translate("+x(index)+",0)");
    pointer.lastElementChild.setAttribute("cy",y(p));
    hint.hidden=!track;
    if(track){
      hint.textContent=label;
      hint.style.left=Math.max(1,Math.min(W-hint.offsetWidth,x(index)-hint.offsetWidth/2))+"px";
    }
    if(preview)$("#previewValue").textContent=priceText(p);
    if(!preview)v.offset=track?index:null;
  }
  if(v.offset!==null&&!preview)focus(v.offset);else focus(last,false);
  el.onpointermove=e=>focus(Math.round((e.clientX-el.getBoundingClientRect().left-8)/width*last));
  el.onpointerdown=el.onpointermove;
  el.onblur=el.onpointerleave=()=>focus(last,false);
  el.onkeydown=e=>{
    const j={ArrowLeft:index-1,ArrowDown:index-1,ArrowRight:index+1,ArrowUp:index+1,Home:0,End:last,Escape:last};
    if(Object.hasOwn(j,e.key)){e.preventDefault();focus(j[e.key],e.key!=="Escape");}
  };
}
