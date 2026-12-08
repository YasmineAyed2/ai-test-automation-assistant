/** Wires the API, the session history and the three panes together. */

import { generateSpec, saveSpec } from './api.js';
import { ActivityLog } from './activityLog.js';
import { Explorer } from './explorer.js';
import { SpecHistory } from './history.js';
import { SpecViewer } from './viewer.js';

const byId = (id) => document.getElementById(id);
const TEST_CASE_ID_PATTERN = /^\d+$/;

const activityLog = new ActivityLog(byId('log'), byId('statusStrip'));
const history = new SpecHistory();
const explorer = new Explorer({
  listElement: byId('testList'),
  countElement: byId('testCount'),
  emptyElement: byId('explorerEmpty'),
});
const viewer = new SpecViewer({
  tab: byId('tab'),
  tabLabel: byId('tabLabel'),
  reviewPill: byId('reviewPill'),
  emptyState: byId('emptyState'),
  pre: byId('pre'),
  codeBlock: byId('codeBlock'),
  editArea: byId('editArea'),
  copyBtn: byId('copyBtn'),
  downloadBtn: byId('downloadBtn'),
  editBtn: byId('editBtn'),
  cancelBtn: byId('cancelBtn'),
  saveBtn: byId('saveBtn'),
});

const testCaseInput = byId('testCaseInput');
const generateBtn = byId('generateBtn');

let activeUid = null;

function renderExplorer() {
  explorer.render(history.entries, activeUid, selectEntry);
}

/** Ask before throwing away unsaved edits. Returns true when it is safe to continue. */
function confirmDiscardEdits() {
  return !viewer.isEditing || confirm('You have unsaved edits on the current spec. Discard them and continue?');
}

function selectEntry(uid) {
  if (!confirmDiscardEdits()) return;
  const entry = history.find(uid);
  if (!entry) return;

  activeUid = uid;
  viewer.show(entry);
  renderExplorer();
}

async function handleGenerate() {
  const value = testCaseInput.value.trim();
  if (!TEST_CASE_ID_PATTERN.test(value)) {
    activityLog.add('[ERROR]', 'err', 'Please enter a numeric test case ID.');
    return;
  }
  if (!confirmDiscardEdits()) return;

  generateBtn.disabled = true;
  viewer.markBusy();
  activityLog.add('[USER]', 'user', `Requested spec for test case #${value}`);
  activityLog.add('[ADO]', 'ado', `Fetching work item #${value} and generating the spec`, { dim: true });
  activityLog.setStatus('busy');

  try {
    const data = await generateSpec(value);
    const entry = history.add(data);
    activeUid = entry.uid;
    viewer.show(entry);
    renderExplorer();

    activityLog.setStatus('done');
    activityLog.add('[DONE]', 'ok', [`"${data.title}" \u2192 `, { strong: data.filename }]);
  } catch (error) {
    activityLog.setStatus('error');
    activityLog.add('[ERROR]', 'err', error.message);
  } finally {
    generateBtn.disabled = false;
  }
}

async function handleSave() {
  const entry = history.find(activeUid);
  if (!entry) return;

  const editedSpec = viewer.editedText;
  viewer.setSaving(true);
  activityLog.add('[USER]', 'user', ['Saving reviewed changes to ', { strong: entry.filename }]);

  try {
    await saveSpec(entry.filename, editedSpec);
    history.markReviewed(entry.uid, editedSpec);
    viewer.show(history.find(entry.uid));
    renderExplorer();
    activityLog.add('[DONE]', 'ok', [{ strong: entry.filename }, ' saved & marked as reviewed']);
  } catch (error) {
    activityLog.add('[ERROR]', 'err', error.message);
  } finally {
    viewer.setSaving(false);
  }
}

generateBtn.addEventListener('click', handleGenerate);
testCaseInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') handleGenerate();
});
byId('saveBtn').addEventListener('click', handleSave);

activityLog.add('[READY]', 'ok', 'Enter an ADO test case ID below.', { dim: true });
renderExplorer();
