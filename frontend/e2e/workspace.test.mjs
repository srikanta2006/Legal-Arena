import {test} from "node:test";
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {setTimeout as sleep} from "node:timers/promises";
import {chromium} from "playwright-core";

test("Production workspace, responsive review and registration", async t=>{
  const port=31879;
  const url="http://127.0.0.1:"+port;
  const server=spawn(process.execPath,["node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p",String(port)],{windowsHide:true,stdio:"inherit"});
  t.after(()=>server.kill());
  for(let i=0;i<60;i++){
    assert.equal(server.exitCode,null);
    if(await fetch(url).then(r=>r.ok,()=>false))break;
    await sleep(250);
  }
  const browser=await chromium.launch({channel:"chrome"});
  t.after(()=>browser.close());
  const page=await browser.newPage();
  page.setDefaultTimeout(12000);
  const errors=[],requests=[],streams=[];
  page.on("pageerror",e=>errors.push(e.message));
  await page.route("**/api/**",route=>{
    const req=route.request();
    if(req.url().includes("/api/observability/")){
      if(req.headers().authorization!=="Bearer fixture")return route.fulfill({status:403,json:{error:{message:"Access denied"}}});
      const latency={samples:1,mean:800,p50:800,p95:800};
      const stats={failed_checks:{application:1},calls:3,reported:2,tokens:900,model_latency:latency,failed_calls:0,retrievals:2,
        empty:0,authorities:5,chunks:12,retrieval_latency:latency,retrieval_failures:0,
        retries:1,corrections:1,rejections:1,verifications:2,errors:{claim:1}};
      const started="2026-01-01T00:00:00Z";
      if(req.url().includes("/trials/"))return route.fulfill({json:{total:1,events:[{
        timestamp:started,event:"agent",agent:"judge",latency_ms:800,round:1,operation_id:"test",status:"completed"
      }]}});
      return route.fulfill({json:{total:1,models:["llama3"],campaigns:[],request_errors:{limited:1},
        trials:[{id:"12345678",mode:"simulation",started,models:["llama3"],status:"completed",rounds:3,latency_ms:800}],
        metrics:{...stats,latency,activity:{"2026-01-01":1},outcomes:{completed:1},agents:{judge:{...stats,latency,failures:0}},providers:{ollama:stats}}}});
    }
    if(req.url().endsWith("/evaluations"))return route.fulfill({json:[]});
    assert.ok(!req.url().includes("fixture"));
    if(req.method()==="DELETE")return route.fulfill({status:204});
    if(req.url().includes("/debate/stream/")){
      assert.equal(req.headers()["x-case-token"],"fixture");
      streams.push(req.url());
      return route.fulfill({contentType:"text/event-stream",body:'data: {"event":"case_started","case_id":"sample"}\n\n'});
    }
    if(req.method()==="POST")requests.push(req.postDataJSON());
    if(req.url().endsWith("/moot"))assert.equal(req.headers()["x-case-token"],"fixture");
    return route.fulfill(req.url().endsWith("/cases")?{headers:{"X-Case-Token":"fixture","Access-Control-Expose-Headers":"X-Case-Token"},json:{...req.postDataJSON(),case_id:"sample"}}:{status:503});
  });
  const open=async hash=>{await page.goto(url+"/#"+hash)};
  const click=name=>page.getByRole("button",{name}).first().click();
  await open("monitor");
  await page.getByLabel("Operator credential").fill("wrong");
  await click("Unlock monitor");
  await page.getByText("Access denied").waitFor();
  await click(/^Lock$/);
  await page.getByLabel("Operator credential").fill("fixture");
  await click("Unlock monitor");
  await page.getByText("Trial outcomes").waitFor();
  await click(/12345678/);
  await page.getByText("Operations", {exact:false}).first().waitFor();
  await page.getByText(/R1 .*judge/).first().waitFor();
  for(const tab of ["Agents","Models & retrieval","Reliability","Overview"]){
    await click(tab);
    for(const width of [1440,1024,768,390,360]){
      await page.setViewportSize({width,height:850});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),tab+" overflow at "+width);
    }
  }
  await click(/^Lock$/);
  assert.equal(await page.getByText("Trial outcomes").count(),0);
  await page.setViewportSize({width:1366,height:850});
  await open("court");
  for(const panel of ["case file","scores"]){
    await click("Collapse "+panel);
    assert.equal(await page.getByLabel("Collapse "+panel).count(),0);
  }
  for(const [hash,selector] of Object.entries({
    transcript:"text=Trial transcript",map:"[aria-label='Zoom in']",evidence:"input[type=search]",
    verdict:"text=What turned the case",evaluations:"text=No runs available",register:"form.registration"
  })){
    await open(hash);
    await page.locator(selector).first().waitFor();
    for(const width of [1920,1366,1280,768,390,360]){
      await page.setViewportSize({width,height:850});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),hash+" overflow at "+width);
    }
  }
  await click("Use sample facts");
  await click("Continue");
  for(const side of ["prosecution","defence"]){
    await page.locator("input[value="+side+"]").check();
    for(const level of ["guided","assisted","expert"]){
      await page.locator("input[value="+level+"]").check();
      await click("Continue");
      await click("Start live trial");
      await page.getByRole("alert").filter({hasText:"Could not start"}).waitFor();
      assert.deepEqual(requests.pop(),{case_id:"sample",side,level});
      assert.ok(requests.pop().applicable_laws.length);
      await click(/^Back$/);
    }
  }
  await page.locator("input[name=side][value='']").check();
  await click("Continue");
  await click("Start live trial");
  const interrupted=page.getByRole("alert").filter({hasText:"Connection lost"});
  await interrupted.waitFor();
  assert.equal(streams.length,1);
  page.once("dialog",dialog=>dialog.accept());
  await click("Restart simulation");
  await interrupted.waitFor();
  assert.equal(streams.length,2);
  assert.ok(streams[1].includes("rerun=true"));
  assert.deepEqual(errors,[]);
});
