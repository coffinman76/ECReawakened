# Ever Crisis: Reawakened — Mobile Edition

This is a **modified version** of Ever Crisis: Reawakened (ECR). It adds playing on iPhone, iPad and Android phones
through the PC. Modified October 2026.

Like ECR, it is licensed under the **GNU General Public License, version 3 or later** (see `LICENSE`). This grant
covers the project's own code only, not Square Enix/Applibot game files, trademarks or third-party components;
`steamfree/` keeps its own licence texts.

## What's different from ECR

- **Phones**: a phone setup page served by the PC (`https://<this PC>/reawakened/`, also shown by the
  **Phone setup…** button) with a per-PC iPhone/iPad profile and the FF7EC Reawakened Android app; encrypted DNS
  for iOS (`mobile/doh.py`), and one certificate authority per PC limited to the game's servers.
- **Game files for phones**: the bundled phone asset lists (`mobile/optional/`, file names and checksums only)
  install themselves, and files the PC's Steam game already has are matched by checksum. Files the PC lacks can
  come from a data server: through an **access key** (the access server signs the data server's address for the
  installed game data's edition, as in the Pro launcher and the Android app), or from a **data server** address
  (typed and saved, as in the Android app; an older `cdn-key.txt` still counts until the box is saved), found by
  checksum (`blobs/by-md5/`) or, on an older file server, by name. The access key is used in place of an address.
  This edition ships with **no** data server address and downloads nothing unless the player supplies a key or an
  address.
- **Launcher**: the phone setup button, the Data server box (address and **Save**) with help, the Access server,
  Access key and Edition (Global or Japan, the game data downloaded with the key, as in Pro) fields with
  **request access**, the downloads from that data server (as in Pro and the Android app):
  **Download game data** (MasterData and LocalizeText), **Download asset lists** (Android, iPhone and Steam),
  **Download assets** (one platform's files, Android, iPhone or, on Windows, Steam: tens of GB, so it says the
  size and free space first and refuses when the drive is too full) and **Download restored files** (files the publisher
  pulled, for the PC and phones; see the README), one at a time with the server stopped, and the phone ad offers
  (watch-an-ad 10-draws and crystals) hidden.

Start it with `Ever Crisis Reawakened.bat` (or the shortcut next to the `app` folder). Its code is in `mobile/`;
everything else is ECR's, unchanged.

No game files, game APKs, accounts, certificates or signing keys are included. Each PC creates its own.

The Android app's source is in `mobile/phone/` next to its APK.

### Optional content

Optional content offers a separate explicit Check availability and Install/Update/Repair flow for the reviewed Sailor Barret pack (Global). It uses a saved access key before the Data server box and installs every platform whose asset list this PC serves. Stop the server first. Claim the gear free once in Gear Exchange after Start; installed outfits remain available and are equipped in game. Adding another platform later may require Repair. iOS bundles are converted but device regression is pending. See [delivery notes](../docs/optional-content.md).
