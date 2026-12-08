/** The console pane (timestamped log) and the thin status strip above the header. */

export class ActivityLog {
  #logElement;
  #statusStrip;

  constructor(logElement, statusStripElement) {
    this.#logElement = logElement;
    this.#statusStrip = statusStripElement;
  }

  /**
   * Append a log row.
   * @param {string} tag      e.g. '[ADO]'
   * @param {string} kind     CSS modifier: user | ado | ok | err
   * @param {Array<string|{strong: string}>} segments  text pieces; `{strong}` renders bold
   * @param {{dim?: boolean}} [options]
   *
   * Content is always inserted as text nodes, never as HTML, so values coming
   * from Azure DevOps (titles, error messages) cannot inject markup.
   */
  add(tag, kind, segments, { dim = false } = {}) {
    const row = document.createElement('div');
    row.className = 'entry';

    const timestamp = document.createElement('span');
    timestamp.className = 'ts';
    timestamp.textContent = new Date().toTimeString().slice(0, 8);

    const tagElement = document.createElement('span');
    tagElement.className = `tag ${kind}`;
    tagElement.textContent = tag;

    const message = document.createElement('span');
    message.className = dim ? 'msg dim' : 'msg';
    for (const segment of [segments].flat()) {
      if (typeof segment === 'string') {
        message.append(segment);
      } else {
        const strong = document.createElement('b');
        strong.textContent = segment.strong;
        message.append(strong);
      }
    }

    row.append(timestamp, tagElement, message);
    this.#logElement.append(row);
    this.#logElement.scrollTop = this.#logElement.scrollHeight;
  }

  /** @param {'idle'|'busy'|'done'|'error'} state */
  setStatus(state) {
    this.#statusStrip.className = `status-strip ${state}`;
  }
}
