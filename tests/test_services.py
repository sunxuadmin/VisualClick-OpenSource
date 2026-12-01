import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from visualclick.core import Halt
from visualclick.updates import Policy,Updater,verify_manifest
from visualclick import storage
from test_core import FakeDesktop


class Transport:
    def __init__(self):
        self.binary=b"isolated installer fixture; not executable"
    def get(self,url,limit):
        return self.binary


def signed(**changes):
    key=Ed25519PrivateKey.generate()
    policy=Policy("https://updates.example.test/visualclick/manifest.json","https://updates.example.test/visualclick",key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
    data=dict(schema=1,product="visualclick-opensource",channel="visualclick-opensource-win64",platform="windows-x64",version="0.1.2",url="https://updates.example.test/visualclick/setup.exe",sha256=hashlib.sha256(Transport().binary).hexdigest(),size=len(Transport().binary),expires=(datetime.now(timezone.utc)+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    data.update(changes)
    payload=json.dumps(data).encode()
    raw=json.dumps(dict(payload=base64.b64encode(payload).decode(),signature=base64.b64encode(key.sign(payload)).decode())).encode()
    return raw,policy


def test_unconfigured_no_network():
    with pytest.raises(Halt,match="disabled"):
        Updater().check()


@pytest.mark.parametrize("changes",[
    {"version":"0.1.1"},{"version":"0.0.9"},{"version":"0.1.2;cmd"},
    {"product":"other-product"},{"channel":"other-channel"},{"platform":"windows-arm64"},
    {"url":"http://updates.example.test/visualclick/setup.exe"},
    {"url":"https://evil.test/visualclick/setup.exe"},
    {"url":"https://updates.example.test/visualclick/../setup.exe"},
    {"url":"https://updates.example.test/visualclick/%2e%2e/setup.exe"},
    {"expires":"2020-01-01T00:00:00Z"},{"size":200_000_001},{"size":True}
])
def test_reject_manifest_policy(changes):
    raw,policy=signed(**changes)
    with pytest.raises(Halt):verify_manifest(raw,policy)


def test_signatures_and_tampering(tmp_path):
    raw,policy=signed()
    assert verify_manifest(raw,policy)["version"]=="0.1.2"
    _,wrong=signed()
    with pytest.raises(Halt):verify_manifest(raw,wrong)
    envelope=json.loads(raw)
    payload=base64.b64decode(envelope["payload"]).replace(b"0.1.2",b"0.1.3")
    envelope["payload"]=base64.b64encode(payload).decode()
    with pytest.raises(Halt):verify_manifest(json.dumps(envelope).encode(),policy)
    transport=Transport(); updater=Updater(policy,transport)
    path=updater.stage(raw,tmp_path)
    assert path.read_bytes()==transport.binary
    with pytest.raises(Halt,match="confirmation"):updater.launch(raw,path)
    transport.binary=b"corrupt"
    with pytest.raises(Halt,match="hash"):updater.stage(raw,tmp_path)


def test_storage_never_persists_authorization(tmp_path,monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA",str(tmp_path))
    d=FakeDesktop();path=tmp_path/"task.vctask"
    from visualclick.core import Rect
    storage.save_task(path,Rect(0,0,300,200),d.template,96,(300,200),.93,2)
    loaded=storage.load_task(path)
    assert loaded[2:]==(96,(300,200),.93,2)
    value=json.loads(path.read_text())
    assert not {"window","handle","pid","title","armed","running"}.intersection(value)
    value["scope"]=[-1,0,300,200];path.write_text(json.dumps(value))
    with pytest.raises(Halt):storage.load_task(path)


def test_real_local_https_and_no_redirects(tmp_path):
    from tools.local_service import local_service
    from visualclick.network import HttpsTransport
    with local_service(tmp_path) as (base,context,routes):
        transport=HttpsTransport(context)
        with pytest.raises(Halt,match="redirect"):transport.get(base+"/redirect",100)
        routes["/large"]=b"too large"
        with pytest.raises(Halt,match="large"):transport.get(base+"/large",2)
        with pytest.raises(Exception):HttpsTransport().get(base+"/large",100)  # untrusted TLS certificate
        key=Ed25519PrivateKey.generate()
        policy=Policy(base+"/visualclick/manifest.json",base+"/visualclick",key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
        payload=dict(schema=1,product="visualclick-opensource",channel="visualclick-opensource-win64",platform="windows-x64",version="0.1.2",url=base+"/visualclick/setup.exe",sha256=hashlib.sha256(b"fixture").hexdigest(),size=7,expires=(datetime.now(timezone.utc)+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        data=json.dumps(payload).encode()
        routes["/visualclick/manifest.json"]=json.dumps(dict(payload=base64.b64encode(data).decode(),signature=base64.b64encode(key.sign(data)).decode())).encode()
        routes["/visualclick/setup.exe"]=b"fixture"
        updater=Updater(policy,transport)
        raw=updater.check()
        assert updater.stage(raw,tmp_path).read_bytes()==b"fixture"


def test_launch_rechecks_hash_and_requires_windows_confirmation(tmp_path,monkeypatch):
    import visualclick.updates as updates
    raw,policy=signed()
    updater=Updater(policy,Transport())
    path=updater.stage(raw,tmp_path)
    called=[]
    monkeypatch.setattr(updates.sys,"platform","win32")
    monkeypatch.setattr(updates.platform,"machine",lambda:"AMD64")
    monkeypatch.setattr(updates.subprocess,"Popen",lambda args,**kwargs:called.append((args,kwargs)))
    updater.launch(raw,path,confirmed=True)
    assert called==[([str(path.resolve())],{"shell":False})]
    path.write_bytes(b"tampered after download")
    with pytest.raises(Halt,match="hash"):updater.launch(raw,path,confirmed=True)
    assert len(called)==1
    monkeypatch.setattr(updates.platform,"machine",lambda:"ARM64")
    with pytest.raises(Halt,match="platform"):updater.launch(raw,path,confirmed=True)
