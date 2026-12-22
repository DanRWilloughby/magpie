"use strict";

const formBox = (name,body,action) => `<form data-form="${name}">${body}<div class="actions">
  ${submit(action)}${button("close","Cancel","text")}</div></form>`;
const splitTerms = s => [...new Set(s.split(/[,\n]/).map(v=>v.trim()).filter(Boolean))];
const slugify = text => text.normalize("NFKD").toLowerCase().replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g,"-")
  .slice(0,52).replace(/^-+|-+$/g,"") || "idea";
function freshName(text,used) {
  const base = slugify(text);
  let slug = base;
  for (let i=2;used.includes(slug);i++) slug = base+"-"+i;
  return slug;
}
function goalName(title) {return freshName(title,home.goals.map(g=>g.slug))}
const sourceList = c => c.sources.map(s=>[s.path,shelfName(s.path)]);
const showPassage = ref => `<div class="slip yellow"><span class="path">${esc(ref.path)} · ${ref.line}</span>
    <p class="quote">${esc(ref.passage)}</p></div>`;
function suggestedPassages(view) {
  const choices = view.choices.map((c,i)=>`<article class="flow dense">${showPassage(c)}
    ${button("acceptInterest","Learn from this line","solid",{i})}</article>`).join("<hr>");
  openEditor("Learn about "+view.subject,`<div class="flow">${choices||hint("This subject appears in tags or headings only. Choose a line in the library when you have evidence.")}
    ${button("bareInterest","Start with an open question","text")}</div>`,{view});
};
function createGoal({ref=null,study="",subject=""}={}) {
  const body = `${input("title","What do you want to learn?","Photograph motion",subject)}
    ${input("purpose","What will that help you do?","Make a moving subject look fast.")}
    ${ref ? showPassage(ref):""}
    ${study ? hint("Start with the next question in “"+study+"”. Your earlier attempts stay in their own history.") :
      `${input("topic","First topic","Shutter speed",subject)}
      ${area("question","First question","What happens if you leave the shutter open longer?",subject?"Where could you use what you’ve learned about "+subject+"?":"")}
      ${!ref?hint("You’ll see a gap until you attach a source. You can choose one right after this."):""}`}`;
  const extras = !ref && !study ? `<hr><p class="hint">Already have material?</p><div class="actions">
    ${button("draft","Draft a course from topics") }${link("library","Start with a passage")}</div>`:"";
  openEditor("Create a goal",formBox("create",body,"Save goal")+extras,{ref,study});
}
async function draftPlan() {
  const previous = new FormData($("form",modal));
  const c = await api("catalog");
  const body = `${input("title","Your goal","Photograph motion",previous.get("title"))}
   ${input("purpose","What do you want to do?","Photograph the school race",previous.get("purpose"))}
   ${area("topics","Topics, one per line","shutter\ntrain\naperture",previous.get("topic"))}
   ${checkboxes("sources","Check these files for possible matches",sourceList(c))}
   ${hint("A matching phrase gives you a line to check. You decide if it belongs. Unmatched topics stay open.")}`;
  openEditor("Draft a short course",formBox("draft",body,"Review proposed questions"));
}
function reviewDraft(draft) {
  const body = `<h3>${esc(draft.title)}</h3><p>${esc(draft.purpose)}</p>${draft.steps.map((s,i)=>`
    <hr><h4>${num(i+1)} · ${esc(s.title)}</h4>
    ${s.source?showPassage(s.source)+`<label class="check"><input type="checkbox" name="keep${i}" value="yes">Use this line. I checked it.</label>`:
      hint("No line found. Keep this open until you have evidence.")}
    ${area("q"+i,"Question","",s.question)}`).join("")}`;
  openEditor("Check the matches",formBox("course",body,"Save this course"),{draft});
}
async function chooseSource(state) {
  const c = await api("catalog");
  if (!c.sources.length) {
    openEditor("Find a passage",`<p>There aren’t any sources yet. Save an excerpt first.</p><div class="actions">${button("capture","Save a passage","solid")}</div>`,state);
    return;
  }
  const body = `${select("path","Source file",sourceList(c))}
    ${hint("Next, choose the line that supports your question.")}`;
  openEditor("Choose a source",formBox("choose",body,"Show passages"),state);
}
function lineOptions(file) {
  return `<fieldset><legend>${esc(file.path)}</legend><div class="listbox">
   ${file.lines.map(row=>`<label class="check"><input name="line" required type="radio" value="${row.line}"><span>${row.line} · ${esc(row.passage)}</span></label>`).join("") || hint("No readable lines.")}</div></fieldset>`;
}
function bind(ref,g,number) {
  const step = g.steps[number-1];
  const body = `${showPassage(ref)}
    ${area("question","Question to ask","",step.question||"")}
    ${step.source?hint("A new source starts a fresh review interval. The earlier record stays on disk."):""}`;
  openEditor("Link this passage",formBox("bind",body,"Link passage"),{g,number,ref});
}
function addLesson(g,ref=null) {
  const body = `${input("title","Topic","What’s the idea?")}
    ${area("question","What should Magpie ask?","Use a real situation.")}
    ${ref? showPassage(ref) :hint("You can add a source to this question in a moment.")}`;
  openEditor("Add a question",formBox("lesson",body,"Add to goal"),{g,ref});
}
function useLine(ref) {
  if (!home.goals.length) return createGoal({ref});
  const body = `${showPassage(ref)}
    ${select("goal","Where does it belong?",[["new-goal...","Start a new goal"],...home.goals.map(g=>[g.slug,g.title])])}`;
  openEditor("Use this passage",formBox("useLine",body,"Continue"),{ref});
}
function savedExcerpt(receipt) {
  const ref = receipt.source;
  const body = `<div class="flow"><p>${esc(receipt.warning || "Your excerpt is in the library. Select a line to use in a goal.")}</p>
    ${link(sourceLink(ref),"Choose a line","button solid")}</div>`;
  openEditor("Passage saved",body);
}

function decideForm(g,challenge=null) {
  const viable = g.steps.filter(s=>s.source && s.state!=="unavailable");
  if (!viable.length) throw new Error("Link a source to a question before recording a decision.");
  const body = `${select("step","What helped you?",viable.map(s=>[s.step,s.title]))}
    ${input("before","What were you going to do?","The earlier plan",challenge?.question || "")}
    ${area("after","What did you decide?","Include what changed or stayed the same.")}
    ${challenge?showPassage(challenge.item):""}
    ${input("objection","What could make this wrong?"+(challenge?"":" (optional)"),"The strongest objection","",!challenge)}
    ${input("test","How will you know?","One thing you can check afterward")}
    ${hint("This records a decision. Come back when you have seen the result.")}`;
  openEditor("Use it in a decision",formBox("decide",body,"Record the decision"),{g,challenge});
}
function outcomeForm(g,decision,prediction="") {
  const saved = g.decisions.find(d=>d.decision===decision);
  if (!saved || saved.unavailable) throw new Error("Check the original decision before continuing.");
  const body = `${items([["You decided",saved.after],["You planned to check",saved.test]])}
    ${area("observed","What actually happened?","Only what you observed.",prediction)}
    ${select("verdict","Did it help?",[["unclear","Still unclear"],["helped","It helped"],["unchanged","No change"],["hurt","It hurt"]])}`;
  openEditor("What happened?",formBox("outcome",body,"Save outcome"),{g,decision});
}
function methodForm(decision) {
  const d = goal.decisions.find(d=>d.decision===decision);
  const body = `<p>Keep a private method with the original decision as a worked example.</p>
    ${items([["Example",d.after],["Observation",d.outcome.observed]])}
    ${input("title","Name this method") }${input("when","When would you use it?")}
    ${area("steps","What would you do?", "",d.after)}${input("exception","When would you skip it?")}
    ${hint("This stays in your learning history. It won’t install or run a skill.")}`;
  openEditor("Keep a method",formBox("method",body,"Keep method"),{decision,g:goal});
}
async function facultyForm() {
  const c = await api("catalog");
  if (!c.people.length) {
    openEditor("A personal faculty",`<div class="flow"><p>With the Magpie skill, ask to collect a passage by a person you want to learn from. Choose firsthand work with a date or mark it undated. Then return to this goal.</p></div>`);
    return;
  }
  const body = `${checkboxes("people","Choose from saved people",c.people.map(x=>[x.slug,x.name]),goal.faculty)}
    ${hint("Choose one mentor or at least three people for Boardroom. Uncheck everyone to clear the group.")}`;
  openEditor("Choose your faculty",formBox("faculty",body,"Save faculty"),{g:goal});
}
function panel(view) {
  const html = `<div class="flow"><h3>${esc(view.question)}</h3>
    <p>Compare the original statements. Which one makes you reconsider? These people haven’t seen your question.</p>
    ${view.seats.map(seat=>`<hr><div class="line"><h3>${esc(seat.name || seat.slug)}</h3>
    ${seat.status==="abstain"?tag("No usable evidence","blank"):""}
    ${seat.new.length?tag("New material","sun"):""}</div>
    ${seat.firsthand.map(item=>`<article class="flow dense">
      ${label((item.date || "Undated")+" · "+item.kind+(seat.new.includes(item.id)?" · new":""))}
      <p>${esc(item.passage)}</p>${citation(item)}
      ${button("challenge","Challenge my decision","text",{evidence:item.id})}</article>`).join("")}
    ${seat.commentary_excluded+seat.ambiguous.length+seat.unavailable.length ?
      hint(seat.commentary_excluded+" secondhand · "+seat.ambiguous.length+" ambiguous · "+seat.unavailable.length+" unavailable"):""}`).join("")}
    <hr><p>What would settle the disagreement? Pick an observation that could prove you wrong.</p></div>`;
  openEditor(view.seats.length>=3?"Boardroom":"Personal faculty",html,{view,g:goal});
}
async function scopeForm() {
  const c = await api("catalog");
  const prefs = home.preferences;
  const body = `${checkboxes("sources","Look only in these saves",sourceList(c),prefs.sources)}
    ${area("watch","Phrases to watch (optional)","One per line",prefs.watch.join("\n"),true)}
    ${hint("Saving updates the comparison date for these files. No external search runs.")}`;
  openEditor("Select material",formBox("scope",body,"Save selection"));
}
function later() {
  const body = `${select("days","Bring this goal back in",[[1,"One day"],[3,"Three days"],[7,"One week"],[30,"Thirty days"]])}
    ${hint("Snoozing leaves any unsaved guess out of your history.")}`;
  openEditor("Ask another day",formBox("later",body,"Snooze goal"));
}
async function goalChange(g,action,body,msg) {
  await api(action,g.slug,g.version,body);
  currentTip=null;
  return go(goalLink(g.slug),msg);
}
async function preferences(change,path,message) {
  const response = await api("settings","",home.preferences.version,change);
  home.preferences.version = response.version;
  currentTip = null;
  return go(path,message);
}
function askHelp() {
  openEditor("Your learning desk",`<div class="flow">
    ${home.sample?`<p><strong>Practice library.</strong> The examples and earlier attempts are fictional. Closing the desk process discards all changes. Open a separate desk with your chosen library for real work.</p>` :
       `<p>You’re using your own library. Changes are stored as numbered Markdown files. This desk does not transmit your work.</p>`}
    <h3>Try it first</h3><p>Start with a question. Commit to an answer before reading the passage. Be honest about how much help you needed. Choose a different situation for next time.</p>
    <h3>Revisit it</h3><p>A miss or a hint brings the question back tomorrow. Independent answers on due dates move it out by 1, 3, 7, 14, 30 and then 60 days. Extra practice won’t move the due date forward.</p>
    <h3>Take it into a decision</h3><p>Record what you chose and how you’ll check the result. Come back to the goal to add what actually happened. A practice answer is always separate.</p>
    <h3>Compare perspectives</h3><p>Give Magpie a question and a few names or links in conversation. Open ${link("roundtables","Roundtables")} here to read the saved brief and check the original passages.</p>
    <h3>Let it come to you</h3><p>Check-ins start off. When enabled, opening Today or visiting from your local agent can surface one question. You can reserve one dated question to take elsewhere.</p>
    ${link("checkins","Check-in settings","button")}</div>`);
}

async function handleAction(element) {
  const d = element.dataset;
  const state = editorState;
  switch (d.action) {
    case "close":return closeEditor();
    case "capture":
      return openEditor("Save a passage",formBox("capture",
        input("title","Source name","A photography field guide")+
        input("origin","Where did it come from?","Author, page, time or link")+
        area("text","Original words","Paste only material you can save.")+
        hint("Saved as a local excerpt of an outside source. Links aren’t opened."),"Save to library"));
    case "create":return createGoal();
    case "fromStudy":return createGoal({study:d.study});
    case "draft":return draftPlan();
    case "addLesson":return addLesson(goal);
    case "history":{
      const record = await api("review",goal.slug,goal.version,{step:Number(d.step)});
      return openEditor("Your attempts",`<div class="flow">
        ${record.attempts.slice().reverse().map(r=>`<article class="flow dense">
          ${tag(fmt(r.day)+" · "+({again:"Missed it",independent:"On my own",help:"Some help"})[r.result])}
          <h3>${esc(r.question)}</h3>${items([["Prediction",r.prediction],["Reflection",r.reflection]])}</article><hr>`).join("")}
        ${showPassage(record.source)}</div>`);
    }
    case "editPrediction":return paper(practice(lesson.prediction));
    case "discard":return go(goalLink(focus.goal),"Left unsaved.");
    case "later":return later();
    case "pause":
    case "resume":return goalChange(goal,d.action,{},d.action==="pause"?"Goal paused.":"Goal resumed.");
    case "bind":return chooseSource({g:goal,number:Number(d.step)});
    case "decide":return decideForm(goal);
    case "outcome":return outcomeForm(goal,Number(d.id));
    case "method":return methodForm(Number(d.id));
    case "faculty":return facultyForm();
    case "consult":return openEditor("A question for the table",formBox("consult",
      area("question","What are you considering?","A real decision you’re working on.",goal.purpose)+
      hint("See each person’s saved work in publication order, with new material marked."),"Compare perspectives"));
    case "challenge":{
      const item = state.view.seats.flatMap(s=>s.firsthand).find(x=>x.id===d.evidence);
      return decideForm(state.g,{question:state.view.question,item});
    }
    case "connections":{
      const related = [];
      for (const summary of home.goals) {
        const g = await api("show",summary.slug);
        if (g.steps.some(s=>s.source?.path===doc.path) ||
            g.decisions.some(s=>s.evidence?.path===doc.path || s.source?.path===doc.path)) related.push(g);
      }
      if ($("#connections")) $("#connections").innerHTML = related.map(g=>`<p>${link(goalLink(g.slug),g.title)}</p>`).join("") ||
        hint("No goals linked yet.");
      return;
    }
    case "useLine":return useLine({path:doc.path,...doc.lines.find(l=>l.line===Number(d.line))});
    case "scope":return scopeForm();
    case "filter":
      for (const el of $$(".tabs button")) el.setAttribute("aria-pressed",String(el===element));
      return filterLibrary();
    case "mute":
    case "unmute":{
      const muted = home.preferences.muted.filter(s=>s!==d.subject);
      if (d.action==="mute") muted.push(d.subject);
      return preferences({muted},"explore",d.action==="mute"?"Subject hidden. You can bring it back below.":"Subject restored.");
    }
    case "interest":return suggestedPassages(await api("interested","",null,{subject:d.subject}));
    case "dismissTip":currentTip=null;return go("today");
    case "acceptInterest":return createGoal({subject:state.view.subject,ref:state.view.choices[Number(d.i)]});
    case "bareInterest":return createGoal({subject:state.view.subject});
    case "refresh":return go("explore","Checked your selected files again.");
    case "visits":return preferences({visits:!home.preferences.visits},"checkins",
      home.preferences.visits?"Off. Pending answers can no longer be imported.":"Check-ins are on. No other account was connected.");
    case "issue":{
      if (!brief || !brief.result.brief) throw new Error("Preview a question first.");
      const reserved = await api("issue","",brief.result.version,{...brief.data,preview:brief.result.brief});
      home.preferences.version = reserved.version;
      brief = {result:reserved,issued:true};
      return prepared(reserved,true);
    }
    case "copy":{
      const box = $(".copyarea");
      try {
        await navigator.clipboard.writeText(box.value);
        element.textContent="Copied";
      } catch {
        box.focus();box.select();
        element.textContent="Selected. Copy now.";
      }
      return;
    }
    case "download":{
      if (!brief?.issued) throw new Error("Reserve the question first.");
      const a=document.createElement("a");
      const url = URL.createObjectURL(new Blob([brief.result.message+"\n"],{type:"text/markdown"}));
      a.href=url;
      a.download="question-"+brief.result.brief.on+".md";
      a.click();
      setTimeout(()=>URL.revokeObjectURL(url),2000);
      return;
    }
    case "tip":{
      const ref = await api("reply","",null,{id:currentTip.id,prediction:"Show the decision"});
      return outcomeForm(await api("show",ref.goal),ref.decision);
    }
    case "help":return askHelp();
    default:throw new Error("This action isn’t available. Open the desk again.");
  }
}
async function handleForm(form) {
  const state = editorState;
  const fd = new FormData(form);
  const data = Object.fromEntries([...fd.entries()].map(([key,value])=>[key,value.trim()]));
  const action = form.dataset.form;
  switch (action) {
    case "capture":{
      const c = await api("catalog");
      const used = c.sources.map(s=>slugify(pathTitle(s.path)));
      const receipt = await api("excerpt",freshName(data.title,used),0,data);
      return savedExcerpt(receipt);
    }
    case "create":{
      const step = state.study?{study:state.study}:{title:data.topic,question:data.question,source:state.ref};
      const name = goalName(data.title);
      await api("goal",name,0,{title:data.title,purpose:data.purpose,steps:[step]});
      currentTip=null;
      return go(goalLink(name),"Goal saved.");
    }
    case "draft":return reviewDraft(await api("draft","",null,{...data,topics:splitTerms(data.topics),sources:fd.getAll("sources")}));
    case "course":{
      const draft=state.draft;
      const steps=draft.steps.map((step,i)=>({
        title:step.title,question:data["q"+i],source:data["keep"+i]?step.source:null
      }));
      const name=goalName(draft.title);
      await api("goal",name,0,{...draft,steps});
      return go(goalLink(name),"Course saved. Any unchecked match stays open.");
    }
    case "predict":return reveal(data.prediction);
    case "attempt":{
      const response = await api("attempt",focus.goal,focus.version,{...data,step:focus.step,prediction:lesson.prediction});
      currentTip=null;
      const current = await api("show",focus.goal);
      const when = current.steps[focus.step-1].due;
      return go(goalLink(focus.goal),response.version===current.version ? "Saved. This question comes back "+fmt(when)+"." : "Saved. Your goal also changed in another session.");
    }
    case "later":
      await api("snooze",focus.goal,focus.version,{days:Number(data.days)});
      currentTip=null;
      return go("today","You’ll see this goal again in "+plural(Number(data.days),"day")+".");
    case "choose":{
      const file=await api("passages","",null,data);
      return openEditor("Choose the evidence",formBox("line",lineOptions(file),"Check this line"),{...state,file});
    }
    case "line":{
      const line=state.file.lines.find(l=>l.line===Number(data.line));
      return bind({path:state.file.path,...line},state.g,state.number);
    }
    case "bind":return goalChange(state.g,"link",{step:state.number,source:state.ref,question:data.question},"Source linked.");
    case "useLine":{
      if (data.goal==="new-goal...") return createGoal({ref:state.ref});
      const g = await api("show",data.goal);
      const gaps = g.steps.filter(s=>s.state==="gap" || s.state==="unavailable");
      if (!gaps.length) return addLesson(g,state.ref);
      const options = [...gaps.map(s=>[s.step,s.title]),[0,"Add a new question"]];
      return openEditor("Use it in this goal",formBox("target",select("step","Choose a question",options),"Continue"),{ref:state.ref,g});
    }
    case "target":return Number(data.step)?bind(state.ref,state.g,Number(data.step)):addLesson(state.g,state.ref);
    case "lesson":return goalChange(state.g,"lesson",{...data,source:state.ref},"Question added.");
    case "consult":return panel(await api("consult",goal.slug,null,data));
    case "faculty":return goalChange(state.g,"faculty",{people:fd.getAll("people")},"Faculty updated.");
    case "decide":return goalChange(state.g,"decide",{...data,step:Number(data.step),evidence_id:state.challenge?.item.id},"Decision recorded. Come back with the outcome.");
    case "outcome":
    case "method":return goalChange(state.g,action,{...data,decision:state.decision},action==="outcome"?"Outcome saved.":"Method saved with its example.");
    case "scope":return preferences({sources:fd.getAll("sources"),watch:splitTerms(data.watch)},"explore","Your selection was updated.");
    case "prepare":{
      data.in_days = Number(data.in_days);
      if (data.goal==="...") delete data.goal;
      const result = await api("prepare","",null,data);
      brief={data,result,issued:false};
      return prepared(result,false);
    }
    case "reply":{
      let parsed;
      try {parsed=JSON.parse(data.json)} catch {throw new Error("Paste just the JSON object from your assistant.")}
      const result=await api("reply","",null,parsed);
      const g=await api("show",result.goal);
      if (g.version!==result.version) throw new Error("This goal changed. Revisit it before saving.");
      if (result.kind==="outcome") return outcomeForm(g,result.decision,result.prediction);
      focus={...result,why:"Your reply",title:g.steps[result.step-1].title};
      dirty=true;
      return paper(practice(result.prediction));
    }
  }
}
async function safe(task,button) {
  if (requestInFlight) return;
  requestInFlight = true;
  if (button) button.disabled=true;
  $(".formError").textContent="";
  say();
  try {await task()} catch(e) {failure(e)}
  finally {
    if (button) button.disabled=false;
    requestInFlight = false;
  }
}
document.addEventListener("click",event=>{
  const target = event.target.closest("button[data-action]");
  if (target) safe(()=>handleAction(target),target);
  const a = event.target.closest("a[href^='#']");
  if (!a) return;
  if (a.classList.contains("skip")) {event.preventDefault();main.focus();return}
  if (dirty && !modal.open && !window.confirm("Leave this answer without saving it?")) {
    event.preventDefault();return;
  }
  if (a.hash===location.hash) { event.preventDefault();render().catch(failure) }
});
document.addEventListener("submit",event=>{
  event.preventDefault();
  safe(()=>handleForm(event.target),event.submitter);
});
document.addEventListener("input",event=>{
  if (event.target.matches(".search,.goalFilter")) filterLibrary();
  if (event.target.closest("#predict,[data-form=attempt]")) dirty = true;
  if (event.target.closest("[data-form=prepare]") && !brief?.issued) {
    brief=null;
    $("#prepared").replaceChildren();
  }
});
window.addEventListener("beforeunload",event=>{
  if (dirty) {event.preventDefault();event.returnValue=""}
});
window.addEventListener("hashchange",()=>render().catch(failure));
render(true).catch(failure);
