"use strict";
// Chart-only reference for the 5/20 comparator. No prices or alerts return
// to the local worker. Packaged .pine and in-app copy share this source.
const pineOverlay=`//@version=6
indicator("Market Mind 5/20 reference", overlay = true)
float fast = ta.sma(close, 5)
float slow = ta.sma(close, 20)
bool ready = barstate.isconfirmed and not na(slow)
bool above = fast > slow
plot(barstate.isconfirmed ? fast : na, title = "5-bar average", color = color.teal, linewidth = 2)
plot(ready ? slow : na, title = "20-bar average", color = color.orange, linewidth = 2)
plotshape(ready and above and not above[1], title = "5 above 20", style = shape.triangleup, location = location.belowbar, color = color.teal, size = size.tiny)
plotshape(ready and not above and above[1], title = "5 at or below 20", style = shape.triangledown, location = location.abovebar, color = color.orange, size = size.tiny)
`;
function pineDialog(){
  const c=Bot.configuring()?Bot.view.draft:Bot.view.session.run.config;
  const stock=Tape.items[c.symbol];
  const id=Bot.btc(c)?"KRAKEN:BTCUSD":stock?stock.venue+":"+stock.id:"";
  const chart="https://www.tradingview.com/chart/"+(id?"?symbol="+encodeURIComponent(id):"");
  modal("Chart with Pine",`<p class="muted">Compare the 5-bar and 20-bar averages visually. Copy the indicator into TradingView’s Pine Editor and select Add to chart.</p>
    <textarea aria-label="Pine v6 chart indicator" id="pineCode" spellcheck="false" readonly>${safe(pineOverlay)}</textarea>
    <small>Triangles mark a change on a completed bar. The bot fills one close later. Chart prices and sessions can differ from this run.</small>
    <div class="actions">${btn("botPineDownload","Save .pine","secondary","","download")}${btn("botPineCopy","Copy Pine","primary","","copy")}</div>
    <a class="link tv" href="${chart}" target="_blank" rel="noopener noreferrer">Open TradingView ${ico("external-link",15)}</a>
    <p class="fine">TradingView stays separate. No Pine alerts or chart data feed the bot.</p>`,"bot-pine");
}
async function copyOverlay(){
  try{await navigator.clipboard.writeText(pineOverlay);$("#dialog .primary").textContent="Copied";}
  catch{$("#pineCode").select();throw Error("Use Copy on the selected text.");}
}
