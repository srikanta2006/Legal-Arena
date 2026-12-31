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
  page.setDefaultTimeout(5000);
  const errors=[],requests=[],streams=[];
  page.on("pageerror",e=>errors.push(e.message));
  await page.route("**/api/**",route=>{
    const req=route.request();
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
