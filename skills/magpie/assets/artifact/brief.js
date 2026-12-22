"use strict";
const printButton = document.querySelector("#print");
printButton.hidden = false;
printButton.addEventListener("click", () => window.print());

const controls = document.querySelector("#controls");
if (controls) {
  const choices = [...controls.querySelectorAll("button")];
  const voices = [...document.querySelectorAll("[data-voice]")];
  const comparisons = [...document.querySelectorAll("[data-voices]")];
  const heading = document.querySelector("#comparisons");

  function focusOn(choice) {
    const selected = choice.dataset.pick;
    const all = selected === "all";
    for (const button of choices) button.setAttribute("aria-pressed", String(button === choice));
    for (const voice of voices) voice.hidden = !all && selected !== voice.dataset.voice;
    for (const pair of comparisons) pair.hidden = !all && !pair.dataset.voices.split(" ").includes(selected);
    if (heading) heading.hidden = comparisons.every(el => el.hidden);
    document.querySelector("#status").textContent = all ? "All perspectives" :
      "Showing " + choice.textContent + " and related comparisons.";
  }
  controls.hidden = false;
  choices.forEach(button => button.addEventListener("click", () => focusOn(button)));
  function restoreVoice() {
    const voice = voices.find(v => "#" + v.id === location.hash);
    if (voice && voice.hidden) {
      focusOn(choices[0]);
      voice.scrollIntoView({block:"start"});
    }
  }
  window.addEventListener("hashchange", restoreVoice);
  restoreVoice();
}
