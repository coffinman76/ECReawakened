'use strict';
const $ = id => document.getElementById(id);
let state = null, sequence = 0, operating = false, logLines = [];
const extensions = [];     // render(state, busy) of an edition's page script (pro/ui, mobile/ui), run after render
let pageError = '';        // the last page script error logged, so a refresh every second doesn't repeat it
let pageLocked = false;    // the shared page failed to draw: only the recovery actions below run (see render)
let lockedControls = [];   // what lockControls made inert: usable again once a status draws cleanly
// What stays usable while the page is locked: saving the logs and stopping things, which
// is always safe and which Save logs needs first on Android. pro/ui/pro.js checks pageLocked for its own buttons.
const RECOVERY_CONTROLS = ['[data-action="save_logs"]', '#stop', '#android-download', '#android-fetch-data',
                          '#android-restored-download', '#pro-stop', '#pro-busy-stop', '#mobile-restored',
                          '#mobile-gamedata', '#mobile-index', '#mobile-assets', '#mobile-busy-stop', '#content-stop', '#content-alphreid-stop', '#content-infantry-stop', '#content-matriarch-stop', '#content-crimson-stop', '#content-academy-stop', '#content-embodiment-stop', '#content-inline-stop', '#content-busy-stop'];
const recovery = (name, value) => name === 'save_logs' || name === 'stop' || name === 'pro_stop' || name === 'content_stop'
  || (name === 'android_download' && value === true)
  || ((name === 'data_download' || name === 'restored_download') && value === false);

function log(text) {
  logLines.push(text);
  logLines = logLines.slice(-1000);
  const nearBottom = $('log').scrollHeight - $('log').scrollTop - $('log').clientHeight < 40;
  $('log').textContent = logLines.join('\n');
  if (nearBottom) $('log').scrollTop = $('log').scrollHeight;
}

function options(element, items, selected) {
  const signature = JSON.stringify(items);
  if (element.dataset.options !== signature) {
    element.replaceChildren(...items.map(([value, label]) => {
      const option = document.createElement('option');
      option.value = value; option.textContent = label; return option;
    }));
    element.dataset.options = signature;
  }
  if (selected !== undefined) element.value = selected;
}

// A page script error is logged once and the rest of the page still renders: render runs on every refresh and
// inside act, so an error escaping it would leave the page on "Working…" with every button ignored.
// When the shared page itself fails to draw, which buttons may be used is unknown (it may have stopped half way,
// with Start enabled while the server runs). Then the page is locked until a status draws cleanly: act runs only the
// recovery actions, every other control is made inert (not disabled, so an edition's own poll, such as Pro's, can't
// undo the lock, and the lock leaves the edition's disabled states alone), open dialogs close, and the footer says
// what to do.
function render() {
  if (!state) return;
  for (const control of lockedControls) control.inert = false;
  lockedControls = [];
  pageLocked = false;
  const busy = operating || state.busy || !state.data_ready;
  const errors = [];
  let broken = false;
  try { renderPage(busy); } catch (error) { errors.push(error); broken = true; }
  for (const extend of extensions) {
    try { extend(state, busy); } catch (error) { errors.push(error); }
  }
  if (broken) lockControls();
  const text = errors.map(error => `Page error: ${error && error.message || error}`).join('\n');
  if (text && text !== pageError) log(text);
  pageError = text;
}

// A Stop for work an edition's page started that keeps the launcher busy (Pro's scripts, Mobile's Download restored
// files): on Windows the busy overlay covers the page, so this button sits on the overlay itself. The page script
// shows it (hidden = false) while its work runs; it calls the window's API directly, as the page's own Stop does.
function busyStop(id, onClick) {
  const button = Object.assign(document.createElement('button'), {id, type: 'button', textContent: 'Stop', hidden: true});
  button.addEventListener('click', onClick);
  const overlay = $('busy');
  ((overlay && overlay.querySelector('.busy-box')) || overlay || document.body).append(button);
  return button;
}

function lockControls() {
  pageLocked = true;
  const keep = new Set(RECOVERY_CONTROLS.map(selector => document.querySelector(selector)));
  for (const tag of ['button', 'input', 'select', 'summary', 'a']) {
    for (const control of document.querySelectorAll(tag)) {
      if (keep.has(control) || control.inert) continue;
      control.inert = true;
      lockedControls.push(control);
    }
  }
  for (const dialog of document.querySelectorAll('dialog')) if (dialog.open) dialog.close();
  // Missing markup (a page script that doesn't match ui/index.html) must not stop the recovery itself.
  const footer = $('operation'), overlay = $('busy');
  if (footer) footer.textContent = document.getElementById('phone-data')
    ? 'The app could not show its state (see the log). Stop the server, use Save logs, then restart the app.'
    : 'The launcher could not show its state (see the log). Save the logs, then restart the launcher.';
  if (overlay) overlay.hidden = true;      // the log and the recovery buttons stay in view
}

function renderPage(busy) {
  for (const button of document.querySelectorAll('[data-action]')) button.disabled = busy;
  const selection = $('accounts').value, kept = state.accounts.some(a => a.id === selection);
  options($('accounts'), state.accounts.map(a => [a.id, `${a.id === state.active ? '▶ ' : ''}${a.name || '(no name yet)'}   ${a.id}`]), kept ? selection : state.active || '');
  $('use').hidden = state.accounts.length < 2;
  $('use').disabled = busy || state.game_running || !$('accounts').value;
  $('remove').hidden = !state.accounts.length;
  $('export').hidden = !state.accounts.length;
  $('export').disabled = busy || !$('accounts').value;
  $('remove').disabled = busy || state.running || state.game_running || !$('accounts').value;
  $('data-folder').textContent = state.data_folder || '';
  $('server-state').textContent = state.server;
  $('region').textContent = `Region: ${state.region === 'jp' ? 'Japan' : 'Global'}`;
  $('start').disabled = busy || state.running || !state.client_data.ready;
  $('stop').disabled = busy || !state.running;
  $('play').disabled = busy || !state.ready || state.game_running;
  options($('season'), [['0', 'None (all ended)'], ...state.seasons.map(s => [String(s.id), s.label])], state.season);
  $('season').disabled = busy || state.running;
  options($('guild-battle'), [['0', 'None (all ended)'], ...state.guild_battles.map(g => [String(g.id), g.label])], state.guild_battle);
  $('guild-battle').disabled = busy || state.running;
  options($('farm-visitor'), [['0', 'Default (Mog)'], ...(state.farm_visitors || []).map(v => [String(v.id), v.label])], state.farm_visitor || '0');
  $('farm-visitor').disabled = busy || state.running;
  renderRebalancing(state.rebalancing || {on: false, groups: []}, busy || state.running);
  $('detailed-logging').checked = state.detailed_logging === true;
  $('detailed-logging').disabled = busy || state.running;
  $('startup-test').hidden = !(state.platform === 'android' && state.detailed_logging === true);   // a phone-only test
  $('startup-test').value = state.startup_test || '';
  $('startup-test').disabled = busy || state.running;
  const currentIP = $('ip').value;
  options($('ip'), state.network.addresses.map(ip => [ip, ip]), state.network.addresses.includes(currentIP) ? currentIP : state.network.addresses[0]);
  $('game-info').textContent = state.game;
  const clientData = state.client_data;
  $('client-data-find').disabled = busy || state.running;
  $('client-data-source').disabled = busy || state.running;
  $('client-data-find').textContent = clientData.running ? 'Finding files…' : 'Find MasterData & LocalizeText';
  $('client-data-folder').textContent = clientData.source ? `Source: ${clientData.source}` : 'Searches gameassets, your Documents player folders, and the game installation.';
  $('client-data-info').textContent = clientData.label;
  $('protect').textContent = state.copy ? 'Protected' : 'Protect…';
  $('protect').disabled = busy || state.running || state.game_running || state.copy || !state.installed;
  $('use-copy').textContent = state.copy ? 'Change folder…' : 'Use a copy…';
  $('use-copy').disabled = busy || state.running || state.game_running;
  $('operation').textContent = !state.data_ready ? 'Setting up…' : busy ? 'Working…' : '';
  $('busy').hidden = !busy || state.platform === 'darwin';     // Mac: no overlay, so a stalled or failed setup shows its log
  if (busy) {
    $('busy-title').textContent = !state.data_ready ? 'Setting up Reawakened…'
      : state.client_data.running ? 'Checking game data…' : 'Working…';
    $('busy-detail').textContent = (logLines[logLines.length - 1] || '').slice(0, 160);
  }
  const steamGame = !state.platform || state.platform === 'win32';     // the Steam game runs on Windows only
  $('steam-row').hidden = !steamGame;
  $('game-info').hidden = !steamGame;
  $('game-legend').textContent = steamGame ? '3. Steam game' : '3. Game data';
  renderUpdate();
}

// The new-version notice (engine/update_check.py, through engine/gameplay_options.py status): a newer public release
// than this build, with a link to its page and Dismiss, which hides it until a later release. Notify only: nothing is
// downloaded. Its box turns the daily check off; neither needs the server stopped.
function renderUpdate() {
  const update = state.update_check !== false && state.update && state.update.latest ? state.update : null;
  $('update').hidden = !update;
  if (update) $('update-text').textContent = `${update.latest} is out (you have ${update.current}).`;
  $('update-check').checked = state.update_check !== false;
}

// ECR Rebalancing: one box, and in its dialog the groups of changes (tools/launcher_backend.py lists them from the
// engine's recipe), each with a box of its own and a picker for each change with a choice. Only usable while the box
// is ticked and the server is stopped.
function renderRebalancing(rebalancing, locked) {
  $('rebalancing').checked = rebalancing.on;
  $('rebalancing').disabled = locked;
  const groups = rebalancing.groups;
  const signature = JSON.stringify(groups.map(g => [g.id, g.name, g.changes, g.choices.map(c => [c.id, c.label, c.options])]));
  if ($('rebalancing-groups').dataset.signature !== signature) {
    $('rebalancing-groups').replaceChildren(...groups.map(group => {
      const box = document.createElement('input'), name = document.createElement('label');
      box.type = 'checkbox';
      box.dataset.group = group.id;
      box.addEventListener('change', () => act('rebalancing_group', [group.id, box.checked]));
      name.className = 'check group-name';
      name.append(box, ` ${group.name}`);
      const list = document.createElement('div');      // one line per change: its name, opened for the details
      list.className = 'rebalancing-changes';
      list.append(...group.changes.map(change => {
        const item = document.createElement('details'), title = document.createElement('summary'),
              text = document.createElement('p');
        title.textContent = change.name;
        text.textContent = change.text;
        item.append(title, text);
        return item;
      }));
      const section = document.createElement('section');
      section.className = 'rebalancing-group';
      section.append(name, list, ...group.choices.map(choice => {
        const select = document.createElement('select');
        select.dataset.change = choice.id;
        select.setAttribute('aria-label', choice.label);
        select.addEventListener('change', () => act('rebalancing_choice', [choice.id, select.value]));
        return select;
      }));
      return section;
    }));
    $('rebalancing-help').title = ['Off: the game as it was at the end. On:', ...groups.map(g =>
      `${g.name}: ${g.changes.map(c => c.name).join(', ')}`)].join('\n');
    $('rebalancing-groups').dataset.signature = signature;
  }
  for (const group of groups) {
    const box = $('rebalancing-groups').querySelector(`[data-group="${group.id}"]`);
    box.checked = group.on;
    box.disabled = locked || !rebalancing.on;
    for (const choice of group.choices) {
      const select = $('rebalancing-groups').querySelector(`[data-change="${choice.id}"]`);
      options(select, choice.options.map(([value, label]) => [value, `${choice.label}: ${label}`]), choice.value);
      select.disabled = locked || !rebalancing.on || !group.on;
    }
  }
  $('rebalancing-options').textContent = `Groups & options (${groups.filter(g => g.on).length}/${groups.length})…`;
}

async function refresh() {
  try {
    const next = await window.pywebview.api.status(sequence);
    if (next.error) { log(next.error); return; }
    state = next;
    for (const message of state.messages) { sequence = Math.max(sequence, message.id); log(message.text); }
    render();
  } catch (error) { log(String(error)); }
}

// -> the action's answer (undefined when another action is still running, the page is locked, or the call failed).
async function act(name, value) {
  if (operating) return undefined;
  const refused = () => {
    if (!pageLocked || recovery(name, value)) return false;
    log('The launcher could not show its state, so only saving the logs and stopping work now (see above).');
    return true;
  };
  if (refused()) return undefined;
  operating = true;
  try {
    render();
    if (refused()) return undefined;        // drawing the busy page can be what fails and locks it
    return await window.pywebview.api.action(name, value);
  } catch (error) {
    log(String(error));
    return undefined;
  } finally {
    operating = false;
    await refresh();
  }
}

for (const button of document.querySelectorAll('[data-action]')) {
  button.addEventListener('click', () => {
    $('connection').open = false;
    const name = button.dataset.action;
    act(name, ['use', 'remove', 'export_account'].includes(name) ? $('accounts').value : button.dataset.pack || null);
  });
}
const contentBusyStop = busyStop('content-busy-stop', () => act('content_stop'));
const contentTabs = [...$('content-tabs').querySelectorAll('[role="tab"]')];
function selectContentTab(selected) {
  for (const tab of contentTabs) {
    const active = tab === selected;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    $(tab.getAttribute('aria-controls')).hidden = !active;
  }
  $('content-packs').scrollTop = 0;
}
for (const tab of contentTabs) {
  tab.addEventListener('click', () => selectContentTab(tab));
  tab.addEventListener('keydown', event => {
    const index = contentTabs.indexOf(tab);
    let next;
    switch (event.key) {
      case 'ArrowLeft': next = (index + contentTabs.length - 1) % contentTabs.length; break;
      case 'ArrowRight': next = (index + 1) % contentTabs.length; break;
      case 'Home': next = 0; break;
      case 'End': next = contentTabs.length - 1; break;
      default: return;
    }
    event.preventDefault();
    selectContentTab(contentTabs[next]);
    contentTabs[next].focus();
  });
}
$('content-open').addEventListener('click', () => {
  if (!pageLocked && !operating && !state?.busy && state?.optional_content?.supported) {
    $('content-dialog').showModal();
    contentTabs.find(tab => tab.getAttribute('aria-selected') === 'true').focus();
  }
});
$('content-close').addEventListener('click', () => $('content-dialog').close());
extensions.push((current, busy) => {
  const content = current.optional_content;
  $('optional-content').hidden = !content?.supported;
  if (!content?.supported) {
    if ($('content-dialog').open) $('content-dialog').close();
    return;
  }
  const job = content.job || {};
  const other = Boolean(current.download?.running || current.data_download?.running);
  const locked = busy || current.running || other || job.running || !current.client_data?.ready;
  $('content-open').disabled = busy || other || Boolean(job.running);
  const packs = new Map((content.packs || [content]).map(pack => [pack.id || 'sailor-barret', pack]));
  for (const [id, prefix] of [['sailor-barret', 'content'], ['alphreids-regalia', 'content-alphreid'], ['seventh-infantry-disguise', 'content-infantry'], ['wall-market-matriarch', 'content-matriarch'], ['crimson-winged-soldier', 'content-crimson'], ['lucia-academy', 'content-academy'], ['lucia-turks-marksman-attire', 'content-turks-marksman-attire'], ['lucia-crimson-regimental-coat', 'content-crimson-regimental-coat'], ['lucia-corel-gym-wear', 'content-corel-gym-wear'], ['embodiment-of-darkness', 'content-embodiment'], ['wall-market-modest-dress', 'content-modest'], ['wall-market-charming-dress', 'content-charming'], ['wall-market-agile-dress', 'content-agile'], ['wall-market-alluring-dress', 'content-alluring'], ['wall-market-minimalist-dress', 'content-minimalist'], ['wall-market-opulent-dress', 'content-opulent'], ['tifa-gilded-rosa-gown', 'content-gilded-rosa'], ['zack-seventh-high-rebel', 'content-rebel'], ['vincent-clockwork-gunman', 'content-clockwork'], ['cid-highwind-legacy', 'content-highwind'], ['cloud-seventh-infantry-captain', 'content-infantry-captain'], ['tifa-seventh-infantry-trooper', 'content-infantry-trooper'], ['tifa-majestic-glamour', 'content-majestic-glamour'], ['tifa-avalanche-sapper-gear', 'content-avalanche-sapper-gear'], ['tifa-gilded-honeygirl', 'content-tifa-gilded-honeygirl'], ['aerith-seventh-infantry-medic', 'content-infantry-medic'], ['matt-tactical-operator-armor', 'content-tactical-operator'], ['matt-shinra-8-captains-uniform', 'content-shinra-8-captains-uniform'], ['matt-tactical-operatives-suit', 'content-tactical-operatives-suit'], ['matt-honeybee-cabaret-suit', 'content-honeybee-cabaret-suit'], ['glenn-galactic-savior-armor', 'content-galactic-savior'], ['glenn-chocobo-wrangler', 'content-chocobo-wrangler'], ['cait-sith-tri-elemental-puppet', 'content-tri-elemental-puppet'], ['cait-sith-fools-regalia', 'content-fools-regalia'], ['angeal-soldier-first-class-white-wing', 'content-angeal-white-wing'], ['yuffie-crimson-shadow-shinobi', 'content-crimson-shadow-shinobi'], ['sephiroth-covert-operative-attire', 'content-covert-operative-attire'], ['sephiroth-yorha-type-51-attire', 'content-yorha-type-51-attire'], ['vincent-shinra-executive-attire', 'content-shinra-executive-attire'], ['sephiroth-one-winged-angel', 'content-one-winged-angel'], ['angeal-phantom-guardian', 'content-phantom-guardian'], ['angeal-turks-bulwark-suit', 'content-turks-bulwark-suit'], ['angeal-rhadoran-vanguard', 'content-rhadoran-vanguard'], ['angeal-kalm-innkeepers-attire', 'content-kalm-innkeepers-attire'], ['sephiroth-phantom-prodigy', 'content-phantom-prodigy'], ['yuffie-wro-scout-attire', 'content-wro-scout-attire'], ['yuffie-summer-orange', 'content-summer-orange'], ['yuffie-undercover-operative', 'content-undercover-operative'], ['cloud-ocean-chocobo', 'content-ocean-chocobo'], ['cloud-soldier-first-class', 'content-soldier-first-class'], ['cloud-wild-surf', 'content-wild-surf'], ['zack-investigation-division-rogue', 'content-investigation-division-rogue'], ['zack-honeybee-impresario', 'content-honeybee-impresario'], ['zack-elite-public-security', 'content-elite-public-security'], ['vincent-corel-outlaw', 'content-corel-outlaw'], ['aerith-floral-delight', 'content-floral-delight'], ['aerith-gilded-honeygirl', 'content-gilded-honeygirl'], ['aerith-sector-5-sundress', 'content-sector-5-sundress'], ['cid-enforcers-tailored-suit', 'content-enforcers-tailored-suit'], ['bandaged-blade', 'content-bandaged-blade'], ['twin-stinger-cloud', 'content-twin-stinger-cloud'], ['slipstream-saber', 'content-slipstream-saber'], ['twin-stinger-zack', 'content-twin-stinger-zack'], ['crescent-sickle', 'content-crescent-sickle'], ['excalipoor', 'content-excalipoor'], ['bandits-scimitar', 'content-bandits-scimitar'], ['resounding-megaphone', 'content-resounding-megaphone'], ['iron-megaphone', 'content-iron-megaphone'], ['gilded-papillon', 'content-gilded-papillon'], ['riot-suppressor', 'content-riot-suppressor'], ['renos-em-rod', 'content-renos-em-rod'], ['sailors-hook', 'content-sailors-hook'], ['iwatooshi', 'content-iwatooshi'], ['executives-shotgun', 'content-executives-shotgun'], ['wall-market-double-barrel', 'content-wall-market-double-barrel'], ['savage-dagger', 'content-savage-dagger'], ['cacstar', 'content-cacstar'], ['rekka', 'content-rekka']]) {
    const pack = packs.get(id) || {};
    const ownJob = Boolean(job.running && (job.pack || 'sailor-barret') === id);
    $(prefix + '-check').disabled = locked;
    $(prefix + '-install').disabled = locked || !pack.available;
    $(prefix + '-install').textContent = pack.installed ? pack.repair ? 'Repair' : pack.update ? 'Update' : 'Repair / reinstall' : 'Install';
    $(prefix + '-stop').hidden = !ownJob;
    $(prefix + '-stop').disabled = !ownJob || Boolean(job.stopping) || operating;
    const size = pack.download_bytes ? `${(pack.download_bytes / 1024 ** 2).toFixed(1)} MB` : '';
    const local = pack.installed ? pack.repair ? 'Needs repair for this host' : `Installed${pack.revision ? `  -  version ${pack.revision}` : ''}` : 'Not installed';
    const offered = pack.available ? `${pack.update ? 'Update available' : 'Available'}${size ? `  -  ${size}` : ''}` : 'Check availability using your configured source';
    const lines = [local, offered];
    if (pack.problem) lines.push(pack.problem);
    if (ownJob) lines.push(job.stopping ? 'Stopping...' : job.phase || 'Working...');
    if (job.total_bytes && ownJob) lines.push(`${((job.bytes || 0) / 1024 ** 2).toFixed(1)} / ${(job.total_bytes / 1024 ** 2).toFixed(1)} MB`);
    if (job.error && (job.pack || 'sailor-barret') === id) lines.push(job.error);
    $(prefix + '-status').textContent = lines.join('  -  ');
  }
  $('content-inline-stop').hidden = !job.running;
  $('content-inline-stop').disabled = !job.running || Boolean(job.stopping) || operating;
  const overlayStop = contentBusyStop;
  overlayStop.hidden = !job.running;
  overlayStop.disabled = !job.running || Boolean(job.stopping);
  if (job.running) {
    $('busy-title').textContent = 'Optional content';
    $('busy-detail').textContent = job.stopping ? 'Stopping...' : job.phase || 'Working...';
  }
});
$('accounts').addEventListener('change', render);
$('season').addEventListener('change', () => act('season', $('season').value));
$('guild-battle').addEventListener('change', () => act('guild_battle', $('guild-battle').value));
$('farm-visitor').addEventListener('change', () => act('farm_visitor', $('farm-visitor').value));
$('rebalancing').addEventListener('change', () => act('rebalancing', $('rebalancing').checked));
$('rebalancing-help').addEventListener('click', () => $('rebalancing-info').showModal());
$('detailed-logging').addEventListener('change', () => act('detailed_logging', $('detailed-logging').checked));
$('startup-test').addEventListener('change', () => act('startup_test', $('startup-test').value));
$('detailed-logging-help').addEventListener('click', () => $('detailed-logging-info').showModal());
$('detailed-logging-info-close').addEventListener('click', () => $('detailed-logging-info').close());
$('rebalancing-info-close').addEventListener('click', () => $('rebalancing-info').close());
$('rebalancing-options').addEventListener('click', () => $('rebalancing-dialog').showModal());
$('update-check').addEventListener('change', () => act('update_check', $('update-check').checked));
$('update-open').addEventListener('click', () => { if (state && state.update) act('open_release', state.update.tag); });
$('update-dismiss').addEventListener('click', () => { if (state && state.update) act('update_dismiss', state.update.latest); });
$('rebalancing-close').addEventListener('click', () => $('rebalancing-dialog').close());
$('dns').addEventListener('click', async () => {
  $('connection').open = false;
  if (!$('ip').value || !state) { log('No LAN address found. Connect to your local network and refresh IP addresses.'); return; }
  try {
    await navigator.clipboard.writeText(state.network.hosts.map(host => `${$('ip').value} ${host}`).join('\r\n') + '\r\n');
    log('DNS rewrites copied. Use this PC’s LAN address in your phone connector.');
  } catch (error) { log(`Could not copy DNS rewrites: ${error}`); }
});
window.addEventListener('pywebviewready', async () => {
  await window.pywebview.api.initialize();
  await refresh();
  async function poll() { await refresh(); setTimeout(poll, 1000); }
  setTimeout(poll, 1000);
});
