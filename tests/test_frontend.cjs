const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const mock = {addEventListener(){},classList:{add(){},remove(){}},innerHTML:'',hidden:false};
const context = vm.createContext({
  document:{querySelector(){return mock},addEventListener(){},querySelectorAll(){return []}},
  localStorage:{getItem(){return null},setItem(){}},
  window:{addEventListener(){}}, location:{hash:'',protocol:'file:'},
  setTimeout(){}, clearTimeout(){}, console
});
const source=fs.readFileSync(path.join(__dirname,'../assets/app.js'),'utf8')
 .split("selectPage(labels[location.hash.slice(1)]")[0];
vm.runInContext(source,context);
const run=s=>vm.runInContext(s,context);
assert.equal(run("esc('<img onerror=x>')"),'&lt;img onerror=x&gt;');
assert.equal(run("parseCSV('a,b\\n\"x,y\",z')[1][0]"),'x,y');
context.csv=fs.readFileSync(path.join(__dirname,'../examples/gsc-demo.csv'),'utf8');
assert.equal(run("importSEO(csv).length"),5);
assert.equal(run("importSEO('查询,点击次数,展示次数,平均排名\\n测试,3,100,5')[0].position"),5);
run("db.seo=importSEO(csv)");
assert.equal(run('seoStats().clicks'),165);
assert.equal(run('seoStats().imp'),5780);
assert.equal(run('seoStats().op.length'),4);
assert.ok(run('seoReport()').includes('未接入 API'));
assert.ok(run("articleTemplate({title:'设备选型',keyword:'设备',notes:'已确认事实'}).body").includes('已确认事实'));
assert.ok(run("quality({title:'设备',keyword:'设备',body:'设备',factcheck:false}).at(-1)[1]")===false);
run("db.docs=[{title:'设备文档',source:'测试',text:'高压注浆设备的选型条件。\\n产品参数需核实。'}]");
assert.equal(run("searchDocs('高压注浆设备').length"),1);
assert.equal(run("searchDocs('火星探测').length"),0);
run("var shots=videoTemplate({topic:'生产流程',duration:45})");
assert.equal(run('shots.length'),5);
assert.equal(run('shots[0].start'),0);
assert.equal(run('shots[4].end'),45);
assert.ok(run('srt({shots})').includes('00:00:45,000'));
for(const page of ['dashboard','articles','seo','kb','video','ops','settings']){
  const html=run(page+'()');
  assert.ok(html.length>200, page+' failed');
}
console.log('Frontend logic: escaping, CSV formats, SEO math, template, knowledge retrieval, video SRT, all pages PASS');
