# -*- coding: utf-8 -*-
# ==============================================================================
#  MAHDI ACCOUNT GENERATOR API (/gen) + WEB PANEL (BD / IND / ME)
#  Endpoint: /gen?cuonect=10&server=ME&name=xore&bio=هلا مهدي&key=Xxmahdi.py
#  Max Accounts per request: 50 | Client IP awareness + Bio support + File export
# ==============================================================================

import io
import os
import re
import json
import hmac
import time
import uuid
import base64
import random
import hashlib
import threading
import warnings
from datetime import datetime
from urllib.parse import unquote
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, request, jsonify, Response, send_file
import requests
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

try:
    from google_play_scraper import app as play_scraper
except Exception:
    play_scraper = None

urllib3.disable_warnings()
warnings.filterwarnings("ignore")

# ═══════════════════════════════════════════════════════════════
#  CONFIG & SERVER DEFINITIONS (BD + IND + ME)
# ═══════════════════════════════════════════════════════════════
API_KEY_REQUIRED = os.environ.get("API_KEY", "Xxmahdi.py")
MAX_ACCOUNTS_PER_REQUEST = 50
DEFAULT_REGION = "BD"
DEFAULT_BIO = "هلا مهدي\nكيف الحال"

FALLBACK_API_BASE = "https://100067.connect.garena.com"
FALLBACK_MAJOR_BASE = "https://loginbp.ppmainecoonghj.com"
FALLBACK_RELEASE_VERSION = "OB55"
FALLBACK_APP_VER = {
    "BD": "1.132.21",
    "IND": "1.134.21",
    "ME": "1.132.21",
}
API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

CLIENT_BASE_FALLBACK = {
    "BD": "https://clientbp.ppmainecoonghj.com",
    "IND": "https://client.ind.freefiremobile.com",
    "ME": "https://clientbp.ppmainecoonghj.com",
}

AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

REGION_LANG = {
    "BD": "bn",
    "IND": "hi",
    "ME": "ar",
    "PK": "ur",
    "SG": "en",
    "ID": "id",
    "CIS": "ru",
    "TH": "th",
    "EU": "en",
    "US": "en",
    "SAC": "es",
    "VN": "vi",
    "TW": "zh",
    "BR": "pt",
}
REGION_ALIASES = {
    "BD": ["BD"],
    "IND": ["IND", "IN"],
    "ME": ["ME"],
}

_CLEAN_TAGS = [
    "・", "٭", "ッ", "么", "シ", "乡", "气", "々",
    "⁰", "¹", "²", "³", "⁴", "⁵", "⁶", "⁷", "⁸", "⁹",
    "ᵃ", "ᵉ", "ⁱ", "ᵒ", "ᵘ", "ˣ",
]

SKILL_HOMER = 5506
CLAIM_AVATAR_PAYLOAD = bytes.fromhex("27 D2 78 C5 57 91 4A 29 99 12 90 FC 2D C8 F6 D2")
CHOOSE_PIC_PAYLOAD = bytes.fromhex("9B B7 A3 17 CD 23 52 54 FE D7 1E C2 EB A1 E7 18")

DEVICES = [
    ("SM-S918B", "Jio", "Adreno 740"),
    ("SM-S908B", "Airtel", "Adreno 730"),
    ("OnePlus 11", "Airtel", "Adreno 740"),
    ("Xiaomi 13 Pro", "Grameenphone", "Adreno 660"),
    ("Pixel 7 Pro", "Robi", "Mali-G78"),
    ("Nothing Phone 2", "Airtel", "Adreno 730"),
]

DEVICE_NAMES = [
    "samsung SM-S918B",
    "samsung SM-S908B",
    "OnePlus CPH2449",
    "Xiaomi 2210132G",
    "Google Pixel 7 Pro",
    "Nothing A065",
]

ANDROID_OS_VERSIONS = [
    "Android OS 11 / API-30 (RP1A.200720.012)",
    "Android OS 12 / API-31 (SP1A.210812.016)",
    "Android OS 13 / API-33 (TP1A.220624.014)",
    "Android OS 14 / API-34 (UP1A.231005.007)",
    "Android OS 15 / API-35 (AP3A.240905.015.A2)",
]

COOKIES = [
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7JixXpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv",
    "datadome=oYpIhVco_RFvLHe_T9KFd5wuY0gcQuNfrlt4rHJY5QOkwv4TGt8gPMK32MbHuBdzJyfXnXlfzNZT_2tHr2kys8AMYT2~T71QP1S78_7Pdx4JLOXdSrflPT6cOX2vsyJh",
]

_XOR_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACC_TXT_FILE = os.path.join(BASE_DIR, "acc.txt")
PROXIES_FILE = os.path.join(BASE_DIR, "proxies.txt")

_tl = threading.local()
_reg_gate_lock = threading.Lock()
_last_reg_ts = 0.0
REGISTER_INTERVAL = 0.12

app = Flask(__name__)


# ═══════════════════════════════════════════════════════════════
#  CLIENT IP & REQUEST HELPERS
# ═══════════════════════════════════════════════════════════════
def get_client_ip(req) -> str:
    xff = req.headers.get("X-Forwarded-For", "")
    if xff:
        first_ip = xff.split(",")[0].strip()
        if first_ip:
            return first_ip
    xri = req.headers.get("X-Real-IP", "").strip()
    if xri:
        return xri
    cf_ip = req.headers.get("CF-Connecting-IP", "").strip()
    if cf_ip:
        return cf_ip
    return req.remote_addr or "0.0.0.0"


def _normalize_region(raw_server: str) -> str:
    s = (raw_server or DEFAULT_REGION).strip().upper()
    if s in ("IN", "IND", "INDIA"):
        return "IND"
    if s in ("ME", "MEA", "MIDDLE EAST", "AR"):
        return "ME"
    if s in ("BD", "BANGLADESH"):
        return "BD"
    return "BD"


def _normalize_bio(bio_text: str) -> str:
    if not bio_text:
        return ""
    text = unquote(str(bio_text)).replace("\\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    return "\n".join(lines)


def _host_of(url: str) -> str:
    return url.replace("https://", "").replace("http://", "").split("/")[0]


def _wait_reg_slot():
    global _last_reg_ts
    while True:
        with _reg_gate_lock:
            now = time.time()
            wait = REGISTER_INTERVAL - (now - _last_reg_ts)
            if wait <= 0:
                _last_reg_ts = now
                return
        time.sleep(min(wait, 0.08))


# ═══════════════════════════════════════════════════════════════
#  CORE PROTOCOL, VERSION & ACCOUNT CREATION ENGINE
# ═══════════════════════════════════════════════════════════════
def _get_playstore_version(region="BD") -> str:
    pkg = "com.garena.game.ffi" if str(region).upper() in ("IND", "IN") else "com.dts.freefireth"
    if play_scraper:
        for p in (pkg, "com.dts.freefireth"):
            try:
                av = play_scraper(p).get("version")
                if av:
                    return str(av).strip()
            except Exception:
                pass
    try:
        r = requests.get(
            f"https://play.google.com/store/apps/details?id={pkg}&hl=en&gl=US",
            headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36"},
            timeout=5,
            verify=False,
        )
        if r.status_code == 200:
            vers = re.findall(r"\b(1\.\d{1,3}\.\d{1,3})\b", r.text)
            real = [v for v in vers if v != "1.000.000"]
            if real:
                return real[-1]
    except Exception:
        pass
    return FALLBACK_APP_VER.get(str(region).upper(), "1.132.21")


def check_version(region="BD"):
    reg_up = _normalize_region(region)
    appv = _get_playstore_version(reg_up)
    aliases = REGION_ALIASES.get(reg_up, [reg_up])

    for reg_code in aliases:
        lang = REGION_LANG.get(reg_code, "en")
        ver_try = appv
        for _ in range(2):
            urls = [
                f"https://version.ggwhitehawk.com/live/ver.php?version={ver_try}&lang={lang}"
                f"&device=android&channel=android&appstore=googleplay&region={reg_code}"
                f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0",
                f"https://version.ggwhitehawk.com/live/ver.php?version={ver_try}&lang=en"
                f"&device=android&channel=android&appstore=googleplay&region=ID"
                f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0",
            ]
            next_ver = None
            for url in urls:
                try:
                    r = requests.get(url, timeout=6, verify=False)
                    if r.status_code != 200:
                        continue
                    j = r.json()
                    if j.get("remote_version"):
                        next_ver = str(j["remote_version"]).strip()
                    su = (j.get("server_url") or "").strip().rstrip("/")
                    if not su:
                        continue
                    if not su.startswith(("http://", "https://")):
                        su = "https://" + su
                    rel = str(j.get("latest_release_version") or FALLBACK_RELEASE_VERSION).strip()
                    rv = str(j.get("remote_version") or ver_try).strip()
                    gops = [u.strip().rstrip("/") for u in j.get("gop_url", "").split(";") if u.strip()]
                    gop1 = gops[0] if gops else FALLBACK_API_BASE
                    if not gop1.startswith(("http://", "https://")):
                        gop1 = "https://" + gop1
                    return {
                        "release_version": rel,
                        "client_version": rv,
                        "app_version": appv,
                        "major_base": su,
                        "api_base": gop1,
                        "live": True,
                    }
                except Exception:
                    pass
            if next_ver and next_ver != ver_try:
                ver_try = next_ver
            else:
                break

    return {
        "release_version": FALLBACK_RELEASE_VERSION,
        "client_version": appv,
        "app_version": appv,
        "major_base": CLIENT_BASE_FALLBACK.get(reg_up, FALLBACK_MAJOR_BASE),
        "api_base": FALLBACK_API_BASE,
        "live": False,
    }


def _load_proxies():
    if not os.path.exists(PROXIES_FILE):
        return []
    plist = []
    try:
        with open(PROXIES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                p = line.strip()
                if not p or p.startswith("#"):
                    continue
                if "://" not in p:
                    parts = p.split(":")
                    if len(parts) == 4:
                        ip_h, port_h, usr_h, pwd_h = parts
                        p = f"http://{usr_h}:{pwd_h}@{ip_h}:{port_h}"
                    else:
                        p = f"http://{p}"
                plist.append(p)
    except Exception:
        pass
    return plist


def _apply_proxy_for_client(s, client_ip: str = ""):
    plist = _load_proxies()
    if plist:
        idx = int(hashlib.md5(client_ip.encode()).hexdigest(), 16) % len(plist) if client_ip else random.randrange(len(plist))
        px = plist[idx]
        s.proxies.clear()
        s.proxies.update({"http": px, "https": px})
    else:
        s.proxies.clear()


def _get_session(client_ip: str = "", rotate_proxy: bool = False):
    s = getattr(_tl, "s", None)
    if s is None:
        s = requests.Session()
        s.verify = False
        ad = HTTPAdapter(
            max_retries=Retry(total=0, connect=0, read=0, status=0),
            pool_connections=20,
            pool_maxsize=40,
        )
        s.mount("https://", ad)
        s.mount("http://", ad)
        s.headers.update({"Connection": "Keep-Alive", "Accept-Encoding": "gzip, deflate"})
        _tl.s = s
        _apply_proxy_for_client(s, client_ip)
    elif rotate_proxy:
        _apply_proxy_for_client(s, client_ip)

    if client_ip:
        s.headers["X-Forwarded-For"] = client_ip
        s.headers["X-Real-IP"] = client_ip
    return s


def _sign(payload: str) -> str:
    return hmac.new(API_HEX_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def _encrypt(raw: bytes) -> bytes:
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))


def _varint(n: int) -> bytes:
    if n < 0:
        return b""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _proto(fields: dict) -> bytes:
    out = bytearray()
    for fn, v in fields.items():
        if isinstance(v, dict):
            if not v:
                continue
            nested = _proto(v)
            out.extend(_varint((fn << 3) | 2) + _varint(len(nested)) + nested)
        elif isinstance(v, int):
            out.extend(_varint((fn << 3) | 0) + _varint(v))
        elif isinstance(v, (str, bytes)):
            ev = v.encode() if isinstance(v, str) else v
            out.extend(_varint((fn << 3) | 2) + _varint(len(ev)) + ev)
    return bytes(out)


def _dec_varint(data, off):
    r = 0
    s = 0
    while off < len(data):
        b = data[off]
        r |= (b & 0x7F) << s
        off += 1
        if not (b & 0x80):
            return r, off
        s += 7
    return None, off


def _extract_raw_fields(data):
    r = {}
    off = 0
    n = len(data)
    while off < n:
        h, off = _dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = _dec_varint(data, off)
            if v is not None:
                r[fn] = v
        elif wt == 2:
            ln, off = _dec_varint(data, off)
            if ln is None or off + ln > n:
                break
            r[fn] = bytes(data[off:off + ln])
            off += ln
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return r


def _dec_proto(data):
    out = {}
    off = 0
    while off < len(data):
        h, off = _dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = _dec_varint(data, off)
            if v is not None:
                out[fn] = v
        elif wt == 2:
            ln, off = _dec_varint(data, off)
            if ln is None or off + ln > len(data):
                break
            val = data[off:off + ln]
            off += ln
            try:
                s = val.decode("utf-8")
                out[fn] = s if s else val.hex()
            except UnicodeDecodeError:
                n = _dec_proto(val)
                out[fn] = n if n else val.hex()
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return out


def _extract_major_login(ml_resp):
    if not ml_resp or len(ml_resp) <= 32:
        return None
    cands = [ml_resp[64:], ml_resp] if (len(ml_resp) > 64 and ml_resp[0] != 0x0A) else [ml_resp, ml_resp[64:]]
    for cand in cands:
        if not cand:
            continue
        rf = _extract_raw_fields(cand)
        jb = rf.get(8)
        if isinstance(jb, bytes) and len(jb) > 50:
            ub = rf.get(10)
            return {
                "account_id": rf.get(1) if isinstance(rf.get(1), int) else None,
                "jwt": jb.decode("utf-8", "ignore"),
                "url": ub.decode("utf-8", "ignore") if isinstance(ub, bytes) else None,
            }
    return None


def _major_register_result(raw: bytes):
    if not raw:
        return None
    if len(raw) % 16 == 0:
        try:
            dec = unpad(AES.new(AES_KEY, AES.MODE_CBC, AES_IV).decrypt(raw), 16)
            rf = _extract_raw_fields(dec)
            if 1 in rf and isinstance(rf[1], int):
                return rf[1]
        except Exception:
            pass
    rf = _extract_raw_fields(raw)
    return rf.get(1) if isinstance(rf.get(1), int) else None


def _build_clean_name(base_name: str, used_names: set, ascii_fallback: bool = False) -> str:
    clean = (base_name or "xore").strip()
    if ascii_fallback:
        clean = re.sub(r"[^A-Za-z0-9_]", "", clean) or "xore"
        for _ in range(100):
            tag = random.choice(["x", "z", "v", "k", "m", "n"]) + random.choice(["a", "e", "i", "o", "u"])
            cand = f"{clean}_{tag}"
            if cand not in used_names:
                used_names.add(cand)
                return cand
        return f"{clean}_x"

    for _ in range(120):
        t1 = random.choice(_CLEAN_TAGS)
        t2 = random.choice(_CLEAN_TAGS) if random.random() < 0.45 else ""
        cand = f"{clean}{t1}{t2}"
        if cand not in used_names:
            used_names.add(cand)
            return cand

    fb = f"{clean}・{random.choice(_CLEAN_TAGS)}"
    used_names.add(fb)
    return fb


def _make_password(length: int = 32) -> str:
    alphabet = "0123456789ABCDEF"
    return "".join(random.choice(alphabet) for _ in range(length))


def _field14(open_id: str) -> bytes:
    ob = open_id.encode("utf-8")
    return bytes(ob[i] ^ _XOR_KEYSTREAM[i % 32] for i in range(len(ob)))


def _decode_jwt_claims(jwt_token: str) -> dict:
    pb = jwt_token.split(".")[1]
    pb += "=" * ((4 - len(pb) % 4) % 4)
    return json.loads(base64.urlsafe_b64decode(pb))


def _client_or_region_ip(region: str = "BD", client_ip: str = "") -> str:
    if client_ip and re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", client_ip.strip()):
        return client_ip.strip()
    reg = str(region or DEFAULT_REGION).upper()
    if reg in ("IND", "IN"):
        a, b = random.choice([(27, 56), (27, 61), (49, 36), (106, 200), (157, 48), (223, 178)])
    elif reg == "ME":
        a, b = random.choice([(94, 96), (188, 247), (5, 36), (78, 93), (91, 74), (176, 16)])
    else:
        a, b = random.choice([(42, 0), (59, 152), (103, 108), (103, 230), (118, 179), (27, 147)])
    return f"{a}.{b}.{random.randint(1, 254)}.{random.randint(2, 253)}"


def _login_proto(open_id, access_token, lang, region, client_ver, device_name=None, client_ip="") -> bytes:
    reg = _normalize_region(region)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    device_uuid = f"Google|{uuid.uuid4()}"
    ip = _client_or_region_ip(reg, client_ip)
    chosen_device = device_name or random.choice(DEVICE_NAMES)
    chosen_os = random.choice(ANDROID_OS_VERSIONS)

    payload = {}
    if reg in ("IND", "IN"):
        payload.update({
            3: now_str, 4: "free fire", 5: 1, 7: client_ver,
            8: chosen_os, 9: "Handheld", 10: "WIFI", 11: "WIFI",
            12: 1610, 13: 720, 14: "272", 15: "ARM64 FP ASIMD AES | 5606 | 8",
            16: 7659, 17: "Adreno (TM) 610",
            18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
            19: device_uuid, 20: ip, 21: lang, 22: str(open_id), 23: "4",
            24: "Handheld", 25: chosen_device, 26: "IND", 29: str(access_token),
            30: 1, 41: "WIFI", 42: "WIFI", 57: "7428b253defc164018c604a1ebbfebdf",
            60: 105308, 61: 71063, 62: 2425, 64: 71191, 65: 105308, 66: 71191, 67: 105308,
            73: 3,
            74: "/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/lib/arm64",
            76: 3,
            77: "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~TLO6Vcw_gTgruDm7-RlXBw==/com.garena.game.ffi-xLdrCd1_-yHt8gZWu5hoYw==/base.apk",
            78: 3, 79: 2, 81: "64", 83: "2019121269", 86: "OpenGLES2",
            87: 4095, 88: 4, 92: 23280, 93: "android",
            94: "KqsHT0cG8J6T3KEYS5LdBYzcF7/3nDqu2jkhBqo5qOU5dHm1PoLlrhou3p5Rei7YKosANKYYDfUDguXUGUyDaZPlgPtHI8h/8YUY6YVDwfkg1fQf",
            95: 111207, 96: '{"cur_rate":[60,90,120],"support_etc2":false}', 97: 1, 99: "4", 100: "4",
            102: {}, 104: 35985, 105: 1,
            106: "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
            107: "1.1686d744a88f55b9",
        })
    else:
        reg_code = "ME" if reg == "ME" else "BD"
        payload.update({
            3: now_str, 4: "free fire", 5: 1, 7: client_ver,
            8: chosen_os, 9: "Handheld", 10: "WIFI", 11: "WIFI",
            12: 1610, 13: 720, 14: "272", 15: "ARM64 FP ASIMD AES | 5606 | 8",
            16: 7659, 17: "Adreno (TM) 610",
            18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
            19: device_uuid, 20: ip, 21: lang, 22: str(open_id), 23: "4",
            24: "Handheld", 25: chosen_device, 26: reg_code, 29: str(access_token),
            30: 1, 41: "WIFI", 42: "WIFI", 57: "7428b253defc164018c604a1ebbfebdf",
            60: 105308, 61: 71075, 62: 2425, 64: 71203, 65: 105308, 66: 71203, 67: 105308,
            73: 2,
            74: "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64",
            76: 1,
            77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk",
            78: 3, 79: 2, 81: "64", 83: "2019121229", 85: 3, 86: "OpenGLES2",
            87: 4095, 88: 4, 92: 10123, 93: "android",
            94: "KqsHT/JBfwCTDMrgzKaDGNvGCbzfv1uZ2UygUeRU+Tgdrz78N42mIyaTLaKXIJ2Wx1WsVrUvLhxBcq2OO0dMoVwxYeruFFxb/8ByahXQZzVgE5Vq",
            95: 111207, 96: '{"cur_rate":[60,90,120],"support_etc2":false}', 97: 1, 99: "4", 100: "4",
            102: bytes.fromhex("43014246555d055663"), 103: 1, 104: 49863, 105: 1,
            106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
            107: "1.7808b26c4b1c200c",
        })

    return _encrypt(_proto(payload))


def register_guest_only(region="BD", vc=None, client_ip=""):
    reg = _normalize_region(region)
    lang = REGION_LANG.get(reg, "en")
    session = _get_session(client_ip=client_ip, rotate_proxy=True)
    api_base = vc["api_base"]
    appv = vc["app_version"]

    try:
        dev_model, _, _ = random.choice(DEVICES)
        ua = f"GarenaMSDK/4.0.44({dev_model} ;Android 13;{lang};{reg};app {appv} 2019118047;)"
        password = _make_password(32)
        reg_body = json.dumps(
            {"app_id": 100067, "client_type": 2, "password": password, "source": 2},
            separators=(",", ":"),
        )
        rh = {
            "Host": _host_of(api_base),
            "User-Agent": ua,
            "Cookie": random.choice(COOKIES),
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Signature {_sign(reg_body)}",
        }
        if client_ip:
            rh["X-Forwarded-For"] = client_ip
        _wait_reg_slot()
        r = session.post(f"{api_base}/api/v2/oauth/guest:register", headers=rh, data=reg_body, timeout=10)
        if r.status_code in (429, 503):
            time.sleep(1.2)
            return None
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        uid = str(j["data"]["uid"])
        return {"uid": uid, "password": password, "ua": ua, "cookie": rh["Cookie"]}
    except Exception:
        return None


def _apply_homer_avatar_bio(session, jwt_token: str, surl: str, rel_ver: str, bio_text: str, client_ip: str = ""):
    hdrs = {
        "Host": _host_of(surl),
        "authorization": f"Bearer {jwt_token}",
        "x-ga": "v1 1",
        "content-type": "application/x-www-form-urlencoded",
        "accept-encoding": "deflate, gzip",
        "releaseversion": str(rel_ver),
        "user-agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "accept": "*/*",
        "x-unity-version": "2022.3.47f1",
    }
    if client_ip:
        hdrs["X-Forwarded-For"] = client_ip

    homer_ok = False
    avatar_ok = False
    bio_ok = False

    try:
        p1 = _encrypt(_proto({1: 1}))
        r1 = session.post(f"{surl}/GiveAccountNewbieRoles", headers=hdrs, data=p1, timeout=12)
        time.sleep(0.2)
        homer_fields = {
            1: {1: 102000037},
            2: {1: 102000037, 2: 50462976, 3: 414929892933512066, 4: 0},
            6: {1: {1: 1, 2: 102000037, 3: {1: 3, 2: SKILL_HOMER}, 6: "PRESET 1", 7: 1}},
            11: 1,
        }
        p2 = _encrypt(_proto(homer_fields))
        r2 = session.post(f"{surl}/SelectPresetLoadout", headers=hdrs, data=p2, timeout=12)
        homer_ok = (r1.status_code == 200 and r2.status_code == 200)
    except Exception:
        homer_ok = False

    try:
        ra1 = session.post(f"{surl}/ClaimAvatarProficiencyAward", headers=hdrs, data=CLAIM_AVATAR_PAYLOAD, timeout=12)
        ra2 = session.post(f"{surl}/ChooseHeadPic", headers=hdrs, data=CHOOSE_PIC_PAYLOAD, timeout=12)
        avatar_ok = (ra1.status_code == 200 and ra2.status_code == 200)
    except Exception:
        avatar_ok = False

    clean_bio = _normalize_bio(bio_text)
    if clean_bio:
        try:
            bh = dict(hdrs)
            bh["user-agent"] = "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
            bh["x-unity-version"] = "2018.4.12f1"
            bh["x-ga-sv"] = str(int(time.time()))
            pb = _encrypt(_proto({2: 17, 8: clean_bio, 9: 1}))
            rb = session.post(f"{surl}/UpdateSocialBasicInfo", headers=bh, data=pb, timeout=12)
            bio_ok = (rb.status_code == 200)
        except Exception:
            bio_ok = False

    return homer_ok, avatar_ok, bio_ok


def create_and_setup_account(
    guest,
    base_name: str,
    bio_text: str,
    used_names: set,
    name_lock: threading.Lock,
    region="BD",
    vc=None,
    client_ip="",
):
    reg = _normalize_region(region)
    lang = REGION_LANG.get(reg, "en")
    session = _get_session(client_ip=client_ip)
    uid = guest["uid"]
    password = guest["password"]
    chosen_device = random.choice(DEVICE_NAMES)

    api_base = vc["api_base"]
    major_base = vc["major_base"]
    rel_ver = vc["release_version"]
    client_ver = vc["client_version"]

    try:
        dev_id = f"02-{uuid.uuid4()}"
        tok_body = json.dumps(
            {
                "client_id": 100067,
                "client_secret": API_HEX_KEY,
                "client_type": 2,
                "device_id": dev_id,
                "password": password,
                "response_type": "token",
                "uid": int(uid) if uid.isdigit() else uid,
            },
            separators=(",", ":"),
        )
        th = {
            "Host": _host_of(api_base),
            "User-Agent": guest["ua"],
            "Cookie": guest["cookie"],
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Signature {_sign(tok_body)}",
        }
        if client_ip:
            th["X-Forwarded-For"] = client_ip
        r = session.post(f"{api_base}/api/v2/oauth/guest/token:grant", headers=th, data=tok_body, timeout=10)
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        access_token = j["data"]["access_token"]
        open_id = j["data"]["open_id"]

        major_host = _host_of(major_base)
        mh = {
            "Host": major_host,
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": str(int(time.time())),
            "Authorization": f"Bearer {access_token}",
            "X-GA": "v1 1",
            "ReleaseVersion": rel_ver,
            "Content-Type": "application/octet-stream",
            "X-Unity-Version": "2018.4.12f1",
        }
        ml_hdr = {
            "Host": major_host,
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": str(int(time.time())),
            "Authorization": "Bearer ",
            "X-GA": "v1 1",
            "ReleaseVersion": rel_ver,
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.12f1",
        }
        if client_ip:
            mh["X-Forwarded-For"] = client_ip
            ml_hdr["X-Forwarded-For"] = client_ip

        def _pick_cand(ascii_fb=False):
            with name_lock:
                return _build_clean_name(base_name, used_names, ascii_fallback=ascii_fb)

        def _do_major_register():
            for cand_name in (_pick_cand(False), _pick_cand(False), _pick_cand(True)):
                enc_reg = _encrypt(_proto({
                    1: cand_name,
                    2: access_token,
                    3: open_id,
                    5: 102000007,
                    6: 4,
                    7: 1,
                    13: 1,
                    14: _field14(open_id),
                    15: lang,
                    16: 1,
                    22: FIELD_22,
                }))
                rr = session.post(f"{major_base}/MajorRegister", headers=mh, data=enc_reg, timeout=10)
                if rr.status_code == 200:
                    res_code = _major_register_result(rr.content)
                    if res_code in (None, 1):
                        return cand_name
                elif "dirty" not in (rr.text or "").lower():
                    return None
            return None

        name = _do_major_register()
        if not name:
            return None

        enc_login = _login_proto(
            open_id, access_token, lang, reg,
            client_ver=client_ver, device_name=chosen_device, client_ip=client_ip
        )

        login_resp = None
        for attempt in range(1, 5):
            if attempt > 1:
                time.sleep(0.25 if attempt == 2 else 0.5)
            r = session.post(f"{major_base}/MajorLogin", headers=ml_hdr, data=enc_login, timeout=10)
            if r.status_code == 200 and len(r.content) >= 20:
                login_resp = r
                break
            if r.status_code == 404 and attempt < 4:
                new_name = _do_major_register()
                if new_name:
                    name = new_name
                continue
            return None

        if login_resp is None:
            return None

        parsed = _extract_major_login(login_resp.content)
        if parsed and parsed.get("jwt"):
            jwt_token = parsed["jwt"]
            surl = parsed.get("url")
            acc_id = parsed.get("account_id")
        else:
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", login_resp.content)
            if not m:
                return None
            jwt_token = m.group(0).decode("utf-8", errors="ignore")
            surl = None
            acc_id = None

        claims = _decode_jwt_claims(jwt_token)
        lock_reg = str(claims.get("lock_region") or claims.get("noti_region") or "").upper()
        target_aliases = REGION_ALIASES.get(reg, [reg])

        if (not surl) or (lock_reg not in target_aliases):
            ch_hdr = dict(ml_hdr)
            ch_hdr["Authorization"] = f"Bearer {jwt_token}"
            for reg_try in target_aliases:
                cr = session.post(
                    f"{major_base}/ChooseRegion",
                    headers=ch_hdr,
                    data=_encrypt(_proto({1: reg_try})),
                    timeout=10,
                )
                if cr.status_code == 200:
                    time.sleep(0.2)
                    r2 = session.post(f"{major_base}/MajorLogin", headers=ml_hdr, data=enc_login, timeout=10)
                    if r2.status_code == 200:
                        p2 = _extract_major_login(r2.content)
                        if p2 and p2.get("jwt"):
                            jwt_token = p2["jwt"]
                            surl = p2.get("url") or surl
                            acc_id = p2.get("account_id") or acc_id
                            claims = _decode_jwt_claims(jwt_token)
                        else:
                            m2 = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", r2.content)
                            if m2:
                                jwt_token = m2.group(0).decode("utf-8", errors="ignore")
                                claims = _decode_jwt_claims(jwt_token)
                    break

        if not surl:
            surl = CLIENT_BASE_FALLBACK.get(reg, "https://clientbp.ppmainecoonghj.com")
        if not surl.startswith(("http://", "https://")):
            surl = "https://" + surl
        surl = surl.rstrip("/")

        gld_hdr = {
            "Host": _host_of(surl),
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": str(int(time.time())),
            "Authorization": f"Bearer {jwt_token}",
            "X-GA": "v1 1",
            "ReleaseVersion": rel_ver,
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.12f1",
        }
        if client_ip:
            gld_hdr["X-Forwarded-For"] = client_ip
        gr = session.post(f"{surl}/GetLoginData", headers=gld_hdr, data=enc_login, timeout=12)
        if gr.status_code != 200 or not gr.content:
            return None

        ld = None
        for off in (0, 64, 48, 32, 80, 16, 128, 8, 96):
            if off >= len(gr.content):
                continue
            c = _dec_proto(gr.content[off:])
            if c and len(c) >= 3:
                ld = c
                break
        if not ld:
            return None

        acc_id = acc_id or ld.get(1) or ld.get(5) or claims.get("account_id") or claims.get("external_id") or claims.get("uid")
        if not acc_id:
            return None

        clean_bio = _normalize_bio(bio_text)
        homer_ok, avatar_ok, bio_ok = _apply_homer_avatar_bio(
            session, jwt_token, surl, rel_ver, clean_bio, client_ip=client_ip
        )

        return {
            "uid": str(uid),
            "password": str(password),
            "account_id": str(acc_id),
            "name": name,
            "region": reg,
            "bio": clean_bio,
            "client_ip": client_ip,
            "homer": "OK" if homer_ok else "NO",
            "avatar": "OK" if avatar_ok else "NO",
            "bio_status": "OK" if bio_ok else "NO",
            "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    except Exception:
        return None


def format_accounts_txt(accounts: list) -> str:
    lines = []
    for idx, a in enumerate(accounts, start=1):
        bio_one_line = (a.get("bio") or "").replace("\n", " / ")
        lines.append(
            f"[{idx}] UID: {a['uid']} | PASS: {a['password']} | NAME: {a['name']} "
            f"| REGION: {a['region']} | HOMER: {a.get('homer', 'NO')} "
            f"| AVATAR: {a.get('avatar', 'NO')} | BIO: {bio_one_line}"
        )
    return "\n".join(lines) + ("\n" if lines else "")


def save_to_acc_txt(accounts: list, path: str = ACC_TXT_FILE):
    with open(path, "w", encoding="utf-8") as f:
        f.write(format_accounts_txt(accounts))


def generate_batch(region: str, base_name: str, bio_text: str, count: int, client_ip: str = "", threads: int = 8):
    reg = _normalize_region(region)
    total = max(1, min(int(count or 1), MAX_ACCOUNTS_PER_REQUEST))
    clean_bio = _normalize_bio(bio_text) if bio_text is not None else DEFAULT_BIO
    vc = check_version(reg)

    verified = []
    v_lock = threading.Lock()
    used_names = set()
    name_lock = threading.Lock()
    max_loops = 6
    loops = 0

    while len(verified) < total and loops < max_loops:
        loops += 1
        needed = total - len(verified)
        guests = []
        g_lock = threading.Lock()
        g_stop = threading.Event()
        p1_workers = min(threads, needed)

        def p1_worker():
            attempts = 0
            while not g_stop.is_set() and attempts < 8:
                attempts += 1
                g = register_guest_only(reg, vc=vc, client_ip=client_ip)
                if g:
                    with g_lock:
                        if len(guests) >= needed:
                            g_stop.set()
                            return
                        guests.append(g)
                        if len(guests) >= needed:
                            g_stop.set()
                            return

        with ThreadPoolExecutor(max_workers=p1_workers) as ex:
            for fut in [ex.submit(p1_worker) for _ in range(p1_workers)]:
                fut.result()

        guests = guests[:needed]
        if not guests:
            continue

        def p2_worker(guest):
            res = create_and_setup_account(
                guest,
                base_name,
                clean_bio,
                used_names,
                name_lock,
                region=reg,
                vc=vc,
                client_ip=client_ip,
            )
            if res:
                with v_lock:
                    if len(verified) < total:
                        verified.append(res)

        with ThreadPoolExecutor(max_workers=min(threads, len(guests))) as ex:
            for fut in [ex.submit(p2_worker, g) for g in guests]:
                fut.result()

    verified = verified[:total]
    save_to_acc_txt(verified, ACC_TXT_FILE)
    return verified


# ═══════════════════════════════════════════════════════════════
#  WEB UI (DARK CYBERPUNK / MATRIX STYLE)
# ═══════════════════════════════════════════════════════════════
HTML_PANEL = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>XORE / MAHDI — Account Generator API</title>
<style>
  :root {
    --bg: #070b14;
    --card: rgba(13, 20, 36, 0.88);
    --line: rgba(0, 255, 136, 0.25);
    --green: #00ff88;
    --cyan: #00d4ff;
    --text: #e6f1ff;
    --muted: #8fa3bf;
  }
  * { box-sizing: border-box; font-family: Tahoma, system-ui, sans-serif; }
  body {
    margin: 0; padding: 20px; background: var(--bg); color: var(--text);
    background-image: radial-gradient(circle at 20% 20%, rgba(0,255,136,0.08), transparent 45%),
                      radial-gradient(circle at 80% 80%, rgba(0,212,255,0.08), transparent 45%);
  }
  .box {
    max-width: 720px; margin: auto; background: var(--card); border: 1px solid var(--line);
    border-radius: 16px; padding: 22px; backdrop-filter: blur(12px);
    box-shadow: 0 0 35px rgba(0, 255, 136, 0.08);
  }
  h1 { margin: 0 0 6px; color: var(--green); font-size: 22px; }
  .sub { color: var(--muted); font-size: 13px; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
  label { display: block; font-size: 12px; color: var(--cyan); margin-bottom: 5px; }
  input, select, textarea {
    width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.14);
    background: #050811; color: var(--text); font-size: 14px; outline: none;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--green); }
  textarea { min-height: 75px; resize: vertical; }
  .row { margin-top: 12px; }
  .btns { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
  button, a.btn {
    cursor: pointer; border: none; border-radius: 10px; padding: 11px 16px; font-weight: bold;
    font-size: 14px; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
  }
  .btn-gen { background: var(--green); color: #04100a; }
  .btn-dl { background: rgba(0,212,255,0.16); color: var(--cyan); border: 1px solid rgba(0,212,255,0.4); }
  .btn-cp { background: rgba(255,255,255,0.08); color: var(--text); }
  pre {
    margin-top: 16px; background: #04070f; border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px; padding: 14px; color: #b7ffdc; font-size: 12.5px; overflow-x: auto;
    max-height: 360px; white-space: pre-wrap; word-break: break-word;
  }
  .pill { font-size: 12px; color: var(--muted); margin-top: 10px; }
</style>
</head>
<body>
<div class="box">
  <h1>⚡ MAHDI ACCOUNT API (/gen)</h1>
  <div class="sub">الحد الأقصى 50 حساب لكل طلب · دعم البايو · التقاط IP الطالب · حفظ تلقائي في acc.txt</div>

  <div class="grid">
    <div>
      <label>العدد (cuonect — أقصى 50)</label>
      <input id="cuonect" type="number" min="1" max="50" value="5">
    </div>
    <div>
      <label>السيرفر (server)</label>
      <select id="server">
        <option value="ME">ME (الشرق الأوسط)</option>
        <option value="BD">BD (بنغلاديش)</option>
        <option value="IND">IND (الهند)</option>
      </select>
    </div>
    <div>
      <label>اسم الحساب (name)</label>
      <input id="name" type="text" value="xore">
    </div>
    <div>
      <label>المفتاح (key)</label>
      <input id="key" type="text" value="Xxmahdi.py">
    </div>
  </div>

  <div class="row">
    <label>البايو (bio)</label>
    <textarea id="bio">هلا مهدي&#10;كيف الحال</textarea>
  </div>

  <div class="pill" id="urlPreview"></div>

  <div class="btns">
    <button class="btn-gen" onclick="runGen()">تشغيل /gen</button>
    <button class="btn-cp" onclick="copyUrl()">نسخ رابط API</button>
    <a class="btn btn-dl" id="dlLink" href="/download-acc?key=Xxmahdi.py">تحميل ملف acc.txt</a>
  </div>

  <pre id="out">بانتظار إرسال الطلب...</pre>
</div>

<script>
function buildApiUrl() {
  const c = Math.max(1, Math.min(50, parseInt(document.getElementById("cuonect").value || "1", 10)));
  const s = encodeURIComponent(document.getElementById("server").value);
  const n = encodeURIComponent(document.getElementById("name").value);
  const b = encodeURIComponent(document.getElementById("bio").value);
  const k = encodeURIComponent(document.getElementById("key").value);
  return `/gen?cuonect=${c}&server=${s}&name=${n}&bio=${b}&key=${k}`;
}
function refreshPreview() {
  const u = buildApiUrl();
  document.getElementById("urlPreview").textContent = "رابط الطلب: " + location.origin + u;
  document.getElementById("dlLink").href = `/download-acc?key=${encodeURIComponent(document.getElementById("key").value)}`;
}
["cuonect","server","name","bio","key"].forEach(id => {
  document.getElementById(id).addEventListener("input", refreshPreview);
  document.getElementById(id).addEventListener("change", refreshPreview);
});
refreshPreview();

function copyUrl() {
  navigator.clipboard.writeText(location.origin + buildApiUrl());
  alert("تم نسخ رابط API");
}

async function runGen() {
  const out = document.getElementById("out");
  out.textContent = "⏳ جاري التوليد وتطبيق البايو...";
  try {
    const res = await fetch(buildApiUrl());
    const data = await res.json();
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    out.textContent = "❌ خطأ في الاتصال: " + e;
  }
}
</script>
</body>
</html>
"""


# ═══════════════════════════════════════════════════════════════
#  API ROUTES
# ═══════════════════════════════════════════════════════════════
def _authorized(req) -> bool:
    provided = req.args.get("key") or req.headers.get("X-API-Key") or ""
    return bool(API_KEY_REQUIRED) and provided == API_KEY_REQUIRED


@app.route("/", methods=["GET"])
def home():
    return Response(HTML_PANEL, mimetype="text/html; charset=utf-8")


@app.route("/gen", methods=["GET", "POST"])
def gen_route():
    if not _authorized(request):
        return jsonify({
            "status": False,
            "error": "invalid_key",
            "message": "مفتاح key غير صحيح أو مفقود."
        }), 401

    client_ip = get_client_ip(request)
    raw_count = (
        request.args.get("cuonect")
        or request.args.get("connect")
        or request.args.get("count")
        or (request.get_json(silent=True) or {}).get("cuonect")
        or 1
    )
    raw_server = (
        request.args.get("server")
        or request.args.get("region")
        or (request.get_json(silent=True) or {}).get("server")
        or DEFAULT_REGION
    )
    raw_name = (
        request.args.get("name")
        or (request.get_json(silent=True) or {}).get("name")
        or "xore"
    )
    raw_bio = (
        request.args.get("bio")
        if "bio" in request.args
        else (request.get_json(silent=True) or {}).get("bio", DEFAULT_BIO)
    )

    try:
        requested_count = int(raw_count)
    except Exception:
        requested_count = 1

    if requested_count < 1:
        requested_count = 1

    capped = requested_count > MAX_ACCOUNTS_PER_REQUEST
    final_count = min(requested_count, MAX_ACCOUNTS_PER_REQUEST)
    region = _normalize_region(raw_server)
    clean_bio = _normalize_bio(raw_bio)

    t0 = time.time()
    accounts = generate_batch(
        region=region,
        base_name=str(raw_name).strip() or "xore",
        bio_text=clean_bio,
        count=final_count,
        client_ip=client_ip,
        threads=min(10, max(2, final_count)),
    )
    elapsed = round(time.time() - t0, 2)
    txt_content = format_accounts_txt(accounts)

    if request.args.get("format") == "txt":
        return Response(
            txt_content,
            mimetype="text/plain; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="acc.txt"'},
        )

    return jsonify({
        "status": True,
        "client_ip": client_ip,
        "server": region,
        "requested_count": requested_count,
        "generated_count": len(accounts),
        "max_limit": MAX_ACCOUNTS_PER_REQUEST,
        "capped_to_max": capped,
        "bio": clean_bio,
        "elapsed_seconds": elapsed,
        "file_name": "acc.txt",
        "accounts_txt": txt_content,
        "accounts": accounts,
    })


@app.route("/download-acc", methods=["GET"])
def download_acc():
    if not _authorized(request):
        return jsonify({"status": False, "error": "invalid_key"}), 401
    if not os.path.exists(ACC_TXT_FILE):
        save_to_acc_txt([], ACC_TXT_FILE)
    return send_file(
        ACC_TXT_FILE,
        as_attachment=True,
        download_name="acc.txt",
        mimetype="text/plain; charset=utf-8",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, threaded=True)
