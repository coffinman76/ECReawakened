# Ever Crisis Reawakened (ECR)
ECR is developed for educational and preservation purposes. To run it, you must supply the required files from your own lawfully acquired game installation. It is an independent free-to-play community project, not affiliated with or endorsed by Square Enix or Applibot.

## PC Requirements

- Windows 10 or 11, with permission to approve administrator access for local networking and certificate setup.
- A fully downloaded Steam game installation. ECR does not install the game or download missing game assets.
- Microsoft's Edge WebView2 Runtime for the launcher. If it is missing, install the [Evergreen WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/).
- Internet access for the initial Python and Python-package setup. These are tooling dependencies, not game files. This snapshot is an unpacked Python application, not an Android app or Flatpak.

## Android Requirements

- Android 10.0 or later
- RAM: 6GB minimum, 8GB recommended
- Storage: 30GB recommended

## Frequently Acsked Questions

- All Platforms
- Where can I download the game?
- You must obtain the game on you own. There will be no instructions provided on how to obtain the game itself.

- If this is an offline game, why does it need a connection?
- Once you have all the requied files, there is no requirement for an internet connection. Initial setup may require downloading prerequisites and missing files.

- The game download is slow, why?
- It will depends on the speed of your internet connection and your device. Initial download can be a very large amouint of files which may take some time.

- Is an access key required?
- It is only required on Android to download required files. It is required on all platforms if you want to download addtional content.

- Android:
- I'm getting "PermissionError 1 (Operation not permitted)"
- Restart device and try again. This means the app did not have access to it's own storage, possibly due to a background process.

- I try to open the game and get a Network Error
- Check background apps and RAM to ensure enough space for ECR to run. Your device may be low on resources and Android is choosing to stop the Reawakened app to save memory.

## Licence and credits

Project-owned ECR code is licensed under **GNU GPL version 3 or later** (`GPL-3.0-or-later`); see [LICENSE](LICENSE). This grant does not cover Square Enix/Applibot game files, trademarks, or third-party components. Existing third-party copyright and licence notices remain applicable.

ECR is built through community contributions. Protocol structures, constants, and numeric gameplay defaults support interoperability; they are not a grant of rights to the original game or its assets.
This work is solely to preserve functionality of copies that were installed by players.

The separately bundled `steamfree/steam_api64.dll` is the unmodified third-party gbe_fork implementation described in [steamfree/README.txt](steamfree/README.txt), with its GPL/LGPL licence texts retained in that folder. Its corresponding upstream source is at [release-2026_09_27](https://github.com/Detanup01/gbe_fork/tree/release-2026_09_27).
Other Python dependencies are listed in `requirements.txt` and retain their respective licences.
