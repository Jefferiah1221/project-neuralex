const test=require("node:test"),assert=require("node:assert/strict");
const Tape=require("../web/prices"),Book=require("../web/ledger"),Lab=require("../web/strategy");
const form={capital:"20000",base:"10",ai:"20",fee:"0.50",nA:"10",nB:"14",resultA:"70",resultB:"80"};
test("break-even test charges shared costs once per path and compares the marginal difference",()=>{
  assert.deepEqual(Lab.compare(form),{capital:2000000,costA:1500,costB:3700,extra:2200,execA:500,execB:700,
    a:5500,b:4300,delta:-1200,stressA:5000,stressB:3600,stressD:-1400});
  const loss=Lab.compare({...form,resultA:"-1.50",resultB:"-99"});
  assert.equal(loss.a,-1650);assert.equal(loss.b,-13600);
});
test("optional gross results are paired, counts are whole, no negative costs",()=>{
  const none=Lab.compare({...form,resultA:"",resultB:""});
  assert(!Object.hasOwn(none,"delta"));
  for(const change of [{base:"-1"},{capital:"0.10"},{nA:"12.1"},{nB:"-2"},{resultA:""},{ai:"1e3"},{fee:"0.001"}])
    assert.throws(()=>Lab.compare({...form,...change}));
});
test("integer windows accept a whole number and reject decimal periods",()=>{
  assert.equal(Book.decimal("20",0,200),20);
  for(const value of ["2.0",".4","2.2","201"])assert.throws(()=>Book.decimal(value,0,200));
});
test("the moving average signal executes one close later and charges both fills",()=>{
  const closes=[100,200,300,400,100,200,250].map((p,i)=>[i,p]);
  const r=Lab.replay(closes,2,3,10000,10);
  assert.equal(r.start,3);assert.equal(r.rule.log[0].price,400);assert.equal(r.rule.log[0].size,24);
  assert.equal(r.rule.log[1].tick,5);
  assert.equal(r.rule.value,5180);assert.equal(r.hold.value,6390);
  assert.equal(r.rule.fills,2);assert.equal(r.hold.fills,1);
});
test("rule replay never reads imported bars in the future or places orders",()=>{
  const csv=Tape.parseCSV("X","date,open,high,low,close\n2026-01-01,5,6,4,5\n2026-01-02,5,8,4,7\n2026-01-03,9,12,6,12");
  const a=Book.newAccount("replay",100000,csv);
  assert.deepEqual(Lab.sample(a,"X"),[[0,500]]);
  assert.throws(()=>Lab.replay(Lab.sample(a,"X"),2,3,100000,0),/completed/);
  Book.advance(a,1);assert.deepEqual(Lab.sample(a,"X"),[[0,500],[1,700]]);
  const demo=Book.init().accounts.demo;
  const before=structuredClone(demo);
  assert.equal(Lab.replay(Lab.sample(demo,"NVDA"),5,20,demo.initial,0).bars,232);
  assert.deepEqual(demo,before);
});
