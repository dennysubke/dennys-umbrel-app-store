'use strict';

const $ = id => document.getElementById(id);
const de = navigator.language.toLowerCase().startsWith('de');
const german = {
  Files:'Dateien', Glossary:'Glossar', Translate:'Übersetzen', Copy:'Kopieren',
  'Other ways to say it':'Alternative Formulierungen',
  'Drop a file here':'Datei hier ablegen', 'Choose file':'Datei auswählen',
  Remove:'Entfernen', 'Translate file':'Datei übersetzen', 'Download translation':'Übersetzung herunterladen',
  'Processed on your Umbrel':'Auf deinem Umbrel verarbeitet', 'Source & credits':'Quellcode und Mitwirkende',
  'Use these translations for text and files in this tab. The glossary clears when you reload.':
    'Diese Übersetzungen gelten für Texte und Dateien in diesem Tab. Beim Neuladen wird das Glossar geleert.',
  'Add term':'Begriff hinzufügen', 'Apply glossary':'Glossar anwenden', 'Copy code':'Code kopieren',
  'Run example':'Beispiel ausführen', 'Translation':'Übersetzung', 'Enter text to translate…':'Text eingeben…',
  'Run this example in the browser console on this page. API requests require an authenticated Umbrel session.':
    'Dieses Beispiel funktioniert in der Browserkonsole auf dieser Seite. API-Anfragen benötigen eine aktive Umbrel-Sitzung.',
  'Change LANGUAGES in your Umbrel app settings to download more languages. The package guide lists all supported codes.':
    'Ändere LANGUAGES in den App-Einstellungen von Umbrel, um weitere Sprachen herunterzuladen. Die Anleitung enthält alle Sprachcodes.',
  'Package guide':'Anleitung', 'Installed languages':'Installierte Sprachen', 'languages':'Sprachen',
  'Toggle dark mode':'Farbschema umschalten', 'Source language':'Ausgangssprache', 'Target language':'Zielsprache',
  'Swap languages':'Sprachen tauschen', 'Text to translate':'Zu übersetzender Text', 'Clear text':'Text löschen',
  Close:'Schließen', 'Detect language':'Sprache erkennen', 'Local API':'Lokale API', 'Detected':'Erkannt',
  'Preparing the translator…':'Übersetzer wird vorbereitet…', 'Downloading language models…':'Sprachmodelle werden geladen…',
  'Download interrupted. Check your internet connection. Retrying automatically.':
    'Download unterbrochen. Prüfe deine Internetverbindung. Der Download startet automatisch erneut.',
  'Check LANGUAGES in Umbrel app settings. Use codes such as en,de,fr.':
    'Prüfe LANGUAGES in den App-Einstellungen von Umbrel. Verwende Sprachcodes wie en,de,fr.',
  'Connecting to the translation service…':'Verbindung zum Übersetzungsdienst wird hergestellt…',
  'Translating…':'Übersetzung läuft…', 'Translation is ready':'Übersetzung fertig', 'Copied':'Kopiert',
  'Copy failed. Select the text and copy it manually.':'Kopieren fehlgeschlagen. Markiere und kopiere den Text manuell.',
  'Translation failed. Try a smaller input or reload the page.':'Übersetzung fehlgeschlagen. Versuche es mit weniger Inhalt oder lade die Seite neu.',
  'Choose a supported file up to 20 MB.':'Wähle eine unterstützte Datei bis 20 MB.',
  'Enter both terms and use each source term once.':'Fülle beide Felder aus und verwende jeden Ausgangsbegriff nur einmal.',
  'Term':'Begriff', 'Preferred translation':'Gewünschte Übersetzung', 'Remove term':'Begriff löschen',
  'Choose a different target language.':'Wähle eine andere Zielsprache.', 'Select a source language to swap.':'Wähle zum Tauschen eine Ausgangssprache.',
};
function t(s) { return de && german[s] || s; }
document.documentElement.lang = de ? 'de' : 'en';
document.querySelectorAll('[data-l]').forEach(el => { el.textContent = t(el.dataset.l); });
document.querySelectorAll('[aria-label]').forEach(el => {
  el.ariaLabel = t(el.getAttribute('aria-label'));
  if (el.tagName === 'BUTTON') el.title = el.ariaLabel;
});
for (const el of [$('input'),$('result')]) el.placeholder = t(el.placeholder);
const paths = {
  globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M2 12h20M12 2c-5 5-5 15 0 20 5-5 5-15 0-20Z',
  code:'M7 6l-6 6 6 6m10-12 6 6-6 6M14 3l-4 18', moon:'M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10Z',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0 M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
  type:'M4 7V4h16v3m-8-3v16m-4 0h8', file:'M5 2h9l5 5v15H5z M14 2v6h5M9 12h6m-6 5h4',
  book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14', down:'m6 9 6 6 6-6',
  swap:'M3 8h17l-4-4M21 16H4l4 4',close:'m6 6 12 12M6 18 18 6',arrow:'M3 12h17m-6-6 6 6-6 6',
  copy:'M9 9h12v12H9z M15 5V3H3v12h2',upload:'M4 15v6h16v-6 M12 16V3m-5 5 5-5 5 5',
  download:'M4 15v6h16v-6 M12 3v13m-5-5 5 5 5-5',plus:'M4 12h16M12 4v16',
  lock:'M5 10h14v11H5z M8 10V7a4 4 0 1 1 8 0v3M12 14v3',check:'m4 12 5 5L20 6',
  spark:'M4 5h8l6 6h3M4 19h8l6-6h3M4 12h6M18 8l3 3-3 3m0-4 3 3-3 3',
};
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  for (const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor',
      'stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'})) svg.setAttribute(k,v);
  path.setAttribute('d',paths[name]);
  svg.append(path);
  return svg;
}
document.querySelectorAll('i[data-icon]').forEach(el => el.replaceWith(icon(el.dataset.icon)));
function theme(dark) {
  document.documentElement.classList.toggle('dark',dark);
  $('theme').replaceChildren(icon(dark?'sun':'moon'));
}
let dark = matchMedia('(prefers-color-scheme: dark)').matches;
try { dark = JSON.parse(localStorage.getItem('dark')) ?? dark; } catch {}
theme(dark);
$('theme').onclick = () => {
  dark = !dark;
  theme(dark);
  try { localStorage.setItem('dark',JSON.stringify(dark)); } catch {}
};

const source = $('source'), target = $('target'), input = $('input'), result = $('result');
let languages = [], formats = [], mode = 'text', selected, detected, timer, requestNumber = 0;
let glossary = Object.create(null);
const failure = 'Translation failed. Try a smaller input or reload the page.';
const names = new Intl.DisplayNames([de ? 'de' : 'en'], {type:'language'});
function message(s, error = false) {
  $('feedback').textContent = t(s);
  $('feedback').classList.toggle('error',error);
}
async function request(path, options = {}) {
  const response = await fetch(path, { ...options, redirect:'error' });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}
function post(path, body) {
  return request(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
}
async function start() {
  $('stage').textContent = t('Preparing the translator…');
  try {
    const [langs, settings] = await Promise.all([request('/languages'), request('/frontend/settings')]);
    languages = langs.map(l => l.code).sort((a,b) => names.of(a).localeCompare(names.of(b)));
    if (languages.length < 2) throw new Error('loading');
    const compact = matchMedia('(max-width: 480px)');
    const auto = new Option('', 'auto');
    const label = () => { auto.text = compact.matches ? 'Auto' : t('Detect language'); };
    compact.addEventListener('change', label);
    label();
    source.add(auto);
    for (const code of languages) {
      for (const select of [source,target]) select.add(new Option(names.of(code),code));
      const el = document.createElement('span');
      el.textContent = names.of(code)+' · '+code;
      $('installed').append(el);
    }
    const local = navigator.language.split('-')[0];
    target.value = local === 'en' && languages.includes('de') ? 'de' : languages.includes(local) ? local : 'en';
    $('langCount').textContent = languages.length+' '+t('languages');
    $('languages').disabled = false;
    $('languages').ariaLabel = t('Installed languages');
    formats = settings.supportedFilesFormat;
    input.maxLength = settings.charLimit;
    $('upload').accept = formats.join(',');
    $('formats').textContent = formats.map(f=>f.slice(1).toUpperCase()).join(' · ')+'  ·  20 MB';
    $('setup').hidden = true;
    $('ready').hidden = false;
    update();
    example();
  } catch {
    let line = t('Connecting to the translation service…');
    try {
      const info = await request('/setup.json');
      if (info.total) {
        $('progress').max = info.total;
        $('progress').value = info.done;
      }
      if (info.state === 'downloading') {
        $('stage').textContent = t('Downloading language models…');
        line = (info.done+1)+' / '+info.total+' · '+info.name;
      }
      if (info.state === 'retry') line = t('Download interrupted. Check your internet connection. Retrying automatically.');
      if (info.state === 'invalid') line = t('Check LANGUAGES in Umbrel app settings. Use codes such as en,de,fr.');
    } catch {}
    $('step').textContent = line;
    setTimeout(start, 3500);
  }
}
function swapState() {
  const current = source.value === 'auto' ? detected : source.value;
  $('swap').disabled = !current || current === target.value;
  $('swap').title = !current ? t('Select a source language to swap.') : t('Swap languages');
}
function update() {
  clearTimeout(timer);
  requestNumber++;
  message('');
  detected = '';
  $('detected').textContent = result.value = '';
  $('length').textContent = input.value.length.toLocaleString()+' / '+input.maxLength.toLocaleString();
  $('clear').hidden = !input.value;
  $('copy').disabled = true;
  $('translate').disabled = !input.value.trim();
  $('options').hidden = true;
  $('download').hidden = true;
  $('send').hidden = !selected;
  $('send').disabled = false;
  $('drop').classList.remove('done');
  $('drop').firstElementChild.replaceWith(icon(selected?'file':'upload'));
  $('filename').textContent = selected ? selected.name : t('Drop a file here');
  $('remove').hidden = !selected;
  $('formats').hidden = $('choose').hidden = Boolean(selected);
  swapState();
}
function schedule() {
  update();
  if (mode === 'text' && input.value.trim() && input.value.length <= 1200) timer = setTimeout(translate,650);
}
async function translate() {
  clearTimeout(timer);
  const doc = mode === 'files';
  if (doc ? !selected : !input.value.trim()) return;
  if (source.value === target.value) return message('Choose a different target language.',true);
  const id = ++requestNumber;
  const args = {source:source.value,target:target.value,glossary};
  const action = doc ? $('send') : $('translate');
  action.disabled = true;
  message('Translating…');
  try {
    if (doc) {
      const data = new FormData();
      data.set('file',selected,selected.name.replace(/\.[^.]+$/,s=>s.toLowerCase()));
      data.set('source',args.source);
      data.set('target',args.target);
      data.set('glossary',JSON.stringify(glossary));
      const reply = await request('/translate_file',{method:'POST',body:data});
      if (id !== requestNumber) return;
      const path = new URL(reply.translatedFileUrl, location.origin).pathname;
      if (!/^\/download_file\/[^/]+$/.test(path)) throw new Error('Invalid download path');
      $('download').href = path;
      $('download').hidden = false;
      $('send').hidden = true;
      $('drop').classList.add('done');
      $('drop').firstElementChild.replaceWith(icon('check'));
      message('Translation is ready');
    } else {
      const reply = await post('/translate',{...args,q:input.value,alternatives:input.value.length <= 350 ? 2 : 0});
      if (id !== requestNumber) return;
      result.value = reply.translatedText;
      $('copy').disabled = !result.value;
      detected = reply.detectedLanguage?.language;
      if (detected) $('detected').textContent = t('Detected')+' · '+names.of(detected);
      swapState();
      $('alts').replaceChildren();
      for (const option of reply.alternatives || []) {
        const button = document.createElement('button');
        const text = document.createElement('span');
        text.dir = 'auto';
        text.textContent = option;
        button.append(text, icon('arrow'));
        button.onclick = () => { [text.textContent, result.value] = [result.value, text.textContent]; };
        $('alts').append(button);
      }
      $('options').hidden = !$('alts').childElementCount;
      message(detected === target.value ? 'Choose a different target language.' : '');
    }
  } catch {
    if (id === requestNumber) message(failure,true);
  } finally {
    if (id === requestNumber) action.disabled = false;
  }
}
for (const name of ['text','files']) $(name).onclick = () => {
  if (mode === name) return;
  mode = name;
  $('writing').hidden = mode !== 'text';
  $('documents').hidden = mode !== 'files';
  for (const id of ['text','files']) $(id).setAttribute('aria-pressed',mode===id);
  schedule();
};
input.oninput = source.onchange = target.onchange = schedule;
input.onkeydown = event => {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) { event.preventDefault(); translate(); }
};
$('translate').onclick = $('send').onclick = translate;
$('clear').onclick = () => { input.value = ''; input.focus(); update(); };
$('swap').onclick = () => {
  const old = source.value === 'auto' ? detected : source.value;
  source.value = target.value;
  target.value = old;
  if (mode === 'text' && result.value) input.value = result.value;
  schedule();
};
async function copy(button, value) {
  const label = button.querySelector('span');
  try {
    await navigator.clipboard.writeText(value);
    label.textContent = t('Copied');
    setTimeout(() => { label.textContent = t(label.dataset.l); },1600);
  } catch {
    if (button === $('copy')) result.select();
    else window.getSelection().selectAllChildren($('example'));
    if (button === $('copy')) message('Copy failed. Select the text and copy it manually.',true);
    else label.textContent = de ? 'Markiert' : 'Selected';
    setTimeout(() => { label.textContent = t(label.dataset.l); },2500);
  }
}
$('copy').onclick = () => copy($('copy'),result.value);
function choose(file) {
  if (file && (!file.size || file.size > 20000000 || !formats.some(f=>file.name.toLowerCase().endsWith(f)))) {
    message('Choose a supported file up to 20 MB.',true);
    return;
  }
  selected = file;
  update();
}
$('choose').onclick = () => $('upload').click();
$('upload').onchange = e => { choose(e.target.files[0]); e.target.value = ''; };
$('remove').onclick = () => choose(null);
$('drop').ondragover = e => { e.preventDefault(); $('drop').classList.add('over'); };
$('drop').ondragleave = () => $('drop').classList.remove('over');
$('drop').ondrop = e => {
  e.preventDefault();
  $('drop').classList.remove('over');
  choose(e.dataTransfer.files[0]);
};

function show(section, title) {
  for (const name of ['list','terms','docs']) $(name).hidden = name !== section;
  $('heading').textContent = t(title);
  $('dialog').showModal();
}
$('close').onclick = () => $('dialog').close();
$('languages').onclick = () => show('list','Installed languages');
$('api').onclick = () => show('docs','Local API');
function addEntry(from='', to='') {
  const row = document.createElement('div');
  row.className = 'entry';
  for (const [label,value] of [['Term',from],['Preferred translation',to]]) {
    const field = document.createElement('input');
    field.ariaLabel = field.placeholder = t(label);
    field.maxLength = 200;
    field.value = value;
    if (row.children.length) row.append(icon('arrow'));
    row.append(field);
  }
  const remove = document.createElement('button');
  remove.className = 'icon';
  remove.append(icon('close'));
  remove.ariaLabel = t('Remove term');
  remove.onclick = () => { row.remove(); $('add').disabled = false; };
  row.append(remove);
  $('entries').append(row);
  $('add').disabled = $('entries').childElementCount >= 200;
  row.firstElementChild.focus();
}
$('glossary').onclick = () => {
  $('validation').textContent = '';
  $('entries').replaceChildren();
  for (const [k,v] of Object.entries(glossary)) addEntry(k,v);
  if (!$('entries').childElementCount) addEntry();
  show('terms','Glossary');
};
$('add').onclick = () => addEntry();
$('apply').onclick = () => {
  const terms = Object.create(null);
  for (const row of $('entries').children) {
    const [a,b] = Array.from(row.querySelectorAll('input'),el=>el.value.trim());
    if (!a && !b) continue;
    if (!a || !b || a in terms) {
      $('validation').textContent = t('Enter both terms and use each source term once.');
      return;
    }
    terms[a] = b;
  }
  glossary = terms;
  $('count').textContent = Object.keys(terms).length;
  $('count').hidden = !Object.keys(terms).length;
  $('dialog').close();
  schedule();
};

let sample;
function example() {
  sample = {q:'Welcome to our home.',source:'en',target:languages.find(x=>x==='de') || languages.find(x=>x!=='en') || 'de'};
  $('example').textContent = 'const response = await fetch("/translate", {\n  method: "POST",\n  headers: {"Content-Type": "application/json"},\n  body: JSON.stringify({\n    q: "' + sample.q + '",\n    source: "en", target: "' + sample.target + '"\n  })\n});\nawait response.json()';
}
$('snippet').onclick = () => copy($('snippet'),$('example').textContent);
$('try').onclick = async () => {
  $('response').hidden = false;
  $('response').textContent = t('Translating…');
  try { $('response').textContent = JSON.stringify(await post('/translate',sample),null,2); }
  catch { $('response').textContent = t(failure); }
};
example();
start();
