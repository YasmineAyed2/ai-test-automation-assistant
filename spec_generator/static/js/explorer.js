/** The left pane: list of generated specs. Pure rendering, no state of its own. */

export class Explorer {
  #listElement;
  #countElement;
  #emptyElement;

  constructor({ listElement, countElement, emptyElement }) {
    this.#listElement = listElement;
    this.#countElement = countElement;
    this.#emptyElement = emptyElement;
  }

  /**
   * @param {Array} entries           history entries, newest first
   * @param {string|null} activeUid   entry currently shown in the viewer
   * @param {(uid: string) => void} onSelect
   */
  render(entries, activeUid, onSelect) {
    this.#countElement.textContent = entries.length;

    if (entries.length === 0) {
      this.#listElement.replaceChildren(this.#emptyElement);
      return;
    }

    this.#listElement.replaceChildren(
      ...entries.map((entry) => this.#createCard(entry, entry.uid === activeUid, onSelect)),
    );
  }

  #createCard(entry, isActive, onSelect) {
    const card = document.createElement('div');
    card.className = isActive ? 'test-card active' : 'test-card';
    card.addEventListener('click', () => onSelect(entry.uid));

    const title = document.createElement('div');
    title.className = 'test-card-title';
    title.textContent = entry.title;

    const meta = document.createElement('div');
    meta.className = 'test-card-meta';
    meta.append(
      badge(`TC-${entry.id}`, 'id'),
      badge(entry.project, 'project'),
      entry.reviewed ? badge('\u2713 Reviewed', 'reviewed') : badge('Pending review', 'pending'),
    );

    const time = document.createElement('div');
    time.className = 'test-card-time';
    time.textContent = new Date(entry.timestamp).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });

    card.append(title, meta, time);
    return card;
  }
}

function badge(text, modifier) {
  const element = document.createElement('span');
  element.className = `badge ${modifier}`;
  element.textContent = text;
  return element;
}
