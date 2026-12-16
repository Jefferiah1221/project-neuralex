"use strict";
// The desktop service has exactly one clock. The portable file uses the same
// Go executor, compiled as WebAssembly, while this tab stays open.
const Bot=(()=>{
  const key="market-mind-paper-bot-2";
  const engines={rules:"Moving averages",neighbors:"Pattern model",local:"Local language model",codex:"Codex CLI",gemini:"Gemini · Antigravity"};
  const sources={sample:"Sample stocks",csv:"Import CSV",kraken:"BTC/USD · live", "btc-history":"BTC/USD · replay",iex:"US stocks · live"};
  const live=c=>c.source==="kraken"||c.source==="iex";
  const remote=c=>["local","codex","gemini"].includes(c.engine);
  const feeds=c=>live(c)||c.source==="btc-history";
  const btc=c=>c.source==="kraken"||c.source==="btc-history";
  const display=c=>btc(c)?"BTC/USD":c.symbol;
  const defaults=()=>({engine:"rules",source:"sample",symbol:"NVDA",capital:500000,stake:50000,fee:50,slipBP:5,stop:5000,overhead:0,budget:0});
  const sample=id=>Array.from({length:120},(_,i)=>{
    const t=(i-119)*Tape.N;
    return [Tape.timestamp({},t),Tape.price({},id,t)];
  });
  const view={session:null,features:{},loading:false,error:"",setup:false,draft:defaults(),fast:false,
    csv:null,filter:"fills",rows:6,series:"balance",offset:null,sending:false};
  let rev=null,tag="",serial=0,timer=0,offlineReady=null;
  const running=()=>view.session?.status==="running";
  const configuring=()=>!view.session?.run||view.setup;
  async function initFile(){
    if(typeof window.paperCommand==="function")return;
    const packed=$("#bot-module")?.textContent;
    if(!packed||typeof Go!=="function"||typeof DecompressionStream!=="function")throw Error("Use the desktop app or open the offline file in a current browser.");
    const bytes=Uint8Array.from(atob(packed),c=>c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const go=new Go();
    const {instance}=await WebAssembly.instantiate(await new Response(stream).arrayBuffer(),go.importObject);
    go.run(instance).catch(()=>fail("The offline bot stopped. Reopen the file to resume."));
    if(typeof window.paperCommand!=="function")throw Error("This browser could not start the offline bot.");
  }
  async function offline(cmd){
    await (offlineReady??=initFile());
    const saved=localStorage.getItem(key);
    if(cmd&&saved!==rev)throw Error("A different tab updated the saved run. Reload to continue.");
    const response=JSON.parse(window.paperCommand(cmd?"send":"open",cmd?JSON.stringify(cmd):saved||""));
    if(response.error)throw Error(response.error);
    rev=saved;
    if(response.session.run){
      const next=JSON.stringify(response.session);
      if(next!==saved){
        try{localStorage.setItem(key,next);}
        catch{throw Error("Insufficient browser storage. Reopen the file or use the desktop app.");}
        rev=next;
      }
    }
    return response;
  }
  async function desktop(cmd){
    const headers={"X-Market-Mind":"local"};
    if(cmd)headers["Content-Type"]="application/json";
    else if(tag)headers["If-None-Match"]=tag;
    let response;
    try{
      response=await fetch("/api/bot",{method:cmd?"POST":"GET",headers,body:cmd?JSON.stringify(cmd):undefined,cache:"no-store",signal:AbortSignal.timeout(11500)});
    }catch{throw Error("The local app did not respond. Reopen it to check the last saved fill.");}
    if(response.status===304)return null;
    if(!response.headers.get("Content-Type")?.includes("application/json"))throw Error("Open the Market Mind Bot desktop app to use this page.");
    const data=await response.json();
    if(!response.ok||data.error)throw Error(data.error||"Could not open the bot account.");
    return {tag:response.headers.get("ETag"),...data};
  }
  function repaint(){
    if(!state||stopped)return;
    if(ui.page==="bot"){
      const focused=document.activeElement;
      const ref=focused?.dataset?.do,v=focused?.dataset?.v;
      const graph=focused?.id==="botChart";
      $("#main").innerHTML=botPage();
      renderBotChart();
      if(!dialog.open){
        if(ref)Array.from($("#main").querySelectorAll("[data-do]")).find(e=>e.dataset.do===ref&&e.dataset.v===v)?.focus({preventScroll:true});
        if(graph)$("#botChart")?.focus({preventScroll:true});
      }
    }
    const shortcut=$("#botShortcut");
    if(shortcut)shortcut.outerHTML=botShortcut();
    for(const el of document.querySelectorAll('nav [data-v="bot"]')){
      el.title=running()?"Trading bot is running":"Trading bot";
      el.classList.toggle("bot-on",running());
    }
  }
  function fail(msg){
    view.error=msg;
    clearTimeout(timer);
    repaint();
  }
  function schedule(){
    clearTimeout(timer);
    if(stopped||view.error||view.sending)return;
    if(!hosted){
      if(running())timer=setTimeout(()=>send("tick").catch(e=>fail(e.message)),view.session.fast?25:210);
      return;
    }
    const delay=running()?(live(view.session.run.config)?2600:document.hidden?2600:390):ui.page==="bot"?2600:9000;
    timer=setTimeout(refresh,delay);
  }
  function accept(data){
    if(!data)return;
    const before=view.session;
    if(data.tag)tag=data.tag;
    view.session=data.session;view.features=data.features;
    if(before?.id!==data.session.id){
      view.rows=6;view.offset=null;view.series="balance";view.filter="fills";view.setup=false;
    }
    if(before?.status==="running"&&data.session.status==="finished"&&ui.page!=="bot"){
      notify("Paper run finished. Open Trading bot to see the result.");
    }
    if(data.session.status==="running")view.setup=false;
    if(!before||before.rev!==data.session.rev||before.id!==data.session.id)repaint();
  }
  async function refresh(){
    if(stopped||view.sending||view.loading)return;
    if(!hosted&&ui.page!=="bot")return;
    if(!hosted&&view.session&&!view.error)return;
    const id=++serial;
    view.loading=true;
    try{
      const data=await (hosted?desktop():offline());
      if(serial===id&&!stopped){
        const err=view.error;
        view.error="";accept(data);
        if(err)repaint();
      }
    }catch(e){if(serial===id)fail(e.message);}
    finally{view.loading=false;schedule();}
  }
  async function send(action,extras={}){
    if(view.sending||!view.session||stopped)return;
    clearTimeout(timer);serial++;
    view.sending=true;
    const cmd={id:view.session.id,rev:view.session.rev,action,...extras};
    const b=$('#main [data-do="botStart"]');
    if(b&&action==="start"){b.disabled=true;b.textContent="Starting…";}
    try{
      const data=await (hosted?desktop(cmd):offline(cmd));
      if(stopped)return;
      view.error="";
      if(action!=="tick"&&dialog.open&&ui.screen.startsWith("bot"))hideDialog();
      accept(data);
    }catch(e){
      if(b&&action==="start"){b.disabled=false;b.textContent="Start bot";}
      if(hosted){tag="";setTimeout(refresh,0);}
      else if(/storage|different tab/.test(e.message))fail(e.message);
      throw e;
    }finally{view.sending=false;schedule();}
  }
  function retry(){tag="";if(!hosted){location.reload();return;}refresh();}
  function setup(){
    const s=view.session;
    view.setup=true;
    view.draft=s?.run?{...s.run.config}:defaults();
    view.fast=!!s?.fast;
    view.csv=null;
    if(view.draft.source==="csv"&&s?.run)view.csv={id:view.draft.symbol,bars:s.run.bars};
    repaint();
    window.scrollTo({top:0});
  }
  function start(){
    const c=view.draft;
    if(view.features.syntheticOnly&&(c.source!=="sample"||!["rules","neighbors"].includes(c.engine)))throw Error("Synthetic candidate: sample replay and deterministic strategies only.");
    if(c.source==="csv"&&!view.csv)throw Error("Choose a CSV with at least 22 rows first.");
    if(c.source==="csv")c.symbol=view.csv.id;
    const bars=c.source==="sample"?sample(c.symbol):c.source==="csv"?view.csv.bars:[];
    const connected=feeds(c)||remote(c);
    if(connected&&!$("#botConsent")?.checked)throw Error("Check the connection details before starting.");
    return send("start",{config:c,bars,fast:view.fast&&!live(c),consent:connected});
  }
  return {view,engines,sources,live,remote,feeds,btc,display,defaults,sample,configuring,running,refresh,retry,repaint,send,setup,start};
})();
