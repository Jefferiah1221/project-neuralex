"use strict";
const netOrder=o=>o.gross+(o.side==="buy"?o.fee:-o.fee);
const orderTotal=o=>o.side==="buy"?"Total cost":"Net proceeds";
const orderSize=n=>(n/Book.UNIT).toFixed(6).replace(/\.?0+$/,"");
function draftFor(id){
  return ui.tickets[id]??={id,side:"buy",type:"market",mode:"dollars",size:"",limit:"",note:""};
}
function ticketBody(id,modalTicket=false){
  const sizeField=modalTicket?"orderSize":"inlineSize",limitField=modalTicket?"orderLimit":"inlineLimit";
  const a=account(),d=draftFor(id),quote=Tape.price(a,id),sell=d.side==="sell";
  const available=Book.sellable(a,id);
  const tabs=(key,options,label)=>`<div role="group" aria-label="${label}" class="segment ${key}">
    ${options.map(k=>`<button type="button" aria-pressed="${d[key]===k}" ${command("ticketTab",key+"-"+k)}>${titleCase(k)}</button>`).join("")}</div>`;
  return `<form class="ticket" data-asset="${safe(id)}" autocomplete="off">
    ${tabs("side",["buy","sell"],"Side")}
    <div class="quote-line"><span>${a.csv?"Imported":"Simulated"} price</span><b>${priceText(quote)}</b></div>
    <label class="ticket-select">Order type<select data-key="type" aria-label="Order type">
      <option value="market" ${d.type==="market"?"selected":""}>Market</option>
      <option value="limit" ${d.type==="limit"?"selected":""}>Limit</option></select></label>
    ${d.type==="limit"?input(limitField,"Limit price",d.limit,{prefix:"$",placeholder:(quote/100).toFixed(2)}):""}
    <div class="row size-row">${tabs("mode",["dollars","shares"],"Order unit")}
      ${sell&&available?btn("maxSell","Sell all","textbtn",id):""}</div>
    ${input(sizeField,d.mode==="shares"?"Number of shares":"Amount",d.size,d.mode==="shares"?{placeholder:"0",suffix:"shares"}:{placeholder:"0.00",prefix:"$"})}
    <div class="fine available">${sell?hidden(units(available))+" shares available":hidden(priceText(Book.available(a)))+" buying power"}</div>
    <div class="estimate" aria-live="polite"></div>
    <p class="order-error" role="alert"></p>
    <button class="btn primary full" type="submit">Review order</button>
    <div class="paper-mark">${ico("shield-check",16)} Paper trading only</div>
    </form>`;
}
function drawTicket(id,asDialog=false){
  if(asDialog)modal("Trade "+safe(id),`<div id="popTicket">${ticketBody(id,true)}</div>`,"order-modal","#orderSize");
  else if($("#ticket"))$("#ticket").innerHTML=`<h2>Trade ${safe(id)}</h2>${ticketBody(id)}`;
  updateEstimate(asDialog?$("#popTicket .ticket"):$("#ticket .ticket"));
}
function updateEstimate(form){
  if(!form)return;
  const a=account(),d=draftFor(form.dataset.asset);
  const est=form.querySelector(".estimate"),err=form.querySelector(".order-error");
  err.textContent="";
  let o;
  if(d.size.trim()){
    try{o=Book.preview(a,d);}
    catch(error){if(d.type==="market"||d.limit)err.textContent=error.message;}
  }
  est.innerHTML=lineItem(d.mode==="shares"?"Order value":"Estimated shares",o?(d.mode==="shares"?priceText(o.gross):units(o.units)):"—")+
    (a.fee?lineItem("Fee",priceText(a.fee)):"")+lineItem(orderTotal(d),o?priceText(netOrder(o)):"—","sum");
}
function changeTicket(form,key,value){
  const id=form.dataset.asset,d=draftFor(id);
  if(key==="mode"&&d.mode!==value)d.size="";
  if(key==="side"&&d.side!==value){d.size="";d.note="";}
  d[key]=value;
  const inModal=!!form.closest("dialog");
  drawTicket(id,inModal);
}
function ticketInput(e){
  const form=e.target.closest(".ticket");
  if(e.target.id==="tradeNote"&&ui.order)draftFor(ui.order.id).note=e.target.value;
  if(!form)return;
  const d=draftFor(form.dataset.asset);
  if(["orderSize","inlineSize"].includes(e.target.id))d.size=e.target.value;
  else if(["orderLimit","inlineLimit"].includes(e.target.id))d.limit=e.target.value;
  else return;
  updateEstimate(form);
}
function reviewOrder(form){
  const id=form.dataset.asset,d=draftFor(id),a=account();
  let o;
  try{o=Book.preview(a,d);}
  catch(e){form.querySelector(".order-error").textContent=e.message;return;}
  ui.order=o;
  ui.inline=!form.closest("dialog");
  const totalLabel=o.ready?orderTotal(o):o.side==="buy"?"Maximum total cost":"Minimum net proceeds";
  const fill=o.ready?"Fills now at the displayed price.":`Waits for a closing price at or ${o.side==="buy"?"below":"above"} ${priceText(o.limit)}. Use the replay clock to advance prices.`;
  modal("Review paper "+o.side,`<div class="receipt-top">${company(id)}<b>${priceText(Tape.price(a,id))}</b></div>
    ${lineItem("Account",paperName(a))}${lineItem("Order type",titleCase(o.type))}
    ${o.limit?lineItem("Limit price",priceText(o.limit)):""}
    ${lineItem("Shares",units(o.units))}${lineItem("Fee",priceText(o.fee))}
    ${lineItem(totalLabel,priceText(netOrder(o)),"sum")}
    <label class="comments">Trade note <span>(optional)</span><textarea maxlength="240" id="tradeNote" placeholder="What are you testing?">${safe(d.note)}</textarea></label>
    ${note(fill+" No real money changes hands.")}
    <div class="actions">${btn("revise","Edit","secondary",id)}${btn("place","Confirm paper "+o.side,"primary")}</div>`,"review");
}
async function placeOrder(){
  const o=ui.order;
  if(!o||ui.screen!=="review")return;
  const noteText=draftFor(o.id).note;
  const receipt=await save(a=>Book.place(a,o,noteText));
  delete ui.tickets[o.id];ui.order=null;
  draw();
  const filled=receipt.status==="filled";
  modal(filled?"Paper order filled":"Limit order pending",`<div class="success">
    <span class="success-icon">${ico(filled?"check":"clock-3",30)}</span>
    <h3>${filled?(receipt.side==="buy"?"Bought":"Sold"):titleCase(receipt.side)} ${units(receipt.units)} ${safe(receipt.id)}</h3>
    <p class="muted">${filled?"Filled at "+priceText(receipt.price)+" per share":"Your limit is "+priceText(receipt.limit)+" per share"}</p></div>
    ${lineItem(filled?orderTotal(receipt):"Limit value",priceText(netOrder(receipt)))}
    ${lineItem("Buying power",hidden(priceText(Book.available(account()))))}
    ${!filled?note("Advance the replay clock to check future prices, or cancel from Activity."):""}
    <div class="actions">${btn("receipt","View receipt","secondary",receipt.key)}${btn("close","Done")}</div>`);
}
function receiptFor(key){
  const a=account(),o=a.orders.find(o=>o.key===Number(key));
  if(!o)throw Error("Order not found.");
  const filled=o.status==="filled";
  modal("Paper order #"+o.key,`<div class="receipt-top">${company(o.id,titleCase(o.side)+" · "+titleCase(o.type))}<b class="tag ${o.status}">${titleCase(o.status)}</b></div>
    ${lineItem("Submitted",at(o.tick))}${filled?lineItem("Filled",at(o.filled)):o.status==="canceled"?lineItem("Canceled",at(o.canceled)):""}
    ${lineItem("Shares",units(o.units))}${o.limit?lineItem("Limit price",priceText(o.limit)):""}
    ${filled?lineItem("Fill price",priceText(o.price)):""}
    ${lineItem(filled?"Fee paid":"Fee if filled",priceText(o.fee))}
    ${lineItem(filled?orderTotal(o):"Limit value",priceText(netOrder(o)),"sum")}
    ${o.realized!=null?lineItem("Realized return",signed(o.realized),shade(o.realized)):""}
    ${o.note?`<p class="quote-note">${safe(o.note)}</p>`:""}
    ${o.status==="pending"?note("The order stays open until it fills on a replay close or you cancel it."):""}
    <div class="actions">${btn("stock","View "+safe(o.id),"secondary",o.id)}
    ${o.status==="pending"?btn("cancelOrder","Cancel order","danger",o.key):btn("close","Done")}</div>`);
}
function exportActivity(){
  const a=account(),rows=[["order","symbol","side","type","status","submitted_"+(a.csv?"utc":"simulated_et"),"resolved","shares","limit_usd","fill_usd","gross_usd","fee_paid_usd","realized_usd","note"]];
  const dollars=n=>n==null?"":(n/100).toFixed(2);
  const stamp=t=>t==null?"":new Date(Tape.timestamp(a,t)).toISOString().slice(0,19);
  for(const o of a.orders)rows.push([o.key,o.id,o.side,o.type,o.status,stamp(o.tick),stamp(o.filled??o.canceled),
    orderSize(o.units),dollars(o.limit),o.filled!=null?dollars(o.price):"",o.filled!=null?dollars(o.gross):"",o.filled!=null?dollars(o.fee):"0.00",
    dollars(o.realized),(/^\s*[=+\-@\t\r]/.test(o.note)?"'":"")+o.note]);
  const asCsv=rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(",")).join("\r\n")+"\r\n";
  download("Market-Mind-"+a.kind+"-activity.csv",asCsv,"text/csv;charset=utf-8");
}
async function orderAction(act,v,el){
  if(act==="trade")drawTicket(v,true);
  if(act==="ticketTab")changeTicket(el.closest("form"),...v.split("-"));
  if(act==="maxSell"){
    const d=draftFor(v);d.mode="shares";d.size=orderSize(Book.sellable(account(),v));
    drawTicket(v,!!el.closest("dialog"));
  }
  if(act==="revise"){
    if(ui.inline&&$("#ticket")&&!matchMedia("(max-width: 820px)").matches){
      hideDialog();drawTicket(v);$("#ticket #inlineSize").focus();
    }else drawTicket(v,true);
  }
  if(act==="place")await placeOrder();
  if(act==="receipt")receiptFor(v);
  if(act==="cancelOrder"){
    await save(a=>Book.cancel(a,Number(v)));draw();receiptFor(v);
  }
  if(act==="export")exportActivity();
}
