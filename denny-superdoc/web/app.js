// SPDX-License-Identifier: AGPL-3.0-only
'use strict';

const filename = document.querySelector('#filename');
const status = document.querySelector('#status');
const fileInput = document.querySelector('#file');
const newButton = document.querySelector('#new');
const openButton = document.querySelector('#open');
const downloadButton = document.querySelector('#download');
const toolbar = document.querySelector('#toolbar');
const editorArea = document.querySelector('#editor');

let editor;
let ready = false;
let busy = false;
let revision = 0;
let downloadedRevision = 0;

function showStatus(message, error = false) {
  status.textContent = message;
  status.toggleAttribute('data-error', error);
}

function setBusy(value) {
  busy = value;
  for (const button of [newButton, openButton, downloadButton]) button.disabled = !ready || busy;
  editorArea.inert = busy;
  toolbar.inert = busy;
}

function markChanged() {
  if (!ready || busy) return;
  revision++;
  showStatus('Unsaved changes');
}

function showEditorError({ error }) {
  console.error('SuperDoc', error);
  if (!busy) showStatus(ready ? 'The last action could not be completed.' : 'Could not open the editor. Reload to try again.', true);
}

function imageDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Could not read the image.'));
    reader.readAsDataURL(file);
  });
}

async function replaceDocument(file) {
  if (!ready || busy) return;
  if (revision !== downloadedRevision && !window.confirm('Discard changes since your last DOCX download?')) return;
  setBusy(true);
  showStatus('Opening document…');
  try {
    let source = file;
    if (!source) {
      const blank = await fetch('/blank.docx');
      if (!blank.ok) throw new Error('Blank document unavailable.');
      source = await blank.blob();
    }
    const result = await editor.replaceDocument(source);
    if (!result.ok) throw new Error(result.detail || result.reason || 'Could not read the DOCX.');
    filename.textContent = file?.name || 'Untitled.docx';
    document.title = filename.textContent + ' · SuperDoc';
    editor.setDocumentMode('editing');
    // Replacing a DOCX recreates the page surface at 100% in SuperDoc 2.37.
    editor.activeEditor?.pageMetrics?.setZoom(editor.ui.zoom.getSnapshot().value);
    revision = downloadedRevision = 0;
    showStatus('Ready');
  } catch (error) {
    console.error('Open DOCX', error);
    showStatus('Could not open this document. Choose a valid DOCX file.', true);
  } finally {
    setBusy(false);
  }
}

async function downloadDocument() {
  if (!ready || busy) return;
  setBusy(true);
  showStatus('Preparing download…');
  try {
    const name = filename.textContent.replace(/\.docx$/i, '') || 'Untitled';
    await editor.export({
      exportedName: name,
      policies: { trackedChanges: 'review-preserving', comments: 'preserve' },
    });
    downloadedRevision = revision;
    showStatus('DOCX downloaded');
  } catch (error) {
    console.error('Download DOCX', error);
    showStatus('Download failed. Your document is still open.', true);
  } finally {
    setBusy(false);
  }
}

newButton.addEventListener('click', () => replaceDocument(null));
openButton.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => {
  const file = fileInput.files[0];
  fileInput.value = '';
  if (file) replaceDocument(file);
});
downloadButton.addEventListener('click', downloadDocument);
window.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
    event.preventDefault();
    downloadDocument();
  }
});
window.addEventListener('beforeunload', (event) => {
  if (revision !== downloadedRevision) {
    event.preventDefault();
    event.returnValue = '';
  }
});

try {
  editor = new SuperDoc({
    selector: '#editor',
    document: '/blank.docx',
    documentMode: 'editing',
    zoom: { mode: window.matchMedia('(max-width: 700px)').matches ? 'fit-width' : 'manual' },
    user: { name: 'Local editor', email: 'editor@umbrel.local' },
    telemetry: { enabled: false },
    fonts: SuperDocFonts.superdocFonts,
    handleImageUpload: imageDataUrl,
    ui: { toolbar: { container: '#toolbar', responsiveTo: 'container' }, comments: { layout: 'auto' } },
    onReady: () => {
      if (ready) return;
      ready = true;
      showStatus('Ready');
      setBusy(false);
    },
    onContentError: showEditorError,
    onException: showEditorError,
  });
  editor.ui.document.onChange(markChanged);
} catch (error) {
  showEditorError({ error });
}
