# -*- coding: utf-8 -*-
"""
GUEST-GEN - single-file OB56/V5 guest ID generator + optional guild join.
Works on Linux, Windows and Termux (Android).

Run:
    python guest_gen.py

Flow:
  1) Region (default BD)
  2) How many guest IDs (NO 4-cap)
  3) Guild join? y/n
     - n => only generate + save guest IDs, skip guild
     - y => ask Guild ID, generate all IDs, then send RequestJoinClan
Output:
    guest_accounts.json (same folder)
"""
import sys, os, asyncio, httpx, aiohttp, ssl, random, json, uuid, string, time
import hmac, hashlib, traceback
from datetime import datetime
from typing import Dict, List, Optional, Any
from google_play_scraper import app as play_scraper
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from protobuf_decoder.protobuf_decoder import Parser

def print_success(t): print("[OK]  ", t)
def print_error(t):   print("[FAIL]", t)
def print_warning(t): print("[WARN]", t)
def print_info(t):    print("[INFO]", t)

AES_KEY_OB55 = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV_OB55  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
OB56_AES_KEY = b"4>!?DMF*4U+:T$.4"
OB56_AES_IV  = b"tru1*eN!tIC.b}j~"
AES_KEY = OB56_AES_KEY
AES_IV  = OB56_AES_IV
HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HEX_KEY.encode()
_ACTIVE_MAJOR_LOGIN_URL = None
_LAST_GOP_URLS = ["https://100067.connect.garena.com", "https://ffmconnect.ppmainecoonghj.com"]
DEFAULT_NAME_PREFIX = "NAIM"
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guest_accounts.json")
UIDPASS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guest_uidpass.txt")


# ========================================================================
# login cluster urls
# ========================================================================

LOGIN_CLUSTER_URLS = [
    "https://loginbp.ggpolarbear.com",
    "https://loginbp.ppmainecoonghj.com",
    "https://loginbp.ggblueshark.com",
    "https://loginbp.ggwhitehawk.com",
    "https://loginbp.ggredfox.com",
    "https://loginbp.gggreyshark.com",
    "https://loginbp.ggblackwolf.com",
    "https://loginbp.ggfirefly.com",
    "https://loginbp.ggoctopus.com",
    "https://loginbp.ggleo.com",
    "https://loginbp.ggtiger.com",
    "https://loginbp.gglion.com",
    "https://loginbp.ggeagle.com",
    "https://loginbp.ggfalcon.com",
    "https://loginbp.ggraven.com",
    "https://loginbp.ggphoenix.com",
    "https://loginbp.ggdragon.com",
    "https://loginbp.ggviper.com",
    "https://loginbp.ggcobra.com",
    "https://loginbp.ggpanther.com",
    "https://loginbp.ggjaguar.com",
    "https://loginbp.ggcheetah.com",
    "https://loginbp.ggleopard.com",
    "https://loginbp.gglynx.com",
    "https://loginbp.ggcougar.com",
    "https://loginbp.ggpuma.com",
    "https://loginbp.ggocelot.com",
    "https://loginbp.ggserval.com",
    "https://loginbp.ggcaracal.com",
    "https://loginbp.ggmargay.com",
] + [f"https://loginbp.ggnode{i}.com" for i in range(1, 171)]  # 170 more mirrors


# ========================================================================
# keystream
# ========================================================================

KEYSTREAM = bytes([0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30])


# ========================================================================
# region lang
# ========================================================================

REGION_LANG = {"ME":"ar","IND":"hi","ID":"id","VN":"vi","TH":"th","BD":"bn",
               "PK":"ur","TW":"zh","RU":"ru","SAC":"es","BR":"pt","NA":"pt",
               "SG":"pt","US":"pt"}


# ========================================================================
# major register blob + proto std
# ========================================================================

GGRE_RAW = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa878bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf71e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8afd66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303dfb846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d06440aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

def _encode_proto_std(fields):
    out = b""
    for f in sorted(fields.keys()):
        v = fields[f]
        if isinstance(v, bool):
            out += encode_varint((f << 3) | 0) + encode_varint(int(v))
        elif isinstance(v, int):
            out += encode_varint((f << 3) | 0) + encode_varint(v)
        elif isinstance(v, (str, bytes)):
            if isinstance(v, str): v = v.encode()
            out += encode_varint((f << 3) | 2) + encode_varint(len(v)) + v
    return out



# ========================================================================
# http client
# ========================================================================

client = httpx.AsyncClient(verify=False, timeout=15.0,
    limits=httpx.Limits(max_connections=300, max_keepalive_connections=150))
_LOGIN_SEMAPHORE = asyncio.Semaphore(4)

# gen.py-style speedups: shared keep-alive aiohttp session + cached version config
_SHARED_HTTP = None
_SHARED_CONNECTOR = None
_VERCFG_CACHE = {}
_APP_VERSION_CACHE = None
_DIRECT_PACE_LOCK = None
_LAST_DIRECT_AT = 0.0
_DIRECT_PACE_PENALTY = 0.0

def _get_http():
    """Shared pooled aiohttp session (lazy, created inside running loop)."""
    global _SHARED_HTTP, _SHARED_CONNECTOR
    if _SHARED_HTTP is None or _SHARED_HTTP.closed:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        _SHARED_CONNECTOR = aiohttp.TCPConnector(
            ssl=ssl_ctx, limit=200, limit_per_host=60,
            ttl_dns_cache=600, keepalive_timeout=60, force_close=False)
        _SHARED_HTTP = aiohttp.ClientSession(
            connector=_SHARED_CONNECTOR,
            timeout=aiohttp.ClientTimeout(total=12, connect=6))
    return _SHARED_HTTP

async def _pace_direct():
    """Tiny global gap between guest registrations; back off only on 429."""
    global _DIRECT_PACE_LOCK, _LAST_DIRECT_AT
    if _DIRECT_PACE_LOCK is None:
        _DIRECT_PACE_LOCK = asyncio.Lock()
    async with _DIRECT_PACE_LOCK:
        gap = random.uniform(0.10, 0.22) + _DIRECT_PACE_PENALTY
        wait = (_LAST_DIRECT_AT + gap) - time.time()
        if wait > 0:
            await asyncio.sleep(wait)
        _LAST_DIRECT_AT = time.time()

def _bump_penalty():
    global _DIRECT_PACE_PENALTY
    _DIRECT_PACE_PENALTY = min(0.80, _DIRECT_PACE_PENALTY + 0.12)

def _relax_penalty():
    global _DIRECT_PACE_PENALTY
    _DIRECT_PACE_PENALTY = max(0.0, _DIRECT_PACE_PENALTY - 0.03)

# ---------- HTTP /Ping session keepalive (CHECK V5) ----------
def _http_rel_candidates(release_version, host="default"):
    rv = str(release_version or "OB56").strip() or "OB56"
    if rv == "OB55":
        rv = "OB56"
    return [rv]


# ========================================================================
# varint + proto + aes
# ========================================================================

def encode_varint(n: int) -> bytes:
    out = bytearray()
    if n < 0: n &= 0xFFFFFFFFFFFFFFFF
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)

def _pb_varint(fn, val): return encode_varint((fn<<3)|0) + encode_varint(val)
def _pb_length(fn, val):
    enc = val.encode('utf-8') if isinstance(val,str) else val
    return encode_varint((fn<<3)|2) + encode_varint(len(enc)) + enc

def create_proto(fields) -> bytes:
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(field, str): field = int(field)
        if isinstance(value, dict):
            packet.extend(_pb_length(field, bytes(create_proto(value))))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    packet.extend(_pb_length(field, bytes(create_proto(item))))
                elif isinstance(item, str):
                    packet.extend(_pb_length(field, item))
                elif isinstance(item, (bytes, bytearray)):
                    packet.extend(_pb_length(field, bytes(item)))
                elif isinstance(item, bool):
                    packet.extend(_pb_varint(field, 1 if item else 0))
                elif isinstance(item, int):
                    packet.extend(_pb_varint(field, item))
        elif isinstance(value, bool):
            packet.extend(_pb_varint(field, 1 if value else 0))
        elif isinstance(value, int):
            packet.extend(_pb_varint(field, value))
        elif isinstance(value, str):
            packet.extend(_pb_length(field, value))
        elif isinstance(value, (bytes, bytearray)):
            packet.extend(_pb_length(field, bytes(value)))
    return bytes(packet)

def encrypt_aes(hex_data: str) -> str:
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return cipher.encrypt(pad(bytes.fromhex(hex_data), AES.block_size)).hex()


# ========================================================================
# protobuf decode
# ========================================================================

def decode_varint(data, offset):
    result = 0; shift = 0
    while offset < len(data):
        byte = data[offset]
        result |= (byte & 0x7F) << shift
        offset += 1
        if not (byte & 0x80): return result, offset
        shift += 7
    return None, offset

def decode_protobuf_2(data):
    result = {}; offset = 0; data_len = len(data)
    while offset < data_len:
        header, offset = decode_varint(data, offset)
        if header is None: break
        fn = header >> 3; wt = header & 0x7
        if wt == 0:
            v, offset = decode_varint(data, offset)
            if v is not None: result[fn] = v
        elif wt == 2:
            length, offset = decode_varint(data, offset)
            if length is None: break
            value = data[offset:offset+length]; offset += length
            try:
                s = value.decode('utf-8')
                result[fn] = s if s else value.hex()
            except UnicodeDecodeError:
                nested = decode_protobuf_2(value)
                result[fn] = nested if nested else value.hex()
        elif wt == 1: offset += 8
        elif wt == 3: offset += 4
        else: break
    return result

def extract_raw_fields(data: bytes) -> dict:
    result = {}; offset = 0; data_len = len(data)
    while offset < data_len:
        header, offset = decode_varint(data, offset)
        if header is None: break
        fn = header >> 3; wt = header & 0x7
        if wt == 0:
            v, offset = decode_varint(data, offset)
            if v is not None: result[fn] = v
        elif wt == 2:
            length, offset = decode_varint(data, offset)
            if length is None: break
            if offset + length > data_len: break
            result[fn] = bytes(data[offset:offset+length]); offset += length
        elif wt == 1: offset += 8
        elif wt == 3: offset += 4
        else: break
    return result

def _parse_results_sync(results):
    out = {}
    for r in results:
        fd = {"wire_type": r.wire_type}
        if r.wire_type == "varint": fd["data"] = r.data
        elif r.wire_type in ("string","bytes"): fd["data"] = r.data
        elif r.wire_type == "length_delimited":
            if hasattr(r.data, "results"): fd["data"] = _parse_results_sync(r.data.results)
            elif isinstance(r.data, list): fd["data"] = _parse_results_sync(r.data)
            else: fd["data"] = str(r.data)
        out[str(r.field)] = fd
    return out

def decode_protobuf_dict(data: bytes) -> dict:
    try:
        parsed = Parser().parse(data)
        return _parse_results_sync(parsed)
    except Exception: return {}


# ========================================================================
# extract key/iv
# ========================================================================

def _extract_key_iv(res_json):
    if "__RAW_HEX__" in res_json and "__OFFSET__" in res_json:
        try:
            raw = bytes.fromhex(res_json["__RAW_HEX__"])
            off = int(res_json["__OFFSET__"])
            rf = extract_raw_fields(raw[off:])
            for kf, vf in [(22,23),(24,25),(6,7)]:
                k = rf.get(kf); v = rf.get(vf)
                if isinstance(k,(bytes,bytearray)) and len(k)==16 and \
                   isinstance(v,(bytes,bytearray)) and len(v)==16:
                    return bytes(k), bytes(v)
        except Exception: pass
    found = {}
    for k, v in res_json.items():
        if str(k).startswith("__"): continue
        if not isinstance(v, dict): continue
        data = v.get("data")
        if data is None: continue
        raw = None
        if isinstance(data, (bytes,bytearray)) and len(data)==16: raw = bytes(data)
        elif isinstance(data, str) and len(data)==32:
            try:
                c = bytes.fromhex(data)
                if len(c)==16: raw = c
            except Exception: pass
        if raw and len(raw)==16:
            try: found[int(k)] = raw
            except Exception: pass
    if len(found) < 2: return None, None
    for kf, vf in [(22,23),(24,25),(6,7)]:
        if kf in found and vf in found: return found[kf], found[vf]
    sk = sorted(found.keys())
    return found[sk[0]], found[sk[1]]


# ========================================================================
# version defaults + get_app_version
# ========================================================================


# ==================== VERSION / LOGIN ====================
_DEFAULT_OB_VER = "OB56"
_DEFAULT_CLIENT_VER = "1.132.21"

def get_app_version():
    global _APP_VERSION_CACHE
    if _APP_VERSION_CACHE:
        return _APP_VERSION_CACHE
    try:
        v = play_scraper('com.dts.freefireth').get('version')
        if v and isinstance(v, str) and v.strip():
            _APP_VERSION_CACHE = v.strip()
            return _APP_VERSION_CACHE
    except Exception:
        pass
    _APP_VERSION_CACHE = _DEFAULT_CLIENT_VER
    return _APP_VERSION_CACHE


# ========================================================================
# version_config
# ========================================================================

async def version_config(region="BD"):
    global _LAST_GOP_URLS
    reg_key = str(region or "BD").upper()
    if reg_key in _VERCFG_CACHE:
        return _VERCFG_CACHE[reg_key]
    app_version = get_app_version()
    lang = REGION_LANG.get(region.upper(), "en")
    url = (f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
           f"&lang={lang}&device=android&channel=android&appstore=googleplay"
           f"&region={region.upper()}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0")
    server_url = None
    remote_version = None
    latest_release_version = None
    gops = []
    try:
        r = await client.get(url)
        j = r.json()
        server_url = j.get("server_url")
        remote_version = j.get("remote_version")
        latest_release_version = j.get("latest_release_version")
        gops = [u.strip().rstrip("/") for u in j.get("gop_url","").split(";") if u.strip()]
    except Exception as e:
        print_warning(f"[VERCONFIG] fetch fallback ({e})")

    merged_gops = []
    for gu in ["https://100067.connect.garena.com"] + gops + ["https://ffmconnect.ppmainecoonghj.com"]:
        if gu and gu not in merged_gops:
            merged_gops.append(gu)
    _LAST_GOP_URLS = merged_gops
    gop_1 = merged_gops[0]

    latest_release_version = (str(latest_release_version).strip() if latest_release_version else "") or _DEFAULT_OB_VER
    remote_version = (str(remote_version).strip() if remote_version else "") or app_version or _DEFAULT_CLIENT_VER

    cluster_set = {u.rstrip("/") for u in LOGIN_CLUSTER_URLS}
    clean_srv = server_url.rstrip("/") if isinstance(server_url, str) else ""
    if clean_srv not in cluster_set:
        server_url = _ACTIVE_MAJOR_LOGIN_URL or "https://loginbp.ppmainecoonghj.com"
    vc = (latest_release_version, remote_version, server_url, gop_1, app_version)
    _VERCFG_CACHE[reg_key] = vc
    return vc


# ========================================================================
# access token + signature + gop
# ========================================================================

async def get_access_token(uid, password):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    hdrs = {"Host":"100067.connect.garena.com",
        "User-Agent":"Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B)",
        "Content-Type":"application/x-www-form-urlencoded",
        "Accept-Encoding":"gzip, deflate, br","Connection":"close"}
    data = {"uid":str(uid),"password":password,"response_type":"token","client_type":"2",
        "client_secret":HEX_KEY,"client_id":"100067"}
    for _ in range(4):
        try:
            r = await client.post(url, headers=hdrs, data=data)
            if r.status_code == 200:
                j = r.json()
                oid = j.get("open_id"); at = j.get("access_token"); pf = j.get("platform",4)
                if oid and at: return oid, at, pf
        except Exception: pass
        await asyncio.sleep(0.7)
    return None

def generate_signature(payload_str):
    return hmac.new(API_KEY, payload_str.encode(), hashlib.sha256).hexdigest()

_MSDK_MODELS = [
    ("SM-E135F", "Android 14", "en;GB"),
    ("SM-G998B", "Android 13", "bn;BD"),
    ("SM-A225F", "Android 12", "en;BD"),
    ("Redmi Note 11", "Android 13", "en;US"),
    ("RMX3085", "Android 12", "bn;BD"),
    ("V2027", "Android 11", "en;BD"),
]

def _get_gop_candidates(primary_gop=None):
    cands = []
    for u in ([primary_gop] if primary_gop else []) + [
        "https://100067.connect.garena.com",
        "https://ffmconnect.ppmainecoonghj.com",
    ] + list(_LAST_GOP_URLS):
        if isinstance(u, str) and u.strip():
            cu = u.strip().rstrip("/")
            if cu not in cands:
                cands.append(cu)
    return cands


# ========================================================================
# register + grant
# ========================================================================

async def register_account(password, gop_url, app_version):
    rp = {"app_id":100067,"client_type":2,"password":password,"source":2}
    payload = json.dumps(rp, separators=(',',':'))
    sig = generate_signature(payload)
    gop_cands = _get_gop_candidates(gop_url)
    last_err = ""
    s = _get_http()
    for attempt in range(5):
        base_gop = gop_cands[attempt % len(gop_cands)]
        model, and_ver, locale = _MSDK_MODELS[attempt % len(_MSDK_MODELS)]
        headers = {
            "User-Agent": f"GarenaMSDK/4.0.44({model} ;{and_ver};{locale};app {app_version} 2019118525;)",
            "Authorization": f"Signature {sig}",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json; charset=utf-8",
            "Connection": "Keep-Alive",
            "Host": base_gop.replace("https://", "").replace("http://", "").split("/")[0],
        }
        is_rate_limit = False
        await _pace_direct()
        try:
            async with s.post(f"{base_gop}/api/v2/oauth/guest:register",
                              headers=headers, data=payload) as resp:
                raw_txt = await resp.text()
                data = json.loads(raw_txt)
                if data.get("code") == 0 and data.get("data", {}).get("uid"):
                    _relax_penalty()
                    return data["data"]["uid"]
                err_code = str(data.get("code", ""))
                err_msg = str(data.get("error", raw_txt[:80]))
                last_err = f"HTTP {resp.status} code={err_code} err={err_msg}"
                if resp.status == 429 or err_code == "1006" or "too_many" in err_msg.lower():
                    is_rate_limit = True
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        if is_rate_limit:
            _bump_penalty()
            await asyncio.sleep(0.6 + attempt * 0.5)
        else:
            await asyncio.sleep(0.25 * (attempt + 1))
    print_error(f"[REGISTER] failed after retries ({last_err})")
    return None

async def grant_token(uid, password, gop_url, app_version):
    gop_cands = _get_gop_candidates(gop_url)
    last_err = ""
    s = _get_http()
    for attempt in range(4):
        base_gop = gop_cands[attempt % len(gop_cands)]
        model, and_ver, locale = _MSDK_MODELS[attempt % len(_MSDK_MODELS)]
        gp = {"client_id":100067,"client_secret":HEX_KEY,"client_type":2,
              "device_id":f"02-{uuid.uuid4()}","password":password,
              "response_type":"token","uid":int(uid)}
        payload = json.dumps(gp, separators=(',',':'))
        sig = generate_signature(payload)
        headers = {
            "User-Agent": f"GarenaMSDK/4.0.44({model} ;{and_ver};{locale};app {app_version} 2019118525;)",
            "Authorization": f"Signature {sig}",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json; charset=utf-8",
            "Connection": "Keep-Alive",
            "Host": base_gop.replace("https://", "").replace("http://", "").split("/")[0],
        }
        try:
            async with s.post(f"{base_gop}/api/v2/oauth/guest/token:grant",
                              headers=headers, data=payload) as resp:
                raw_txt = await resp.text()
                data = json.loads(raw_txt)
                if data.get("code") == 0 and data.get("data"):
                    return data["data"]
                last_err = f"HTTP {resp.status} code={data.get('code')} err={data.get('error', raw_txt[:80])}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        await asyncio.sleep(0.25 * (attempt + 1))
    print_error(f"[GRANT] failed after retries ({last_err})")
    return None


# ========================================================================
# get_payload
# ========================================================================

async def get_payload(access_token, open_id, platform, version, lang_code="en", region="BD"):
    ver_str = (str(version).strip() if version else "") or _DEFAULT_CLIENT_VER
    reg_str = (str(region).strip().upper() if region else "") or "BD"
    device_id = f"Google|{uuid.uuid4()}"
    major_login = {
        "3": str(datetime.now())[:-7], "4": "free fire", "5": 1, "7": ver_str,
        "8": "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)",
        "9": "Handheld", "11": "CarrierDataNetwork", "12": 1672, "13": 750, "14": "338",
        "15": "ARMv7 VFPv3 NEON | 2002 | 8", "16": 3702, "17": "Mali-G52",
        "18": "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8",
        "19": device_id, "20": "104.28.197.151", "21": lang_code,
        "22": f"{open_id}", "23": f"{platform}", "24": "Handheld",
        "25": "samsung SM-E135F", "26": reg_str, "29": f"{access_token}", "30": 1,
        "42": "Cellular", "57": "7428b253defc164018c604a1ebbfebdf",
        "60": 52037, "61": 5355, "62": 3723, "63": 3, "64": 5483, "65": 52037,
        "66": 5483, "67": 52037, "73": 2,
        "74": "/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/lib/arm",
        "76": 1,
        "77": "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/base.apk",
        "78": 3, "79": 1, "81": "32", "83": "2019121229", "85": 3, "86": "OpenGLES2",
        "87": 8191, "88": int(platform), "90": "Kushtia", "91": "D", "92": 16091, "93": "android",
        "94": "KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG",
        "95": 111207, "96": "{\"cur_rate\":null,\"support_etc2\":false}",
        "97": 1, "98": 1, "99": f"{platform}", "100": f"{platform}",
        "102": "10071140545f0b5218550f4c5902125a45675e0509070877551601641000005b113e010365",
        "104": 53792, "105": 1,
        "106": "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        "107": "1.7808b26c4b1c200c",
    }
    get_login_data = dict(major_login)
    get_login_data["90"] = "Kushtia"
    get_login_data["91"] = "D"
    get_login_data["99"] = "0"
    get_login_data["103"] = 1
    proto1 = create_proto(major_login).hex()
    proto2 = create_proto(get_login_data).hex()
    return bytes.fromhex(encrypt_aes(proto1)), bytes.fromhex(encrypt_aes(proto2))


# ========================================================================
# major login
# ========================================================================

def _get_major_login_candidates(preferred_url=None):
    cluster_set = {u.rstrip("/") for u in LOGIN_CLUSTER_URLS}
    ordered = []
    seen = set()
    priority_urls = [
        _ACTIVE_MAJOR_LOGIN_URL,
        preferred_url,
        "https://loginbp.ppmainecoonghj.com",
        "https://loginbp.ggblueshark.com",
        "https://loginbp.ggwhitehawk.com",
    ]
    for u in priority_urls:
        if isinstance(u, str) and u.strip():
            cu = u.strip().rstrip("/")
            if cu in cluster_set and cu not in seen:
                seen.add(cu)
                ordered.append(cu)
    for u in LOGIN_CLUSTER_URLS:
        cu = u.rstrip("/")
        if cu not in seen:
            seen.add(cu)
            ordered.append(cu)
    return ordered

def _decode_major_login_bytes(response_content):
    best = None; best_score = -1; best_off = 0
    for offset in [64, 0, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
        if offset >= len(response_content): continue
        cb = response_content[offset:]
        cand = None
        try: cand = decode_protobuf_dict(cb)
        except Exception: cand = None
        if not cand:
            try:
                c2 = decode_protobuf_2(cb)
                if c2: cand = {str(k): {"data": v} for k, v in c2.items()}
            except Exception: cand = None
        if not cand: continue
        keys = set(cand.keys())
        has_jwt = ("8" in keys) or (8 in keys)
        has_url = ("10" in keys) or (10 in keys)
        score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
        if score > best_score:
            best = cand; best_score = score; best_off = offset
        if has_jwt and has_url: break
    return best, best_off

async def major_login(payload, login_url, release_version):
    global _ACTIVE_MAJOR_LOGIN_URL
    # OPEN (BD/OB56) capture: https://loginbp.ppmainecoonghj.com/MajorLogin
    rel_str = (str(release_version).strip() if release_version else "") or "OB56"
    candidates = _get_major_login_candidates(login_url)
    # Ensure OPEN BD endpoint is tried first; cap to fast priority mirrors
    # (gen.py-style) instead of walking all 200 cluster hosts serially.
    open_url = "https://loginbp.ppmainecoonghj.com"
    preferred = [open_url] + [u for u in candidates if u.rstrip('/') != open_url]
    ordered = preferred[:8]
    session = _get_http()
    last_err = None
    for base_url in ordered:
        url = f"{base_url}/MajorLogin"
        host_hdr = base_url.replace("https://", "").replace("http://", "").split("/")[0]
        req_headers = {
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Authorization": "Bearer ",
            "Content-Type": "application/x-www-form-urlencoded",
            "Host": host_hdr,
            "ReleaseVersion": rel_str,
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": "2018.4.12f1",
        }
        try:
            async with session.post(url, headers=req_headers, data=payload) as response:
                response_content = await response.read()
                print_info(f"MAJOR-LOGIN [{host_hdr}] status={response.status} len={len(response_content)}")
                if response.status != 200 or len(response_content) < 8:
                    continue
                best, best_off = _decode_major_login_bytes(response_content)
                if best and (("8" in best) or (8 in best)):
                    _ACTIVE_MAJOR_LOGIN_URL = base_url
                    best["__RAW_HEX__"] = response_content.hex()
                    best["__OFFSET__"] = best_off
                    return best
                summary = {k: v.get("data") if isinstance(v, dict) else v for k, v in (best or {}).items()}
                print_warning(f"MAJOR-LOGIN [{host_hdr}] no JWT in 200 response (len={len(response_content)}): {summary}")
                continue
        except Exception as e:
            last_err = e
            continue
    print_error(f"MAJOR-LOGIN all cluster URLs failed{f': {last_err}' if last_err else ''}")
    return None


# ========================================================================
# get_login_data
# ========================================================================

async def get_login_data(payload, jwt_token, server_url, release_version):
    # OPEN (BD/OB56) capture: https://clientbp.ppmainecoonghj.com/GetLoginData
    rel_str = (str(release_version).strip() if release_version else "") or "OB56"
    base_candidates = []
    for u in [server_url, "https://clientbp.ppmainecoonghj.com"]:
        if isinstance(u, str) and u.strip():
            cu = u.strip().rstrip('/')
            if cu not in base_candidates:
                base_candidates.append(cu)
    s = _get_http()
    for base in base_candidates:
        url = f"{base}/GetLoginData"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0]
        hdrs = {
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Host": host_hdr,
            "ReleaseVersion": rel_str,
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": "2018.4.12f1",
        }
        try:
            async with s.post(url, headers=hdrs, data=payload) as r:
                print_info(f"GET-LOGINDATA [{host_hdr}] status={r.status}")
                if r.status != 200:
                    continue
                content = await r.read()
                for off in [0,64,48,32,80,16,128,8,96]:
                    if off >= len(content): continue
                    try:
                        c = decode_protobuf_dict(content[off:])
                        if c and len(c) >= 3:
                            return c
                    except Exception:
                        pass
                for off in [0,64,48,32,80]:
                    if off >= len(content): continue
                    c = decode_protobuf_2(content[off:])
                    if c and len(c) >= 3:
                        return {str(k): {"data": v} for k, v in c.items()}
        except Exception:
            continue
    return None


# ========================================================================
# gf_field + choose_region
# ========================================================================

def _gf_field(ld, key, default=None):
    if not ld: return default
    v = ld.get(str(key), {})
    if isinstance(v, dict): return v.get("data", default)
    return v if v is not None else default

async def choose_region(region, jwt_token, login_url, release_version):
    region_code = region.upper()
    url = f"{login_url.rstrip('/')}/ChooseRegion"
    proto = create_proto({1: region_code})
    payload = bytes.fromhex(encrypt_aes(proto.hex()))
    hdrs = {"Accept-Encoding": "gzip", "Authorization": f"Bearer {jwt_token}",
        "Connection": "Keep-Alive",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": f"{release_version}",
        "User-Agent": "UnityPlayer/2018.4.12f1",
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1"}
    try:
        async with _get_http().post(url, data=payload, headers=hdrs) as r:
            print_info(f"CHOOSE-REGION {region} → HTTP {r.status}")
            return r.status
    except Exception as e:
        print_error(f"CHOOSE-REGION {e}"); return None


# ========================================================================
# major_register + guest names
# ========================================================================

_MAJOR_REGISTER_HOSTS = [
    "https://loginbp.ppmainecoonghj.com",
    "https://loginbp.ggblueshark.com",
    "https://ggpolarbear.com",
    "https://ggwhitehawk.com",
]

def _parse_major_register(content, key=None, iv=None):
    """Extract JWT/fields from a MajorRegister reply (raw or AES protobuf)."""
    for off in [0, 64, 48, 32, 80, 16, 8, 96, 128]:
        if off >= len(content):
            continue
        try:
            r = decode_protobuf_2(content[off:])
            if r and 3 in r:
                return {str(k): {"data": v} for k, v in r.items()}
        except Exception:
            pass
    if len(content) % 16 == 0:
        try:
            pt = AES.new(key or AES_KEY, AES.MODE_CBC, iv or AES_IV).decrypt(content)
            pad_len = pt[-1]
            if 1 <= pad_len <= 16 and all(b == pad_len for b in pt[-pad_len:]):
                pt = pt[:-pad_len]
            r = decode_protobuf_2(pt)
            if r and 3 in r:
                return {str(k): {"data": v} for k, v in r.items()}
        except Exception:
            pass
    return None

async def major_register(release_v, access_token, open_id, name, game_version,
                          login_url, lang_code="en"):
    """Register the guest nickname via cmd MajorRegister.

    OPEN BD sometimes answers 500/503 for a perfectly valid guest token.
    Try the configured host first, then the known-good mirror, with OB55 as a
    release fallback, so the generator recovers as soon as any backend is up.
    """
    field14 = bytes(ord(c) ^ KEYSTREAM[i % 32] for i, c in enumerate(open_id))
    fields = {1: name, 2: access_token, 3: open_id, 5: 102000007,
              6: 4, 7: 1, 13: 1, 14: field14, 15: lang_code,
              16: 2, 20: "2.132.4", 21: 1, 22: GGRE_RAW}
    proto = _encode_proto_std(fields)

    ua = ("UnityPlayer/2018.4.12f1 "
          "(UnityWebRequest/1.0, libcurl/8.5.0-DEV)")
    bases = []
    for u in [login_url] + _MAJOR_REGISTER_HOSTS:
        u = (u or "").rstrip("/")
        if u and u not in bases:
            bases.append(u)
    releases = []
    for r in [str(release_v or ""), "OB55"]:
        if r and r not in releases:
            releases.append(r)

    last = "no attempt"
    sess = _get_http()
    for base in bases:
        for rel in releases:
            if rel == "OB55":
                key, iv = AES_KEY_OB55, AES_IV_OB55
            else:
                key, iv = AES_KEY, AES_IV
            payload = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(proto, 16))
            hdrs = {"Accept": "*/*", "Accept-Encoding": "deflate, gzip",
                "Authorization": "Bearer",
                "Content-Type": "application/x-www-form-urlencoded",
                "ReleaseVersion": rel, "User-Agent": ua,
                "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
                "X-Unity-Version": "2018.4.12f1"}
            try:
                async with sess.post(f"{base}/MajorRegister", headers=hdrs,
                                     data=payload) as resp:
                    content = await resp.read()
                    if resp.status == 200 and content:
                        parsed = _parse_major_register(content, key, iv)
                        if parsed:
                            return parsed
                        last = f"HTTP 200 no JWT len={len(content)}"
                    else:
                        last = (f"HTTP {resp.status} len={len(content)} "
                                f"body={content[:60]!r}")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                last = f"{type(e).__name__}: {str(e)[:80]}"
            await asyncio.sleep(0.2)
    print_warning(f"MAJOR-REG all attempts failed [{base}/{rel}]: {last} name={name!r}")
    return None

def _ariyan_guest_name():
    # NAIM prefix + 6 random superscript digits
    sup = {'0':'\u2070','1':'\u00B9','2':'\u00B2','3':'\u00B3','4':'\u2074','5':'\u2075','6':'\u2076','7':'\u2077','8':'\u2078','9':'\u2079'}
    prefix = "NAIM"
    suffix = ''.join(sup[d] for d in ''.join(random.choice('0123456789') for _ in range(6)))
    return prefix + suffix

def _ariyan_guest_password():
    return "NAIM_" + ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(8))



# ==================== GUILD JOIN (OB56 RequestJoinClan) ====================
async def join_guild(jwt_token: str, clan_id: str, region_hint: str = "BD",
                     server_url: Optional[str] = None, release_version: str = "OB56"):
    try:
        raw = (encode_varint(8) + encode_varint(int(clan_id)) +
               encode_varint(16) + encode_varint(1))
        payload = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
        reg = str(region_hint or "BD").upper()
        extra = ["https://client.ind.freefiremobile.com"] if reg == "IND" else (
                ["https://client.us.freefiremobile.com"] if reg in ("BR", "US", "NA", "SAC") else [])
        bases = []
        for u in [server_url, "https://clientbp.ppmainecoonghj.com"] + extra:
            cu = (u or "").strip().rstrip("/")
            if cu and cu not in bases:
                bases.append(cu)
        last = "no attempt"
        first_detail = None
        s = _get_http()
        for base in bases:
            host = base.replace("https://", "").replace("http://", "").split("/")[0]
            hdrs = {
                "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
                "Authorization": f"Bearer {jwt_token}",
                "Content-Type": "application/x-www-form-urlencoded",
                "Host": host, "ReleaseVersion": str(release_version or "OB56"),
                "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
                "X-Unity-Version": "2018.4.12f1",
            }
            try:
                async with s.post(base + "/RequestJoinClan", headers=hdrs,
                                  data=payload) as r:
                    body = await r.read()
                    if r.status == 200:
                        return True, "HTTP 200"
                    detail = f"{host} HTTP {r.status} {body[:60]!r}"
                    if first_detail is None:
                        first_detail = detail
                    last = detail
            except Exception as e:
                last = f"{host}: {type(e).__name__}"
        return False, first_detail or last
    except Exception as e:
        return False, str(e)

# ==================== GUEST CREATION ====================
def _gd(res_json, k, default=None):
    v = res_json.get(str(k)) if isinstance(res_json, dict) else None
    if isinstance(v, dict) and "data" in v:
        return v["data"]
    if v is not None and not isinstance(v, dict):
        return v
    return default

async def create_one_guest(region: str) -> Optional[Dict[str, Any]]:
    vc = await version_config(region)
    if not vc:
        print_error("version_config failed")
        return None
    release_v, remote_v, login_url, gop_1, app_version = vc
    if not login_url.endswith("/"):
        login_url += "/"
    lang = REGION_LANG.get(region.upper(), "en")
    game_version = remote_v or app_version
    for bot_try in range(2):
        try:
            acc_password = _ariyan_guest_password()
            uid = await register_account(acc_password, gop_1, app_version)
            if not uid:
                print_warning(f"register failed (try {bot_try+1})")
                await asyncio.sleep(0.4)
                continue
            tok = await grant_token(uid, acc_password, gop_1, app_version)
            if not tok:
                print_warning(f"token grant failed (try {bot_try+1})")
                await asyncio.sleep(0.4)
                continue
            open_id = tok["open_id"]; access_token = tok["access_token"]
            platform = tok.get("platform", 4)
            nickname = _ariyan_guest_name()
            mr = await major_register(release_v, access_token, open_id,
                                      nickname, game_version, login_url, lang)
            if not mr:
                print_warning(f"MajorRegister failed (try {bot_try+1})")
                await asyncio.sleep(0.4)
                continue
            await asyncio.sleep(0.25)
            res_json = None
            for _ in range(3):
                mp, lp = await get_payload(access_token, open_id, platform,
                                           game_version, lang, region=region)
                res_json = await major_login(mp, login_url, release_v)
                if res_json and _gd(res_json, 8):
                    login_payload = lp
                    break
                res_json = None
                await asyncio.sleep(0.35)
            if not res_json:
                print_warning(f"MajorLogin failed (try {bot_try+1})")
                continue
            jwt_token = _gd(res_json, 8)
            server_url_raw = _gd(res_json, 10)
            server_time = _gd(res_json, 21)
            acc_id_raw = _gd(res_json, 1)
            if not jwt_token:
                continue
            if not server_url_raw:
                cr = await choose_region(region, jwt_token, login_url, release_v)
                if cr != 200:
                    print_warning(f"ChooseRegion failed (try {bot_try+1})")
                    continue
                await asyncio.sleep(0.25)
                for _ in range(3):
                    mp2, lp2 = await get_payload(access_token, open_id, platform,
                                                 game_version, lang, region=region)
                    res_json2 = await major_login(mp2, login_url, release_v)
                    if res_json2 and _gd(res_json2, 10):
                        res_json = res_json2; login_payload = lp2
                        break
                    await asyncio.sleep(0.35)
                jwt_token = _gd(res_json, 8)
                server_url_raw = _gd(res_json, 10)
                server_time = _gd(res_json, 21)
                acc_id_raw = _gd(res_json, 1)
            aes_ak, iv_i = _extract_key_iv(res_json)
            if not (jwt_token and aes_ak and iv_i):
                print_warning(f"AES key/IV failed (try {bot_try+1})")
                continue
            ld = await get_login_data(login_payload, jwt_token, server_url_raw, release_v)
            level, exp, likes = 1, 0, 0
            if ld:
                level = int(_gf_field(ld, 6, 1) or 1)
                exp = int(_gf_field(ld, 7, 0) or 0)
                likes = int(_gf_field(ld, 8, 0) or 0)
                nickname = str(_gf_field(ld, 4, nickname) or nickname)
            return {
                "uid": str(uid),
                "password": acc_password,
                "account_id": str(acc_id_raw),
                "nickname": nickname,
                "region": region,
                "level": level, "exp": exp, "likes": likes,
                "token": jwt_token,
                "server_url": server_url_raw,
                "release_version": release_v,
                "client_version": game_version,
                "server_time": server_time,
                "aes_ak": aes_ak.hex(), "iv_i": iv_i.hex(),
                "access_token": access_token,
                "open_id": open_id,
                "platform": str(platform),
            }
        except Exception as e:
            print_error(f"create attempt {bot_try+1}: {e}")
            await asyncio.sleep(0.35)
    return None

def _load_existing():
    """Load previously saved accounts (JSON + companion uid:password) without deleting anything."""
    existing = []
    seen = set()

    def _add(uid, pw, extra=None):
        uid = str(uid or "").strip()
        pw = str(pw or "").strip()
        if not uid or uid in seen:
            return
        seen.add(uid)
        rec = {"uid": uid, "password": pw}
        if isinstance(extra, dict):
            rec.update({k: v for k, v in extra.items() if k not in rec})
        existing.append(rec)

    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            rows = loaded.get("accounts", []) if isinstance(loaded, dict) else loaded
            if isinstance(rows, list):
                for ad in rows:
                    if isinstance(ad, dict):
                        _add(ad.get("uid"), ad.get("password"), ad)
        except Exception as e:
            print_warning(f"Could not read existing {OUTPUT_FILE}: {e}")

    if os.path.exists(UIDPASS_FILE):
        try:
            with open(UIDPASS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if ":" in line:
                        uid, pw = line.split(":", 1)
                        _add(uid, pw)
        except Exception as e:
            print_warning(f"Could not read existing {UIDPASS_FILE}: {e}")
    return existing

def _save_uidpass(data):
    """Write companion uid:password file (one account per line, deduped)."""
    lines = []
    seen = set()
    for ad in data.get("accounts", []):
        uid = str(ad.get("uid", "")).strip()
        pw = str(ad.get("password", "")).strip()
        if uid and pw and uid not in seen:
            seen.add(uid)
            lines.append(f"{uid}:{pw}")
    tmp = UIDPASS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))
    os.replace(tmp, UIDPASS_FILE)

def _save(data):
    tmp = OUTPUT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, OUTPUT_FILE)
    _save_uidpass(data)

def _ask(prompt, default=""):
    try:
        raw = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        raise KeyboardInterrupt
    return raw or default

async def run():
    print("=" * 64)
    print("  GUEST-GEN  |  OB56/V5  |  Termux Ready")
    print("=" * 64)
    region = _ask("Region [BD]: ", "BD").upper() or "BD"
    while True:
        raw = _ask("How many guest IDs to create (no 4 limit) [4]: ", "4")
        try:
            count = int(raw)
            if count >= 1:
                break
        except ValueError:
            pass
        print_error("Enter a number >= 1")
    while True:
        raw = _ask("Threads / parallel speed [2] (max 40): ", "2")
        try:
            workers = int(raw)
            if workers >= 1:
                break
        except ValueError:
            pass
        print_error("Enter a number >= 1")
    workers = max(1, min(40, workers))
    guild_ans = _ask("Guild join lagbe? (y/n) [n]: ", "n").lower()
    do_guild = guild_ans in ("y", "yes")
    clan_id = ""
    if do_guild:
        while not clan_id:
            clan_id = _ask("Guild ID: ", "").strip()
            if not clan_id:
                print_error("Guild ID lagbei")
    existing = _load_existing()
    if existing:
        print_info(f"Existing accounts kept: {len(existing)} (new ones will be appended)")
    print_info(f"region={region} | new={count} | workers={workers} | guild_join={'YES ('+clan_id+')' if do_guild else 'SKIP'}")
    data = {"region": region, "count": count, "clan_id": clan_id if do_guild else None,
            "guild_join": do_guild, "workers": workers, "accounts": existing}
    known_uids = {str(ad.get("uid", "")).strip() for ad in existing}
    new_accounts = []
    _save(data)

    created = 0
    attempt = 0
    max_attempts = max(count * 6, 24)
    lock = asyncio.Lock()
    stop = asyncio.Event()
    # pre-warm caches once (gen.py style) instead of per-account
    await version_config(region)

    async def worker():
        nonlocal created, attempt
        while not stop.is_set():
            async with lock:
                if created >= count or attempt >= max_attempts or stop.is_set():
                    return
                attempt += 1
                my_created = created
            if workers == 1:
                if my_created > 0 and my_created % 2 == 0:
                    await asyncio.sleep(2.0)
            else:
                await asyncio.sleep(random.uniform(0.02, 0.08))
            try:
                ad = await create_one_guest(region)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print_error(f"worker error: {e}")
                continue
            if not ad:
                continue
            async with lock:
                if created >= count:
                    return
                uid = str(ad.get("uid", "")).strip()
                if uid not in known_uids:
                    known_uids.add(uid)
                    data["accounts"].append(ad)
                    new_accounts.append(ad)
                    _save(data)
                created += 1
                n = created
                total = len(data["accounts"])
            print_success(f"[+{n}/{count} | total {total}] {ad['nickname']} | auth_uid={ad['uid']} | game_uid={ad['account_id']}")

    tasks = [asyncio.create_task(worker()) for _ in range(workers)]
    try:
        await asyncio.gather(*tasks)
    except Exception:
        stop.set()
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise

    if created < count:
        print_warning(f"Only {created}/{count} created (saved). Re-run to add more? This run replaces the file.")
        return
    if do_guild and new_accounts:
        print_info(f"Sending guild join requests to {clan_id} for {len(new_accounts)} new accounts...")
        for i, ad in enumerate(new_accounts, 1):
            try:
                ok, msg = await join_guild(ad["token"], clan_id, region_hint=region,
                                           server_url=ad.get("server_url"),
                                           release_version=ad.get("release_version"))
                if ok:
                    print_success(f"Guild join [{i}/{len(new_accounts)}] uid={ad['account_id']} -> HTTP 200")
                else:
                    print_warning(f"Guild join [{i}/{len(new_accounts)}] uid={ad['account_id']} -> {msg}")
            except Exception as e:
                print_error(f"Guild join [{i}/{len(new_accounts)}]: {e}")
            await asyncio.sleep(0.25)
    print_success(f"DONE. +{created} new, {len(data['accounts'])} total -> {OUTPUT_FILE}, {UIDPASS_FILE}")

async def _main():
    try:
        await run()
    except KeyboardInterrupt:
        print_warning("Stopped by user.")
    finally:
        global _SHARED_HTTP, _SHARED_CONNECTOR
        if _SHARED_HTTP is not None and not _SHARED_HTTP.closed:
            await _SHARED_HTTP.close()
        _SHARED_HTTP = None
        _SHARED_CONNECTOR = None

if __name__ == "__main__":
    asyncio.run(_main())
