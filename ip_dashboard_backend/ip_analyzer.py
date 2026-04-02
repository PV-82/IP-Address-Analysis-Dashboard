import os
import json
import re
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from datetime import datetime
import pytz
import time
import requests

def convert_to_ist(timestamp_str, fmt="%Y-%m-%d %H:%M:%S"):
    """Converts a UTC timestamp string to IST."""
    try:
        dt_utc = datetime.strptime(timestamp_str, fmt)
        dt_utc = dt_utc.replace(tzinfo=pytz.utc)
        dt_ist = dt_utc.astimezone(pytz.timezone("Asia/Kolkata"))
        return dt_ist.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        print(f"[DEBUG] Failed to convert timestamp to IST: {e}")
        return "N/A"

def get_proxy_type(proxy, hosting, isp, org):
    if not proxy:
        return "No"
    text = f"{isp} {org}".lower()
    if hosting:
        return "Hosting"
    elif "vpn" in text:
        return "VPN"
    elif "tor" in text:
        return "Tor"
    else:
        return "Anonymous Proxy"

def enrich_ip_info(ip):
    try:
        response = requests.get(
            f"http://ip-api.com/json/{ip}?fields=country,regionName,city,isp,org,proxy,hosting,query"
        )
        if response.status_code == 200:
            data = response.json()
            proxy_type = get_proxy_type(
                proxy=data.get("proxy", False),
                hosting=data.get("hosting", False),
                isp=data.get("isp", ""),
                org=data.get("org", "")
            )
            return {
                "Country": data.get("country"),
                "City": data.get("city"),
                "ISP": data.get("isp"),
                "Proxy": proxy_type
            }
    except Exception as e:
        print(f"[DEBUG] IP enrichment failed for {ip}: {e}")
    return {}

def extract_ips_from_facebook_html(content):
    soup = BeautifulSoup(content, 'html.parser')
    td_texts = [td.get_text(strip=True) for td in soup.find_all("td")]

    data_rows = []
    current_ip = None
    current_ts = None

    for text in td_texts:
        if "IP Address" in text:
            ip = text.replace("IP Address", "").strip()
            if ip and len(ip.split(".")) == 4:
                current_ip = ip
        elif "Time" in text and "UTC" in text:
            timestamp = text.replace("Time", "").strip().replace("UTC", "").strip()
            try:
                dt_utc = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
                dt_ist = dt_utc.astimezone(pytz.timezone("Asia/Kolkata"))
                current_ts = {
                    "Timestamp UTC": dt_utc.strftime("%Y-%m-%d %H:%M:%S"),
                    "Timestamp IST": dt_ist.strftime("%Y-%m-%d %H:%M:%S")
                }
            except Exception:
                current_ts = None

        if current_ip and current_ts:
            row = {
                "IP Address": current_ip,
                "Port": "N/A"
            }
            row.update(current_ts)
            data_rows.append(row)
            current_ip = None
            current_ts = None

    return data_rows

def process_json_pgp_data(content):
    raw_data = []
    try:
        json_start = content.find('[')
        json_end = content.rfind(']') + 1
        if json_start == -1 or json_end == 0:
            return []

        json_content = content[json_start:json_end]
        data = json.loads(json_content)

        for item in data:
            if "ipAudit" in item:
                audit = item["ipAudit"]
                ip = audit.get("loginIp")
                timestamp_utc_str = audit.get("createdAt")
                port = audit.get("loginPortNumber", "N/A")

                if ip and timestamp_utc_str:
                    dt_utc = datetime.fromisoformat(timestamp_utc_str.replace('Z', '+00:00'))
                    ts_utc = dt_utc.strftime('%Y-%m-%d %H:%M:%S')
                    ts_ist = convert_to_ist(ts_utc)

                    raw_data.append({
                        "IP Address": ip,
                        "Port": port,
                        "Timestamp UTC": ts_utc,
                        "Timestamp IST": ts_ist
                    })
    except Exception:
        return []
    return raw_data

def process_universal_regex(content):
    ip_timestamp_regex = r"\[(\d{1,2}/\d{1,2}/\d{4}, \d{1,2}:\d{1,2}:\d{1,2})\][^\]]*?(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
    raw_data = []
    for match in re.finditer(ip_timestamp_regex, content):
        ist_timestamp = match.group(1)
        raw_data.append({
            "IP Address": match.group(2),
            "Port": "N/A",
            "Timestamp UTC": "N/A",
            "Timestamp IST": ist_timestamp,
        })
    return raw_data

def extract_all_ips(content):
    ipv4_regex = r'\b((?:[0-9]{1,3}\.){3}[0-9]{1,3})(?::(\d{1,5}))?\b'
    timestamp_regex = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})'

    timestamps = []
    for m in re.finditer(timestamp_regex, content):
        timestamps.append((m.start(), m.group(1)))

    def find_nearest_ts(pos):
        prev = None
        for tpos, ts in timestamps:
            if tpos > pos:
                break
            prev = ts
        return prev or "N/A"

    results = []
    for match in re.finditer(ipv4_regex, content):
        ip, port = match.group(1), match.group(2) or "N/A"
        ts = find_nearest_ts(match.start())
        results.append({
            "IP Address": ip,
            "Port": port,
            "Timestamp UTC": ts if ts != "N/A" else "N/A",
            "Timestamp IST": convert_to_ist(ts) if ts != "N/A" else "N/A"
        })
    return results

def analyze_file(file_path, ip_cache=None):
    source_name = os.path.basename(file_path)
    ip_cache = ip_cache or {}
    enriched_data = []

    try:
        with open(file_path, 'rb') as f:
            raw = f.read()

        try:
            text_content = raw.decode('utf-8', errors='ignore')
        except:
            text_content = ''

        all_results = []

        # --- Try Facebook HTML parser if HTML is detected ---
        if '<html' in text_content.lower():
            try:
                html_results = extract_ips_from_facebook_html(text_content)
                print(f"[DEBUG] HTML extracted rows: {len(html_results)}")
                all_results += html_results
            except Exception as e:
                print(f"[DEBUG] HTML extraction failed: {e}")

        # --- Try PDF parser ---
        if file_path.endswith('.pdf'):
            try:
                doc = fitz.open(file_path)
                pdf_text = ''
                for page in doc:
                    pdf_text += page.get_text()
                pdf_results = process_universal_regex(pdf_text)
                print(f"[DEBUG] PDF extracted rows: {len(pdf_results)}")
                all_results += pdf_results
            except Exception as e:
                print(f"[DEBUG] PDF processing failed: {e}")

        # --- Try JSON/PGP Twitter audit logs ---
        try:
            json_results = process_json_pgp_data(text_content)
            print(f"[DEBUG] JSON PGP extracted rows: {len(json_results)}")
            all_results += json_results
        except Exception as e:
            print(f"[DEBUG] JSON PGP parsing failed: {e}")

        # --- Try regex-based timestamp + IP logs ---
        try:
            regex_results = process_universal_regex(text_content)
            print(f"[DEBUG] Regex extracted rows: {len(regex_results)}")
            all_results += regex_results
        except Exception as e:
            print(f"[DEBUG] Universal regex failed: {e}")

        # --- Fallback to raw IPs if nothing else worked ---
        try:
            ip_only_results = extract_all_ips(text_content)
            print(f"[DEBUG] Raw IP fallback rows: {len(ip_only_results)}")
            all_results += ip_only_results
        except Exception as e:
            print(f"[DEBUG] Fallback IP extraction failed: {e}")

        # --- Deduplicate and enrich ---
        seen = set()
        unique_results = []

        for row in all_results:
            ip = row.get("IP Address")
            ts = row.get("Timestamp IST") or row.get("Timestamp") or row.get("Timestamp UTC")
            key = f"{ip}_{ts}"
            if key not in seen:
                seen.add(key)
                row["Source File"] = source_name
                if ip in ip_cache:
                    ip_info = ip_cache[ip]
                else:
                    ip_info = enrich_ip_info(ip)
                    ip_cache[ip] = ip_info
                    time.sleep(1)  # avoid rate-limit
                row.update(ip_info)
                unique_results.append(row)

        print(f"[DEBUG] Final unique enriched rows: {len(unique_results)}")
        return unique_results

    except Exception as e:
        print(f"[ERROR] Failed to analyze file {file_path}: {e}")
        return []
