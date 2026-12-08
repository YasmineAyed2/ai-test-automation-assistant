/** Generated specs of the current browser session, persisted in sessionStorage. */

const STORAGE_KEY = 'ado_generated_tests';

export class SpecHistory {
  #entries = [];
  #storage;

  constructor(storage = window.sessionStorage) {
    this.#storage = storage;
    try {
      this.#entries = JSON.parse(storage.getItem(STORAGE_KEY)) ?? [];
    } catch {
      this.#entries = []; // storage unavailable or corrupted: start fresh
    }
  }

  /** Newest first. */
  get entries() {
    return this.#entries;
  }

  find(uid) {
    return this.#entries.find((entry) => entry.uid === uid);
  }

  /** Record a freshly generated spec and return the stored entry. */
  add({ id, title, filename, project, spec }) {
    const entry = {
      uid: `${id}-${Date.now()}`,
      id,
      title,
      filename,
      project: project || 'Unknown',
      spec,
      reviewed: false,
      timestamp: new Date().toISOString(),
    };
    this.#entries.unshift(entry);
    this.#persist();
    return entry;
  }

  /** Store the reviewed text and flag the entry as reviewed. */
  markReviewed(uid, spec) {
    const entry = this.find(uid);
    if (!entry) return undefined;
    entry.spec = spec;
    entry.reviewed = true;
    this.#persist();
    return entry;
  }

  #persist() {
    try {
      this.#storage.setItem(STORAGE_KEY, JSON.stringify(this.#entries));
    } catch {
      /* storage full or unavailable: history simply won't survive a reload */
    }
  }
}
