"use strict";
const $=sel=>document.querySelector(sel);
const dialog=$("#dialog");
const safe=str=>String(str??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const ico=(key,size=20,cls="")=>`<svg aria-hidden="true" class="ico ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">${GLYPHS[key]||""}</svg>`;
const command=(act,v="")=>`data-do="${act}" data-v="${safe(v)}"`;
function ib(act,label,glyph,v="",sz=20,cls=""){
  return `<button type="button" class="iconbtn ${cls}" aria-label="${safe(label)}" title="${safe(label)}" ${command(act,v)}>${ico(glyph,sz)}</button>`;
}
function btn(act,text,cls="primary",v="",icon=""){
  return `<button type="button" class="btn ${cls}" ${command(act,v)}>${icon?ico(icon,18):""}${text}</button>`;
}
const dollars=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"});
const priceText=c=>dollars.format(c/100);
const signed=n=>(n>0?"+":"")+priceText(n);
const percent=(n,sign=true)=>(n>0&&sign?"+":"")+n.toFixed(2)+"%";
const units=n=>(n/Book.UNIT).toLocaleString("en-US",{maximumFractionDigits:6});
const shade=n=>n<0?"down":n>0?"up":"neutral";
const tint=n=>n<0?"var(--coral)":n>0?"var(--line)":"var(--muted)";
const ui={page:"portfolio",symbol:"",range:"1D",type:"line",showPercent:false,sort:"worth",desc:true,
  period:"All",search:"",filter:"All",screen:"",focus:null,order:null,tab:"test",tickets:{}};
let state,revision,busy=false,hosted=false;
const account=()=>state.accounts[state.active];
const hidden=(v)=>state.privacy?"••••••":v;
const paperName=a=>a.kind==="demo"?"Demo portfolio":a.kind==="replay"?"CSV replay":"Practice account";
const titleCase=s=>s.slice(0,1).toUpperCase()+s.slice(1);
const pos=id=>Book.position(account(),id);
const asset=id=>Tape.stock(account(),id);
const clock=(time,mode="date")=>new Intl.DateTimeFormat("en-US",{timeZone:"UTC",...({
  short:{month:"short",day:"numeric"}, date:{month:"short",day:"numeric",year:"numeric"},
  time:{hour:"numeric",minute:"2-digit",hour12:true},long:{month:"short",day:"numeric",year:"numeric",hour:"numeric",minute:"2-digit",hour12:true}
})[mode]}).format(time).replaceAll("\u202f"," ");
function at(t=account().tick,mode="long"){return clock(Tape.timestamp(account(),t),mode);}
function inkLogo(){
  return `<svg class="wordmark" aria-hidden="true" viewBox="0 0 41 36"><g transform="translate(6,0) skewX(-12)"><rect x="1" y="12" width="8.5" height="21" rx="2.2" fill="#009b68"/><rect x="13" y="2" width="8.5" height="31" rx="2.2" fill="#00875b"/><rect x="25" y="8" width="8.5" height="25" rx="2.2" fill="#00b67a"/></g></svg>`;
}
function logo(id){
  const symbol=asset(id);
  if(!symbol?.logo) return `<span class="logo generic">${safe(id[0])}</span>`;
  const k=symbol.logo;
  return `<span class="logo ${k}"><svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">${LOGOS[k]}</svg></span>`;
}
function company(id,sub=null){
  return `<span class="company">${logo(id)}<span class="companytext"><strong>${safe(id)}</strong><small>${safe(sub??asset(id).name)}</small></span></span>`;
}
function star(id) {
  const watched=account().watch.includes(id);
  return ib("watch",watched?`Remove ${id} from watchlist`:`Add ${id} to watchlist`,"star",id,20,watched?"star chosen":"star");
}
function note(text,tone="info") {
  return `<div class="note ${tone}">${ico(tone==="error"?"circle-alert":"info",17)}<span>${text}</span></div>`;
}
let toastTimer;
function notify(msg,error=false) {
  const node=$("#toast");
  node.innerHTML=ico(error?"circle-alert":"circle-check",18)+`<span>${safe(msg)}</span>`;
  node.className="show"+(error?" error":"");
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>{node.className="";},4200);
}
function modal(title,content,name="sheet",focus=null){
  ui.screen=name;ui.restore=null;
  dialog.className=name;
  dialog.innerHTML=`<div class="modalhead"><h2 id="dialogTitle">${title}</h2>${ib("close","Close","x")}</div>
    <div class="modalbody">${content}</div><p class="modalerror" id="modalError" role="alert"></p>`;
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
  if(focus)dialog.querySelector(focus)?.focus({preventScroll:true});
}
function hideDialog(){dialog.close();ui.screen="";ui.order=null;ui.restore=null;}
function message(error){
  const msg=error.message||String(error);
  if (dialog.open && $("#modalError")) $("#modalError").textContent=msg;
  else notify(msg,true);
}
function input(key,label,value,opts={}){
  const {prefix="",suffix="",placeholder="",mode="decimal",max=18}=opts;
  return `<label class="inputlabel"><span>${label}</span><span class="inputbox">${prefix?`<b>${prefix}</b>`:""}<input id="${key}" inputmode="${mode}" autocomplete="off" maxlength="${max}" value="${safe(value)}" placeholder="${safe(placeholder)}">${suffix?`<small>${suffix}</small>`:""}</span></label>`;
}
const lineItem=(left,right,classes="")=>`<div class="kv ${classes}"><span>${left}</span><b>${right}</b></div>`;
function blank(icon,title,copy,action=""){
  return `<div class="empty">${ico(icon,30)}<h3>${title}</h3><p>${copy}</p>${action}</div>`;
}
function download(name,text,type="text/plain"){
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([text],{type}));link.download=name;
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);
}
function tv(id){
  const s=asset(id);
  const sym=s.venue?s.venue+":"+id:id;
  return `<a href="https://www.tradingview.com/chart/?symbol=${encodeURIComponent(sym)}" target="_blank" rel="noopener noreferrer" class="link tv">Open in TradingView ${ico("external-link",15)}</a>`;
}
function snippetTime(a=account()) {
  return a.csv?`Imported bars · ${at(a.tick,"long")} UTC`:`Simulated prices · ${at(a.tick,"time")} ET`;
}
