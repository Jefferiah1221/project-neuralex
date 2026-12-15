// Developer checks only. Refuses a desktop profile with an existing ledger.
// Example: node tests/bot.cjs http://127.0.0.1:17840/ --webkit
"use strict";
const {chromium,webkit,firefox}=require("playwright");
const fs=require("node:fs"),assert=require("node:assert/strict");
const url=process.argv[2];
if(!/^http:\/\/127\.0\.0\.1:\d+\/$|^file:\/\/\//.test(url))throw Error("Expected local test app or a local file.");
const hosted=url.startsWith("http:");
const mobile=process.argv.includes("--mobile"),ff=process.argv.includes("--firefox"),wk=process.argv.includes("--webkit");
async function get(which){
  const res=await fetch(url+"api/"+which,{headers:{"X-Market-Mind":"local"}});
  assert.equal(res.status,200);
  return res.json();
}
const sample=(n=28)=>Array.from({length:n},(_,i)=>{
  const date=new Date(Date.UTC(2026,0,i+1)).toISOString().slice(0,10);
  return [date,...Array(4).fill(100+i)].join(",");
});
async function test(browser){
  if(hosted){
    assert.equal((await get("bot")).session.run,null,"Use a fresh bot test profile.");
    assert.equal(await get("state"),null,"Use a fresh manual test profile.");
  }
  const errors=[],outbound=[];
  const ctx=await browser.newContext({viewport:mobile?{width:375,height:812}:{width:1366,height:800},acceptDownloads:true,reducedMotion:"reduce"});
  const page=await ctx.newPage();
  page.on("pageerror",e=>errors.push(e.message));
  page.setDefaultTimeout(9000);
  await ctx.route("**/*",r=>{
    const u=r.request().url();
    if(u.startsWith(url)||/^(file|data|blob):/.test(u))return r.continue();
    outbound.push(u);return r.abort();
  });
  const cmd=(key,v)=>page.locator('[data-do="'+key+'"]'+(v?'[data-v="'+v+'"]':'')).first().click();
  const wait=sel=>page.waitForSelector(sel);
  const session=()=>page.evaluate(()=>Bot.view.session);
  const start=async()=>{await cmd("botStart");await wait('[data-status="running"]');};
  const finish=()=>wait('[data-status="finished"]');
  const close=()=>page.keyboard.press("Escape");
  const exportRun=async()=>{
    const download=page.waitForEvent("download");
    await cmd("botExport");
    const f=await download;
    return JSON.parse(fs.readFileSync(await f.path(),"utf-8"));
  };
  await page.goto(url);await wait("#amount");
  const nav=k=>page.locator((mobile?"#mobile":".topnav")+' [data-v="'+k+'"]').click();
  const amount=await page.textContent("#amount");
  await nav("bot");await wait(".bot-form");
  assert((await page.locator("#botSource option").count())===(hosted?5:2));
  const engines=()=>page.locator("#botEngine option").evaluateAll(options=>options.map(x=>x.value));
  assert.deepEqual(await engines(),hosted?["rules","neighbors","local","codex","gemini"]:["rules","neighbors"]);
  if(hosted){
    for(const k of ["gemini","codex","local"]){
      await page.selectOption("#botEngine",k);
      assert.equal(await page.locator("#botBudget option:last-child").getAttribute("value"),k==="local"?"12":"3");
      if(await page.locator('[data-do="botStart"]').isEnabled()){
        assert.equal(await page.isChecked("#botConsent"),false);
        await cmd("botStart");await wait("#botError:not(:empty)");
        assert.match(await page.textContent("#botError"),/connection/);
      }
    }
    await page.selectOption("#botSource","kraken");
    assert.deepEqual(await engines(),["rules","neighbors","local"]);
    await page.selectOption("#botSource","iex");
    assert.deepEqual(await engines(),["rules","neighbors"]);
    await page.selectOption("#botSource","sample");
    assert.equal(await page.inputValue("#botEngine"),"rules");
    assert.equal((await get("bot")).session.run,null);
  }
  await cmd("botOptions");
  await page.fill("#botStake","1500");await cmd("botApply");
  assert.match(await page.textContent("#modalError"),/Entry size/);
  await page.fill("#botStake","500");await page.fill("#botCost","4.00");await cmd("botApply");
  assert.equal(await page.locator("dialog[open]").count(),0);
  await start();
  await page.waitForFunction(()=>Bot.view.session.run.history.length>=2);
  await cmd("botPause");
  await wait('[data-status="paused"]');
  const paused=await session();
  await page.waitForTimeout(520);
  assert.deepEqual(await session(),paused);
  await cmd("botStep");
  await page.waitForFunction(n=>Bot.view.session.run.history.length===n+1,paused.run.history.length);
  await cmd("botResume");
  await wait('[data-status="running"]');
  await nav("portfolio");
  assert.equal(await page.textContent("#amount"),amount);
  await nav("bot");await cmd("botPause");await wait('[data-status="paused"]');
  const stopped=await session();
  await page.reload();await wait('[data-status="paused"]');
  assert.deepEqual((await session()).run,stopped.run);
  if(hosted)assert.equal(await get("state"),null);
  await cmd("botEnd");await cmd("botEndConfirm");await finish();
  const ended=(await session()).run;
  assert.equal(ended.done,"ended");
  assert.equal(ended.bot.qty,0);
  assert.equal(ended.history.length,stopped.run.history.length+1);
  assert.equal(ended.history.at(-1).by,"manual");
  console.log("PASS pause, step, resume, tab navigation, persistence and isolated manual funds");
  await cmd("botNew");await page.selectOption("#botEngine","neighbors");
  await page.check("#botFast");await cmd("botStart");await finish();
  const finished=await session(),r=finished.run;
  assert.equal(r.history.length,100);
  assert.equal(r.bot.fills,28);
  assert.equal(r.bot.cash,503072);
  assert.equal(r.bot.cash-r.config.capital,r.bot.realized);
  assert.equal(r.bot.qty,0);assert.equal(r.config.overhead,400);
  assert.match(await page.locator(".bot-compare .sum").textContent(),/\+\$26\.72/);
  await cmd("botSeries","price");
  await page.focus("#botChart");await page.keyboard.press("Home");
  assert.equal(await page.getAttribute("#botChart","aria-valuenow"),"0");
  await page.keyboard.press("End");
  assert.equal(await page.getAttribute("#botChart","aria-valuenow"),"100");
  await cmd("botRecord");
  assert.match(await page.textContent("#dialog"),/Fill time/);
  assert((await page.locator("#dialog").boundingBox()).width<=455);
  await close();await cmd("botMath");await wait("#dialog[open]");await close();
  await cmd("botPast");assert.match(await page.textContent("#dialog"),/Ended/);await close();
  await cmd("botFilter","all");await cmd("botMore");
  assert.equal(await page.locator(".bot-record").count(),30);
  await cmd("botPine");await wait("#pineCode");
  const pine=await page.inputValue("#pineCode");
  assert(pine.includes("barstate.isconfirmed")&&pine.includes("ta.sma(close, 5)")&&pine.includes("ta.sma(close, 20)"));
  assert(!/alert\(|strategy\.entry|webhook/.test(pine));
  const downloading=page.waitForEvent("download");
  await cmd("botPineDownload");
  const script=await downloading;
  assert.equal(fs.readFileSync(await script.path(),"utf8"),pine);
  await close();
  const downloaded=await exportRun();
  assert.deepEqual(downloaded.run,r);assert(!downloaded.recent);
  await page.reload();await finish();assert.deepEqual((await session()).run,r);
  console.log("PASS 100-bar model replay, 28 fills, costs, receipts, exports, chart and reload");
  await cmd("botNew");await page.selectOption("#botSource","csv");
  const file=async n=>page.setInputFiles("#botFile",{name:"XYZ.csv",mimeType:"text/csv",buffer:Buffer.from("date,open,high,low,close\n"+sample(n).join("\n"))});
  await file(20);await wait("#botError:not(:empty)");
  assert.match(await page.textContent("#botError"),/22 to 5,000/);
  await file(28);await page.waitForFunction(()=>Bot.view.csv?.bars?.length===28);
  await page.selectOption("#botEngine","rules");
  await page.check("#botFast");await cmd("botStart");await finish();
  const imported=(await session()).run;
  assert.equal(imported.config.symbol,"XYZ");assert.equal(imported.history.length,8);
  assert.equal(imported.history[0].fill.price,12000*10005);
  assert.equal(imported.history[7].fill.side,"sell");
  assert.equal(imported.bot.fills,2);assert.deepEqual(imported.rules,imported.bot);
  assert.equal(imported.bot.qty,0);
  if(hosted){
    await cmd("botNew");
    await page.selectOption("#botSource","kraken");
    await cmd("botStart");await wait("#botError:not(:empty)");
    assert.match(await page.textContent("#botError"),/connection/);
    assert.deepEqual((await get("bot")).session.run,imported);
    assert.equal(await get("state"),null);
  }
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  assert.deepEqual(outbound,[]);assert.deepEqual(errors,[]);
  console.log("PASS CSV, invalid history, next-close pricing, no external requests, no page errors");
}
(async()=>{
  const browser=await (wk?webkit:ff?firefox:chromium).launch(wk||ff?{}:{channel:"chrome"});
  try{await test(browser);}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
