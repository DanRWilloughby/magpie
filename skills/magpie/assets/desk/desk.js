"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const key = $('meta[name="magpie"]').content;
const main = $("#main");
const modal = $("dialog");
const notice = $("#notice");
const num = n => String(n).padStart(2, "0");
const esc = x => String(x ?? "").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
const param = encodeURIComponent;
const fmt = day => day ? new Date(day+"T12:00:00").toLocaleDateString("en-US", {month:"short",day:"numeric"}) : "";
const pathTitle = name => {
  const parts = name.split("/");
  const slug = parts[0] === "raw" ? parts[1] : parts.at(-1).replace(/\.(md|txt)$/i,"");
  return slug.replaceAll("-", " ").replace(/^./, c => c.toUpperCase());
};
const plural = (n,s) => n+" "+s+(n === 1 ? "" : "s");
const tag = (text, tint = "") => `<span class="tag ${tint}">${esc(text)}</span>`;
const label = s => `<span class="label">${esc(s)}</span>`;
const hint = s => `<p class="hint">${esc(s)}</p>`;
const attrs = data => Object.entries(data).map(([k,v]) => `data-${k}="${esc(v)}"`).join(" ");
const button = (action,text,style="",data={}) =>
  `<button type="button" class="${style}" data-action="${action}" ${attrs(data)}>${esc(text)}</button>`;
const submit = (text,style="solid") => `<button class="${style}" type="submit">${esc(text)}</button>`;
const link = (href,text,style="textlink") => `<a class="${style}" href="#${esc(href)}">${esc(text)}</a>`;
const section = (title,action="") => `<div class="between"><h2>${esc(title)}</h2>${action}</div>`;
const input = (name,title,placeholder="",value="",optional=false) => `<label>${esc(title)}
  <input name="${name}" type="text" placeholder="${esc(placeholder)}" value="${esc(value)}" ${optional?"":"required"}></label>`;
const area = (name,title,placeholder="",value="",optional=false) => `<label>${esc(title)}
  <textarea name="${name}" rows="3" placeholder="${esc(placeholder)}" ${optional?"":"required"}>${esc(value)}</textarea></label>`;
const select = (name,title,options,chosen="") => `<label>${esc(title)}<select required name="${name}">
  ${options.map(([id,text])=>`<option value="${esc(id)}" ${String(id)===String(chosen)?"selected":""}>${esc(text)}</option>`).join("")}</select></label>`;
const checkboxes = (name,title,values,chosen=[]) => `<fieldset><legend>${esc(title)}</legend><div class="listbox">
  ${values.map(([id,text])=>`<label class="check"><input type="checkbox" name="${name}" value="${esc(id)}" ${chosen.includes(id)?"checked":""}>
  <span>${esc(text)}</span></label>`).join("") || hint("Nothing available here yet.")}</div></fieldset>`;
const page = (eyebrow,title,sub="",action="") => `<header class="page between"><div>${label(eyebrow)}
  <h1>${esc(title)}</h1>${sub?`<p class="desc">${esc(sub)}</p>`:""}</div>${action}</header>`;
const items = entries => `<dl>${entries.map(([title,value])=>value?`<div><dt>${esc(title)}</dt><dd>${esc(value)}</dd></div>`:"").join("")}</dl>`;
const route = () => (location.hash.slice(1) || "today").split("/").map(decodeURIComponent);
const goalLink = slug => "goal/"+param(slug);
const sourceLink = ref => "read/"+param(ref.path)+"/"+ref.line;
const newGoal = () => button("create","Create a goal","solid");
const offline = "The desk is closed. Reopen it from Magpie to continue.";
let home, goal, catalog, doc, brief, focus, lesson, editorState, currentTip;
let pageId = 0, sampleVisit = false, requestInFlight = false, afterRoute = "", dirty = false;
const shelfName = p => pathTitle(p)+" · "+p;

async function api(action, name="", version=null, data={}) {
  let response;
  try {
    response = await fetch("/api", {method:"POST",headers:{"Content-Type":"application/json","X-Magpie":key},
      body:JSON.stringify({action,name,version,data}),cache:"no-store"});
  } catch {throw new Error(offline)}
  const value = await response.json().catch(()=>({error:offline}));
  if (!response.ok || value.error) throw new Error(value.error || offline);
  return value;
}
function say(message="",error=false) {
  notice.classList.toggle("error",error);
  notice.textContent = message;
  if (error && message) notice.scrollIntoView({block:"nearest"});
}
function failure(error) {
  if (modal.open) {
    const line = $(".formError");
    line.textContent = error.message;
    line.scrollIntoView({block:"nearest"});
  } else say(error.message,true);
}
function openEditor(title,html,state={}) {
  editorState = state;
  $("#title").textContent = title;
  $("#editor").innerHTML = html;
  $(".formError").textContent = "";
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  const field = $("input:not([type=hidden]),textarea,select",modal) || $("button",modal);
  field.focus({preventScroll:true});
}
function closeEditor() {
  modal.close();
  $("#editor").replaceChildren();
  editorState = null;
}
function paper(html, focusMain=true) {
  main.innerHTML = `<div class="pane">${html}</div>`;
  if (focusMain) {
    main.focus({preventScroll:true});
    window.scrollTo(0,0);
  }
}
function go(path,message="") {
  dirty = false;
  if (modal.open) closeEditor();
  afterRoute = message;
  if (location.hash === "#"+path) return render();
  location.hash = path;
}
async function render(initial=false) {
  const stamp = ++pageId;
  if (modal.open) closeEditor();
  const [view,slug,index] = route();
  const tab = ({goal:"goals",practice:"goals",read:"library",roundtable:"roundtables"})[view] || view;
  for (const a of $$("nav a")) {
    if (a.hash === "#"+tab) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  const next = await api("home");
  if (stamp !== pageId) return;
  home = next;
  $("#edition").innerHTML = home.sample ? "<b>Practice library</b> · Clears on close" : "Local library · Private";
  $("#date").textContent = new Date(home.day+"T12:00:00").toLocaleDateString("en-US",
    {weekday:"short",month:"short",day:"numeric"});
  if (initial && home.preferences.visits && tab === "today" && !sampleVisit) {
    sampleVisit = true;
    const tip = await api("visit");
    if (tip.suggestion) {
      currentTip = {kind:"interest",...tip.suggestion};
      home.preferences.version = tip.version;
    }
    if (tip.brief) {
      currentTip = tip.brief;
      home.preferences.version = tip.version;
    }
  }
  let html;
  if (view === "goal" || view === "practice") {
    const value = await api("show",slug);
    if (stamp !== pageId) return;
    goal = value;
    if (view === "practice") {
      const step = goal.steps.find(s=>s.step===Number(index));
      if (!step?.source || !step.question) throw new Error("Select a current source for this question.");
      focus = {goal:slug,version:goal.version, ...step,why:"Your choice"};
      html = practice();
    } else html = goalPage();
  } else if (view === "goals") {
    html = page("Your learning","My goals","Pick one thing you want to be able to do.",newGoal())+shelves();
  } else if (view === "library") {
    const value = await api("catalog");
    if (stamp !== pageId) return;
    catalog = value;
    html = libraryPage();
  } else if (view === "read") {
    const value = await api("passages","",null,{path:slug});
    if (stamp !== pageId) return;
    doc = value;
    html = reading(Number(index) || 0);
  } else if (view === "roundtables") {
    html = roundtablesPage(await api("roundtables"));
  } else if (view === "roundtable") {
    html = roundtablePage(await api("roundtable",slug));
  } else if (view === "explore") {
    html = explorePage(await api("discoveries"));
  } else if (view === "checkins") {
    html = checkinsPage();
  } else {
    focus = home.next;
    html = todayPage();
  }
  if (stamp !== pageId) return;
  dirty = false;
  paper(html,!initial);
  document.title = (view==="goal" ? goal.title : $("nav [aria-current]")?.textContent || "Today")+" · Magpie";
  say(afterRoute);
  afterRoute = "";
  if (view==="read" && Number(index)>0) $(".passage.chosen")?.scrollIntoView({block:"center"});
}
function shelves() {
  if (!home.goals.length) return `<section class="slip blue flow"><h2>Start with a question.</h2>
    <p>You can leave a gap and find a source later.</p>${button("create","Start a goal","solid")}</section>`;
  return `<div class="ledger">${home.goals.map((g,i)=>`<a class="spine" href="#${goalLink(g.slug)}">
    <span class="num">${num(i+1)}</span><div><h3>${esc(g.title)}</h3>
    <p class="hint">${esc(g.purpose)}</p>
    <div class="line tight">${tag(g.practised+" of "+g.total+" tried") }
    ${g.gaps?tag(plural(g.gaps,"gap"),"sun"):""}${g.applications?tag(plural(g.applications,"decision"),"green"):""}
    ${g.paused?tag("Paused","blank"):g.snoozed_until>home.day?tag("Back "+fmt(g.snoozed_until),"blank"):""}</div></div>
    <span class="arrow" aria-hidden="true">↗</span></a>`).join("")}</div>`;
}
function todayPage() {
  if(currentTip?.kind==="interest" && home.preferences.visits) {
    const {subject,evidence}=currentTip;
    return `<section class="lead"><div>${label("A subject you keep coming back to")}
       <h1>${esc(subject)}</h1>
       <p class="desc">It came up in ${evidence.length} different saves you chose. Would you like to look closer?</p>
       <div class="actions">${button("interest","See the passages","solid",{subject})}
       ${button("dismissTip","Maybe later","text")}${button("mute","Hide this subject","text",{subject})}</div>
       </div><aside class="slip blue flow"><h2>Why this came up</h2>
        ${evidence.map(e=>`<p>${link(sourceLink(e),pathTitle(e.path))} · ${esc(e.why)} on line ${e.line}</p>`).join("")}
        ${hint("Your assistant hasn’t saved a goal. You choose which direction to take.")}</aside></section>
       ${home.goals.length?`<section class="section">${section("On your desk",link("goals","All goals"))}${shelves()}</section>`:""}`;
  }
  let top = "";
  if (!home.goals.length) {
    return `<section class="lead"><div>${label("A new notebook")}
      <h1>What would you like to learn?</h1><p class="desc">Start with a passage you saved. Or pick a question and come back when you find a source.</p>
      <div class="actions">${newGoal()}${link("library","Browse the library")}</div></div>
      <aside class="slip blue flow"><h2>One good question</h2><p>Think of a choice you have to make. What would you need to understand to make it better?</p>
      ${button("capture","Save your first passage")}</aside></section>`;
  }
  if (currentTip?.kind==="outcome") {
    top = `<article class="slip yellow between"><div>${label("You asked for a check-in")}<h3>${esc(currentTip.question)}</h3></div>
      ${button("tip","Find the decision","solid")}</article><br>`;
  }
  top += focus.question ? practice() :
    `<section class="lead"><div>${label("Today")}<h1>Room for something new.</h1>
    <p class="desc">${focus.due?"Your next question is due "+fmt(focus.due)+".":"There are no questions due. You can fill a gap or add a new one."}</p>
    <div class="actions">${link("explore","Find an idea","button solid")}${newGoal()}</div></div></section>`;
  return top + `<section class="section">${section("On your desk",link("goals","All goals"))}${shelves()}</section>`;
}
function practice(prefill="") {
  const current = home.goals.find(g=>g.slug===focus.goal);
  const showTrain = home.sample && focus.goal==="photography" && focus.question.toLowerCase().includes("train");
  const badge = currentTip?.question === focus.question ? "Your check-in" : focus.why;
  return `<section class="lead">
   <div>
    <div class="line">${tag(badge,focus.why==="Try this again"?"sun":"")}${link(goalLink(focus.goal),current.title)}</div>
    <h1 class="question">${esc(focus.question)}</h1>
    <form id="predict" data-form="predict">
     ${area("prediction","Your call","Write what you’d try, even if it’s a guess.",prefill)}
     <div class="actions">${submit("See the source →")}${button("later","Ask another day","text")}</div>
    </form>
   </div>
   <aside>${showTrain ? contactPrint() : `<div class="slip blue flow">${label("From your library")}
     <h2>${esc(focus.title)}</h2><p>${esc(current.purpose)}</p><hr><p>You’ll see the original passage after you make a prediction.</p></div>`}
     ${hint(home.sample?"This is a practice library. Try a wrong answer and see when it comes back.":"Your prediction stays here until you decide to save it.")}</aside>
   </section>`;
}
function citation(ref) {
  return `<div class="path">${link(sourceLink(ref),ref.path+" · line "+ref.line)}</div>`;
}
function nextExample() {
  const number = lesson.step.attempts+1;
  if (home.sample && focus.goal==="photography" && focus.step===1) {
    const examples = [
      "A skateboarder passes a fence. How would you show the speed and keep the logo sharp?",
      "You want to see every drop from a sprinkler. What would you change?",
      "You’re photographing a river. How could you make the water look smooth?",
      "At a night race you want the runner sharp and the crowd blurred. What should move?"
    ];
    if (examples[number-2]) return examples[number-2];
  }
  const prompts = [
    `Where could you use “${focus.title}” outside the situation you just tried? What would you check first?`,
    `When would the idea behind “${focus.title}” lead you astray? Give a counterexample.`,
    `A friend wants to try “${focus.title}”. What would you ask them before you give advice?`,
    `How would you test whether “${focus.title}” helped without relying on your first impression?`
  ];
  return prompts[number-1] || "";
}
async function reveal(prediction) {
  const start = pageId;
  const [result,detail] = await Promise.all([
    api("reveal",focus.goal,focus.version,{step:focus.step,prediction}),
    api("show",focus.goal)
  ]);
  if (start!==pageId) return;
  if (detail.version!==focus.version) throw new Error("This lesson changed. Reopen it.");
  lesson = {prediction,step:detail.steps[focus.step-1]};
  const s = result.source;
  paper(`<section class="split even">
    <div class="flow"><div class="line">${label("What you said")}${button("editPrediction","Edit","text")}</div>
     <h1 class="question">${esc(prediction)}</h1>
     <article class="slip yellow">${label("Original passage")}<blockquote class="quote">${esc(s.passage)}</blockquote>${citation(s)}</article>
     ${hint("The source can be wrong or incomplete. Judge your answer in context.")}
    </div>
    <form class="flow" data-form="attempt"><h2>What stuck?</h2>
     <fieldset><legend>How much help did you need?</legend><div class="options">
      ${[["again","Missed it","Tomorrow"],["help","Some help","Tomorrow"],["independent","On my own","Space it out"]].map(([id,title,note])=>
        `<label class="option"><input required type="radio" name="result" value="${id}">${title}<small>${note}</small></label>`).join("")}
     </div></fieldset>
     ${input("reflection","What changed your mind? (optional)","One detail you want to keep","",true)}
     ${area("next_question","Next time, ask me this","Try a different situation.",nextExample())}
     ${hint("Edit the suggestion so the next question tests the same idea somewhere else.")}
     <div class="actions">${submit("Save this attempt") }${button("discard","Leave unsaved","text")}</div>
    </form></section>`);
}
function status(step) {
  return ({
    gap:tag("Needs a source","sun"),unavailable:tag("Check source","rust"),new:tag("New"),
    due:tag("Due now","sun"),resting:tag("Revisit "+fmt(step.due),"green"),
    practice:tag(step.due<=home.day?"Try again":"Revisit "+fmt(step.due),"sun")
  })[step.state];
}
function track(s) {
  const ready = s.source && s.state!=="unavailable";
  return `<article class="track"><span class="num">${num(s.step)}</span><div>${status(s)}<h3>${esc(s.title)}</h3>
   <p class="hint">${esc(s.question || "Check the original before using this question again.")}</p>
   <div class="line">${ready?hint(plural(s.attempts,"attempt")+" · "+plural(s.streak,"independent day")):""}</div>
   <div class="actions">${ready?link("practice/"+param(goal.slug)+"/"+s.step,"Try this question","button"):""}
   ${ready && s.attempts ?button("history","Your attempts","text",{step:s.step}):""}
   ${button("bind",ready?"Change source":"Select a source","text",{step:s.step})}</div></div></article>`;
}
function decision(d) {
  if (d.unavailable) return `<article>${tag("Source unavailable","rust")}<p>Review the saved passage before using this decision.</p></article>`;
  return `<article class="flow"><div class="line">${label(fmt(d.day))}${tag(d.outcome?d.outcome.verdict:"Awaiting outcome",d.outcome?"green":"sun")}</div>
    <h3>${esc(d.after)}</h3>${items([["Earlier plan",d.before],["Objection",d.objection],["Test",d.test],["Observed",d.outcome?.observed]])}
    ${citation(d.source)}${d.evidence ? `<div><small>Perspective used</small>${citation(d.evidence)}</div>`:""}
    ${d.method ? `<details><summary>Method · ${esc(d.method.title)}</summary>
    ${items([["When to use it",d.method.when],["Steps",d.method.steps],["Exception",d.method.exception],["Example",d.after]])}</details>` :
    button(d.outcome?"method":"outcome",d.outcome?"Keep as a method":"What happened?","",{id:d.decision})}</article>`;
}
function goalPage() {
  return `${link("goals","← All goals","back")}
   ${page(goal.paused?"Paused":goal.snoozed_until>home.day?"Back "+fmt(goal.snoozed_until):"Learning goal",goal.title,goal.purpose,
     button(goal.paused || goal.snoozed_until>home.day?"resume":"pause",goal.paused || goal.snoozed_until>home.day?"Resume goal":"Pause goal"))}
   <div class="split"><section class="section first">${section("Questions",button("addLesson","Add a question","solid"))}
    <div class="ledger">${goal.steps.map(track).join("")}</div>
    <div class="section">${section("Decisions",goal.steps.some(s=>s.source&&s.state!=="unavailable")?
     button("decide","Use it in a decision","solid"):"")}
    <div class="ledger">${[...goal.decisions].reverse().map(decision).join("")}</div>
    ${!goal.decisions.length?hint("What would you do differently? Make a call, then come back and record the result."):""}</div></section>
    <aside class="slip blue flow">${label("Personal faculty")}<h2>Who would question it?</h2>
     <p>${goal.faculty.length ? esc(goal.faculty.map(pathTitle).join(" · ")):"Choose a person whose work you’ve saved, or put three perspectives around the same table."}</p>
     <div class="actions">${goal.faculty.length?button("consult",goal.faculty.length>=3?"Open Boardroom":"Consult faculty","solid"):""}
     ${button("faculty",goal.faculty.length?"Change faculty":"Choose faculty","text")}</div>
     ${hint("Only dated or explicitly undated firsthand passages. No invented replies.")}</aside></div>`;
}

function libraryPage() {
  const counts = catalog.sources.reduce((map,s)=>({...map, [s.kind]:(map[s.kind]||0)+1}),{});
  const types = [["","All"],["original","Originals"],["note","Notes"],["dossier","Dossiers"]];
  return `${page("Library",plural(catalog.sources.length,"source"),"Pick a passage and make a question out of it.")}
   <div class="tabs" role="group" aria-label="Filter sources">
    ${types.filter(([v])=>!v||counts[v]).map(([v,t])=>button("filter",t,"",{kind:v}).replace("<button",`<button aria-pressed="${!v}"`)).join("")}
    <select name="linked" class="goalFilter" aria-label="Show sources linked to a goal">
     <option value="">All goals</option><option value=".">Unlinked</option>
     ${home.goals.map(g=>`<option value="${esc(g.slug)}">${esc(g.title)}</option>`).join("")}</select>
    <input class="search" type="search" name="find" aria-label="Find by name or path" placeholder="Find by name or path"></div>
   <p id="empty" role="status" ${catalog.sources.length?"hidden":""}>${catalog.sources.length?"No matching sources.":"Save a passage to start your library."}</p>
   <div class="sources">${catalog.sources.map((s,i)=>`<a class="source" data-goals="${esc(s.goals.join(" "))}" data-kind="${esc(s.kind)}" href="#read/${param(s.path)}">
    <div class="book"><span class="num">${num(i+1)} &nbsp; / &nbsp; ${esc(s.kind)}</span>
    <b>${esc(pathTitle(s.path))}</b>
    <span class="edge"><span>${s.goals.length?esc(plural(s.goals.length,"goal")):esc(s.path.match(/\d{4}-\d{2}-\d{2}/)?.[0]||"Read")}</span><span aria-hidden="true">↗</span></span></div>
    <span class="path">${esc(s.path)}</span></a>`).join("")}</div>
   ${catalog.studies.length ? `<section class="section">${section("Saved lessons")}
     ${catalog.studies.map(s=>`<article class="between"><h3>${esc(s.title)}</h3>${button("fromStudy","Continue as a goal","",{study:s.name})}</article>`).join("")}</section>`:""}
   ${catalog.topics.length?`<section class="section">${section("Questions you follow")}
    <div class="line">${catalog.topics.map(t=>tag(t)).join("")}</div>
    <p class="desc">Ask Magpie to revisit a topic by name to check for new evidence.</p></section>`:""}
   ${catalog.skipped.length?hint(plural(catalog.skipped.length,"item")+" unavailable. Check original files."):""}`;
}
function filterLibrary() {
  const type = $('.tabs [aria-pressed="true"]').dataset.kind;
  const query = $(".search").value.toLowerCase().trim();
  const match = $(".goalFilter").value;
  for (const item of $$(".source")) {
    const unlinked = match==="." ? item.dataset.goals!=="" : !!match && !item.dataset.goals.split(" ").includes(match);
    item.hidden = unlinked || !!(type && item.dataset.kind!==type) || !item.textContent.toLowerCase().includes(query);
  }
  $("#empty").hidden = !!$(".source:not([hidden])");
}
function reading(index) {
  return `${link("library","← Library","back")}${page("Source file",pathTitle(doc.path),doc.path)}
    <div class="split"><div><div class="ledger doc">
     ${doc.lines.map(l=>`<article class="passage ${index===l.line?"chosen":""}"><span class="num">${l.line}</span><div><p>${esc(l.passage)}</p><div class="actions">${button("useLine","Use this line","text",{line:l.line})}</div></div></article>`).join("")||hint("No readable lines in this file.")}</div></div>
    <aside class="slip blue flow sticky"><h2>Where does it fit?</h2>
    <p>Choose a line to connect it to a goal, or start a new one.</p>
    ${button("connections","See related goals","")}<div id="connections" class="flow dense"></div>
    ${hint("Text from saved sources is evidence to check. It can contain mistakes.")}</aside></div>`;
}
function roundtablesPage({roundtables}) {
  return page("Saved questions","Roundtables","Compare what people said and open the passages behind each finding.") +
    (roundtables.length ? `<div class="ledger">${roundtables.map((r,i)=>`
      <a class="spine" href="#roundtable/${param(r.slug)}">
       <span class="num">${num(i+1)}</span><div><h2 class="big">${esc(r.question)}</h2>
       ${hint(r.names.join(" · "))}<div class="line tight">${r.has_brief?tag("Brief saved"):tag("Research","sun")}
       ${tag("Updated "+fmt(r.updated.slice(0,10)),"blank")}</div></div>
       <span class="arrow" aria-hidden="true">↗</span></a>`).join("")}</div>` :
      `<section class="slip blue flow"><h2>Who would you like to learn from?</h2>
       <p>Ask Magpie for a roundtable in conversation. Bring a question and a few names or links. Saved roundtables will appear here.</p></section>`);
}
function roundtablePoint(p) {
  const source = [p.kind==="own"?"Own work":"Interview",p.date?"Published "+p.date:"Publication date unknown",
    p.captured && "Saved "+p.captured,p.timestamp,p.captions && "Captions · "+p.captions];
  return `<article class="flow dense"><h3>${esc(p.person)}</h3><p>${esc(p.claim)}</p>
    <p>${link(sourceLink(p.source),p.title+" · line "+p.source.line)}</p>
    ${hint(source.filter(Boolean).join(" · "))}${hint(p.basis)}
    ${p.captions && p.captions!=="manual"?hint("Check the recording before relying on the exact words."):
      `<details><summary>Saved passage</summary><blockquote class="quote">${esc(p.source.passage)}</blockquote></details>`}</article>`;
}
function roundtableTopics({points,comparisons}) {
  return [...new Set(points.map(p=>p.topic))].map(topic=>{
    const group = points.filter(p=>p.topic===topic);
    return `<section class="flow"><h2>${esc(topic)}</h2>
      ${comparisons.filter(c=>c.topic===topic).map(c=>`<div class="finding flow dense">
       ${label("Magpie’s comparison")}<p>${esc(c.finding)}</p><div class="line">
       ${group.filter(p=>c.people.includes(p.person)).map(p=>
         link(sourceLink(p.source),p.person+" · line "+p.source.line)).join("")}</div></div>`).join("")}
      <div class="ledger">${group.map(roundtablePoint).join("")}</div></section>`;
  }).join("");
}
function researchProgress({names,items,queries,recent=[]}) {
  const statuses = {pending:"Waiting",started:"Started",captured:"Saved",failed:"Capture failed"};
  return `<section class="flow"><h2>Research</h2>
    <div class="ledger">${names.map(name=>{
      const sources = items.filter(i=>i.person===name);
      const searches = queries.filter(q=>q.person===name);
      return `<article class="flow dense"><strong>${esc(name)}</strong>
        ${searches.map(q=>hint(q.status==="issued"?"Search requested":"Search pending")).join("")}
        ${sources.map(i=>`<p>${tag(i.reused?"Reused":statuses[i.status],i.status==="failed"?"rust":"blank")}
          ${esc(i.title || i.reader)}</p>${i.reason?hint(i.reason):""}`).join("")}
        ${!sources.length?hint("No new sources selected."):""}</article>`;
    }).join("")}</div>
    ${recent.length?`<div class="flow dense">${label("Recent leads")}
      ${recent.map(r=>hint(r.status==="complete"?plural(r.leads.length,"candidate link"):
        r.status==="started"?"Search started":"Search unavailable")).join("")}
      ${hint("Only reviewed passages count toward coverage.")}</div>`:""}
    ${hint("To add a link or continue the research, return to your conversation with Magpie.")}</section>`;
}
function roundtablePage(session) {
  const {names,question,brief:b} = session;
  const modes = {gaps:"Open question",study:"One-person study",comparison:"Two-person comparison",
    roundtable:"Roundtable",separate:"Separate findings"};
  const stale = b?.needs_review.length;
  return `<div class="roundtable">${link("roundtables","← All roundtables","back")}
    <header class="page">${label(b?modes[b.mode]:"Research so far")}<h1 class="question">${esc(question)}</h1>
     <div class="line">${b?tag(b.covered+" of "+names.length+" covered",b.partial?"":"green"):""}
      ${b?.partial?tag("Partial","sun"):""}<p>${esc(names.join(" · "))}</p></div></header>
    <div class="split"><div class="flow">
     ${stale?`<section class="slip yellow flow"><h2>Sources need review</h2>
      <p>A passage changed or went missing. Magpie has set the conclusions aside until you check the sources again.</p>
      ${b.needs_review.map(p=>hint(p.person+" · "+p.path+" · line "+p.line)).join("")}</section>`:""}
     ${b?.takeaway?`<section class="slip blue flow">${label("Magpie’s takeaway")}
       <p class="quote">${esc(b.takeaway)}</p><p><strong>Try this.</strong> ${esc(b.experiment)}</p></section>`:""}
     ${b?.partial?`<section class="flow"><h2>What’s missing</h2>
       ${items(Object.entries(b.gaps))}${hint("A gap tells us nothing about someone’s view. You can offer another link in conversation.")}</section>`:""}
     ${b?.mode==="separate" && !stale?hint("There’s no shared point to compare yet. Read each finding on its own."):""}
     ${b?roundtableTopics(b):`<section class="slip blue flow"><h2>No brief yet</h2>
       <p>Magpie needs to check who’s speaking and how each passage relates to your question before drawing conclusions.</p></section>`}
    </div><aside>${researchProgress(session)}</aside></div></div>`;
}
function explorePage(report) {
  const prefs = home.preferences;
  const evidence = e => `<p class="path">${link(sourceLink(e),e.path+" · "+e.line)} ${e.why?esc(e.why):""} ${e.changed?tag("File changed","sun"):""}</p>`;
  return `${page("Explore","What keeps coming up?",report.selected?
    "These are clues from the "+plural(report.selected,"file")+" you chose. You decide what to learn.":
    "Select a few things you saved. Look for a shared subject or follow a phrase as your notes grow.",
    button("scope",report.selected?"Edit selection":"Choose sources","solid"))}
    <div class="split"><section class="section first">${section("Shared interests")}
    <div class="ledger">${report.interests.map(i=>`<article class="flow dense"><h3>${esc(i.subject)}</h3>${i.evidence.map(evidence).join("")}
      <div class="actions">${button("interest","See the passages","",{subject:i.subject,source:i.evidence[0].path,line:i.evidence[0].line})}
       ${button("mute","Hide this subject","text",{subject:i.subject})}</div></article>`).join("")}</div>
    ${!report.interests.length?hint("No shared subject yet. It takes at least two different saves."):""}
    ${report.skipped.length ? hint("Couldn’t check "+report.skipped.join(", ")):""}
    </section><aside class="slip blue flow">${label("On your watchlist")}<h2>New since last time?</h2>
     <p>${prefs.watch.length?esc(prefs.watch.join(" · ")):"Choose a phrase to follow in the selected files."}</p>
     ${report.leads.map(l=>`<div><h4>${esc(l.subject)}</h4>${evidence(l)}</div>`).join("")}
     ${!report.leads.length && prefs.watch.length?hint("No matching lines in this selection."):""}
     <div class="actions">${button("refresh","Check again","solid") }${button("scope","Edit phrases","text")}</div>
     ${hint("Only selected files are read. Saving a fresh selection sets the comparison date again.")}
     </aside></div>
    <section class="section">${section("How these ideas came up")}
    <p>Shared tags come first. For untagged files, Magpie looks for words in headings or across several lines. Identical copies and different files from the same capture count once per idea. A repeated word is a reason to look closer.</p>
    ${prefs.muted.length?`<div class="actions">${prefs.muted.map(s=>button("unmute","Show “"+s+"” again","",{subject:s})).join("")}</div>`:""}</section>`;
}
function checkinsPage() {
  const enabled = home.preferences.visits;
  const days = Array.from({length:8},(_,n)=>{
    const d = new Date(home.day+"T12:00:00");
    d.setDate(d.getDate()+n);
    return [n, n===0?"Today":n===1?"Tomorrow":d.toLocaleDateString("en-US",{weekday:"short",month:"short",day:"numeric"})];
  });
  return `${page("Check-ins",enabled?"One question at a time.":"A good time to ask?",
    enabled?"A local visit can bring back one relevant question. You control anything you take to another assistant.":
     "If you turn this on, Magpie can ask one question when you open Today or your local assistant checks in.",
    button("visits",enabled?"Turn off check-ins":"Turn on check-ins",enabled?"":"solid"))}
    <div class="split even"><div class="flow">
     ${enabled?`<form class="slip flow" data-form="prepare">
      <h2>Choose a question</h2>
      ${select("host","Where will you use it?",[["duet","Claude Duet"],["grok-bot","Grok Bot"],["local","Here on this computer"]])}
      ${select("goal","Goal",[["...","Any active goal"],...home.goals.filter(g=>!g.paused).map(g=>[g.slug,g.title])])}
      ${select("in_days","When?",days)}
      ${input("context","What’s coming up? (optional)","Try a subject like checkout","",true)}
      ${submit("Preview only →")}
      <p class="hint">Context helps find a matching goal. It stays out of the saved record and message.</p></form>`:
     `<div class="slip blue flow">${label("Currently off")}<h2>Your notes stay here.</h2>
      <p>A check-in doesn’t connect an account. You can decide later whether to take a single, dated question into a private conversation with Duet or Grok Bot.</p></div>`}
      <div class="flow" id="prepared" aria-live="polite"></div>
     </div>
     <aside class="flow"><h2>Room to think</h2>
      <p>Up to one check-in per day across assistants. An ignored question waits a week. If you need a break, pause a goal or turn check-ins off.</p>
      <p>Nothing runs in the background. Copying a question to another service puts that text under its policies. You can’t recall a copy you’ve already shared.</p>
      ${enabled?`<hr><form data-form="reply"><h3>Bring an answer back</h3>
       ${area("json","Paste your assistant’s reply","The JSON with id and prediction.")}
       ${hint("You’ll see a preview before anything is saved.")}${submit("Review the reply","")}</form>`:""}
     </aside></div>`;
}
function prepared(result,issued) {
  const out = $("#prepared");
  if (!out) return;
  if (!result.brief) {
    out.innerHTML = `<div class="slip yellow flow"><h3>Nothing to ask that day.</h3>
     <p>A question may already be reserved, resting, paused or unrelated to this context. Try another day or revisit a goal yourself.</p>${link("goals","Open my goals")}</div>`;
  } else {
    out.innerHTML = `<article class="slip yellow flow">${label(issued?"Reserved · "+result.brief.on:"Private preview · "+result.brief.on)}
     <h3>${esc(result.brief.question)}</h3>
     <label>Exact message<textarea aria-label="Exact message" class="copyarea" readonly>${esc(result.message)}</textarea></label>
     ${issued ? `<p>Nothing sent. Use only the private conversation you intended.</p><div class="actions">
       ${button("copy","Copy message","solid") }${button("download","Save question file","text")}</div>` :
       `<p>Check for private details in the question itself. Reserving this day keeps other assistants from asking again.</p>${button("issue","Reserve this question","solid")}`}
     </article>`;
  }
  out.scrollIntoView({block:"center"});
}
