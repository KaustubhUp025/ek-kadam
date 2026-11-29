// Parent page: the three stones show how far the setup has come, and the drop zone
// answers a dragged file. Display only; parent.js still owns every decision.
(() => {
  const cards = el("cards");
  const update = () => {
    const boxes = [...cards.querySelectorAll("input[type=checkbox]")];
    const checked = boxes.length > 0 && boxes.every((box) => box.checked);
    el("goAdd").classList.toggle("done", boxes.length > 0);
    el("goCheck").classList.toggle("done", checked);
    el("goChild").classList.toggle("next", checked);
  };
  new MutationObserver(update).observe(cards, { childList: true, subtree: true });
  cards.addEventListener("change", update);
  el("approveAll").addEventListener("click", update);
  update();

  const drop = document.querySelector(".drop");
  for (const type of ["dragenter", "dragover"]) drop.addEventListener(type, () => drop.classList.add("over"));
  for (const type of ["dragleave", "drop"]) drop.addEventListener(type, () => drop.classList.remove("over"));
})();
