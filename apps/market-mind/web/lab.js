"use strict";
const labTabs={test:"Cost test",replay:"Rule replay",journal:"Decision journal"};
const costDefaults=a=>({capital:(a.initial/100).toFixed(2),base:"0",ai:"20",fee:"0.50",nA:"10",nB:"10",resultA:"",resultB:""});
function labPage(){
  const a=account();
  const active=ui.tab;
  return `<div class="frame lab-page"><div class="maincol">
    <div class="row pagehead"><h1>Strategy Lab</h1></div>
    <p class="subtitle">Test an idea on paper and see what it costs to run.</p>
    <div class="tabs" role="group" aria-label="Strategy tools">${Object.entries(labTabs).map(([k,title])=>`<button ${command("labTab",k)} aria-pressed="${active===k}">${title}</button>`).join("")}</div>
    ${active==="test"?costForm(a):active==="replay"?ruleForm(a):journal(a)}
    </div><aside class="side">
    ${active==="test"?`<section id="costSummary" class="panel inset" aria-live="polite"></section>`:
      active==="replay"?`<section class="panel inset"><h2>Replay data</h2>${lineItem("Source",a.csv?"Imported CSV":"Simulated")}
      ${lineItem("Through",at(a.tick,"date"))}${lineItem("Fee per fill",priceText(a.fee))}
      ${btn("replay","Advance the clock","secondary full","","clock-3")}${btn("fees","Change fee","textbtn full")}</section>`:
      `<section class="panel inset"><h2>Ask your model</h2><p class="fine">Copy a neutral prompt with the last 20 available closes. Paste it into Gemini, Codex or another model yourself. Check your data permissions first.</p>
        ${symbolSelect(a,"promptSymbol")}${btn("prompt","Preview prompt","secondary full","","copy")}</section>`}
    <section class="lab-help"><h3>Using Pine?</h3><p>Open a stock’s TradingView chart to run your own script. Keep that analysis separate. The lab has no live model, broker or TradingView connection.</p>
      ${btn("search","Find a stock","textbtn","","search")}</section></aside></div>`;
}
function costForm(a){
  const c=ui.costDraft||a.costs||costDefaults(a);
  const field=(k,l,ct=false)=>input(k,l,c[k],ct?{mode:"numeric",max:6}:{prefix:"$",placeholder:k.startsWith("result")?"Optional":"0.00"});
  return `<section class="tool" id="costForm">
    <h2>Does AI pay for itself?</h2>
    <p class="muted">Use the same month, starting capital and market for both versions. ${a.costs?"Saved values are specific to this paper account.":"The starting figures are examples. Replace them with your own costs."}</p>
    <div class="formgrid">${field("capital","Starting value")}${field("base","Shared monthly costs")}
      ${field("ai","Extra monthly AI cost")}${field("fee","Cost per round trip")}</div>
    <h3>Matched paper results</h3>
    <p class="fine">Count completed round trips. Enter profits or losses before all costs. Use a minus sign for losses.</p>
    <div class="formgrid">${field("nA","Rules trades",true)}${field("nB","AI-assisted trades",true)}
      ${field("resultA","Rules gross result")}${field("resultB","AI-assisted gross result")}</div>
    <div id="costError" class="order-error" role="alert"></div>
    <div class="actions">${btn("saveCosts","Save comparison")}${btn("exampleCosts","Load example","secondary")}</div>
    </section>`;
}
function costValues(){
  return Object.fromEntries(Array.from(document.querySelectorAll("#costForm input"),el=>[el.id,el.value.trim()]));
}
function costPanel(){
  const panel=$("#costSummary");if(!panel)return;
  const data=costValues();
  $("#costError").textContent="";
  try{
    const r=Lab.compare(data);
    const bars=(name,amount,alt="")=>`<div class="costbar">${lineItem(name,priceText(amount))}
      <div><span class="${alt}" style="width:${100*amount/Math.max(r.costA,r.costB,1)}%"></span></div></div>`;
    const result=r.delta===undefined?note("Add both gross results to compare net profit."):
      `<div class="divided"><h3>After costs</h3>${lineItem("Rules only",signed(r.a),shade(r.a))}
        ${lineItem("With AI",signed(r.b),shade(r.b))}${lineItem("AI difference",signed(r.delta),"sum "+shade(r.delta))}
        ${lineItem("Difference at 2× trade costs",signed(r.stressD),shade(r.stressD))}
        ${note((r.b<=0?"The AI version made no net profit. ":r.delta<=0?"The AI version earned no more than the rules alone. ":r.stressD<=0||r.stressB<=0?"Doubling trading costs removes the advantage or profit. ":"The AI version earned more under both cost assumptions. ")+"One month cannot establish an edge.")}</div>`;
    panel.innerHTML=`<span class="fine">Monthly AI break-even</span><div class="modal-figure">${priceText(r.costB)}</div>
      <p class="fine">${percent(100*r.costB/r.capital,false)} of starting value in gross profit to cover all modeled costs.</p>
      <div class="cost-bars">${bars("Rules only",r.costA,"stone")}${bars("With AI",r.costB)}</div>
      ${lineItem("Extra cost of AI",signed(r.extra))}${result}`;
  }catch(e){
    $("#costError").textContent=e.message;
    panel.innerHTML=blank("circle-alert","Check your figures",safe(e.message));
  }
}
function symbolSelect(a,key){
  const chosen=a.csv?.id||ui.labSymbol||ui.symbol||"NVDA";
  return `<label class="inputlabel">Stock<select id="${key}">${Tape.universe(a).map(s=>`<option value="${safe(s.id)}" ${s.id===chosen?"selected":""}>${safe(s.id)} · ${safe(s.name)}</option>`).join("")}</select></label>`;
}
function ruleForm(a){
  const r=ui.ruleDraft||{fast:"5",slow:"20"};
  return `<section class="tool"><h2>Moving average crossover</h2>
    <p class="muted">Compare a simple rule with buying and holding. Use the same starting cash, fees and completed ${a.csv?"bars":"daily closes"} for both.</p>
    <div class="formgrid rule-grid">${symbolSelect(a,"ruleSymbol")}${input("fast","Fast bars",r.fast,{mode:"numeric",max:3})}${input("slow","Slow bars",r.slow,{mode:"numeric",max:3})}</div>
    <p class="fine">When the fast average is higher, buy as many whole shares as cash allows. Otherwise sell the position. Signals fill at the next close. Both portfolios mark any remaining shares at the last close.</p>
    <div class="actions">${btn("runRule","Run comparison","primary","","play")}</div>
    <div id="ruleOutput" aria-live="polite"></div></section>`;
}
function runRule(){
  const a=account(),id=$("#ruleSymbol").value,output=$("#ruleOutput");
  ui.labSymbol=id;
  const fast=$("#fast").value.trim(),slow=$("#slow").value.trim();
  ui.ruleDraft={fast,slow};
  try{
    const result=Lab.replay(Lab.sample(a,id),Book.decimal(fast,0,200,"Fast bars"),Book.decimal(slow,0,200,"Slow bars"),a.initial,a.fee);
    const {rule,hold,start,end,bars}=result;
    const row=(k,u,v)=>`<tr><th scope="row">${k}</th><td>${u}</td><td>${v}</td></tr>`;
    output.innerHTML=`<div class="divided"><h3>${safe(id)} · ${bars} evaluated bars</h3>
      <p class="fine">${at(start,"date")} to ${at(end,"date")} · ${a.csv?"Imported":"Simulated"} prices · ${priceText(a.initial)} each</p>
      <table class="result-table"><thead><tr><th>Result</th><th>Rule</th><th>Hold</th></tr></thead><tbody>
        ${row("Net change",signed(rule.profit),signed(hold.profit))}${row("Fills",rule.fills,hold.fills)}
        ${row("Fees",priceText(rule.fills*a.fee),priceText(hold.fills*a.fee))}
        ${row("Worst decline",percent(-rule.drawdown,false),percent(-hold.drawdown,false))}
      </tbody></table>${lineItem("Rule minus hold",signed(rule.profit-hold.profit),"sum "+shade(rule.profit-hold.profit))}
      <p class="fine">Separate illustration only. No orders were placed. Excludes taxes, spreads, slippage and subscriptions.</p></div>`;
  }catch(e){output.innerHTML=note(safe(e.message),"error");}
}
function journal(a){
  return `<section class="tool"><div class="row"><h2>Decision journal</h2>${btn("newEntry","New entry","primary mini","","plus")}</div>
    <p class="muted">Record a decision before advancing the clock. Label the rule or model so you can review it later.</p>
    ${a.notes.length?a.notes.slice().reverse().map(n=>`<article class="entry"><div class="row">${company(n.id,at(n.tick))}
      <strong>${safe(n.choice)} · ${priceText(n.price)}</strong></div>
      <h3>${safe(n.source)}</h3><p>${safe(n.text)}</p>
      <small>Price since entry · ${percent((Tape.price(a,n.id)/n.price-1)*100)} · excludes costs</small></article>`).join(""):blank("bookmark","No entries yet","Record a rule or model’s reasoning here before you see the next price.")}</section>`;
}
function newEntry(){
  modal("Record a decision",`<div class="formgrid">${symbolSelect(account(),"journalId")}
    <label class="inputlabel">Decision<select id="decision"><option>Hold</option><option>Buy</option><option>Sell</option><option>Skip</option></select></label></div>
    ${input("source","Rule or model","",{mode:"text",max:60,placeholder:"e.g. Gemini or rule v1"})}
    <label class="comments">Reasoning<textarea id="reason" maxlength="600" placeholder="Which evidence matters? What would change your mind?"></textarea></label>
    <p class="fine">This saves a dated note. It won’t place a trade.</p>
    ${btn("saveEntry","Save entry","primary full")}`,"journal");
}
async function saveEntry(){
  const id=$("#journalId").value,choice=$("#decision").value,source=$("#source").value.trim(),text=$("#reason").value.trim();
  if(!source||!text)throw Error("Enter a source and a reason.");
  await save(a=>{
    if(a.notes.length>=500)throw Error("This account already has 500 entries.");
    a.notes.push({id,choice,source,text,tick:a.tick,price:Tape.price(a,id)});
  });
  hideDialog();draw();notify("Journal entry saved");
}
function promptPreview(){
  const id=$("#promptSymbol").value,a=account();
  ui.labSymbol=id;
  const points=Lab.sample(a,id).slice(-20).map(([t,p])=>new Date(Tape.timestamp(a,t)).toISOString().slice(0,a.csv?19:10)+" "+(p/100).toFixed(2));
  const text=`This is a paper exercise on ${a.csv?"user-supplied":"invented"} prices, in USD, for ${id}. Use only these ${points.length} completed ${a.csv?"bars (UTC)":"daily closes"}. Summarize the pattern, uncertainties and a falsifiable hypothesis to compare against a simple rule. Identify missing evidence. Do not use outside information, place orders or claim predictive accuracy.\n\n${points.join("\n")}`;
  modal("Review prompt",`<p class="fine">Only the text below will be copied. Nothing is sent automatically.</p>
    <textarea id="promptText" readonly>${safe(text)}</textarea>${btn("copyPrompt","Copy prompt","primary full","","copy")}`);
}
async function labAction(act,v){
  switch(act){
    case "labTab":ui.tab=v;draw();break;
    case "runRule":runRule();break;
    case "exampleCosts":ui.costDraft={...costDefaults(account()),base:"10",nB:"14",resultA:"70",resultB:"80"};draw();break;
    case "saveCosts":{
      const values=costValues();Lab.compare(values);
      await save(a=>a.costs=values);ui.costDraft=null;draw();notify("Comparison saved");break;
    }
    case "newEntry":newEntry();break;
    case "saveEntry":await saveEntry();break;
    case "prompt":promptPreview();break;
    case "copyPrompt":
      try{await navigator.clipboard.writeText($("#promptText").value);hideDialog();notify("Prompt copied");}
      catch{$("#promptText").select();throw Error("Use Copy on the selected text.");}break;
  }
}
