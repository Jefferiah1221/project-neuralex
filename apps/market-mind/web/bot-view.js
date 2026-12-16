"use strict";
const botMoney=n=>hidden(priceText(n));
const botGain=n=>hidden(signed(n));
const execution=f=>"$"+(f.price/1e6).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:6});
function botPage(){
  const v=Bot.view;
  if(v.error)return blank("circle-alert","Can’t open the trading bot",safe(v.error),btn("botRetry","Try again","secondary"));
  if(!v.session)return `<p class="loading" role="status">Opening the paper bot…</p>`;
  if(Bot.configuring())return botIntro();
  return runPage(v.session);
}
function botStatus(s){
  if(s.status==="running")return s.run.pending?.end?"Closing":s.message?"Reviewing":Bot.live(s.run.config)?"Watching prices":"Running";
  if(s.status==="paused")return "Paused";
  return s.run.done==="stop"?"Drawdown stop":s.run.done==="ended"?"Ended":"Complete";
}
function sourceLabel(c){
  return {sample:"Sample data",csv:"CSV replay",kraken:"Kraken · live prices",iex:"Alpaca IEX · live prices","btc-history":"Kraken · minute replay"}[c.source];
}
function botControls(s){
  const c=s.run.config;
  const single=!Bot.live(c)&&!Bot.remote(c);
  const buttons=Bot.running()?btn("botPause","Pause bot","secondary","","pause"):s.status==="paused"?
    (single?btn("botStep","Step","secondary","","skip-forward"):"")+btn("botResume","Resume","primary","","play"):
    btn("botNew","New run","primary","","plus");
  return `<div class="bot-controls">${buttons}</div>`;
}
function comparison(r){
  const c=r.config,p=r.bot,net=p.equity-c.capital-c.overhead,advantage=p.equity-r.rules.equity-c.overhead;
  return `<section class="panel inset bot-compare">
    <div class="row"><h2>After costs</h2>${ib("botMath","How results are compared","circle-help")}</div>
    ${lineItem("Bot return",botGain(p.equity-c.capital),shade(p.equity-c.capital))}
    ${lineItem("Extra run cost",botMoney(c.overhead))}
    ${lineItem("Net result",botGain(net),"sum "+shade(net))}
    <div class="bot-peers">${c.engine!=="rules"?lineItem("Moving averages",botGain(r.rules.equity-c.capital)):""}
      ${lineItem("Buy & hold",botGain(r.hold.equity-c.capital))}
      ${lineItem(c.engine!=="rules"?"Versus rules":"Versus hold",botGain(c.engine==="rules"?p.equity-c.overhead-r.hold.equity:advantage))}</div>
    <p class="fine">Same starting cash, entry size, prices and trading costs. ${c.overhead?"Extra run cost applies only to the bot.":"No model or service cost entered."}</p>
  </section>`;
}
function botPosition(r){
  const p=r.bot,c=r.config,b=r.bars[r.at],size=hidden(units(p.qty));
  return `<section class="panel inset bot-position">
    <div class="row"><h2>Position</h2>${ib("botDetails","Run settings","sliders-horizontal")}</div>
    <div class="row position-now"><div><strong>${safe(Bot.display(c))}</strong>
    <small>${p.qty?size+(Bot.btc(c)?" BTC":" shares"):"In cash"}</small></div><div><b>${priceText(b[1])}</b><small>Latest close</small></div></div>
    ${lineItem("Cash",botMoney(p.cash))}${lineItem("Invested",botMoney(p.equity-p.cash))}
    ${lineItem("Closed profit or loss",botGain(p.realized))}
    ${p.qty?lineItem("Open profit or loss",botGain(p.equity-p.cash-p.basis)):""}
    ${lineItem("Fees + slippage",botMoney(p.fees+p.slippage))}
    ${lineItem("Largest drop",botMoney(p.drawdown))}
    <small>${p.fills} ${p.fills===1?"fill":"fills"} · ${p.exits} closed ${p.exits===1?"trade":"trades"} · ${p.wins} profitable</small>
  </section>`;
}
function botSignal(s){
  const r=s.run,c=r.config,last=r.history.at(-1);
  let x=r.pending||last;
  if(x?.by==="wait")x=r.history.findLast(item=>item.by!=="wait")||x;
  const closed=s.status==="finished",paused=s.status==="paused";
  const label=closed?r.done==="ended"?"Run ended at your request":r.done==="stop"?"Stopped at the drawdown limit":Bot.live(c)?"Run finished":"Replay finished":
    paused?"Trading paused":
    s.message?"Waiting for a review":!x?"Waiting for the first decision":r.pending?x.target==="long"?r.bot.qty?"Hold position":"Buy at next close":r.bot.qty?"Sell at next close":"Stay in cash":
    x.target==="long"?"Target position":"Target cash";
  const settled=r.done==="budget"?"All scheduled reviews are complete. The bot is in cash.":r.done==="ended"?"The bot is in cash. No more orders are scheduled.":r.done==="stop"?"All portfolios exited on the next available close. The bot is in cash.":"All portfolios finished in cash at the final close.";
  const reason=closed?settled:paused?"No orders will fill while paused. Any open position stays in the bot account.":s.message?"The model is reading completed prices.":x?.reason||"The bot is waiting for enough time before the next close.";
  return `<div class="bot-signal"><span class="wallet">${ico(closed?"circle-check":"activity",19)}</span>
    <div><b>${label}</b><p>${!closed&&!paused&&!s.message&&Bot.remote(c)&&x?.by===c.engine?"Unverified model comment · ":""}${safe(reason)}</p>
    ${Bot.remote(c)?`<small>${safe(s.provider)} · ${s.requests} of ${c.budget} requests used</small>`:""}</div></div>`;
}
function botLog(r){
  const v=Bot.view,all=[];
  for(let i=r.history.length-1;i>=0;i--){
    const h=r.history[i];
    if(v.filter==="all"||v.filter==="fills"&&h.fill.side||v.filter==="reviews"&&Bot.remote(r.config)&&r.config.engine===h.by)all.push(i);
  }
  const tabs=[["fills","Fills"],...(Bot.remote(r.config)?[["reviews","Reviews"]]:[]),["all","All bars"]];
  const rows=all.slice(0,v.rows).map(i=>{
    const h=r.history[i],f=h.fill,fill=!!f.side,buy=f.side==="buy",end=r.bars[20+i];
    const title=fill?(buy?"Bought ":"Sold ")+safe(Bot.display(r.config)):h.by==="sync"?"Price update":h.target==="cash"?"Stayed in cash":"Held position";
    return `<button type="button" class="bot-record" ${command("botRecord",String(i))}>
      <span class="fill-icon ${buy?"bought":fill?"sold":""}">${ico(buy?"arrow-down-left":fill?"arrow-up-right":"minus",19)}</span>
      <span class="fill-what"><strong>${title}</strong><small>${clock(end[0],"long")} UTC</small></span>
      <span class="fill-why">${Bot.remote(r.config)&&h.by===r.config.engine?"Unverified model comment · ":""}${safe(h.reason)}</span>
      <span class="fill-amount"><b>${fill?botGain(f.flow):priceText(end[1])}</b><small>${fill?hidden(units(f.qty))+" × "+execution(f):"Close"}</small></span>${ico("chevron-right",16)}</button>`;
  }).join("");
  return `<section class="bot-log"><div class="row"><h2>Trade log</h2>${btn("botExport","Export run","textbtn","","download")}</div>
    <div class="row log-nav"><div class="periods" role="group" aria-label="Bot activity">${tabs.map(([a,b])=>`<button aria-pressed="${v.filter===a}" ${command("botFilter",a)}>${b}</button>`).join("")}</div>
    <span class="fine">${all.length} ${all.length===1?"entry":"entries"}</span></div>
    ${Bot.remote(r.config)&&all.length?'<p class="fine">Model comments are unverified. Open an entry for the recorded USD prices.</p>':""}
    ${rows||`<p class="fine bot-no-fills">${v.filter==="fills"?"No orders filled. Check All bars for the bot’s decisions.":"No entries yet."}</p>`}
    ${all.length>v.rows?btn("botMore","Show more","textbtn full"):""}</section>`;
}
function runPage(s){
  const r=s.run,p=r.bot,c=r.config,x=p.equity-c.capital,b=r.bars[r.at],price=Bot.view.series==="price";
  const live=Bot.live(c),done=s.status==="finished";
  const n=r.history.length,count=r.bars.length-20,engine=Bot.engines[c.engine];
  const footer=live?`${n} new ${n===1?"bar":"bars"} · ${botStamp(b[0],true)}`:`${n} of ${count} bars · ${botStamp(b[0],true)}`;
  const source=sourceLabel(c);
  return `<div class="bot-heading"><div><div class="bot-title"><h1>Trading bot</h1><span class="run-status ${s.status}" data-status="${s.status}">${botStatus(s)}</span></div>
    <p class="subtitle">${safe(Bot.display(c))} · ${source} · ${engine}</p></div>${botControls(s)}</div>
    <div class="frame bot-active">
      <div class="maincol">
        <section class="bot-performance" aria-label="Paper bot performance">
          <div class="row"><div class="value-title"><h2>${c.source==="sample"?"Demo balance":"Paper balance"}</h2>${ib("privacy",state.privacy?"Show balances":"Hide balances",state.privacy?"eye-off":"eye","",19)}</div>
            <div class="periods bot-series">${["balance","price"].map(k=>`<button aria-pressed="${Bot.view.series===k}" ${command("botSeries",k)}>${titleCase(k)}</button>`).join("")}</div></div>
          <div class="figure" id="botBalance">${botMoney(p.equity)}</div>
          <div class="movement"><span class="pchange ${shade(x)}">${ico(x<0?"trending-down":"trending-up",18)}${hidden(signed(x)+" ("+percent(x/c.capital*100)+")")}</span><span>Since start</span></div>
          ${botPlot(price?"Price history":"Bot balance")}
          <div class="bot-legend ${(price?b[1]-r.bars[19][1]:x)<0?"negative":""}">${price?`<span>${safe(Bot.display(c))} price</span>${p.fills<=50?'<span class="mark-buy">Buy</span><span class="mark-sell">Sell</span>':""}`:
            `<span>Bot</span><span class="compare-hold">Buy & hold</span>${c.engine!=="rules"?'<span class="compare-rule">Rules</span>':""}`}</div>
          <div class="bot-progress"><span>${footer}</span>${!live?`<progress aria-label="Replay" max="${count}" value="${n}"></progress>`:""}</div>
        </section>
        ${s.message?note(safe(s.message),Bot.running()?"info":"warning"):""}
        ${botSignal(s)}
        ${botLog(r)}
      </div>
      <aside class="side">${comparison(r)}${botPosition(r)}
        <div class="bot-utilities">
          ${s.status==="paused"?btn("botEnd","End run","secondary full","","power")+btn("botNew","New run","textbtn","","plus"):""}
          ${s.recent?.length?btn("botPast","Past runs","textbtn","","history"):""}
          ${btn("botPine","Pine chart","textbtn","","chart-candlestick")}
          ${btn("botHelp","How it works","textbtn","","circle-help")}
        </div>
        ${!done?`<p class="fine">${live?"Keep the desktop app open and your laptop awake.":hosted?"The desktop app continues when the tab closes.":"Keep this tab open for offline replay."} Paper trades stay separate from your portfolio.</p>`:""}
      </aside>
    </div>`;
}
