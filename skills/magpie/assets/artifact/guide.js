"use strict";
const printButton = document.querySelector("#print");
printButton.hidden = false;
printButton.addEventListener("click", () => window.print());

const questions = [...document.querySelectorAll(".challenge")];
const picks = [...document.querySelectorAll(".picks button")];
const synthesis = document.querySelector("#synthesis");
const statusLine = document.querySelector("#progress");
const count = () => questions.filter(q => !q.querySelector(".evidence").hidden).length;

function show(index, focus) {
  questions.forEach((q, i) => {
    q.hidden = index !== i;
    picks[i].setAttribute("aria-pressed", String(i === index));
  });
  if (focus) questions[index].querySelector("h2").focus();
}

function update() {
  const revealed = count();
  statusLine.textContent = revealed + " of " + questions.length + " revealed";
  document.querySelector("#reset").disabled = revealed === 0 &&
    !questions.some(q => q.querySelector("textarea").value);
}

function reset() {
  for (const q of questions) {
    q.querySelector("textarea").value = "";
    q.querySelector(".evidence").hidden = true;
    q.querySelector(".reveal").setAttribute("aria-expanded", "false");
    q.querySelector(".reveal").textContent = "Reveal perspective";
  }
  synthesis.hidden = true;
  show(0, false);
  update();
}

function followLink() {
  const target = location.hash.slice(1);
  const index = questions.findIndex(q => q.id === target);
  if (index >= 0) {
    show(index, true);
    questions[index].scrollIntoView();
  } else if (target === "try") {
    synthesis.hidden = false;
    document.querySelector("#try").scrollIntoView();
  }
}

questions.forEach((q, i) => {
  const reveal = q.querySelector(".reveal");
  const panel = q.querySelector(".evidence");
  q.querySelector(".prediction").hidden = false;
  q.querySelector("textarea").addEventListener("input", update);
  picks[i].addEventListener("click", () => show(i, false));
  reveal.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    reveal.setAttribute("aria-expanded", String(!panel.hidden));
    reveal.textContent = panel.hidden ? "Reveal perspective" : "Hide perspective";
    update();
    if (!panel.hidden) {
      panel.querySelector("h3").focus({preventScroll:true});
      panel.scrollIntoView({block:"nearest"});
    }
  });
  const advance = q.querySelector(".advance");
  advance.hidden = false;
  advance.addEventListener("click", () => {
    if (i + 1 < questions.length) {
      show(i + 1, true);
      document.querySelector("#voices").scrollIntoView();
    } else {
      synthesis.hidden = false;
      synthesis.querySelector("h2").focus();
      synthesis.scrollIntoView();
    }
  });
});
document.querySelector(".steps").hidden = false;
document.querySelector("#reset").addEventListener("click", () => {
  if (questions.some(q => q.querySelector("textarea").value) &&
      !window.confirm("Clear your predictions and start again?")) return;
  reset();
  show(0, true);
});
document.querySelector('a[href="#try"]').addEventListener("click", () => { synthesis.hidden = false; });
window.addEventListener("hashchange", followLink);
// Switching questions leaves the fragment intact. A repeated link has no hashchange.
for (const back of document.querySelectorAll(".back")) {
  back.addEventListener("click", () => {
    if (back.hash === location.hash) followLink();
  });
}
window.addEventListener("pagehide", reset);
reset();
followLink();
