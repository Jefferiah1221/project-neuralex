"use strict";
const routes={portfolio:["Portfolio","briefcase-business"],markets:["Markets","chart-no-axes-combined"],
  bot:["Trading bot","gauge"],activity:["Activity","activity"],lab:["Strategy Lab","flask-conical"]};
function drawShell(){
  const page=ui.page==="stock"?"markets":ui.page;
  const links=mobile=>Object.entries(routes).map(([key,[name,icon]])=>
    `<button type="button" ${command("go",key)} ${page===key?'aria-current="page"':""}>${mobile?ico(icon,21):""}${mobile&&key==="lab"?"Lab":mobile&&key==="bot"?"Bot":name}</button>`).join("");
  const a=account();
  $("#header").innerHTML=`<div class="wrap headerline">
    <button class="brand" ${command("go","portfolio")}>${inkLogo()}Market Mind</button>
    <nav class="topnav" aria-label="Main">${links(false)}</nav>
    <div class="header-end">
      <button class="searchbox" ${command("search")} aria-label="Search stocks">${ico("search",18)}<span>Search stocks</span><kbd>/</kbd></button>
      <button class="mode" ${command("accounts")} title="${paperName(a)} · Switch paper account">${ico("wallet",16)}<span>${a.kind==="practice"?"Paper practice":a.csv?"Paper replay":"Paper trading"}</span>${ico("chevron-down",14)}</button>
      ${ib("settings","Settings","settings","",21,"gear")}
    </div></div>`;
  $("#mobile").innerHTML=links(true);
  $("#foot").innerHTML=`<div class="wrap footline">${page==="bot"?`<button ${command("botHelp")}>${ico("shield-check",17)}Separate bot account</button>`:`<button ${command("accounts")}>${ico("shield-check",17)}${paperName(a)} · ${a.csv?"Imported prices":"Simulated prices"}</button>`}
    <span>Paper orders only. No real money.</span><button ${command("settings")}>Settings ${ico("chevron-right",14)}</button></div>`;
  document.title=(ui.page==="stock"?ui.symbol:routes[ui.page][0])+" · Market Mind";
}
function priceRow(id,{graph=true,edit=false,picker="",period="1D"}={}){
  const {last,pct}=Tape.change(account(),id,period);
  const content=`${company(id)}${graph?spark(id,period):""}<span class="quote"><b>${priceText(last)}</b><small class="${shade(pct)}">${percent(pct)}</small></span>`;
  return `<div class="marketrow"><button class="asset-row ${graph?"":"shortrow"}" ${command(picker||"stock",id)}>${content}</button>${edit?star(id):""}</div>`;
}
function watchPanel(){
  const a=account();
  return `<section class="watch panel">
      <div class="panelhead"><h2>Watchlist</h2><small class="watch-source">${a.csv?"CSV replay":a.kind==="demo"?"Sample prices":"Simulated prices"}</small>${ib("editWatch","Edit watchlist","plus","",21)}</div>
      <div class="watched">${a.watch.map(id=>priceRow(id)).join("")||
        blank("star","Watch a stock","Add symbols for quick access.",btn("editWatch","Add symbols","secondary"))}</div>
      <button class="watch-all" ${command("go","markets")}>Explore markets ${ico("arrow-right",17)}</button>
  </section>`;
}
function topography(){
  const lines=Array.from({length:32},(_,i)=>{
    const path=`M ${2+i*3.2} 183 C 85 98, ${110-i*.32} ${180-i*2.6}, ${133+i*.42} ${106-i*1.7} S ${196+i*.45} ${108-i*1.7}, 229 ${8-i*1.75}`;
    return `<path d="${path}" fill="none" stroke="currentColor" stroke-width="1" opacity="${.34+i*.018}"/>`;
  }).join("");
  return `<svg class="contours" viewBox="0 0 210 162" aria-hidden="true" preserveAspectRatio="none">${lines}</svg>`;
}
function shortcut(){
  return `<button class="shortcut" ${command("go","lab")}>
    ${topography()}<span class="lab-copy">Does AI earn its keep?</span>
    <span class="lab-action">${ico("flask-conical",17)}Compare costs in Strategy Lab ${ico("arrow-right",15)}</span></button>`;
}
const shortUnits=n=>units(n).length>7?(n/Book.UNIT).toLocaleString("en-US",{notation:"compact",maximumSignificantDigits:4}):units(n);
const smallPrice=n=>n>=10000000?"$"+(n/100).toLocaleString("en-US",{notation:"compact",maximumSignificantDigits:4}):priceText(n);
function holdingRows(){
  const a=account(),rows=Book.positions(a);
  const sort=(key,name)=>`<button ${command("sort",key)}>${name}${key===ui.sort?ico(ui.desc?"arrow-down":"arrow-up",13):""}</button>`;
  const sorted=(id)=>ui.sort===id?`aria-sort="${ui.desc?"descending":"ascending"}"`:"";
  rows.sort((x,y)=>(ui.desc?-1:1)*(ui.sort==="id"?x.id.localeCompare(y.id):x[ui.sort]-y[ui.sort]));
  return `<section class="holdings">
    <div class="row sectionhead"><h2>Holdings <span class="count">${rows.length}</span></h2>
    ${rows.length?btn("positions","View all "+ico("arrow-right",15),"textbtn"):""}</div>
    ${!rows.length?blank("briefcase-business","Your portfolio is ready","Choose a stock to make your first paper trade.",btn("go","Browse markets","secondary","markets")):
      `<table class="positions data-table"><thead><tr><th ${sorted("id")}>${sort("id","Asset")}</th>
        <th class="widecol" ${sorted("units")}>${sort("units","Shares")}</th>
        <th class="widecol" ${sorted("price")}>${sort("price","Price")}</th>
        <th ${sorted("day")}>${sort("day","Today")}</th>
        <th ${sorted("profit")} class="totalcol">${sort("profit","Total return")}</th>
        <th ${sorted("worth")}>${sort("worth","Value")}</th>
      </tr></thead><tbody>${rows.map(r=>`<tr ${command("stock",r.id)}>
      <td><button><span class="company">${logo(r.id)}<span class="companytext"><strong>${safe(r.id)}</strong><small>${safe(asset(r.id).name)}</small><span class="phone-shares" title="${hidden(units(r.units))} shares">${hidden(shortUnits(r.units))} shares</span></span></span></button></td>
      <td class="widecol">${hidden(units(r.units))}</td>
      <td class="widecol">${priceText(r.price)}</td>
      <td class="${shade(r.day)}">${percent(r.day)}</td>
      <td class="totalcol ${shade(r.profit)}">${hidden(signed(r.profit))}</td>
      <td><b class="holding-value">${hidden(priceText(r.worth))}</b><b class="compact-value" title="${hidden(priceText(r.worth))}">${hidden(smallPrice(r.worth))}</b></td>
      </tr>`).join("")}</tbody></table>`}
  </section>`;
}
function replayControl(header=false){
  const a=account();
  if(header)return `<button class="sim hero-clock" ${command("replay")} title="Advance replay prices">${ico("clock-3",15)}<span>${a.csv?"CSV replay":a.kind==="demo"?"Sample prices":"Simulated prices"}</span><span class="clockstamp"> · ${a.csv?at(a.tick,"date"):at(a.tick,"time")+" ET"}</span>${ico("chevron-right",14)}</button>`;
  return `<button class="sim" ${command("replay")}>${ico("clock-3",15)}${snippetTime()}${ico("chevron-right",15)}</button>`;
}
function portfolioPage(){
  const a=account();
  return `<div class="frame portfolio">
    <div class="maincol">
      ${graphBlock()}
      <button class="buying" ${command("funds")}>
        <span class="buy-left"><span class="wallet">${ico("wallet",19)}</span>Buying power</span>
        <span class="buy-number">${hidden(priceText(Book.available(a)))} ${ico("chevron-right",18)}</span>
      </button>
      ${holdingRows()}
    </div>
    <aside class="side">${watchPanel()}${botShortcut()}</aside>
  </div>`;
}
function stockPage(){
  const a=account(),id=ui.symbol,s=asset(id);
  const p=Book.positions(a).find(r=>r.id===id),q=Tape.change(a,id);
  const ts=Tape.sequence(a,"1D").map(t=>Tape.price(a,id,t));
  return `<div class="frame stock-page"><div class="maincol">
    <button class="crumb" ${command("back")}>${ico("arrow-left",16)} ${routes[ui.previous||"portfolio"][0]}</button>
    ${graphBlock(id)}
    <div class="row below-chart">${replayControl()}${tv(id)}</div>
    <section class="data-section"><h2>Your position</h2>
    ${p?`<div class="metrics">
      ${lineItem("Market value",hidden(priceText(p.worth)))}${lineItem("Shares",hidden(units(p.units)))}
      ${lineItem("Average cost",hidden(priceText(p.avg)))}${lineItem("Total return",hidden(signed(p.profit)),"income "+shade(p.profit))}
      </div>`:`<p class="muted">No shares in this account yet.</p>`}</section>
    <section class="data-section"><h2>Price details</h2><div class="metrics">
    ${lineItem("Previous close",priceText(q.last-q.delta))}${lineItem("Day change",percent(q.pct),shade(q.pct))}
    ${lineItem("Lowest close",priceText(Math.min(...ts)))}${lineItem("Highest close",priceText(Math.max(...ts)))}
    </div><p class="fine">${a.csv?"Prices reflect the imported bars through the selected time.":"These prices come from a simulated market. TradingView opens a separate chart with its own data."}</p></section>
    ${activityList(a.orders.filter(o=>o.id===id).reverse().slice(0,5),true)}</div>
    <aside class="side ticket-side"><section class="panel ticket-panel" id="ticket"></section>
    <button class="aside-link" ${command("go","lab")}>${ico("flask-conical",18)} Strategy Lab ${ico("arrow-right",16)}</button></aside>
    </div>`;
}
function marketView(){
  const a=account();
  return `<div class="frame"><div class="maincol">
  <div class="row pagehead"><h1>Markets</h1>${btn("chooseTrade","Trade","primary trade","","arrow-down-up")}</div>
  <p class="subtitle">${a.csv?"Step through the imported bars to practice with your own data.":"Explore simulated stocks and save the ones you want to follow."}</p>
  <div class="toolrow">${filterPills(["All","Gainers","Losers","Watching"],ui.filter,"marketFilter")}</div>
  <div class="market-header"><span>Asset</span><span>Today</span><span>Price</span></div>
  <div class="biglist">${Tape.universe(a).filter(s=>{
    const value=Tape.change(a,s.id).delta;
    return ui.filter==="Gainers"?value>0:ui.filter==="Losers"?value<0:ui.filter==="Watching"?a.watch.includes(s.id):true;
    }).map(s=>priceRow(s.id,{edit:true})).join("")||blank("search","No matches","Try a different filter.",btn("marketFilter","Show all","secondary","All"))}</div>
  </div><aside class="side">${watchPanel()}${replayControl()}</aside></div>`;
}
function filterPills(options,active,action){
  return `<div class="filters" role="group" aria-label="Filter">${options.map(name=>`<button ${command(action,name)} aria-pressed="${name===active}">${name}</button>`).join("")}</div>`;
}
function activityList(rows,compact=false){
  if(!rows.length)return compact?"":blank("history","No matching orders","Your paper orders and fills will appear here.",btn("chooseTrade","Place a paper trade","secondary"));
  return `<section class="orderlist ${compact?"data-section":""}">${compact?"<h2>Recent orders</h2>":""}
    ${rows.map(o=>{
      const date=at(o.filled??o.canceled??o.tick,"long");
      return `<button class="orderrow" ${command("receipt",o.key)}>
      ${logo(o.id)}<span class="ordertext"><b>${titleCase(o.side)} ${safe(o.id)}</b><small>${date}</small></span>
      <span class="widecol">${titleCase(o.type)}</span><span class="tag ${o.status}">${titleCase(o.status)}</span>
      <span class="amounts"><b>${hidden(priceText(o.gross))}</b><small>${hidden(units(o.units))} shares</small></span>
      ${ico("chevron-right",16)}</button>`;}).join("")}</section>`;
}
function activityView(){
  const a=account();
  let rows=a.orders.filter(o=>ui.period==="All"||titleCase(o.status)===ui.period);
  rows=rows.slice().sort((x,y)=>(y.filled??y.canceled??y.tick)-(x.filled??x.canceled??x.tick)||y.key-x.key);
  return `<div class="frame"><div class="maincol">
    <div class="row pagehead"><h1>Activity</h1>${btn("export","Export CSV","secondary mini","","download")}</div>
    <p class="subtitle">Paper orders in your ${paperName(a).toLowerCase()}. Select an order to see its details.</p>
    <div class="toolrow">${filterPills(["All","Filled","Pending","Canceled"],ui.period,"orderFilter")}</div>
    ${activityList(rows)}</div>
    <aside class="side"><section class="panel inset"><h2>Account summary</h2>
    ${lineItem("Portfolio value",hidden(priceText(Book.equity(a))))}
    ${lineItem("Buying power",hidden(priceText(Book.available(a))))}
    ${lineItem("Realized return",hidden(signed(a.realized)),shade(a.realized))}
    ${lineItem("Fees paid",hidden(priceText(a.feeTotal)))}
    ${lineItem("Pending orders",Book.pending(a).length)}
    ${btn("funds","View balances","secondary full")}</section>${replayControl()}${shortcut()}</aside></div>`;
}
