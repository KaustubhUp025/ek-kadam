// Wispr Flow runs on the user's computer and pastes into the focused field. The
// page cannot talk to it; it can only notice that a block of text has arrived.
function watchForPaste(field, onPaste) {
  let before = field.value.length;
  let timer;
  field.addEventListener("input", (event) => {
    const grew = field.value.length - before;
    before = field.value.length;
    // Phone keyboards and Hindi input methods compose a word letter by letter: that is typing.
    if (event.isComposing || event.inputType === "insertCompositionText") return;
    const block = event.inputType === "insertFromPaste"
      || (event.data && event.data.length > 1)
      || (!event.inputType && grew > 2);
    if (!block) return;
    clearTimeout(timer);
    timer = setTimeout(() => onPaste(field.value), 500);  // let the paste settle
  });
  return {
    clear() { clearTimeout(timer); field.value = ""; before = 0; },
  };
}

const shortcutName = () => (/Mac/i.test(navigator.platform) ? "Fn + Space" : "Ctrl + Win + Space");
