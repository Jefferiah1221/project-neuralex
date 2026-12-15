"use strict";
const storageKey="market-mind-paper-v1";
const apiHeaders={"X-Market-Mind":"local"};
let stopped=false;
async function request(endpoint,init={}){
  let response;
  try{response=await fetch("/api/"+endpoint,{...init,cache:"no-store",headers:{...apiHeaders,...init.headers},signal:AbortSignal.timeout(12000)});}
  catch{throw Error("Local app unavailable. Double-click Market Mind and reload this page to check your saved account.");}
  if(!response.ok){
    if(response.status===412)throw Error("Another tab saved changes. Reload this page before continuing.");
    if(response.status===413)throw Error("This account exceeds local storage limits.");
    throw Error("Could not access your local file. Saved data has been preserved.");
  }
  return response;
}
async function save(change){
  if(stopped||busy)throw Error("Please wait for your changes to save.");
  busy=true;
  try{
    const copy=structuredClone(state);
    const result=change(copy.accounts[copy.active],copy);
    Book.validate(copy);
    const data=JSON.stringify(copy);
    if(hosted){
      const res=await request("state",{method:"PUT",body:data,headers:{"Content-Type":"application/json","If-Match":revision}});
      revision=res.headers.get("ETag");
    }else{
      if(localStorage.getItem(storageKey)!==revision)throw Error("Another window saved changes. Reload before continuing.");
      try{localStorage.setItem(storageKey,data);}
      catch{throw Error("This browser could not save changes. Check storage or use the desktop app.");}
      revision=data;
    }
    state=copy;return result;
  }finally{busy=false;}
}
async function quit(){
  if(!hosted)return;
  await request("stop",{method:"POST"});stopped=true;
  hideDialog();$("#header").replaceChildren();$("#mobile").remove();$("#foot").replaceChildren();
  $("#main").innerHTML=blank("power","Market Mind is closed","You can close this tab. Double-click the app to come back.");
}
function applyTheme(){
  const dark=state.theme==="dark";
  document.documentElement.classList.toggle("dark",dark);
  $('meta[name="theme-color"]').content=dark?"#101719":"#ffffff";
}
function draw(){
  drawShell();
  $("#main").innerHTML=({portfolio:portfolioPage,markets:marketView,activity:activityView,bot:botPage,lab:labPage,stock:stockPage})[ui.page]();
  if(ui.page==="stock")drawTicket(ui.symbol);
  renderGraph();costPanel();renderBotChart();
  if(ui.page==="bot")Bot.refresh();
}
function navigate(page,symbol="",replace=false,fromHistory=false){
  if(!Object.hasOwn(routes,page)&&page!=="stock")page="portfolio";
  if(page==="stock"&&!Tape.universe(account()).some(s=>s.id===symbol)){page="portfolio";symbol="";}
  if(ui.page!=="stock")ui.previous=ui.page;
  hideDialog();
  ui.range="1D";ui.page=page;ui.symbol=symbol;ui.type="line";
  if(!fromHistory){
    const entry={page,symbol,previous:ui.previous};
    const fragment="#"+(symbol?"stock/"+symbol:page);
    const method=replace||location.hash===fragment?"replaceState":"pushState";
    try{history[method](entry,"",fragment);}catch{/* File previews can disable history. */}
  }
  draw();window.scrollTo({top:0});$("#main").focus({preventScroll:true});
}
function fromLocation(initial=false){
  const [page,symbol]=location.hash.slice(1).split("/");
  navigate(page||"portfolio",symbol||"",true,!initial);
  if(history.state?.previous&&Object.hasOwn(routes,history.state.previous)&&ui.page==="stock"){
    ui.previous=history.state.previous;draw();
  }
}
function refreshChart(el){
  const ident=el.dataset.do,value=el.dataset.v;
  $(".graph").outerHTML=graphBlock(ui.page==="stock"?ui.symbol:"");
  renderGraph();
  $(".graph [data-do='"+ident+"'][data-v='"+value+"']")?.focus({preventScroll:true});
}
async function toggleWatch(id){
  await save(a=>Book.toggleWatch(a,id));
  const active=account().watch.includes(id);
  const modalOpen=dialog.open;
  draw();
  if(modalOpen){
    pickerResults();$("#results .star[data-v='"+id+"']")?.focus({preventScroll:true});
  }else{
    $(".maincol .star[data-v='"+id+"']")?.focus({preventScroll:true});
    notify(id+(active?" added to watchlist":" removed from watchlist"));
  }
}
async function action(el){
  const {do:act,v}=el.dataset;
  if(act?.startsWith("bot")&&state&&!stopped){await botAction(act,v);return;}
  if(act==="retry"){location.reload();return;}
  if(stopped||busy||!state)return;
  if($("#modalError"))$("#modalError").textContent="";
  switch(act){
    case "close":hideDialog();break;
    case "go":navigate(v);break;
    case "back":navigate(ui.previous||"portfolio","",true);break;
    case "stock":navigate("stock",v);break;
    case "watch":await toggleWatch(v);break;
    case "search":case "editWatch":case "chooseTrade":picker(act);break;
    case "privacy":await save((a,s)=>s.privacy=!s.privacy);draw();$('[data-do="privacy"]')?.focus({preventScroll:true});break;
    case "period":ui.range=v;refreshChart(el);break;
    case "type":ui.type=v;refreshChart(el);break;
    case "scale":ui.showPercent=v==="pct";refreshChart(el);break;
    case "sort":
      ui.desc=v===ui.sort?!ui.desc:v!=="id";ui.sort=v;draw();$('[data-do="sort"][data-v="'+v+'"]')?.focus({preventScroll:true});break;
    case "marketFilter":ui.filter=v;draw();$('.filters button[aria-pressed="true"]')?.focus({preventScroll:true});break;
    case "orderFilter":ui.period=v;draw();$('.filters button[aria-pressed="true"]')?.focus({preventScroll:true});break;
    default:await orderAction(act,v,el);await toolsAction(act,v);await labAction(act,v);
  }
}
document.addEventListener("click",e=>{
  if(e.target.closest(".skip")){e.preventDefault();$("#main").focus();return;}
  const el=e.target.closest("[data-do]");
  if(el&&!el.disabled)action(el).catch(message);
  else if(e.target===dialog&&!busy){
    const r=dialog.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)hideDialog();
  }
});
document.addEventListener("input",e=>{
  if(e.target.id==="tickerQuery")pickerResults();
  if(e.target.closest("#costForm")){ui.costDraft=costValues();costPanel();}
  if(e.target.closest(".rule-grid")&&$("#ruleOutput"))$("#ruleOutput").replaceChildren();
  ticketInput(e);
});
document.addEventListener("change",e=>{
  if(e.target.dataset.key==="type")changeTicket(e.target.closest(".ticket"),"type",e.target.value);
  if(["ruleSymbol","promptSymbol"].includes(e.target.id))ui.labSymbol=e.target.value;
});
document.addEventListener("submit",e=>{
  e.preventDefault();
  if(!busy&&e.target.matches(".ticket"))reviewOrder(e.target);
});
document.addEventListener("keydown",e=>{
  if(!state||busy||stopped||e.isComposing)return;
  if(e.target.id==="tickerQuery"&&e.key==="Enter"){
    e.preventDefault();$("#results .asset-row")?.click();return;
  }
  if(dialog.open||e.target.closest("input,select,textarea"))return;
  if(e.key==="/"||(e.key.toLowerCase()==="k"&&(e.ctrlKey||e.metaKey))){e.preventDefault();picker("search");}
});
dialog.addEventListener("cancel",e=>{e.preventDefault();if(!busy)hideDialog();});
window.addEventListener("popstate",()=>{if(state&&!stopped)fromLocation();});
let resizeId;
window.addEventListener("resize",()=>{cancelAnimationFrame(resizeId);resizeId=requestAnimationFrame(()=>{renderGraph();renderBotChart();});});
async function openAccount(){
  hosted=location.protocol!=="file:";
  try{
    let saved;
    if(hosted){
      const result=await request("state");
      revision=result.headers.get("ETag");
      if(!revision)throw Error("Open Market Mind with the desktop app or the local HTML file.");
      saved=await result.json();
    }else{
      revision=localStorage.getItem(storageKey);saved=revision===null?null:JSON.parse(revision);
    }
    state=Book.validate(saved===null?Book.init():saved);
    applyTheme();fromLocation(true);
    if(hosted&&ui.page!=="bot")Bot.refresh();
  }catch(error){
    state=null;
    $("#main").innerHTML=blank("database","Unable to open the paper account",
      "Your saved data hasn’t been changed. "+safe(error.message),btn("retry","Reload","secondary"));
  }
}
openAccount();
