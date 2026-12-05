"""The Mobile Edition's certificates: one CA per PC for players to install and trust on their phones, limited to the
game's ffviiec.com hosts and the mobile SDK host. It signs this server's two certificates (server.crt for the game's
hosts, sdk-server.crt for the SDK host, picked by SNI in engine/offline_sdk.tls_context). Its private key (ca.pem)
stays in certs/ and is never shipped, so no two installs share a key. A folder that holds Reawakened's two CAs (one
per domain) has them replaced by this one on the first start, and the old ones are taken out of Windows' trusted
roots."""
import os, subprocess

from engine.devicecerts import _ca, _issue, _permitted, _thumbprint, ensure, permitted   # noqa: F401 (shared with ECR Android)


def untrust(thumbprints):
    """Take these CAs out of Windows' trusted roots where present (machine store; needs admin). -> [(thumbprint, ok)]"""
    if os.name != "nt": return []
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0); done = []
    for thumbprint in thumbprints:
        if subprocess.run(["certutil", "-store", "Root", thumbprint], capture_output=True, creationflags=flags).returncode:
            continue
        r = subprocess.run(["certutil", "-delstore", "Root", thumbprint], capture_output=True, creationflags=flags)
        done.append((thumbprint, r.returncode == 0))
    return done
