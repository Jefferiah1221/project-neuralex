/* Developer utility. Render the bundled vector mark for Finder and Explorer at native sizes.
 * No runtime dependency on the browser automation library.
 */
const fs=require('node:fs'),path=require("node:path");
const {chromium}=require('playwright');
const sizes=[16,24,32,48,64,128,256,512,1024];
const out=path.resolve(process.argv[2]||'desktop-assets');
const mark=fs.readFileSync('web/assets/mark.svg','utf8');
async function render(){
  fs.mkdirSync(out,{recursive:true});
  const png={};
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const page=await browser.newPage();
    for(const s of sizes){
      await page.setViewportSize({width:s,height:s});
      await page.setContent('<style>body{margin:0}svg{display:block;width:100%;height:100%}</style>'+mark);
      png[s]=await page.screenshot({omitBackground:true,type:'png'});
    }
  }finally{await browser.close();}
  const win=sizes.filter(n=>n<=256);
  const header=Buffer.alloc(6+16*win.length);
  header.writeUInt16LE(1,2);header.writeUInt16LE(win.length,4);
  let offset=header.length;
  for(const [i,n] of win.entries()){
    const p=6+i*16;
    header[p]=header[p+1]=n%256;
    header.writeUInt16LE(1,p+4);header.writeUInt16LE(32,p+6);
    header.writeUInt32LE(png[n].length,p+8);header.writeUInt32LE(offset,p+12);
    offset+=png[n].length;
  }
  fs.writeFileSync(path.join(out,'MarketMind.ico'),Buffer.concat([header,...win.map(n=>png[n])]));
  const wrap=(id,png)=>{
    const head=Buffer.alloc(8);head.write(id);head.writeUInt32BE(8+png.length,4);return Buffer.concat([head,png]);
  };
  const types={icp4:16,icp5:32,icp6:64,ic07:128,ic08:256,ic09:512,ic10:1024,ic11:32,ic12:64,ic13:256,ic14:512};
  fs.writeFileSync(path.join(out,'MarketMind.icns'),wrap("icns",Buffer.concat(
    Object.entries(types).map(([id,n])=>wrap(id,png[n])))));
}
render().catch(e=>{console.error(e);process.exitCode=1;});
