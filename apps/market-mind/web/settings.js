"use strict";
function picker(mode){
  const title={search:"Search stocks",chooseTrade:"Trade a stock",editWatch:"Edit watchlist"}[mode];
  modal(title,`<label class="finder">${ico("search")}<input id="tickerQuery" type="search" aria-label="Company name or symbol" placeholder="Company name or symbol" autocomplete="off" spellcheck="false"></label>
    <div class="row finder-caption"><span id="searchCount"></span>${mode==="editWatch"?btn("close","Done","textbtn"):""}</div>
    <div id="results"></div>`,mode,"#tickerQuery");
  pickerResults();
}
function pickerResults(){
  const q=$("#tickerQuery").value.toLowerCase().trim();
  const watch=ui.screen==="editWatch",trade=ui.screen==="chooseTrade";
  const matches=Tape.universe(account()).filter(s=>(s.id+" "+s.name).toLowerCase().includes(q));
  $("#searchCount").textContent=watch?account().watch.length+" on watchlist":matches.length+" "+(matches.length===1?"stock":"stocks");
  $("#results").innerHTML=matches.map(s=>priceRow(s.id,{edit:!trade,graph:false,picker:trade?"trade":watch?"watch":"stock"})).join("")||
    blank("search","No stocks found",account().csv?"Only your imported symbol is available here.":"Try a different symbol from the simulated market.");
}
function funds(){
  const a=account(),equity=Book.equity(a),gain=equity-a.initial;
  modal("Buying power",`<div class="modal-figure">${hidden(priceText(Book.available(a)))}</div>
    <p class="fine">Cash available for new paper orders.</p>
    <div class="divided">${lineItem("Cash",hidden(priceText(a.cash)))}
      ${lineItem("Reserved for orders",hidden(priceText(Book.heldCash(a))))}
      ${lineItem("Holdings",hidden(priceText(equity-a.cash)))}
      ${lineItem("Portfolio value",hidden(priceText(equity)),"sum")}</div>
    ${lineItem("Starting cash",hidden(priceText(a.initial)))}
    ${lineItem("All-time return",hidden(signed(gain)),shade(gain))}
    ${lineItem("Fees paid",hidden(priceText(a.feeTotal)))}
    ${note("Pending buys reserve cash. A canceled order releases it. To choose a starting balance, open a practice account.")}
    <div class="actions">${btn("accounts","Accounts","secondary")}${btn("chooseTrade","Trade")}</div>`);
}
function positionsDialog(){
  const a=account(),rows=Book.positions(a).sort((x,y)=>y.worth-x.worth);
  modal("Holdings",`<p class="fine">Market value and total return, including buy fees.</p>
    <div class="all-positions">${rows.map(r=>`<button class="orderrow" ${command("stock",r.id)}>
      ${company(r.id,hidden(units(r.units))+" shares")}<span class="quote"><b>${hidden(priceText(r.worth))}</b>
      <small class="${shade(r.profit)}">${hidden(signed(r.profit))}${r.cost?" ("+percent(r.pct)+")":""}</small></span>${ico("chevron-right",16)}</button>`).join("")}</div>
    ${lineItem("Total invested value",hidden(priceText(Book.equity(a)-a.cash)),"sum")}
    <div class="actions">${btn("funds","View cash","secondary")}${btn("close","Done")}</div>`);
}
function option(act,title,sub,glyph,v="",active=false){
  return `<button class="option" ${command(act,v)}>${ico(glyph,20)}<span>${title}<small>${sub}</small></span>${ico(active?"check":"chevron-right",18,active?"up":"")}</button>`;
}
function accountsDialog(){
  const list=Object.entries(state.accounts);
  modal("Paper accounts",`<p class="fine">Each account has its own cash, watchlist and orders. ${hosted?"Saved on this laptop.":"Saved in this browser."}</p>
    <div class="optionlist">${list.map(([kind,a])=>option("switch",paperName(a),
      (a.csv?safe(a.csv.id):kind==="demo"?"Sample holdings":"Your trades")+" · "+hidden(priceText(Book.equity(a))),kind==="demo"?"briefcase-business":kind==="practice"?"wallet":"table-2",kind,kind===state.active)).join("")}</div>
    ${!state.accounts.practice?btn("newPractice","Start a practice account","primary full","","plus"):""}
    ${btn("import",state.accounts.replay?"Replace CSV replay":"Import price history","secondary full","","file-up")}
    ${btn("reset","Reset "+paperName(account()).toLowerCase(),"textbtn full","","rotate-ccw")}`);
}
function accountForm(reset){
  const a=account(),kind=reset?a.kind:"practice";
  const amount=reset?(a.initial/100).toFixed(2):"10000";
  const copy=reset?"This clears this account’s orders, watchlist changes, fees and lab entries. Other accounts stay as they are.":
    "Start in cash and choose every trade yourself. You can return to the demo portfolio at any time.";
  modal(reset?"Reset "+paperName(a).toLowerCase()+"?":"Start practicing",`<p class="muted">${copy}</p>
    ${kind==="demo"?"":input("openingCash","Starting cash",amount,{prefix:"$"})}
    ${reset?note(kind==="demo"?"Restore the original five sample holdings.":"Start this account over at the first price.","warning"):""}
    <div class="actions">${btn("accounts","Back","secondary")}${btn(reset?"doReset":"doCreate",reset?"Reset account":"Start practicing",reset?"danger":"primary",kind)}</div>`,reset?"reset":"create");
}
function openingCash(){
  const initial=Book.cents($("#openingCash").value,"Starting cash");
  if(initial<100)throw Error("Start with at least $1.");
  return initial;
}
async function changeAccount(kind,make){
  await save((a,s)=>{
    if(make)s.accounts[kind]=make(a);
    if(!Object.hasOwn(s.accounts,kind))throw Error("Account unavailable.");
    s.active=kind;
  });
  ui.tickets={};ui.costDraft=null;ui.ruleDraft=null;ui.labSymbol=null;ui.filter="All";ui.period="All";ui.tab="test";ui.range="1D";ui.showPercent=false;
  navigate("portfolio","",true);
  notify(paperName(account())+" selected");
}
function importPanel(){
  const old=state.accounts.replay;
  modal("Import price history",`<p class="fine">Choose a CSV file you have permission to use. The replay starts at the first close. Advance it one bar at a time.</p>
    <div class="formgrid">${input("csvId","Symbol","",{mode:"text",placeholder:"XYZ",max:10})}${input("openingCash","Starting cash","10000",{prefix:"$"})}</div>
    <label class="inputlabel">Price file<input id="csvFile" type="file" accept=".csv,text/csv"></label>
    <p class="fine">Use 3 to 20,000 rows in date order. The first five columns must be date, open, high, low and close. Use YYYY-MM-DD or UTC timestamps and USD prices with up to two decimal places.</p>
    ${btn("sample","Download sample CSV","textbtn","","download")}
    ${old?note("Continuing replaces your saved "+safe(old.csv.id)+" replay and its trades. Demo and practice are unchanged.","warning"):""}
    <div class="actions">${btn("accounts","Back","secondary")}${btn("readCSV",old?"Replace replay":"Start replay",old?"danger":"primary")}</div>`,"import");
}
async function readCsv(){
  const file=$("#csvFile").files[0],id=$("#csvId").value,initial=openingCash(),screen=$("#csvFile");
  if(!file||file.size>3*1024*1024)throw Error("Choose a CSV of at most 3 MB.");
  const csv=Tape.parseCSV(id,await file.text());
  if(!dialog.open||screen!==$("#csvFile"))return;
  await changeAccount("replay",()=>Book.newAccount("replay",initial,csv));
  navigate("stock",csv.id);
  replayDialog();
}
function exampleFile(){
  const rows=["date,open,high,low,close"];
  let p=10000;
  for(let i=0;i<60;i++){
    const date=new Date(Date.UTC(2026,0,i+1)).toISOString().slice(0,10);
    const close=10000+Math.round(650*Math.sin(i*.32)+160*Math.sin(i*.75)+i*11);
    rows.push([date,...[p,Math.max(p,close)+81,Math.min(p,close)-64,close].map(n=>(n/100).toFixed(2))].join(","));
    p=close;
  }
  download("XYZ-synthetic-example.csv",rows.join("\r\n")+"\r\n","text/csv");
}
function settingsDialog(){
  const a=account(),dark=state.theme==="dark";
  modal("Settings",`<div class="optionlist">
    ${option("accounts","Paper accounts",paperName(a),"wallet")}
    ${option("replay","Replay clock",snippetTime(), "clock-3")}
    ${option("fees","Trading fees",priceText(a.fee)+" per fill · "+paperName(a),"coins")}
    ${option("theme",dark?"Use light mode":"Use dark mode","Applies to all accounts",dark?"sun":"moon")}
    ${option("backup","Backup and restore","Manual accounts only · Use Export run for the bot","database")}
    ${option("help","How it works","Simulation rules, storage and charting","circle-help")}
    ${hosted?option("stopPrompt","Quit Market Mind","Stop the local server on this computer","power"):""}
    </div><p class="fine">Market Mind Bot · Paper trading · 2.0</p>`,"settings");
}
function backupDialog(){
  const a=account();
  modal("Backup and restore",`<p class="fine">Save your ${paperName(a).toLowerCase()} to a file. It includes all trades, notes, settings for fees, saved comparisons and any imported prices. Keep this unencrypted file private.</p>
    ${btn("backupFile","Download account","secondary full","","download")}
    <div class="divided"><h3>Restore a paper account</h3>
      <label class="inputlabel">Market Mind backup<input id="backupFile" type="file" accept=".json,application/json"></label>
      <p class="fine">You’ll see what the file contains before replacing anything.</p>
      <div class="actions">${btn("settings","Back","secondary")}${btn("verifyBackup","Check file")}</div>
    </div>`,"backup");
}
async function checkBackup(){
  const field=$("#backupFile"),file=field.files[0];
  if(!file||file.size>12*1024*1024)throw Error("Choose a Market Mind JSON file up to 12 MB.");
  let a;
  try{
    const data=JSON.parse(await file.text());
    if(data.format!=="market-mind-account-v1")throw Error();
    a=data.account;
    Book.validate({active:a.kind,version:1,privacy:false,theme:"light",accounts:{[a.kind]:a}});
    if(a.costs)Lab.compare(a.costs);
  }catch{throw Error("This backup didn’t pass the account checks. Your current data is unchanged.");}
  if(field!==$("#backupFile")||!dialog.open)return;
  const old=state.accounts[a.kind];
  modal("Restore "+paperName(a).toLowerCase()+"?",`${lineItem("Portfolio value",hidden(priceText(Book.equity(a))))}
    ${lineItem("Orders",a.orders.length)}${lineItem("Journal entries",a.notes.length)}
    ${lineItem("Through",clock(Tape.timestamp(a,a.tick)))}
    ${old?note("This will replace your "+paperName(old).toLowerCase()+", including "+old.orders.length+" saved orders. Other accounts stay as they are.","warning"):note("Other accounts stay as they are.")}
    <div class="actions">${btn("backup","Back","secondary")}${btn("restore","Restore account",old?"danger":"primary")}</div>`,"restore");
  ui.restore=a;
}
function helpDialog(){
  modal("How it works",`<div class="guide">
    <h3>Practice at your pace</h3><p>Demo starts with five sample investments. Choose Paper trading to create a blank practice account or replay a CSV. Demo and practice use invented prices on a shared starting date. Each account has a separate clock.</p>
    <h3>Review every order</h3><p>Market orders fill at the current close. Limits fill at the first eligible close. Dollar orders convert to a fixed number of shares at review. Fills round to cents. Only available cash or shares can be used.</p>
    <h3>Read the numbers</h3><p>Portfolio value includes cash. Returns include fees. The Today column tracks price changes. The simulation omits dividends, taxes, spreads, partial fills and liquidity. It cannot establish real-world profit.</p>
    <h3>Charting and models</h3><p>Stock pages link to TradingView for separate charting with Pine. The lab accepts results you enter yourself. The Trading bot uses a separate simulated ledger. On-device strategies need no model connection. Optional feeds and model reviews require your confirmation. There is no broker connection.</p>
    <h3>Local storage</h3><p>${hosted?"Your data lives in the Market Mind Bot folder under Application Support on Mac or %LOCALAPPDATA% on Windows. To shut down, use Settings → Quit Market Mind.":"Your data stays in this browser for this local file. Moving the file, using private mode or clearing browser data can remove access."} Use Activity to export manual orders. In Trading bot, use Export run to save decisions and fills. Anyone using this profile can read them. Keep passwords and account numbers out of notes.</p>
    </div>${btn("settings","Back to settings","secondary full")}`);
}
function replayDialog(summary=""){
  const a=account(),remaining=Book.end(a)-a.tick;
  const amounts=a.csv?[[1,"Next bar"],[5,"5 bars"],[20,"20 bars"]]:[[1,"Next bar"],[12,"30 minutes"],[Tape.N,"1 session"]];
  const now=at(a.tick)+" "+(a.csv?"UTC":"ET");
  modal("Replay clock",`<p class="fine">${paperName(a)} · ${a.csv?`Bar ${a.tick+1} of ${a.csv.bars.length}`:"Simulated prices"}</p>
    <h3 class="clockface">${now}</h3>
    ${a.csv||ui.page==="stock"?lineItem(safe(a.csv?.id||ui.symbol),priceText(Tape.price(a,a.csv?.id||ui.symbol))):""}
    ${lineItem("Portfolio value",hidden(priceText(Book.equity(a))))}${lineItem("Pending orders",Book.pending(a).length)}
    <p class="fine">${remaining?"Prices stay still until you advance. Each step checks pending orders at every intervening close. You can’t rewind a trade.":"End of replay. You can export orders in Activity or reset this account."}</p>
    ${summary?note(safe(summary)):""}
    <div class="step-buttons">${amounts.filter(([n])=>n<=remaining).map(([n,s],i)=>btn("advance",s,i===0?"primary mini":"secondary mini",n)).join("")}</div>
    ${btn("close","Done","textbtn full")}`,"replay");
}
async function toolsAction(act,v){
  switch(act){
    case "funds":funds();break;
    case "positions":positionsDialog();break;
    case "settings":settingsDialog();break;
    case "accounts":accountsDialog();break;
    case "help":helpDialog();break;
    case "backup":backupDialog();break;
    case "backupFile":
      download("Market-Mind-"+account().kind+"-"+new Date().toISOString().slice(0,10)+".json",
        JSON.stringify({format:"market-mind-account-v1",account:account()}),"application/json");break;
    case "verifyBackup":await checkBackup();break;
    case "restore":{
      if(!ui.restore||ui.screen!=="restore")break;
      const next=ui.restore;
      await changeAccount(next.kind,()=>next);break;
    }
    case "switch":await changeAccount(v);break;
    case "newPractice":accountForm(false);break;
    case "reset":accountForm(true);break;
    case "doReset":case "doCreate":{
      const initial=v==="demo"?2000000:openingCash();
      await changeAccount(v,a=>Book.newAccount(v,initial,v==="replay"?a.csv:null));break;
    }
    case "import":importPanel();break;
    case "readCSV":await readCsv();break;
    case "sample":exampleFile();break;
    case "theme":await save((a,s)=>s.theme=s.theme==="dark"?"light":"dark");applyTheme();settingsDialog();break;
    case "fees":
      modal("Trading fees",`<p class="fine">Set a flat fee for each new buy or sell in your ${paperName(account()).toLowerCase()}. Open orders keep their original fee.</p>
        ${input("feeField","Fee per filled order",(account().fee/100).toFixed(2),{prefix:"$"})}
        <p class="fine">From $0 to $100 per fill.</p><div class="actions">${btn("settings","Back","secondary")}${btn("setFee","Save fee")}</div>`,"fees","#feeField");break;
    case "setFee":{
      const fee=Book.cents($("#feeField").value,"Fee",10000);
      await save(a=>a.fee=fee);hideDialog();draw();notify("Fee updated");break;
    }
    case "replay":replayDialog();break;
    case "advance":{
      const filled=await save(a=>Book.advance(a,Number(v)));
      draw();replayDialog(filled.length?filled.length+(filled.length===1?" order filled.":" orders filled."):"Prices updated. No fills.");break;
    }
    case "stopPrompt":
      modal("Quit Market Mind?",`<p class="muted">Your saved accounts will be here next time. This stops Market Mind in every tab on this computer and pauses the bot.</p>
      <div class="actions">${btn("settings","Back","secondary")}${btn("stop","Quit Market Mind","danger")}</div>`);break;
    case "stop":await quit();break;
  }
}
