"use strict";

(() => {
 const $ = sel=>document.querySelector(sel);
 const film=$("#film"), stage=$("#scene"), canvas=$("#world"), page=$("#story"), dialog=$("dialog");
 const context = canvas.getContext("2d",{alpha:false});
 const reduce = matchMedia("(prefers-reduced-motion: reduce)");
 const compact = matchMedia("(max-width:850px), (max-aspect-ratio:1/1)");
 const motion=$('[data-do="motion"]');
 const titleKey=new URLSearchParams(location.search).get("name");
 const title=["magpie","stuck","later","tomorrow"].includes(titleKey)?titleKey:"tomorrow";
 const names = {magpie:["Magpie."],stuck:["What","Stuck?"],later:["A week","later."],tomorrow:["Ask me","tomorrow."]};
 const brand=names[title].join(" ");
 const arrow='<svg width="24" height="22" viewBox="0 0 24 22" aria-hidden="true"><path d="M2 11h19m-8-8 8 8-8 8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/></svg>';
 const primary=(action,text)=>`<button type="button" class="primary" data-do="${action}">${text}${arrow}</button>`;
 const quiet=(action,text)=>`<button type="button" class="quiet" data-do="${action}">${text}</button>`;
 const pressed={fast:"1/2000 s",slow:"1/30 s",pan:"1/30 s"};
 const setting=(kind,key)=>pressed[key]+" · "+(key==="pan"?"Pan":kind==="bird"?"Wing study":"Still camera");
 const urlGrain="url("+World.texture.toDataURL()+")";
 $("#grain").style.backgroundImage=urlGrain;
 document.documentElement.style.setProperty("--fibre",urlGrain);
 document.title=brand+" · Dan Built This";
 let current="", mode="cover", scene, elapsed=0, tick=0, last=0, resize=0;
 let paused=reduce.matches, keyboard=false;
 let first="fast", second="pan";
 const stills=new Map();
 const eases={out:"cubic-bezier(.23,1,.32,1)",across:"cubic-bezier(.77,0,.175,1)"};
 const timings=new Set();
 function animate(node,frames,ms,curve=eases.out) {
   if (!node || paused || keyboard || !node.animate) return;
   const anim=node.animate(frames,{duration:ms,easing:curve});
   timings.add(anim);
   anim.onfinish=anim.oncancel=()=>timings.delete(anim);
   return anim;
 }
 function interrupted(){
   for(const anim of timings)anim.cancel();
   timings.clear();$(".turn")?.remove();
 }
 function paint() {
   if(!scene || stage.hidden)return;
   scene.paint(context,elapsed);
 }
 function drawing() {
   if(!["cover","train","bird"].includes(mode))return;
   const w=stage.clientWidth,h=stage.clientHeight;
   if(w<1||h<1)return;
   const density=Math.max(.9,Math.min(devicePixelRatio||1,2,2240/w,1950/h));
   const clear=mode==="cover" ? Math.ceil($(".intro").getBoundingClientRect().bottom-stage.getBoundingClientRect().top+12) : 0;
   const signature=[mode,w,h,density,compact.matches,clear].join("-");
   if(scene?.signature===signature)return;
   canvas.width=Math.round(w*density);
   canvas.height=Math.round(h*density);
   context.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
   scene=new World.Scene(w,h,mode,compact.matches,clear);
   scene.signature=signature;
   paint();
 }
 function loop(now){
   tick=0;
   if(document.hidden || dialog.open || paused || !scene)return;
   if(!last||now-last>=1000/60-1) {
     elapsed+=last?Math.min((now-last)/1000,.05):0;
     last=now;
     paint();
   }
   tick=requestAnimationFrame(loop);
 }
 function play(){
   cancelAnimationFrame(tick);
   tick=0;last=0;
   if(!paused && scene && !document.hidden && !dialog.open)tick=requestAnimationFrame(loop);
 }
 function applyMotion(){
   document.body.classList.toggle("still",paused);
   motion.setAttribute("aria-label",paused?"Play motion":"Pause motion");
   motion.title=motion.getAttribute("aria-label");
   $(".motion path").setAttribute("d",paused?"M5 2 16 9 5 16Z":"M4 3h3v12H4zM11 3h3v12h-3z");
   if(paused)interrupted();
   play();
 }
 function cover() {
   return `<section class="cover">
    <div class="headline" data-title="${title}">
     <div class="rollhead"><i></i> A personal learning experiment</div>
     <h1 tabindex="-1" aria-label="${brand}">${names[title].map(line=>`<span>${line}</span>`).join("")}</h1>
     <p class="intro">You saved it because you wanted to learn something. Can you use it a week later?</p>
     <div class="inline start">${primary("begin","Try the lesson")}<small>Two photos &nbsp; / &nbsp; One idea</small></div>
    </div>
   </section>`;
 }
 const view={
   bird:{
     step:"Today · A note you saved",headline:"Freeze the wing.",
     line:"The longer a shutter stays open, the more movement it records. Which setting would let you see the tip of each feather?",
     legend:"Choose a shutter speed",choices:[["slow","1/30 s","Slower"],["fast","1/2000 s","Faster"]]
   },
   train:{
     step:"A week later · Your assistant asks",headline:"Can you keep 217 sharp?",
     line:"You want the trees to streak past, too. Think back to the bird. What would you do with the camera this time?",
     legend:"Choose a shot",choices:[["fast","1/2000 s","Hold still"],["slow","1/30 s","Hold still"],["pan","1/30 s","Follow it"]]
   }
 };
 function camera(kind) {
   const s=view[kind], chosen=kind==="train" ? "fast":"slow";
   $("#setting").textContent=setting(kind,chosen);
   $("#frame").textContent=kind==="train"?"02 / 02":"01 / 02";
   return `<section class="coach"><div>
     <div class="eyebrow">${s.step}</div>
     <h1 tabindex="-1">${s.headline}</h1>
     <p>${s.line}</p>
    </div><form class="settings">
     <fieldset><legend class="stamp">${s.legend}</legend>
      <div class="selector">${s.choices.map(([id,n,d])=>`<label class="choice">
       <input type="radio" name="exposure" value="${id}" ${id===chosen?"checked":""}>
       <b>${n}</b><small>${d}</small></label>`).join("")}</div>
     </fieldset>
     <button type="submit" class="take"><span class="dot" aria-hidden="true"></span>Take the photo</button>
    </form></section>`;
 }
 const feedback = {
  bird:{
   fast:["Every feather.","The wing was still moving. At 1/2000 of a second, it barely travelled while the shutter was open."],
   slow:["Look at the wingtips.","The shutter was open long enough for the feathers to move. A shorter exposure would catch their edges."]
  },
  train:{
   fast:["Even the trees stood still.","You can read 217. At this speed, the shutter froze the whole scene. To leave a trail behind the train, try a slower exposure and follow the carriage."],
   slow:["The trees are sharp.","The train moved while the shutter was open. Try following the carriage at the same speed. Now the trees will move across the frame."],
   pan:["There’s 217.","You moved with the carriage. The number held its place in the frame while the trees swept past. Photographers call that panning."]
  }
 };
 function comparison(kind,id) {
   if(kind==="train")return id==="pan"?"slow":"pan";
   return id==="fast"?"slow":"fast";
 }
 function describe(kind,id) {
   if(kind==="bird")return "An illustrated magpie in flight with "+(id==="fast"?"sharp feather edges.":"blurred wings.");
   return {slow:"A red train with blurred numbers against sharp trees.",fast:"A sharp red train numbered 217 and sharp trees.",pan:"A sharp red train numbered 217 in front of streaked trees."}[id];
 }
 function stamp(kind,id) {
   return `<figcaption class="printInfo"><span>${kind==="bird"?"01 / Magpie":"02 / Express"}</span>
    <span>${setting(kind,id)}</span></figcaption>`;
 }
 function result(kind,id) {
   const [headline,body]=feedback[kind][id];
   const other=comparison(kind,id);
   const next=kind==="bird"?primary("later","A week later"):primary("finish","What stuck?");
   const difference=kind==="bird"?"Slower or faster":id==="pan"?"Pan or hold still":"Original or pan";
   return `<section class="verdict">
    <div class="printbox">
     <figure class="paper">
      <div id="negative">
       <canvas id="positive" role="img" aria-label="${describe(kind,id)}"></canvas>
       <canvas id="alternate" aria-hidden="true" hidden></canvas><div id="bar" hidden></div>
       <input id="compareRange" aria-label="Reveal the second photo" type="range" min="0" max="100" value="50" hidden>
      </div>
      ${stamp(kind,id)}
     </figure>
     <button type="button" class="quiet compareButton" aria-expanded="false" aria-controls="compareRange" data-do="compare">Compare shots</button>
     <p class="compareNote" hidden>${difference}. Drag the line or use the arrow keys.<br>${setting(kind,id)} &nbsp;/&nbsp; ${setting(kind,other)}</p>
    </div>
    <article><div class="eyebrow">${kind==="bird"?"Today · Your first frame":"A week later · Your second frame"}</div>
     <h1 tabindex="-1">${headline}</h1><p>${body}</p>
     <div class="nextActions">${next}${quiet("retry","Try again")}</div>
    </article></section>`;
 }
 function finalPage(){
   return `<section class="last">
    <article>
     <div class="eyebrow">Personal learning · Magpie</div>
     <h1 tabindex="-1">What stuck?</h1>
     <p>The camera tells you what moved <em>relative to you</em>. That’s how you can photograph a speeding train and blur the trees.</p>
     <p>Give Magpie something you want to learn. Your assistant can bring it back as a different question when you have a use for it.</p>
     <div class="nextActions">${primary("note","Keep the lesson")}${quiet("home","Go again")}</div>
     <p id="kept" class="receipt" role="status"></p>
    </article>
    <div class="portfolio">
     <figure class="paper"><canvas id="one" role="img" aria-label="${describe("bird",first)}"></canvas>${stamp("bird",first)}</figure>
     <figure class="paper"><canvas id="two" role="img" aria-label="${describe("train",second)}"></canvas>${stamp("train",second)}</figure>
    </div>
   </section>`;
 }
 function showPhoto(target,kind,id) {
   const key=kind+id;
   if(!stills.has(key)){
     const photo=document.createElement("canvas");
     World.photograph(photo,kind,id);
     stills.set(key,photo);
   }
   const value=stills.get(key);
   target.width=value.width;target.height=value.height;
   target.getContext("2d").drawImage(value,0,0);
 }
 function compare(trigger){
   const [,kind,id] = current.split("-");
   const next=comparison(kind,id);
   const range=$("#compareRange");
   const open=range.hidden;
   trigger.setAttribute("aria-expanded",String(open));
   trigger.textContent=open?"Close comparison":"Compare shots";
   for(const selector of ["#alternate","#bar","#compareRange",".compareNote"])$(selector).hidden=!open;
   if(!open)return;
   showPhoto($("#alternate"),kind,next);
   $("#alternate").setAttribute("aria-label",describe(kind,next));
   range.setAttribute("aria-label","Reveal "+describe(kind,next));
   range.value="50";setRange();
   animate($("#alternate"),[{clipPath:"inset(0 0 0 100%)"},{clipPath:"inset(0 0 0 50%)"}],240);
   range.focus({preventScroll:true});
 }
 function setRange(){
   const split=$("#compareRange");
   $("#negative").style.setProperty("--split",split.value+"%");
   split.setAttribute("aria-valuetext",split.value+"% of the first image");
 }
 function keepsake(){
   const data=`# What moves in the frame?

A short exposure records less movement. Follow a moving subject through a longer exposure and the background can streak while your subject stays sharp. The important motion is relative to the camera.

## The two pictures I tried

1. The magpie, ${setting("bird",first)}. ${feedback.bird[first][1]}
2. The train, ${setting("train",second)}. ${feedback.train[second][1]}

## Ask me next time

You pass a row of streetlights on a bus. What would you have to follow to keep one light sharp? What else would blur?

These are simulated photos. The right exposure depends on speed, distance and light. See Nikon, Capturing or Freezing Motion in Photos.
https://www.nikonusa.com/learn-and-explore/c/tips-and-techniques/capturing-or-freezing-motion-in-photos

From the private Magpie learning exercise by Dan Willoughby.
`;
   const a=document.createElement("a");
   a.download="What-moves-in-the-frame.md";
   a.href=URL.createObjectURL(new Blob([data],{type:"text/markdown;charset=utf-8"}));
   a.click();
   setTimeout(()=>URL.revokeObjectURL(a.href),3000);
   $("#kept").textContent="Your download includes the settings you tried and one question for later.";
 }

 function entrance(previous) {
   if(paused || keyboard)return;
   if(mode==="cover"){
     animate($(".headline"),[{opacity:.2,transform:"translateY(13px)"},{opacity:1,transform:"none"}],290);
   }else if(mode==="print"){
     const sheet=$(".paper");
     animate(sheet,[
       {opacity:.4,transform:"perspective(1100px) translate3d(3%,-14%,140px) rotateX(9deg) rotate(2deg)"},
       {opacity:1,offset:.3},
       {transform:"perspective(1100px) translate3d(0,0,0) rotateX(0deg) rotate(-3.3deg)"}
     ],640);
     animate($("#positive"),[{opacity:.18},{opacity:1}],690);
   }else if(mode==="end"){
     const [a,b]=document.querySelectorAll(".paper");
     animate(a,[{transform:"rotate(-5deg) translate(0,12%)"},{transform:"rotate(-11deg)"}],360);
     animate(b,[{transform:"rotate(-4deg) translate(-12%,-38%)"},{transform:"rotate(8deg)"}],520);
   }else{
     animate($(".coach"),[{transform:"translateY(14px)",opacity:.4},{transform:"translateY(0)",opacity:1}],250);
     if(mode==="train" && previous.startsWith("print-bird")){
       const turn=document.createElement("div");
       turn.className="turn";turn.textContent="A week later.";turn.setAttribute("aria-hidden","true");
       stage.append(turn);
       const filmChange=animate(turn,[{clipPath:"inset(0% 0 0 0)"},{clipPath:"inset(0% 0 0 0)",offset:.54},
         {clipPath:"inset(0% 0 100% 0)"}],1160,eases.across);
       if(filmChange)filmChange.finished.then(()=>turn.remove(),()=>turn.remove());
       else turn.remove();
     }else{
       animate(canvas,[{transform:"scale(1.04)"},{transform:"scale(1)"}],430);
     }
   }
 }
 function openStage(next,initial=false) {
   const previous=current;
   interrupted();
   current=next;
   mode=next.split("-")[0];
   document.body.dataset.scene=["bird","train"].includes(mode)?"frame":mode;
   $("[data-do=back]").hidden=mode==="cover";
   elapsed=0; scene=null;
   if(mode==="cover")page.innerHTML=cover();
   if(mode==="bird" || mode==="train")page.innerHTML=camera(mode);
   if(mode==="print"){
     const [,kind,id]=next.split("-");
     if(kind==="bird")first=id; else second=id;
     page.innerHTML=result(kind,id);
     showPhoto($("#positive"),kind,id);
   }
   if(mode==="end"){
     page.innerHTML=finalPage();
     showPhoto($("#one"),"bird",first);showPhoto($("#two"),"train",second);
   }
   drawing();
   play();
   window.scrollTo(0,0);
   if(!initial)$("h1").focus({preventScroll:true});
   entrance(previous);
 }
 function restore(){
   const name=location.hash.slice(1);
   const state=history.state;
   if(state && ["slow","fast"].includes(state.first)) first=state.first;
   if(state && ["slow","fast","pan"].includes(state.second)) second=state.second;
   return /^(bird|train|print-bird-(fast|slow)|print-train-(fast|slow|pan)|end)$/.test(name)?name:"cover";
 }
 function goto(next) {
   const hash=next==="cover"?"":("#"+next);
   if(next!==current) {
     try{history.pushState({first,second},"",location.href.split("#")[0]+hash)}
     catch{location.hash=hash}
   }
   openStage(next);
 }
 function snap() {
   const id=new FormData($(".settings")).get("exposure");
   if(mode==="bird")first=id; else second=id;
   const kind=mode;
   if (!paused && !keyboard) {
     // Begin the iris closure before committing an exposure. A second click
     // or a Back action always invalidates this outstanding capture.
     const anim=animate(stage,[{clipPath:"inset(0 0 0 0)"},{clipPath:"inset(49.8% 0)"}],125,eases.across);
     if(anim) {
       anim.finished.then(()=>{if(mode===kind)goto("print-"+kind+"-"+id)},()=>{});
       return;
     }
   }
   goto("print-"+kind+"-"+id);
 }
 function goBack(){
   const where={bird:"cover",train:"print-bird-"+first,end:"print-train-"+second,print:current.split("-")[1]};
   goto(where[mode]||"cover");
 }
 document.addEventListener("click",e=>{
   const button=e.target.closest("button[data-do]");
   if(!button)return;
   const action=button.dataset.do;
   if(action==="motion"){paused=!paused;applyMotion();return}
   if(action==="about"){dialog.showModal();dialog.scrollTop=0;play();return}
   if(action==="dismiss"){dialog.close();return}
   if(action==="back"){goBack();return}
   if(action==="compare"){compare(button);return}
   if(action==="note"){keepsake();return}
   const where={home:"cover",begin:"bird",later:"train",finish:"end",retry:current.split("-")[1]};
   if(where[action])goto(where[action]);
 });
 page.addEventListener("submit",e=>{e.preventDefault();snap()});
 page.addEventListener("input",e=>{
   if(e.target.name==="exposure")$("#setting").textContent=setting(mode,e.target.value);
   if(e.target.id==="compareRange"){
     $("#alternate").getAnimations().forEach(a=>a.cancel());
     setRange();
   }
 });
 document.addEventListener("pointerdown",()=>{keyboard=false});
 document.addEventListener("keydown",()=>{keyboard=true});
 dialog.addEventListener("close",play);
 document.addEventListener("visibilitychange",play);
 window.addEventListener("popstate",()=>openStage(restore()));
 window.addEventListener("hashchange",()=>{if(restore()!==current)openStage(restore())});
 const observe=new ResizeObserver(()=>{
   cancelAnimationFrame(resize);
   resize=requestAnimationFrame(()=>{drawing();play()});
 });
 observe.observe(stage);
 document.fonts.ready.then(drawing);
 reduce.addEventListener("change",()=>{paused=reduce.matches;applyMotion()});
 applyMotion();
 openStage(restore(),true);
})();
