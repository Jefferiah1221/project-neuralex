"use strict";
function botShortcut(){
  const s=Bot.view.session,r=s?.run;
  const title=Bot.running()?"Bot running":s?.status==="finished"?"Paper run complete":r?"Bot paused":"Try the trading bot";
  const detail=r?safe(Bot.display(r.config))+" · "+r.bot.fills+" paper fills":"Watch it trade on paper";
  return `<button class="shortcut" id="botShortcut" ${command("go","bot")}>
    ${topography()}<span class="lab-copy">${title}</span>
    <span class="lab-action">${ico("chart-no-axes-combined",17)}${detail} ${ico("arrow-right",15)}</span></button>`;
}
function botChoice(key,label,items,current){
  return `<label class="inputlabel">${label}<select id="${key}">${items.map(([v,name])=>`<option value="${safe(v)}" ${current===v?"selected":""}>${safe(name)}</option>`).join("")}</select></label>`;
}
function engineNotes(c){
  const v=Bot.view,f=v.features;
  return {
    rules:"Buy when the 5-bar average is above the 20-bar average. Sell otherwise.",
    neighbors:"Compare recent price changes with seven similar past patterns. Buy if at least four beat estimated trading costs.",
    local:`Ask ${safe(f.local)} at 127.0.0.1:${f.port} to choose between holding and cash. Requires a running model server.`,
    codex:"Ask Codex to choose between holding and cash. Requires the signed-in Codex CLI and uses your ChatGPT allowance.",
    gemini:`Ask ${safe(f.geminiModel||"Gemini")} via the signed-in Antigravity CLI. Check Google’s quota and any paid overage settings first.`
  }[c.engine];
}
function consentNote(c){
  if(Bot.remote(c))return `${Bot.btc(c)?"Get BTC/USD prices from Kraken. ":""}Send up to ${c.budget} ${c.budget===1?"review":"reviews"} to ${c.engine==="local"?"my model endpoint":c.engine==="gemini"?"Google via Antigravity":"Codex"}. Each shares 20 closes, position status, estimated costs and review interval.${c.source==="csv"?" I have permission to share this data.":""}`;
  if(Bot.feeds(c))return c.source==="iex"?"Request IEX price data from Alpaca using the desktop app’s environment keys.":"Get BTC/USD minute prices from Kraken’s public API.";
  return "";
}
function botForm(){
  const {draft:c,features:f,fast,csv,session}=Bot.view;
  const sources=Object.entries(Bot.sources).filter(([v])=>f.syntheticOnly?v==="sample":f.desktop||["sample","csv"].includes(v));
  const engines=Object.entries(Bot.engines).filter(([v])=>["rules","neighbors"].includes(v)||(!f.syntheticOnly&&f.desktop&&(!Bot.feeds(c)||Bot.btc(c)&&v==="local")));
  const ticker=Bot.btc(c)?"":c.source==="csv"?
    `<label class="inputlabel">CSV file<input type="file" id="botFile" accept=".csv,text/csv"></label>
    ${csv?`<small>${safe(csv.id)} · ${csv.bars.length.toLocaleString()} completed bars</small>`:""}`:
    botChoice("botSymbol","Stock",Tape.stocks.map(s=>[s.id,s.id+" · "+s.name]),c.symbol);
  const unavailable=c.source==="iex"&&!f.alpaca?"Alpaca credentials weren’t found. Choose sample stocks or import your own CSV.":
    c.engine==="codex"&&!f.codex?"No Codex CLI detected. Choose an on-device strategy to continue.":
    c.engine==="gemini"&&!f.gemini?"Antigravity CLI or Gemini model unavailable. Choose an on-device strategy to continue.":"";
  return `<section class="panel inset bot-form" aria-label="Paper bot settings">
    <div class="row"><h2>${c.source==="sample"?"Set up a demo":"Set up a run"}</h2>${ib("botHelp","How the bot works","circle-help")}</div>
    ${botChoice("botSource","Price source",sources,c.source)}
    ${ticker}
    ${botChoice("botEngine","Strategy",engines,c.engine)}
    <p class="fine engine-note">${engineNotes(c)}${Bot.live(c)&&Bot.remote(c)?" Review once per minute, then close at the next eligible bar.":""}</p>
    ${Bot.remote(c)?botChoice("botBudget","Maximum requests",(c.engine==="local"?[1,2,3,6,9,12]:[1,2,3]).map(n=>[n,n+" per run"]),c.budget):""}
    <button class="run-options" ${command("botOptions")}><span><b>${c.source==="sample"?"Sample cash & limits":"Cash & limits"}</b><small>${priceText(c.capital)} paper cash · ${priceText(c.stake)} entry</small></span>${ico("sliders-horizontal",19)}</button>
    <small>${priceText(c.stop)} drawdown stop · ${priceText(c.fee)} per fill<br>${c.slipBP} bp slippage · ${priceText(c.overhead)} run cost</small>
    ${!Bot.live(c)?`<label class="checkline"><input type="checkbox" id="botFast" ${fast?"checked":""}>Fast replay</label>`:""}
    ${unavailable?note(unavailable,"warning"):
      consentNote(c)?`<label class="checkline"><input type="checkbox" id="botConsent">${consentNote(c)}</label>`:""}
    ${session.run?`<p class="fine replace">Starting replaces this bot’s detailed log. Its summary stays under Past runs. ${btn("botExport","Export log","textbtn")}</p>`:""}
    <p class="order-error" id="botError" role="alert"></p>
    <button type="button" class="btn primary full" ${command("botStart")} ${unavailable?"disabled":""}>${ico("play",17)}Start bot</button>
    ${session.run?btn("botCancel","Back to run","textbtn full"):""}
  </section>`;
}
function botIntro(){
  const {draft:c,csv}=Bot.view;
  const sample=c.source==="sample",file=c.source==="csv",has=sample||file&&csv;
  const b=sample?Bot.sample(c.symbol):file?csv?.bars:null;
  const message=sample?"Sample daily prices":file?"Imported prices":Bot.live(c)?"One-minute closes":"Last 260 completed minutes";
  const how=sample?"The first 20 closes give the bot its starting history. It checks the next 100 bars automatically.":
    file?"Use 22 to 5,000 rows in ascending order. Include date,open,high,low,close in the header and prices in dollars. Only use data licensed for this purpose.":
    Bot.live(c)?"The desktop app watches completed one-minute bars while your laptop is awake. Missing or stale prices won’t trigger a fill.":
    "Replay four hours of completed BTC/USD prices after a 20-minute warm-up. No Kraken account is needed.";
  return `<div class="bot-heading"><div><h1>Trading bot</h1><p class="subtitle">${sample?"Sample data · Invented prices and paper cash":"Trade on paper in a separate account."}</p></div></div>
    <div class="frame bot-setup">
    <div class="maincol">
      ${has?`<div class="row preview-head"><h2>${safe(Bot.display(c))} <span>· ${message}</span></h2><span class="fine">${b.length.toLocaleString()} bars</span></div>
      <div class="figure" id="previewValue">${priceText(b.at(-1)[1])}</div>
      <div class="movement" id="previewDate">${clock(b[0][0])} – ${clock(b.at(-1)[0])}</div>
      ${botPlot("Price preview")}`:
        `<div class="bot-source"><div class="bot-source-title">${ico(file?"file-up":"chart-candlestick",28)}<h2>${file?"Import price history":safe(Bot.display(c))}</h2></div>
        <p>${file?"Select a CSV to preview the closing prices.":message+" from "+(c.source==="iex"?"Alpaca IEX":"Kraken")+". Prices load when you start."}</p>
        ${file?btn("botTemplate","Download sample CSV","textbtn","","download"):""}</div>`}
      <div class="bot-explain">
        <div class="row"><h2>How this run works</h2>${btn("botPine","Pine chart","textbtn","","chart-candlestick")}</div>
        <p>${ico("clock-3",19)}<span>${how}</span></p>
        <p>${ico("arrow-down-up",19)}<span>Orders fill at the next close with costs included. The bot can hold one position or stay in cash.</span></p>
        <p>${ico("coins",19)}<span>At an unchanged price, buying and selling ${priceText(c.stake)} costs about ${priceText(Math.round(c.fee*2+2*c.stake*c.slipBP/(10000+c.slipBP)))} in fees and slippage.</span></p>
        <p>${ico("shield-check",19)}<span>The bot exits on the next close after a ${priceText(c.stop)} drop from peak value. A price gap can increase that loss.</span></p>
      </div>
    </div>
    ${botForm()}
    </div>`;
}
function botOptions(){
  const c=Bot.view.draft;
  const field=(id,label,value)=>input(id,label,(value/100).toFixed(2),{prefix:"$"});
  modal("Cash & limits",`<p class="fine">Use simulated dollars. Orders cannot borrow cash or open a short position.</p>
    <div class="bot-pairs">${field("botCapital","Starting cash",c.capital)}${field("botStake","Entry size",c.stake)}</div>
    <small>Each entry can use up to 20% of starting cash.</small>
    ${field("botStop","Stop after a drop from peak value",c.stop)}
    <div class="bot-pairs">${field("botFee","Fee per fill",c.fee)}${input("botSlip","Slippage",c.slipBP,{mode:"numeric",suffix:"bp"})}</div>
    <small>5 basis points adds 0.05% to a buy and subtracts 0.05% from a sale.</small>
    ${field("botCost","Extra cost for this run",c.overhead)}
    <small>Include any share of subscriptions or model costs here. This reduces the net result once. It doesn’t change buying power.</small>
    <div class="actions">${btn("close","Cancel","secondary")}${btn("botApply","Save limits")}</div>`,"bot-options");
}
function botApply(){
  const read=(k,label)=>Book.cents($("#bot"+k).value,label);
  const capital=read("Capital","Starting cash"),stake=read("Stake","Entry size"),stop=read("Stop","Drawdown stop");
  const fee=read("Fee","Fee"),overhead=read("Cost","Extra cost");
  const slipBP=Number($("#botSlip").value);
  if(capital<10000||capital>1e7)throw Error("Use $100 to $100,000 in starting cash.");
  if(stake<1000||stake>capital/5)throw Error("Entry size must be $10 to "+priceText(Math.floor(capital/5))+".");
  if(stop<100||stop>stake)throw Error("Set a stop between $1 and your entry size.");
  if(fee>Math.min(stake/10,1000))throw Error("Use a fee up to $10 or 10% of the entry, whichever is smaller.");
  if(!/^\d+$/.test($("#botSlip").value)||slipBP>200)throw Error("Slippage must be a whole number from 0 to 200.");
  if(overhead>capital)throw Error("Run cost exceeds starting cash.");
  Object.assign(Bot.view.draft,{capital,stake,stop,fee,overhead,slipBP});
  hideDialog();Bot.repaint();
}
async function botInput(el){
  const v=Bot.view,c=v.draft;
  switch(el.id){
    case "botFast":v.fast=el.checked;return;
    case "botSource":
      c.source=el.value;
      if(Bot.feeds(c)&&Bot.remote(c)&&!(Bot.btc(c)&&c.engine==="local")){c.engine="rules";c.budget=0;}
      c.symbol=Bot.btc(c)?"BTCUSD":c.source==="csv"?v.csv?.id||"CSV":Tape.items[c.symbol]?c.symbol:"NVDA";
      break;
    case "botSymbol":c.symbol=el.value;break;
    case "botEngine":c.engine=el.value;c.budget=c.engine==="local"?6:Bot.remote(c)?2:0;break;
    case "botBudget":c.budget=Number(el.value);break;
    case "botFile":{
      const file=el.files?.[0];if(!file)return;
      v.csv=null;
      c.symbol="CSV";
      if(file.size>1500000)throw Error("Choose a CSV smaller than 1.5 MB.");
      const ticker=file.name.split(/[._ -]/)[0].toUpperCase();
      const result=Tape.parseCSV(/^[A-Z][A-Z0-9]{0,9}$/.test(ticker)?ticker:"CSV",await file.text());
      if(result.bars.length<22||result.bars.length>5000)throw Error("Choose 22 to 5,000 bars for the bot.");
      if(!el.isConnected||el.files?.[0]!==file)return;
      v.csv={id:result.id,bars:result.bars.map(b=>[b[0],b[4]])};c.symbol=result.id;
      break;
    }
    default:return;
  }
  Bot.repaint();
  $("#"+el.id)?.focus({preventScroll:true});
}
function botAlert(err){
  if(dialog.open||!$("#botError")){message(err);return;}
  const e=$("#botError");e.textContent=err.message;e.scrollIntoView({block:"nearest"});
}
document.addEventListener("change",e=>{if(e.target.closest(".bot-form"))botInput(e.target).catch(botAlert);});
