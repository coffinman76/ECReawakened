// Reawakened Pro: adds the data server address and the check and download buttons to the normal launcher page
// (ui/index.html, unchanged). Run once by pro/launcher_pro.py when the page has loaded. The buttons call ProLauncher
// actions; their output goes to the log.
(() => {
  'use strict';
  if (document.getElementById('pro')) return;
  // While the shared page is locked (ui/app.js: it failed to draw), only Stop runs; app.js says why in the log.
  const call = (name, value) => {
    if (typeof pageLocked !== 'undefined' && pageLocked) {
      log('The launcher could not show its state, so only saving the logs and stopping work now (see above).');
      return Promise.resolve(undefined);
    }
    return window.pywebview.api.action(name, value);
  };
  const buttons = [
    ['pro_check_assets', 'Check assets'], ['pro_download_assets', 'Download missing assets'],
    ['pro_check_masterdata', 'Check MasterData'], ['pro_download_masterdata', 'Download MasterData & LocalizeText'],
    ['pro_download_restored', 'Download restored files'],
  ];
  const fieldset = document.createElement('fieldset');
  fieldset.id = 'pro';
  const legend = document.createElement('legend');
  legend.textContent = 'Pro: game data and assets';
  fieldset.append(legend);
  // The data server: one base address; the files and the region come from it (engine/remote_data.py).
  const address = document.createElement('input');
  Object.assign(address, {id: 'pro-data-server', type: 'text', autocomplete: 'off', spellcheck: false,
                          placeholder: 'https://data.example.com/'});
  address.addEventListener('input', () => { address.dataset.edited = '1'; });
  const save = document.createElement('button');
  save.textContent = 'Save';
  save.addEventListener('click', async () => {
    const result = await call('pro_data_server', address.value.trim());
    if (result && result.ok) { address.value = result.address || ''; delete address.dataset.edited; }
  });
  const label = document.createElement('label');
  Object.assign(label, {htmlFor: 'pro-data-server', textContent: 'Data server'});
  const addressRow = document.createElement('div');
  addressRow.className = 'label-row';
  const addressSplit = document.createElement('div');
  addressSplit.className = 'split';
  addressSplit.append(address, save);
  addressRow.append(label, addressSplit);
  fieldset.append(addressRow);
  // Or an access key: the access server signs the data server's address for it (engine/data_access.py). Once saved
  // it is used in place of the address above. The key is never sent back to this page.
  const accessHint = document.createElement('p');
  accessHint.className = 'hint';
  const request = document.createElement('a');
  Object.assign(request, {href: '#', textContent: 'request access'});
  request.addEventListener('click', (event) => {
    event.preventDefault();
    call('pro_request_access', '');       // always EC Reawakened's sign-up page (pro/backend_pro.py)
  });
  accessHint.append('A data server is required. Enter your own address, or sign in with an access key (', request, ').');
  const server = document.createElement('input');
  Object.assign(server, {id: 'pro-access-server', type: 'text', autocomplete: 'off', spellcheck: false,
                         placeholder: 'https://access.example.com/'});
  const key = document.createElement('input');
  Object.assign(key, {id: 'pro-access-key', type: 'password', autocomplete: 'off', spellcheck: false});
  const region = document.createElement('select');
  region.id = 'pro-access-region';
  for (const [value, text] of [['gl', 'Global'], ['jp', 'Japan']]) region.append(new Option(text, value));
  for (const field of [server, key, region]) field.addEventListener('input', () => { server.dataset.edited = '1'; });
  const accessSave = document.createElement('button');
  accessSave.textContent = 'Save';
  accessSave.addEventListener('click', async () => {
    const result = await call('pro_access',
      {server: server.value.trim(), key: key.value.trim(), region: region.value});
    if (result && result.ok) { key.value = ''; delete server.dataset.edited; }
  });
  const forget = document.createElement('button');
  forget.textContent = 'Forget';
  forget.addEventListener('click', async () => {
    const result = await call('pro_access', {server: ''});
    if (result && result.ok) { server.value = key.value = ''; delete server.dataset.edited; }
  });
  const accessStatus = document.createElement('p');
  accessStatus.className = 'hint';
  accessStatus.id = 'pro-access-status';
  const rows = [['pro-access-server', 'Access server', [server]], ['pro-access-key', 'Access key', [key]],
                ['pro-access-region', 'Edition', [region, accessSave, forget]]];
  fieldset.append(accessHint);
  for (const [id, text, fields] of rows) {
    const row = document.createElement('div');
    row.className = 'label-row';
    const name = document.createElement('label');
    Object.assign(name, {htmlFor: id, textContent: text});
    const split = document.createElement('div');
    split.className = 'split';
    split.append(...fields);
    row.append(name, split);
    fieldset.append(row);
  }
  fieldset.append(accessStatus);
  let access = {};
  const row = document.createElement('div');
  row.className = 'split';
  for (const [action, label] of buttons) {
    const button = document.createElement('button');
    button.dataset.pro = action;
    button.textContent = label;
    button.disabled = true;
    button.addEventListener('click', () => {
      // Game data from an access key comes in the chosen edition: downloading it is how the edition changes.
      if (action === 'pro_download_masterdata' && access.key_saved && access.installed_region
          && access.installed_region !== access.region
          && !window.confirm(`Download ${access.region === 'jp' ? 'Japan' : 'Global'} game data? It replaces the `
                             + `installed ${access.installed_region === 'jp' ? 'Japan' : 'Global'} game data.`)) return;
      call(action);
    });
    row.append(button);
  }
  const stop = document.createElement('button');
  stop.id = 'pro-stop';                 // stays usable while the shared page is locked (ui/app.js)
  stop.textContent = 'Stop';
  stop.disabled = true;
  stop.addEventListener('click', () => window.pywebview.api.action('pro_stop'));
  row.append(stop);
  // The same Stop on the busy overlay, which covers this one while a script runs (ui/app.js busyStop).
  const overlayStop = busyStop('pro-busy-stop', () => window.pywebview.api.action('pro_stop'));
  const hint = document.createElement('p');
  hint.className = 'hint';
  hint.textContent = 'The checks run offline. The downloads use the access key when one is saved, otherwise the data server above (its edition, Global or Japan, comes from the server): asset files go to gameassets\\blobs\\by-md5, MasterData and LocalizeText to gameassets, restored files (ones the publisher pulled, such as the REBIRTH battle movies) to gameassets\\restored. Stop the server first.';
  fieldset.append(row, document.getElementById('optional-content'), hint);
  document.getElementById('log').before(fieldset);

  let state = {};
  async function poll() {
    try {
      state = await window.pywebview.api.pro_state();
      access = state.access || {};
      const source = state.data_server || access.key_saved;
      for (const button of row.querySelectorAll('[data-pro]'))
        button.disabled = !state.free || (button.dataset.pro.includes('download') && !source);
      stop.disabled = !state.job;
      overlayStop.hidden = !state.job;
      save.disabled = !state.free;
      accessSave.disabled = forget.disabled = !!state.job;
      forget.disabled ||= !access.key_saved;
      if (document.activeElement !== address && !address.dataset.edited) address.value = state.data_server || '';
      if (!server.dataset.edited && ![server, key, region].includes(document.activeElement)) {
        server.value = access.server || '';
        region.value = access.region || 'gl';
      }
      key.placeholder = access.key_saved ? 'Saved (type a new key to replace it)' : '';
      const lines = [];
      if (access.key_saved) lines.push(access.message || 'Access key saved. The downloads sign in with it.');
      if (access.key_saved && state.data_server) lines.push('It is used in place of the data server above.');
      if (access.key_saved && access.installed_region && access.installed_region !== access.region)
        lines.push(`The installed game data is ${access.installed_region === 'jp' ? 'Japan' : 'Global'}: asset `
                   + 'downloads use it. Download MasterData & LocalizeText to switch editions.');
      accessStatus.textContent = lines.join(' ');
    } catch (error) { /* the window is closing */ }
    setTimeout(poll, 1000);
  }
  poll();
})();
