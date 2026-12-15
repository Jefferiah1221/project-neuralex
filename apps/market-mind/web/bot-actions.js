"use strict";
function botRecord(i){
  const r=Bot.view.session.run,h=r.history[i],f=h.fill,d=r.bars[i+19],b=r.bars[i+20];
  const name=h.by==="sync"?"Price update":f.side?titleCase(f.side)+" "+safe(Bot.display(r.config)):"No fill";
  const modelNote=Bot.remote(r.config)&&h.by===r.config.engine;
  modal(name,`${modelNote?'<strong>Unverified model comment</strong>':""}<p class="muted">${safe(h.reason)}</p>
    ${modelNote?'<small>Model figures may use different units. Check the USD prices below.</small>':""}
    ${lineItem("Source",safe(Bot.engines[h.by]||({safety:"Drawdown stop",finish:"Final exit",wait:"Previous review",sync:"Feed resumed",manual:"End run"})[h.by]))}
    ${lineItem("Decision close",botStamp(d[0],true))}${lineItem("Decision price",priceText(d[1]))}
    ${lineItem("Target",h.target==="cash"?"Cash":"Hold position")}
    <div class="divided">${lineItem(f.side?"Fill time":"Observed",botStamp(b[0],true))}
    ${lineItem("Closing price",priceText(b[1]))}
    ${f.side?lineItem("Fill price",execution(f))+lineItem("Quantity",hidden(units(f.qty)))+
      lineItem("Slippage cost",botMoney(f.slip))+lineItem("Fee",botMoney(r.config.fee))+
      lineItem("Cash change",botGain(f.flow))+(f.side==="sell"?lineItem("Closed result",botGain(f.profit),shade(f.profit)):""):""}
    ${lineItem("Bot balance",botMoney(h.equity),"sum")}</div>
    ${btn("close","Done","secondary full")}`,"bot-receipt");
}
function botInfo(){
  modal("How the bot works",`<div class="guide">
    <h3>Paper only</h3><p>The bot has its own cash and ledger. It never places broker orders or changes your manual accounts.</p>
    <h3>Decide, then fill</h3><p>The first 20 bars provide history. A change in target fills at the next completed close. A buy spends up to the entry size, plus the fee. A sale closes the entire position. Slippage makes both prices less favorable.</p>
    <h3>When it stops</h3><p>After the balance drops by the stop amount from its peak, all three portfolios exit at the next close. A price gap can deepen the loss. Replay also exits on its last bar.</p>
    <h3>Pause and resume</h3><p>Pause freezes the simulation, including open positions. It doesn’t sell. Resume continues the same run. A missed live minute updates the balance without a backdated fill. Reopening pauses the clock.</p>
    <h3>Review the evidence</h3><p>Open a log entry to compare the decision and fill. Export run saves the prices and full ledger as JSON. A new run keeps the last 12 summaries. Clear results on sample prices don’t predict returns.</p>
    </div>${btn("close","Done","secondary full")}`,"bot-help");
}
function botMath(){
  const r=Bot.view.session.run,p=r.bot,c=r.config;
  modal("After trading costs",`<p class="fine">Returns include cash and the value of open positions at the last close. Model costs are a separate estimate.</p>
    ${lineItem("Before trading costs",botGain(p.equity-c.capital+p.fees+p.slippage))}
    ${lineItem("Fees",botMoney(p.fees))}${lineItem("Estimated slippage",botMoney(p.slippage))}
    ${lineItem("Extra run cost",botMoney(c.overhead))}
    ${lineItem("Net result",botGain(p.equity-c.capital-c.overhead),"sum")}
    <div class="guide"><h3>Same test window</h3><p>Buy & hold buys at the first eligible close. The rules use 5-bar and 20-bar averages. All three share the same entry cap, fee, slippage and exit date. The selected bot sets the drawdown stop for the comparison.</p>
    <p>The chart excludes the extra run cost. Net result subtracts it once. Include any share of subscriptions or other costs in Cash & limits when starting a run.</p>
    <p>This simplified simulation omits taxes, dividends, liquidity limits and unfilled orders. Open positions exclude future exit costs.</p></div>${btn("close","Done","secondary full")}`,"bot-math");
}
function botDetails(){
  const s=Bot.view.session,r=s.run,c=r.config;
  modal("Run settings",`${lineItem("Prices",sourceLabel(c))}${lineItem("Strategy",safe(s.provider||Bot.engines[c.engine]))}
    ${lineItem("Starting cash",botMoney(c.capital))}${lineItem("Entry size",botMoney(c.stake))}
    ${lineItem("Drawdown stop",botMoney(c.stop))}${lineItem("Per fill",priceText(c.fee)+" + "+c.slipBP+" bp")}
    ${lineItem("Extra run cost",botMoney(c.overhead))}
    ${Bot.remote(c)?lineItem("Reviews",s.requests+" of "+c.budget)+lineItem("Interval",Bot.live(c)?"1 minute":Math.ceil((r.bars.length-21)/c.budget)+" bars"):""}
    ${lineItem("Started",botStamp(s.started,true))}
    <p class="fine">Settings stay fixed during the run. Pause, then choose New run to change them.</p>
    ${btn("close","Done","secondary full")}`,"bot-details");
}
function pastRuns(){
  modal("Past runs",`<p class="fine">Up to 12 previous summaries, newest first. Results include estimated run costs. Incomplete runs use the last observed price.</p>${Bot.view.session.recent.map(x=>{
    const c=x.config;
    return `<div class="past-bot"><div class="row"><b>${safe(Bot.display(c))} · ${safe(Bot.engines[c.engine])}</b><strong class="${shade(x.net)}">${botGain(x.net)}</strong></div>
      <small>${sourceLabel(c)} · ${clock(x.started,"long")} UTC</small>
      <small>${x.final==="stop"?"Stopped":x.final==="ended"?"Ended":x.final?"Complete":"Incomplete"} · ${x.steps} bars · ${x.fills} fills</small></div>`;
  }).join("")}${btn("close","Done","secondary full")}`,"bot-past");
}
async function botAction(action,value){
  const v=Bot.view,s=v.session,r=s?.run,c=r?.config;
  switch(action){
    case "botStart":
      try{await Bot.start();window.scrollTo({top:0});}catch(e){botAlert(e);}break;
    case "botPause":await Bot.send("pause");break;
    case "botStep":await Bot.send("step");break;
    case "botEnd":
      modal("End this run?",`<p>Cancel any open target and close all simulation positions at the next eligible close. Fees and slippage still apply. No new model reviews will run.</p>
        ${Bot.live(c)?note("The app will reconnect to the price feed and wait for a fresh bar."):""}
        <div class="actions">${btn("close","Cancel","secondary")}${btn("botEndConfirm","End run","primary")}</div>`,"bot-end");break;
    case "botEndConfirm":await Bot.send("finish",{consent:true});break;
    case "botResume":
      if(Bot.remote(c)||Bot.live(c)){
        modal("Resume trading?",`<p>${consentNote(c)}</p>${Bot.remote(c)?note((c.budget-s.requests)+" remaining requests. Canceled or failed attempts count toward this limit."):""}
          <div class="actions">${btn("close","Cancel","secondary")}${btn("botConfirm","Resume")}</div>`,"bot-resume");
      }else await Bot.send("resume");
      break;
    case "botConfirm":await Bot.send("resume",{consent:true});break;
    case "botRetry":Bot.retry();break;
    case "botNew":Bot.setup();break;
    case "botCancel":v.setup=false;Bot.repaint();break;
    case "botOptions":botOptions();break;
    case "botApply":botApply();break;
    case "botSeries":v.series=value;v.offset=null;Bot.repaint();break;
    case "botFilter":v.filter=value;v.rows=6;Bot.repaint();break;
    case "botMore":v.rows+=24;Bot.repaint();break;
    case "botRecord":botRecord(Number(value));break;
    case "botMath":botMath();break;
    case "botDetails":botDetails();break;
    case "botHelp":botInfo();break;
    case "botPine":pineDialog();break;
    case "botPineCopy":await copyOverlay();break;
    case "botPineDownload":download("Market-Mind-5-20.pine",pineOverlay);break;
    case "botPast":pastRuns();break;
    case "botTemplate":{
      const rows=Bot.sample("NVDA").map(([ms,p])=>[new Date(ms).toISOString().slice(0,10),...Array(4).fill((p/100).toFixed(2))].join(","));
      download("NVDA-sample.csv","date,open,high,low,close\n"+rows.join("\n"),"text/csv");break;
    }
    case "botExport":{
      const ledger={format:"market-mind-paper-run-v1",currency:"USD",priceUnit:"cents",timeUnit:"UTC milliseconds",
        quantityScale:1e6,fillPriceUnit:"millionths of a dollar",decisionAt:"bars[i + 19]",filledAt:"bars[i + 20]",...s};
      delete ledger.recent;
      download("Paper-"+c.symbol+"-"+s.id.slice(0,8)+".json",JSON.stringify(ledger,null,2),"application/json");
      break;
    }
  }
}
