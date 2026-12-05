"""The phone setup page at https://<this PC>/reawakened/, and the files it offers.

  /reawakened/                 instructions for iPhone/iPad and Android, with this PC's address and fingerprints
  /reawakened/ios.mobileconfig a profile for this PC: its CA certificate and DNS-over-HTTPS for the game's names
  /reawakened/android.apk      the FF7EC Reawakened phone app, if one is placed in the mobile/phone/ folder

The address in the profile is the one the device used to open the page (or ?address=<IPv4> to choose another), so
it is right for the network the device is on. Only the public certificate is served; its key never leaves certs/.
"""
import hashlib
import html
import ipaddress
import plistlib
import uuid
from pathlib import Path

from mobile.doh import DOH_HOST, DOH_PATH, LOCAL_NAMES

IOS_ID, ANDROID_ID = "123173179", "223173179"


def address_for(raw_path, default):
    """?address=<IPv4> from the request, else the address the device reached this PC on."""
    for part in raw_path.partition("?")[2].split("&"):
        key, _, value = part.partition("=")
        if key == "address":
            try:
                return str(ipaddress.IPv4Address(value))
            except ValueError:
                break
    return default


def _der(path):
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    return x509.load_pem_x509_certificate(Path(path).read_bytes()).public_bytes(Encoding.DER)


def fingerprint(der):
    return ":".join(f"{b:02X}" for b in hashlib.sha256(der).digest())


def _certs(home):
    """This PC's CA (one certificate, limited to the game's names and the SDK host; see mobile/certs.py)."""
    return [("ca", "Ever Crisis Reawakened (this PC)", _der(Path(home) / "certs" / "ca.cer"))]


def ios_profile(home, address):
    """A .mobileconfig for this PC. Its identifier follows this PC's CA, so a new download replaces the old one."""
    certs = _certs(home)
    tag = hashlib.sha256(certs[0][2]).hexdigest()[:16]
    ident = f"local.reawakened.{tag}"
    uid = lambda part: str(uuid.uuid5(uuid.NAMESPACE_URL, f"reawakened:{tag}:{address}:{part}")).upper()
    payloads = [{
        "PayloadType": "com.apple.security.root", "PayloadVersion": 1,
        "PayloadIdentifier": f"{ident}.{key}", "PayloadUUID": uid(key),
        "PayloadDisplayName": name, "PayloadCertificateFileName": f"{key}-ca.cer", "PayloadContent": der,
    } for key, name, der in certs]
    payloads.append({
        "PayloadType": "com.apple.dnsSettings.managed", "PayloadVersion": 1,
        "PayloadIdentifier": f"{ident}.dns", "PayloadUUID": uid("dns"),
        "PayloadDisplayName": "Ever Crisis Reawakened",
        "DNSSettings": {
            "DNSProtocol": "HTTPS",
            "ServerURL": f"https://{DOH_HOST}{DOH_PATH}",
            "ServerAddresses": [address],
            "SupplementalMatchDomains": list(LOCAL_NAMES),
        },
    })
    return plistlib.dumps({
        "PayloadType": "Configuration", "PayloadVersion": 1, "PayloadIdentifier": ident, "PayloadUUID": uid("profile"),
        "PayloadDisplayName": f"Ever Crisis Reawakened ({address})",
        "PayloadDescription": f"Sends only Ever Crisis's server names to Reawakened on your PC at {address}, and "
                              "lets the game trust that PC. Everything else on this device is unaffected.",
        "PayloadOrganization": "Ever Crisis Reawakened (this PC)",
        "PayloadRemovalDisallowed": False,
        "PayloadContent": payloads,
    }, fmt=plistlib.FMT_XML)


def android_app(home):
    """An FF7EC Reawakened APK placed in the mobile/phone/ folder, or None."""
    folder = Path(home) / "mobile" / "phone"
    apks = sorted(folder.glob("*.apk"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    return apks[-1] if apks else None


def page(home, address, registry):
    certs = _certs(home)
    lists = {pid: registry.get(pid) if registry is not None else None for pid in (IOS_ID, ANDROID_ID)}
    def status(pid, platform, option):
        c = lists[pid]
        if c is not None:
            return f'<p class="ok">✓ This PC has the {platform} asset list (revision {c.revision}), so the game can download its files here.</p>'
        return (f'<p class="warn">This PC has no {platform} asset list yet, so a phone that needs to download the game\'s '
                f'files can\'t get them here. On the PC, {option}.</p>')
    values = {
        "address": html.escape(address),
        "ca_fp": fingerprint(certs[0][2]),
        "ios_status": status(IOS_ID, "iPhone/iPad", "start Reawakened again: it installs the bundled iPhone/iPad list"),
        "android_status": status(ANDROID_ID, "Android", "start Reawakened again: it installs the bundled Android list"),
        "apk": ('<a class="button" id="get-apk" href="/reawakened/android.apk">Download the FF7EC Reawakened app</a>'
                f'<p class="note" id="apk-copied">Tapping it also copies this PC’s address (<code class="ip">{html.escape(address)}</code>) '
                'so you can paste it into the app.</p>'
                if android_app(home) else
                '<p class="note">Get the <b>FF7EC Reawakened</b> app from whoever shared Reawakened with you.</p>'),
    }
    return PAGE.format(**values).encode("utf-8")


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reawakened Phone Setup</title>
<style>
  :root {{ --bg:#f1f6f7; --card:#fff; --fg:#0e1e2b; --dim:#5b6b78; --line:#d9e4e8; --accent:#0f8a7b; --button:#0e1e2b; --buttonfg:#eaf7f5;
          --ok:#16803c; --warn:#b45309; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --bg:#0e1e2b; --card:#172c3d; --fg:#eaf7f5; --dim:#8fa3b0; --line:#25405a;
          --accent:#3ddcc4; --button:#3ddcc4; --buttonfg:#0e1e2b; --ok:#4ade80; --warn:#fbbf24; }} }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.5 -apple-system, system-ui, "Segoe UI", sans-serif; }}
  main {{ max-width:640px; margin:0 auto; padding:24px 16px 48px; }}
  h1 {{ font-size:26px; margin:0 0 4px; letter-spacing:-0.01em; }} h1 span {{ color:var(--accent); }}
  .lead {{ color:var(--dim); margin:0 0 20px; }}
  .tabs {{ display:flex; gap:8px; margin-bottom:14px; }}
  .tabs button {{ flex:1; font:inherit; font-weight:600; padding:10px; border-radius:12px; border:1px solid var(--line);
                 background:var(--card); color:var(--fg); }}
  .tabs button.on {{ border-color:var(--accent); color:var(--accent); }}
  section.card {{ background:var(--card); border:1px solid var(--line); border-radius:16px; padding:18px 18px 8px; margin-bottom:14px; }}
  h2 {{ font-size:18px; margin:0 0 10px; }}
  ol {{ padding-left:22px; margin:0 0 10px; }} li {{ margin-bottom:12px; }}
  .path {{ font-weight:600; }}
  .button {{ display:block; text-align:center; text-decoration:none; font-weight:700; padding:14px; border-radius:14px;
            background:var(--button); color:var(--buttonfg); margin:8px 0 6px; }}
  .note {{ color:var(--dim); font-size:14px; }}
  .ok {{ color:var(--ok); font-size:14px; }} .warn {{ color:var(--warn); font-size:14px; }}
  code {{ font:14px ui-monospace, Menlo, Consolas, monospace; word-break:break-all; }}
  code.ip {{ white-space:nowrap; word-break:normal; }}
  .hidden {{ display:none; }}
  footer {{ color:var(--dim); font-size:12px; margin-top:22px; }}
</style>
</head>
<body>
<main>
  <h1>Ever Crisis <span>Reawakened</span></h1>
  <p class="lead">Play on your phone with Reawakened running on this PC (<b>{address}</b>). Keep the phone on the same Wi-Fi as the PC.</p>

  <div class="tabs"><button id="t-ios">iPhone / iPad</button><button id="t-android">Android</button></div>

  <div id="ios">
    <section class="card">
      <h2>1. Install this PC's profile</h2>
      <a class="button" href="/reawakened/ios.mobileconfig">Download the profile</a>
      <ol>
        <li>Tap <b>Allow</b>, then <b>Close</b>.</li>
        <li>Open <span class="path">Settings</span> → <span class="path">Profile Downloaded</span> → <b>Install</b>, enter your passcode,
            and tap <b>Install</b> again. iOS calls it “Not Verified”: that's normal for a profile made by your own PC.</li>
      </ol>
    </section>
    <section class="card">
      <h2>2. Trust this PC</h2>
      <ol>
        <li>Open <span class="path">Settings → General → About → Certificate Trust Settings</span> (at the very bottom).</li>
        <li>Turn on <b>Ever Crisis Reawakened (this PC)</b>.</li>
      </ol>
    </section>
    <section class="card">
      <h2>3. Choose Reawakened for the game</h2>
      <ol>
        <li>Open <span class="path">Settings → General → VPN &amp; Device Management → DNS</span> and pick
            <b>Ever Crisis Reawakened</b>. If you use another Ever Crisis server too, switch here whenever you change.</li>
        <li>Start Reawakened on the PC (<b>Start</b> in its window), then open the game on this device.</li>
      </ol>
      {ios_status}
    </section>
  </div>

  <div id="android" class="hidden">
    <section class="card">
      <h2>1. Get the app</h2>
      {apk}
      <p class="note">Android may ask you to allow installing apps from your browser or file manager.</p>
    </section>
    <section class="card">
      <h2>2. Set it up</h2>
      <ol>
        <li>Open <b>FF7EC Reawakened</b> and paste this PC’s address into <b>Your PC</b> (it was copied when you
            downloaded the app): <code class="ip">{address}</code>. Then switch on <b>Connect to my PC</b>.</li>
        <li>Tap <b>Patch game</b>. The app gets this PC's certificate and builds it into the game, so nothing needs
            installing in Settings. Android uninstalls the original and installs the patched copy, which downloads its
            files again from this PC.</li>
        <li>With Reawakened started on the PC, open the game.</li>
      </ol>
      {android_status}
    </section>
  </div>

  <section class="card">
    <h2>Check it's your PC</h2>
    <p class="note">Your phone shows this fingerprint when you install the profile (iPhone/iPad) or patch the game (Android). It should match.</p>
    <p class="note">Certificate (SHA-256)<br><code>{ca_fp}</code></p>
    <p class="note"><b>Tip:</b> your PC’s address can change when the router restarts. Then type the new one into the
       app (Android), or open this page from the new address and reinstall the profile (iPhone/iPad). To stop it
       changing, reserve an address for your PC in your router’s settings (often called “DHCP reservation”).</p>
    <p class="note">To remove everything on iPhone/iPad: <span class="path">Settings → General → VPN &amp; Device Management</span> → the profile → Remove.</p>
  </section>

  <footer>Fan project, not affiliated with or endorsed by Square Enix. FINAL FANTASY VII EVER CRISIS belongs to Square Enix Co., Ltd.
    Reawakened runs only on your own PC; nothing here is downloaded from or sent to anyone else.</footer>
</main>
<script>
  const apk = document.getElementById('get-apk');
  if (apk) apk.addEventListener('click', () => {{
    const address = '{address}';
    const done = () => {{ document.getElementById('apk-copied').innerHTML =
      '✓ Copied <code class="ip">' + address + '</code>. Paste it into “Your PC” in the app once it’s installed.'; }};
    const fallback = () => {{
      const t = document.createElement('textarea');
      t.value = address; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.opacity = '0';
      document.body.appendChild(t); t.select();
      try {{ if (document.execCommand('copy')) done(); }} catch (e) {{}}
      t.remove();
    }};
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(address).then(done, fallback);
    else fallback();
  }});
  const show = which => {{
    document.getElementById('ios').classList.toggle('hidden', which !== 'ios');
    document.getElementById('android').classList.toggle('hidden', which !== 'android');
    document.getElementById('t-ios').classList.toggle('on', which === 'ios');
    document.getElementById('t-android').classList.toggle('on', which === 'android');
  }};
  document.getElementById('t-ios').onclick = () => show('ios');
  document.getElementById('t-android').onclick = () => show('android');
  show(/android/i.test(navigator.userAgent) ? 'android' : 'ios');
</script>
</body>
</html>
"""
