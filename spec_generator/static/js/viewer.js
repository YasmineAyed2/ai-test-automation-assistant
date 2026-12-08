/** The centre pane: read-only highlighted view, edit mode, copy and download. */

const COPIED_FEEDBACK_MS = 1200;

export class SpecViewer {
  #el;
  #entry = null;
  #editing = false;

  /** @param {Record<string, HTMLElement>} elements  see main.js for the expected keys */
  constructor(elements) {
    this.#el = elements;
    this.#el.copyBtn.addEventListener('click', () => this.#copy());
    this.#el.downloadBtn.addEventListener('click', () => this.#download());
    this.#el.editBtn.addEventListener('click', () => this.enterEditMode());
    this.#el.cancelBtn.addEventListener('click', () => this.cancelEdit());
  }

  get isEditing() {
    return this.#editing;
  }

  get editedText() {
    return this.#el.editArea.value;
  }

  /** Display a history entry in read-only mode. */
  show(entry) {
    this.#entry = entry;
    this.#editing = false;
    this.#renderToolbar();

    this.#el.emptyState.hidden = true;
    this.#el.editArea.hidden = true;
    this.#el.pre.hidden = false;
    this.#el.codeBlock.textContent = entry.spec;
    this.#el.codeBlock.removeAttribute('data-highlighted');
    globalThis.hljs?.highlightElement(this.#el.codeBlock);

    this.#el.tabLabel.textContent = entry.filename;
    this.#el.tab.classList.add('saved');
    this.#el.editBtn.disabled = false;
    this.#renderReviewPill();
  }

  /** Mark the tab as "working" while a new spec is being generated. */
  markBusy() {
    this.#el.tab.classList.remove('saved');
  }

  enterEditMode() {
    if (!this.#entry) return;
    this.#editing = true;
    this.#el.editArea.value = this.#entry.spec;
    this.#el.pre.hidden = true;
    this.#el.editArea.hidden = false;
    this.#el.editArea.focus();
    this.#renderToolbar();
  }

  cancelEdit() {
    if (this.#entry) this.show(this.#entry);
  }

  /** Re-render after the entry changed (e.g. it was saved and marked reviewed). */
  refresh() {
    if (this.#entry) this.show(this.#entry);
  }

  setSaving(isSaving) {
    this.#el.saveBtn.disabled = isSaving;
  }

  #renderToolbar() {
    const editing = this.#editing;
    this.#el.editBtn.hidden = editing;
    this.#el.cancelBtn.hidden = !editing;
    this.#el.saveBtn.hidden = !editing;
    this.#el.copyBtn.disabled = editing;
    this.#el.downloadBtn.disabled = editing;
  }

  #renderReviewPill() {
    const pill = this.#el.reviewPill;
    pill.hidden = false;
    pill.className = this.#entry.reviewed ? 'review-pill reviewed' : 'review-pill pending';
    pill.textContent = this.#entry.reviewed ? '\u2713 Reviewed' : 'Pending review';
  }

  async #copy() {
    if (!this.#entry) return;
    await navigator.clipboard.writeText(this.#entry.spec);
    const original = this.#el.copyBtn.textContent;
    this.#el.copyBtn.textContent = 'Copied!';
    setTimeout(() => {
      this.#el.copyBtn.textContent = original;
    }, COPIED_FEEDBACK_MS);
  }

  #download() {
    if (!this.#entry) return;
    const url = URL.createObjectURL(new Blob([this.#entry.spec], { type: 'text/plain' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = this.#entry.filename;
    link.click();
    URL.revokeObjectURL(url);
  }
}
