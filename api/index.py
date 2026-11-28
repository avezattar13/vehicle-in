import json
import random
import string
import requests
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

BASE = "https://api.riskcovry.com"
UA = (
    "Mozilla/5.0 (Linux; Android 11; M2006C3MII) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/157.0.8103.50 Mobile Safari/537.36"
)

def rnd_email():
    return f"user{random.randint(10000, 99999)}@gmail.com"

def rnd_mobile():
    return "9" + "".join(random.choices(string.digits, k=9))

def signup():
    s = requests.Session()
    s.headers.update({
        "User-Agent": UA,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": "https://surerakshap.ttibi.co.in",
        "Referer": "https://surerakshap.ttibi.co.in/",
        "partner-code": "TTIBI",
        "entity": "AGENT",
    })
    email, mobile = rnd_email(), rnd_mobile()
    r = s.post(
        f"{BASE}/partner_staffs.json",
        json={"email": email, "phone_number": mobile, "g_recaptcha_response": ""},
        timeout=25,
    )
    r.raise_for_status()
    token = (r.json().get("data") or {}).get("authentication_token")
    if not token:
        raise Exception("Signup failed")
    s.headers["staff-token"] = token
    return s, email, mobile

def create_quote(s, category_id: int) -> str:
    r = s.post(
        f"{BASE}/quotation_searches.json",
        json={"category_id": category_id, "device_type": "Desktop"},
        timeout=25,
    )
    r.raise_for_status()
    qid = r.json().get("session_token")
    if not qid:
        raise Exception("Quote session failed")
    return qid

def fetch_vehicle(s, reg_no: str, quote_id: str) -> dict:
    r = s.get(
        f"{BASE}/vehicles/fetch_vehicle_info",
        params={"registration_number": reg_no, "quote_id": quote_id},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()

def get_vehicle_info(reg_no: str) -> dict:
    reg_no = reg_no.upper().replace(" ", "").replace("-", "")
    try:
        s, email, mobile = signup()
    except Exception as e:
        return {"success": False, "error": f"Signup failed: {str(e)}"}
        
    last_err = None
    # 332 = Two Wheeler, 331 = Motor / 4W — auto try both
    for cat in (332, 331):
        try:
            qid = create_quote(s, cat)
            data = fetch_vehicle(s, reg_no, qid)
            if data.get("make") or data.get("chassis_number") or data.get("registration_number"):
                return {
                    "success": True,
                    "developer": "abbas",
                    "data": {
                        "registration_number": data.get("registration_number"),
                        "vehicle_type": data.get("vehicle_type"),
                        "class_category": data.get("class_category"),
                        "make": data.get("make"),
                        "model": data.get("model"),
                        "variant": data.get("variant"),
                        "chassis_number": data.get("chassis_number"),
                        "engine_number": data.get("engine_number"),
                        "registration_date": data.get("registration_date"),
                        "fuel": data.get("fuel_descritpion"),
                        "cc": data.get("cubic_capacity"),
                        "seats": data.get("seat_capacity"),
                        "rto_code": data.get("rto_code"),
                        "registered_at": data.get("registered_at"),
                        "mfg": data.get("manufactoring_month_year"),
                        "rc_status": data.get("rc_status"),
                        "owner_count": data.get("owner_count"),
                        "permanent_address": data.get("permanent_address"),
                        "correspondence_address": data.get("correspondence_address"),
                        "financer": data.get("financer"),
                        "previous_insurer": data.get("previous_insurance_carrier"),
                        "previous_policy_upto": data.get("previous_policy_valid_upto"),
                        "rc_fit_upto": data.get("rc_fit_upto"),
                        "pucc_number": data.get("pucc_number"),
                        "pucc_expiry": data.get("pucc_expiry_date"),
                    },
                    "meta": {
                        "category_id": cat,
                        "quote_id": qid,
                        "signup_email": email,
                        "signup_mobile": mobile,
                    },
                }
        except Exception as e:
            last_err = e
            continue
    return {"success": False, "error": str(last_err), "developer": "abbas"}


# Vercel Serverless Handler
class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Parse the URL to get the ?reg= query parameter
        parsed_path = urlparse(self.path)
        query_params = parse_qs(parsed_path.query)
        
        reg_no = query_params.get("reg", [None])[0]

        # If no registration number is provided in the URL
        if not reg_no:
            self.send_response(400)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_msg = {"success": False, "message": "Please provide a vehicle number. Example: ?reg=MH20BZ4655"}
            self.wfile.write(json.dumps(error_msg).encode('utf-8'))
            return

        # Fetch the data
        result = get_vehicle_info(reg_no)

        # Send the response
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result, indent=2, ensure_ascii=False).encode('utf-8'))
