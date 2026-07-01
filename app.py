import requests
import json
import time
import random
import uuid
import urllib3
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# تعطيل تحذيرات SSL (للتجربة فقط)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ===== تهيئة Flask =====
app = Flask(__name__)
CORS(app)  # للسماح بالطلبات من أي نطاق

# ===== البيانات الثابتة (عدّل ما تشاء) =====
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJndGF2NTEwMzFAZ21haWwuY29tIn0.LR0lbOdO6Qq5d_4X0jKUC6mx18PP1-w2ChvBXQTETw0"
PUBLISHER_ID = "MUSTAF-641324"
BASE_ASOTOOLS = "https://asotools.app"
REF_CODE = "MVt2oerW"

PACKAGES = [
    {"package": "com.onsoftware.giftcodefree", "reward": 9500},
    {"package": "com.SmartJoyStudio.SeaAnimalsPuzzlesforKIDS", "reward": 7600},
    {"package": "com.kolekciapps.listenbabyai", "reward": 4900},
    {"package": "com.autostudioai", "reward": 4560},
]

# ===== قائمة البروكسيات =====
PROXY_RAW = """
156.38.112.11	80
195.158.8.123	3128
8.211.49.86	10801
47.237.113.119	16010
172.237.73.24	80
65.108.203.36	18080
163.172.53.142	80
104.225.220.233	80
167.172.153.21	1080
"""

def parse_proxies(raw):
    proxies = []
    for line in raw.strip().split( \n ):
        parts = line.split()
        if len(parts) >= 2:
            ip, port = parts[0].strip(), parts[1].strip()
            if ip and port and ip != "0.0.0.0":
                proxies.append(f"http://{ip}:{port}")
    return proxies

PROXY_LIST = parse_proxies(PROXY_RAW)

def get_proxy():
    return random.choice(PROXY_LIST) if PROXY_LIST else None

# ===== دوال مساعدة =====
def get_balance(user_id):
    url = "https://giftcode.betelgeuse.app/api/daily-rewards/status"
    headers = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "okhttp/5.3.2"}
    try:
        r = requests.get(url, params={"user_id": user_id}, headers=headers, verify=False, timeout=5)
        if r.status_code == 200:
            return r.json().get("user_balance", {}).get("gold", 0)
    except:
        pass
    return None

def generate_device_id():
    return str(uuid.uuid4()).replace("-", "")[:16]

def exploit_asotools(package_name, user_id, device_id):
    # 1. Click
    url_click = f"{BASE_ASOTOOLS}/api/click"
    click_payload = {
        "country": "YE",
        "deviceId": device_id,
        "offerId": None,
        "packageName": package_name,
        "publisherId": PUBLISHER_ID,
        "ts": int(time.time() * 1000),
        "userId": user_id
    }
    headers = {"User-Agent": "okhttp/5.3.2", "Content-Type": "application/json"}
    try:
        r = requests.post(url_click, json=click_payload, headers=headers, verify=False, timeout=10)
        if r.status_code != 200:
            return False, 0
        click_id = r.json().get("clickId")
        if not click_id:
            return False, 0
    except:
        return False, 0

    time.sleep(random.randint(5, 15))

    # 2. Claim
    url_claim = f"{BASE_ASOTOOLS}/api/claim"
    claim_payload = {
        "click_id": click_id,
        "first_install_time": int(time.time() * 1000),
        "package_name": package_name,
        "user_id": user_id
    }
    try:
        r = requests.post(url_claim, json=claim_payload, headers=headers, verify=False, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get("granted"):
                return True, data.get("rewardVc", 0)
    except:
        pass
    return False, 0

# ===== المسارات (Routes) =====
@app.route( / )
def index():
    return send_from_directory( . ,  index.html )

@app.route( /dashboard )
def dashboard():
    return send_from_directory( . ,  dashboard.html )

@app.route( /api/run , methods=[ POST ])
def run():
    data = request.json
    user_id = data.get( user_id )
    attempts = data.get( attempts , 20)
    package_name = data.get( package_name , PACKAGES[0][ package ])
    proxy_mode = data.get( proxy_mode ,  auto )

    logs = []
    total_earned = 0
    success_count = 0
    used_proxies = []

    logs.append({"message": f"🚀 بدء التشغيل للمستخدم {user_id}", "type": "info"})
    initial_balance = get_balance(user_id)
    logs.append({"message": f"💰 الرصيد الابتدائي: {initial_balance} ذهب", "type": "gold"})

    for i in range(attempts):
        device_id = generate_device_id()
        proxy = None
        if proxy_mode ==  auto :
            for _ in range(10):
                p = get_proxy()
                if p and p not in used_proxies:
                    used_proxies.append(p)
                    proxy = p
                    break

        logs.append({"message": f"[>] المحاولة {i+1}/{attempts}", "type": "info"})
        success, earned = exploit_asotools(package_name, user_id, device_id)

        if success:
            total_earned += earned
            success_count += 1
            logs.append({"message": f"   ✅ ربح {earned} ذهب (الإجمالي: {total_earned})", "type": "success"})
        else:
            logs.append({"message": "   ❌ فشلت المحاولة", "type": "error"})

        if (i+1) % 5 == 0:
            bal = get_balance(user_id)
            logs.append({"message": f"📊 التقدم: {i+1}/{attempts} | الرصيد: {bal} ذهب", "type": "gold"})

        time.sleep(random.randint(2, 5))

    final_balance = get_balance(user_id)
    return jsonify({
        "total_earned": total_earned,
        "success_count": success_count,
        "attempts_done": attempts,
        "initial_balance": initial_balance,
        "current_balance": final_balance,
        "logs": logs
    })

if __name__ ==  __main__ :
    app.run(host= 0.0.0.0 , port=5000, debug=True)
