"""Signed, bounded, isolated-channel updater; no production trust configured."""
import base64
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from . import PRODUCT, __version__
from .core import Halt
from .network import HttpsTransport, https_url


@dataclass(frozen=True)
class Policy:
    manifest_url: str
    artifact_base: str
    public_key: bytes
    channel: str = "visualclick-opensource-win64"


PRODUCTION_POLICY = None


def version(value):
    if not isinstance(value,str) or not re.fullmatch(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})",value):
        raise Halt("invalid_version")
    return tuple(map(int,value.split(".")))


def unique(pairs):
    value = {}
    for key,item in pairs:
        if key in value:
            raise Halt("duplicate_key")
        value[key] = item
    return value


def decode(raw):
    return json.loads(raw,object_pairs_hook=unique)


def verify_manifest(raw, policy, current=__version__, now=None):
    if policy is None:
        raise Halt("updates_disabled")
    try:
        if len(raw) > 16384:
            raise Halt("manifest_too_large")
        https_url(policy.manifest_url)
        base = https_url(policy.artifact_base)
        envelope = decode(raw)
        if set(envelope) != {"payload","signature"}:
            raise Halt("invalid_manifest")
        payload = base64.b64decode(envelope["payload"],validate=True)
        signature = base64.b64decode(envelope["signature"],validate=True)
        Ed25519PublicKey.from_public_bytes(policy.public_key).verify(signature,payload)
        data = decode(payload)
        if set(data) != {"schema","product","channel","platform","version","url","sha256","size","expires"}:
            raise Halt("invalid_manifest")
        if data["schema"] != 1 or data["product"] != PRODUCT or data["channel"] != policy.channel or data["platform"] != "windows-x64":
            raise Halt("inapplicable_update")
        if version(data["version"]) <= version(current):
            raise Halt("downgrade_rejected")
        if not re.fullmatch("[0-9a-f]{64}",data["sha256"]):
            raise Halt("invalid_hash")
        if type(data["size"]) is not int or not 1 <= data["size"] <= 200_000_000:
            raise Halt("invalid_size")
        url = https_url(data["url"])
        if (url.scheme,url.netloc) != (base.scheme,base.netloc) or not url.path.startswith(base.path.rstrip("/")+"/") or not url.path.endswith(".exe") or url.query or "%" in url.path or "/../" in url.path or "\\" in url.path:
            raise Halt("untrusted_artifact")
        expires = datetime.strptime(data["expires"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        remaining = (expires-(now or datetime.now(timezone.utc))).total_seconds()
        if not 0 < remaining <= 31*86400:
            raise Halt("expired_manifest")
        return data
    except Halt:
        raise
    except Exception as exc:
        raise Halt("invalid_signature_or_manifest") from exc


class Updater:
    def __init__(self, policy=PRODUCTION_POLICY, transport=None, current=__version__):
        self.policy, self.current = policy,current
        self.transport = transport or HttpsTransport()

    def check(self):
        if self.policy is None:
            raise Halt("updates_disabled")
        raw = self.transport.get(self.policy.manifest_url,16384)
        verify_manifest(raw,self.policy,self.current)
        return raw

    def stage(self, raw, directory):
        data = verify_manifest(raw,self.policy,self.current)
        binary = self.transport.get(data["url"],data["size"])
        if len(binary) != data["size"] or hashlib.sha256(binary).hexdigest() != data["sha256"]:
            raise Halt("artifact_hash_mismatch")
        directory = Path(directory)
        directory.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=directory,prefix="visualclick-",suffix=".exe",delete=False) as output:
            output.write(binary)
            path = Path(output.name)
        return path

    def launch(self, raw, path, *, confirmed=False):
        if confirmed is not True:
            raise Halt("confirmation_required")
        if sys.platform != "win32" or platform.machine().lower() not in ("amd64","x86_64"):
            raise Halt("inapplicable_platform")
        data = verify_manifest(raw,self.policy,self.current)
        path = Path(path).resolve(strict=True)
        if path.stat().st_size != data["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != data["sha256"]:
            raise Halt("artifact_hash_mismatch")
        # Interactive installer; no silent switches or shell evaluation.
        return subprocess.Popen([str(path)],shell=False)
