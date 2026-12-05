// Reawakened Mobile Edition: adds the phone setup button and dialog, the data server row (an address and Save, as the
// Android app's Asset server), the access key rows and the downloads (game data, the asset lists, one phone
// platform's asset files, restored files) to the normal launcher page (ui/index.html, unchanged; its styles are in ui/styles.css, as the page's CSP allows no
// inline style). Run once by mobile/launcher_mobile.py when the page has loaded. Uses app.js's $, state, act and log.
(() => {
  'use strict';
  if (document.getElementById('phone')) return;
  const make = (tag, props = {}, ...children) => {
    const element = Object.assign(document.createElement(tag), props);
    element.append(...children);
    return element;
  };
  const para = (...children) => make('p', {}, ...children);
  const code = text => make('code', {textContent: text});
  const bold = text => make('b', {textContent: text});

  document.title = 'Ever Crisis: Reawakened — Mobile Edition';
  document.querySelector('header').append(make('span', {className: 'edition', textContent: 'Mobile Edition'}));
  // Guild battles need the PC game's patch (tools/scoreboss.py patch_guild_practice); phones have none yet.
  $('guild-battle').closest('.label-row').hidden = true;

  // Connection: Phone setup… next to Start/Stop, and the data server row under the LAN IP.
  const phone = make('button', {id: 'phone', textContent: 'Phone setup…'});
  $('stop').after(phone);
  const cdn = make('input', {id: 'cdn', type: 'text', spellcheck: false, autocomplete: 'off'});
  const save = make('button', {id: 'cdn-save', textContent: 'Save'});
  const help = make('button', {id: 'cdn-help', className: 'help', textContent: '?'});
  help.setAttribute('aria-label', 'What is the data server?');
  const info = make('p', {id: 'cdn-info', className: 'hint'});
  // Or an access key: the access server signs the data server's address for it (engine/data_access.py), for the
  // installed game data's edition. Once saved it is used in place of the address above. The key is never sent back.
  const accessServer = make('input', {id: 'access-server', type: 'text', spellcheck: false, autocomplete: 'off',
                                      placeholder: 'https://access.example.com/'});
  const accessKey = make('input', {id: 'access-key', type: 'password', spellcheck: false, autocomplete: 'off'});
  // The edition Download game data gets with the access key (Global or Japan), as Pro's picker: downloading game data
  // is how the edition changes. With a typed address the edition is the data server's own.
  const accessRegion = make('select', {id: 'access-region'});
  accessRegion.setAttribute('aria-label', 'Edition');
  accessRegion.append(new Option('Global', 'gl'), new Option('Japan', 'jp'));
  const accessSave = make('button', {id: 'access-save', textContent: 'Save'});
  const accessForget = make('button', {id: 'access-forget', textContent: 'Forget'});
  const request = make('a', {href: '#', textContent: 'request access'});
  const accessInfo = make('p', {id: 'access-info', className: 'hint', role: 'status'});
  // The downloads, as Pro's and the Android app's (engine/remote_data.py; mobile/backend_mobile.py DOWNLOADS): game
  // data (MasterData and LocalizeText), the asset lists (phones' and Steam's), the asset files of the platform picked, and restored
  // files (ones the publisher pulled, into gameassets\restored for every installed asset list). One runs at a time,
  // with the server stopped; its button turns into its Stop.
  const labels = {gamedata: 'Download game data', index: 'Download asset lists', assets: 'Download assets',
                  restored: 'Download restored files'};
  const downloads = Object.fromEntries(Object.entries(labels).map(([kind, text]) =>
    [kind, make('button', {id: `mobile-${kind}`, textContent: text})]));
  const restored = downloads.restored;
  const phonePick = make('select', {id: 'mobile-assets-platform'});
  phonePick.setAttribute('aria-label', 'Which platform\'s asset files');
  // Steam too, as in Pro, where the Steam game runs (Windows): files its own download cache has are skipped.
  const steamOption = new Option('Steam', 'steam');
  phonePick.append(new Option('Android', 'android'), new Option('iPhone & iPad', 'ios'), steamOption);
  const restoredInfo = make('p', {id: 'mobile-restored-info', className: 'hint'});
  const stopDownload = () => window.pywebview.api.action('mobile_download', false);
  // Its Stop on the busy overlay too, which covers the page while a download runs (ui/app.js busyStop).
  const overlayStop = busyStop('mobile-busy-stop', stopDownload);
  const ipRow = $('ip').closest('.label-row');
  ipRow.after(make('div', {className: 'label-row'},
    make('span', {className: 'label-help'}, make('label', {htmlFor: 'cdn', textContent: 'Data server'}), help),
    make('div', {className: 'split'}, cdn, save)), info,
    make('p', {className: 'hint'}, 'Or sign in with an access key (', request, ').'),
    make('div', {className: 'label-row'}, make('label', {htmlFor: 'access-server', textContent: 'Access server'}),
      accessServer),
    make('div', {className: 'label-row'}, make('label', {htmlFor: 'access-key', textContent: 'Access key'}),
      make('div', {className: 'cdn-row'}, accessKey, accessSave, accessForget)),
    make('div', {className: 'label-row'}, make('label', {htmlFor: 'access-region', textContent: 'Edition'}),
      make('div', {className: 'split'}, accessRegion, make('span'))),
    accessInfo,
    make('div', {className: 'label-row'}, make('span', {textContent: 'Game data'}), make('div', {}, downloads.gamedata)),
    make('div', {className: 'label-row'}, make('span', {textContent: 'Asset lists'}), make('div', {}, downloads.index)),
    make('div', {className: 'label-row'}, make('label', {htmlFor: 'mobile-assets-platform', textContent: 'Assets'}),
      make('div', {className: 'split'}, phonePick, downloads.assets)),
    make('div', {className: 'label-row'}, make('span', {textContent: 'Restored files'}), make('div', {}, restored)),
    restoredInfo, $('optional-content'));

  const cdnDialog = make('dialog', {id: 'cdn-dialog'},
    make('h2', {textContent: 'Data server'}),
    para('Optional. When the game on a phone or this PC needs a file this PC doesn\'t have, Reawakened can fetch it from ',
         'a data server and keep a copy here. Each file is checked against the game\'s asset list before it is used.'),
    para('Enter the server\'s base address, such as ', code('https://data.example.com/'), ', if you know one: the same ',
         'address the other Reawakened launchers take. Files are found by checksum (', code('blobs/by-md5'), '); an older ',
         'file server that serves them by name works too. Reawakened doesn\'t come with an address and downloads nothing ',
         'unless you enter one.'),
    para('Leave it empty to use only the files on this PC: the Steam game\'s own downloads (including sound and video ',
         'phones can use too) and any game files stored here.'),
    para('With an access key, enter the ', bold('Access server'), ' and ', bold('Access key'), ' from your approval email ',
         'below and click Save: the data server then comes from the access server, and is used in place of an address. ',
         'No key yet? Click ', bold('request access'), '.'),
    para('The same address (or the access key) is where ', bold('Download game data'), ', ', bold('Download asset lists'),
         ', ', bold('Download assets'), ' and ', bold('Download restored files'), ' get their files. Stop the server ',
         'first. The asset files of one platform are tens of GB: Download assets says the size and the free space ',
         'first, and stops when the drive is too full.'),
    make('div', {className: 'dialog-buttons'}, make('button', {textContent: 'Close', onclick: () => cdnDialog.close()})));

  const urls = make('div', {id: 'phone-urls'});
  const stopped = make('p', {className: 'warn', textContent: 'Reawakened isn\'t started yet. Click Start first, or the page won\'t open.'});
  const phoneDialog = make('dialog', {id: 'phone-dialog'},
    make('h2', {textContent: 'Play on a phone or tablet'}),
    para('On the iPhone, iPad or Android phone, join the same Wi-Fi as this PC and open this address in its browser ',
         '(Safari on iPhone/iPad):'),
    urls, stopped,
    para('The page has the steps for each device:'),
    make('ul', {},
      make('li', {}, bold('iPhone/iPad:'), ' download this PC\'s profile, then install and trust it in Settings.'),
      make('li', {}, bold('Android:'), ' download the FF7EC Reawakened app, which patches the game for this PC.')),
    make('p', {className: 'hint', textContent: 'The browser warns that the connection isn\'t private, because the phone ' +
         'doesn\'t know this PC\'s certificate yet. That\'s expected here: choose Show Details → visit this website ' +
         '(iPhone/iPad) or Advanced → Proceed (Android). The page shows this PC\'s certificate fingerprint, so you can ' +
         'check it\'s yours.'}),
    make('div', {className: 'dialog-buttons'}, make('button', {textContent: 'Close', onclick: () => phoneDialog.close()})));
  document.body.append(cdnDialog, phoneDialog);

  function showPhone() {
    $('connection').open = false;
    const addresses = state ? state.network.addresses : [];
    const chosen = $('ip').value;
    const ordered = chosen ? [chosen, ...addresses.filter(ip => ip !== chosen)] : addresses;
    urls.replaceChildren(...(ordered.length ? ordered.map(ip => {
      const url = code(`https://${ip}/reawakened/`);
      const copy = make('button', {textContent: 'Copy'});
      copy.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(url.textContent); copy.textContent = 'Copied'; }
        catch (error) { log(`Could not copy the address: ${error}`); }
      });
      return make('div', {className: 'url-row'}, url, copy);
    }) : [make('p', {className: 'warn', textContent: 'No LAN address found. Connect this PC to your network and use ' +
                                                      'Connection options → Refresh IP addresses.'})]));
    stopped.hidden = !!(state && state.running);
    phoneDialog.showModal();
  }

  phone.addEventListener('click', showPhone);
  help.addEventListener('click', () => cdnDialog.showModal());
  cdn.addEventListener('input', () => { cdn.dataset.edited = '1'; });
  cdn.addEventListener('keydown', event => { if (event.key === 'Enter') save.click(); });
  save.addEventListener('click', async () => {
    delete cdn.dataset.edited;
    await act('cdn_host', cdn.value.trim());
  });
  for (const field of [accessServer, accessKey, accessRegion]) {
    field.addEventListener('input', () => { accessServer.dataset.edited = '1'; });
    field.addEventListener('keydown', event => { if (event.key === 'Enter') accessSave.click(); });
  }
  accessRegion.addEventListener('change', () => { accessServer.dataset.edited = '1'; });
  accessSave.addEventListener('click', async () => {
    const result = await act('mobile_access', {server: accessServer.value.trim(), key: accessKey.value.trim(),
                                               region: accessRegion.value});
    // Cleared only once saved: a refusal (busy, or a mistyped address) keeps what was typed.
    if (result && result.ok !== false) { accessKey.value = ''; delete accessServer.dataset.edited; }
  });
  accessForget.addEventListener('click', async () => {
    if (!window.confirm('Forget the access server and key on this PC?')) return;
    const result = await act('mobile_access', {server: ''});
    if (result && result.ok !== false) { accessServer.value = accessKey.value = ''; delete accessServer.dataset.edited; }
  });
  for (const [kind, button] of Object.entries(downloads)) {
    button.addEventListener('click', () => {
      // Stop goes straight to the launcher, as Pro's Stop does: it must work while the page shows busy.
      if (state?.phone?.download_job) { stopDownload(); return; }
      // Game data from an access key comes in the chosen edition: downloading it replaces the installed one (Pro).
      const access = state?.phone?.access || {};
      const name = region => region === 'jp' ? 'Japan' : 'Global';
      if (kind === 'gamedata' && access.key_saved && access.installed_region && access.installed_region !== access.region
          && !window.confirm(`Download ${name(access.region)} game data? It replaces the installed `
                             + `${name(access.installed_region)} game data.`)) return;
      act('mobile_download', kind === 'assets' ? {kind, platform: phonePick.value} : {kind});
    });
  }
  request.addEventListener('click', event => {
    event.preventDefault();
    act('mobile_request_access', '');     // always EC Reawakened's sign-up page (mobile/backend_mobile.py)
  });

  extensions.push((current, busy) => {
    const settings = current.phone || {};
    const access = settings.access || {};
    if (document.activeElement !== cdn && !cdn.dataset.edited) cdn.value = settings.cdn_host || '';
    if (!accessServer.dataset.edited && ![accessServer, accessKey, accessRegion].includes(document.activeElement)) {
      accessServer.value = access.server || '';
      accessRegion.value = access.region || 'gl';
    }
    // The running download's button is its Stop; the others wait. An older launcher only says restored_job.
    const job = settings.download_job || (settings.restored_job ? 'restored' : null);
    const source = Boolean(access.key_saved || settings.cdn_host);
    for (const [kind, button] of Object.entries(downloads)) {
      button.textContent = job === kind ? 'Stop download' : labels[kind];
      button.disabled = job ? job !== kind : busy || current.running || !source;
    }
    phonePick.disabled = Boolean(job) || busy || current.running;
    const steamGame = !current.platform || current.platform === 'win32';      // as ui/app.js shows the Steam row
    steamOption.hidden = steamOption.disabled = !steamGame;
    if (!steamGame && phonePick.value === 'steam') phonePick.value = 'android';
    overlayStop.hidden = !job;
    restoredInfo.textContent = job ? 'Downloading: progress is in the log below.'
      : !source ? 'The downloads need a data server address or an access key.'
      : 'From the data server, into this PC\'s game folders, for this PC and phones. Stop the server first; '
        + 'the files are used at the next start. Restored files are ones the publisher pulled.';
    save.disabled = accessSave.disabled = busy;
    accessForget.disabled = busy || !access.key_saved;
    accessKey.placeholder = access.key_saved ? 'Saved (type a new key to replace it)' : '';
    info.textContent = access.key_saved
      ? `Phones get files this PC lacks from the access key's data server${settings.cdn_host ? ', in place of this address' : ''}.`
      : settings.cdn_host
      ? `Phones get files this PC lacks from ${settings.cdn_host}${settings.cdn_source === 'key file' ? ' (from cdn-key.txt)' : ''}.`
      : 'No data server: phones get only the files this PC has (Steam game sound and video, and any phone files stored here).';
    const lines = [];
    if (access.key_saved) lines.push(access.message || 'Access key saved. The server signs in with it when it starts.');
    if (access.key_saved && access.installed_region && access.installed_region !== access.region)
      lines.push(`The installed game data is ${access.installed_region === 'jp' ? 'Japan' : 'Global'}: the server and `
                 + 'the asset downloads use it. Download game data to switch editions.');
    if (!access.key_saved) lines.push('Edition: the game data Download game data gets with an access key. With an '
                                      + 'address instead, the data server\'s own edition.');
    accessInfo.textContent = lines.join(' ');
  });
  render();
})();
