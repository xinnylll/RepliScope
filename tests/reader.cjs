// Optional browser tests. The reader itself has no runtime dependencies.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL, fileURLToPath} = require("node:url");
const {chromium} = require("playwright");

const root = path.resolve(__dirname, "..");
const reader = path.join(root, "deliverables", "RepliScope-Evidence.html");
const captures = process.env.REPLISCOPE_QA_OUT;
const ids = {release:"9fbc17d5", integrated:"74b73bbd", max:"c0d01df2"};
const folders = {release:"runs/release/evidence", integrated:"runs/integrated",
                 max:"experiments/model_check/attempt_01/evidence"};
const read = p => JSON.parse(fs.readFileSync(path.join(root,p),"utf-8"));
const url = pathToFileURL(reader).href;

async function setup(browser,width) {
  const page=await browser.newPage({viewport:{width,height:width<820?844:940},deviceScaleFactor:1});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on("console", m=>{if (["warning","error"].includes(m.type())) errors.push(m.text().slice(0,200));});
  page.on("pageerror", e=>errors.push(e.message));
  page.on("request", r=>{if (!r.url().startsWith("file:")) errors.push("Unexpected request "+r.url());});
  await page.context().setOffline(true);
  return {page,errors};
}

async function check(page,errors,state) {
  const info = await page.evaluate(()=>{
    const blocking = [...document.querySelectorAll("body > header, main, pre, .tableScroll, .readout, .steps, .rail, .timeline, dialog[open], dialog[open] pre")];
    return {
      blank:!document.querySelector("h1") || document.querySelector("main").innerText.length<160,
      wide: document.documentElement.scrollWidth-innerWidth,
      overflow: blocking.filter(n=>n.clientWidth && n.scrollWidth>n.clientWidth+2)
                         .map(n=>n.outerHTML.slice(0,80)),
      links: [...document.querySelectorAll("a[target=_blank]")].map(a=>a.href)
    };
  });
  assert.deepEqual(errors,[],state+" console "+errors);
  assert(!info.blank, state+" empty");
  assert(info.wide<=1, state+" wide "+info.wide);
  assert.deepEqual(info.overflow,[],state+" clipped "+info.overflow);
  for(const link of info.links) {
    if (link.startsWith("file:")) assert(fs.existsSync(fileURLToPath(link)),state+" "+link);
    else assert(link.startsWith("https://github.com/xinnylll/RepliScope/blob/"),state+" unexpected URL");
  }
}

async function open(page,run,section) {
  const part=section.split("/")[0];
  await page.goto(url+"#"+run+"/"+section);
  await page.waitForFunction(([run,part])=>
    document.querySelector("nav [aria-current]")?.hash==="#"+run+"/"+part,[run,part]);
}

async function snapshot(page,width,state) {
  if (captures && [390,1366].includes(width)) {
    fs.mkdirSync(captures,{recursive:true});
    await page.screenshot({path:path.join(captures,"reader-"+state+"-"+width+".png"),fullPage:width<=390});
  }
}

async function flow(browser,width) {
  const {page:p,errors}=await setup(browser,width);
  const section=async id=>{
    await p.locator('nav a[href$="/'+id+'"]').click();
    await p.waitForSelector('nav [aria-current][href$="/'+id+'"]');
    await check(p,errors,width+" "+id);
  };
  const dialog=async (btn,match)=>{
    await p.locator(btn).first().click();
    await p.waitForSelector("dialog[open]");
    assert.match(await p.innerText("dialog[open]"),match);
    await check(p,errors,width+" "+btn);
    await p.keyboard.press("Escape");
    await p.waitForSelector("dialog[open]",{state:"detached"});
  };
  await p.goto(url);
  await check(p,errors,width+" home");
  assert.equal(await p.inputValue("#run"),"release");
  assert((await p.getAttribute("#pdf","href")).includes("runs/release/report/"));
  assert.match(await p.innerText("main"),/9fbc17d5/);
  await snapshot(p,width,"overview");
  await p.locator("#teams").press("ArrowRight");
  assert.match(await p.innerText("#readout"),/5 authors/);
  await p.locator("#teams").press("End");
  assert.match(await p.innerText("#readout"),/10 authors/);
  await dialog('[data-act="instruction"]',/research agent/i);
  await section("audit");
  await p.locator('.auditStages a').first().click();
  await p.waitForSelector('.auditStages a:first-child[aria-current]');
  assert.equal(await p.locator(".auditStages [aria-current] .badge").count(),2);
  await section("log");
  if (width<=920) await p.selectOption("#logJump","02");
  else await p.locator('.timeline a[href$="/02"]').click();
  await p.waitForSelector(".reading .reject");
  assert.match(await p.innerText(".reading"),/records:impact.low/);
  await snapshot(p,width,"log");
  await p.locator(".reject a").click();
  await p.locator(".reading").getByText(/records:n/).first().waitFor();
  await dialog('.reading [data-act="instruction"]',/format_feedback/);
  await section("plan");
  assert.equal(await p.locator(".formula").count(),5);
  await p.selectOption("#run","max");
  await p.waitForSelector(".formula:nth-of-type(6)");
  assert.match(await p.innerText(".eyebrow"),/c0d01df2/i);
  await p.selectOption("#run","release");
  await p.waitForFunction(()=>document.querySelectorAll(".formula").length===5);
  await section("points");
  assert.match(await p.innerText(".draws"),/2 of 200/);
  await p.locator('#teams').press('ArrowRight');
  await p.waitForFunction(()=>document.querySelector(".picked th")?.innerText==="5");
  await p.locator('tr[data-row="4"] td').last().click();
  await p.waitForFunction(()=>document.querySelector(".picked th")?.innerText==="4");
  await dialog('[data-act="point"]',/"source": 57.7/);
  await p.selectOption("#series","S2");
  await p.waitForSelector(".equation:has-text('np.median')");
  assert.equal(await p.locator('.draws').count(),0);
  await section("controls");
  assert(await p.isDisabled("#run"));
  await dialog('[data-act="control"]',/P05/);
  await section("tests");
  assert.equal(await p.locator("[data-case]").count(),6);
  await snapshot(p,width,"tests");
  await p.locator('.filters a[href$="agent_only"]').click();
  await p.waitForFunction(()=>document.querySelectorAll("[data-case]").length===2);
  await p.locator('[data-case="d03892e5a014fbd0"] button').click();
  assert.match(await p.innerText("#detail"),/middle citation count/);
  await p.locator('[data-act="arm"][data-id="static"]').click();
  assert.match(await p.innerText("#detail"),/missed/);
  await p.locator('[data-act="partner"]').click();
  assert.match(await p.innerText("#detail"),/Consistent evidence/);
  await p.locator("#close").click();
  await p.locator('.switch a').last().click();
  await p.waitForSelector(".batch:has-text('Same 20 packets')");
  await p.locator('.filters a[href$="different"]').click();
  await p.waitForFunction(()=>document.querySelectorAll("[data-case]").length===5);
  await dialog('[data-act="rubric"]',/One change per pair/);
  await section("limits");
  assert(await p.isEnabled("#run"));
  await p.selectOption("#run","integrated");
  await p.waitForSelector(".eyebrow:has-text('74b73bbd')");
  assert((await p.getAttribute("#pdf","href")).includes("deliverables/fig2a/"));
  await check(p,errors,width+" integrated");
  console.log("PASS",width,"px, eight sections, model switching, ID retry, slider, case, partner and wording repeat");
  await p.close();
}

async function exhaustive(browser) {
  const {page:p,errors}=await setup(browser,1280);
  let calls=0, formulas=0, cases=0, arms=0;
  for(const [name,folder] of Object.entries(folders)) {
    await open(p,name,"overview");
    assert.match(await p.innerText("main"), new RegExp(ids[name]));
    for(const file of fs.readdirSync(path.join(root,folder,"responses")).filter(f=>f.endsWith(".json"))) {
      const call = file.slice(0,-5);
      await open(p,name,"log/"+call);
      await p.waitForFunction(n=>document.querySelector(".reading h2")?.textContent.startsWith(n),call);
      const rec=read(folder+"/responses/"+file);
      assert.equal(await p.textContent(".raw pre"),rec.text);
      await p.locator(".reading details summary").click();
      assert((await p.innerText(".reading details")).includes(rec.request));
      await check(p,errors,name+" call "+call);
      calls++;
    }
    for(const event of ["locked","computed","benchmark_access","compared","diagnosed"]) {
      await open(p,name,"log/"+event);
      await p.waitForFunction(id=>document.querySelector(".timeline [aria-current]")?.hash.endsWith("/"+id),event);
      assert.match(await p.innerText(".reading"),new RegExp(event));
    }
    for(const panel of ["audit/0","audit/1","audit/2","plan","limits"]) {
      await open(p,name,panel);
      await check(p,errors,name+" "+panel);
    }
    const plan=read(folder+"/proposal.json");
    for (const [i,s] of plan.series.entries()) {
      await open(p,name,"points/S"+(i+1)+"/4");
      await p.waitForFunction(expr=>document.querySelector(".equation code")?.textContent===expr,s.expr);
      assert.equal(await p.locator('[data-row]').count(),10);
      await check(p,errors,name+" "+s.expr);
      formulas++;
    }
  }
  for(let b=0;b<2;b++){
    await open(p,"release","tests/"+b+"/all");
    await p.waitForFunction(i=>document.querySelector(".switch [aria-current]")?.hash.includes("/"+i+"/"),b);
    assert.equal(await p.locator(".cases [data-case]").count(),20);
    const folder=b?"wording_responses":"responses";
    for(const row of await p.locator(".cases [data-case]").all()){
      const id=await row.getAttribute("data-case");
      await row.locator("button").click();
      assert((await p.innerText("#detail")).includes(id));
      for(const [arm,file] of Object.entries({static:"static.json",first:"responses/01.json",reviewed:"assessment.json"})) {
        await p.locator('[data-act="arm"][data-id="'+arm+'"]').click();
        const rec=read("experiments/"+folder+"/"+id+"/"+file);
        const expected=(arm==="first"?JSON.parse(rec.text):rec).findings;
        assert.equal(await p.locator("#detail .finding").count(),expected.length);
        assert((await p.getAttribute("#detail .toolbar a","href")).endsWith("/"+id+"/"+file));
        await check(p,errors,"batch "+b+" "+id+" "+arm);
        arms++;
      }
      await p.keyboard.press("Escape");
      cases++;
    }
  }
  assert.deepEqual([calls,formulas,cases,arms],[30,16,40,120]);
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"reader-"));
  const single=path.join(dir,"evidence.html");
  fs.copyFileSync(reader,single);
  try {
    await p.goto(pathToFileURL(single).href);
    assert((await p.getAttribute("#pdf","href")).startsWith("https://github.com/xinnylll/RepliScope/"));
    await check(p,errors,"standalone HTML");
  } finally {
    fs.unlinkSync(single);
    fs.rmdirSync(dir);
  }
  console.log("PASS",calls,"raw replies,",formulas,"formulas,",cases,"case views,",arms,"method views and a standalone copy");
  await p.close();
}

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.REPLISCOPE_CHROME||undefined});
  try {
    console.log("Chromium", browser.version());
    for(const w of [320,390,768,820,1024,1170,1366,1600]) await flow(browser,w);
    await exhaustive(browser);
  } finally {
    await browser.close();
  }
})().catch(err=>{console.error(err); process.exitCode=1;});
