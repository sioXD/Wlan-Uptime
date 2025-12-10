import time
import socket
import datetime
from pathlib import Path

def check_internet_connection():
    """Testet die Internetverbindung durch Verbindung zu verschiedenen DNS-Servern"""
    dns_servers = [
        ("8.8.8.8", 443),      # Google DNS
        ("8.8.4.4", 53),      # Google DNS Alternative
        ("1.1.1.1", 53),      # Cloudflare DNS
        ("1.0.0.1", 53),      # Cloudflare DNS Alternative
    ]
    
    # Versuche jeden DNS-Server, wenn einer funktioniert = verbunden
    for host, port in dns_servers:
        try:
            socket.create_connection((host, port), timeout=3)
            return True
        except OSError:
            continue
    
    # Alle Tests fehlgeschlagen
    return False

def log_status(status, log_file="uptime_log.txt"):
    """Schreibt den Status in eine Log-Datei"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status_text = "VERBUNDEN" if status else "NICHT VERBUNDEN"
    log_entry = f"[{timestamp}] {status_text}\n"
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)
    
    return log_entry

def main():
    print("WLAN Uptime Monitor gestartet...")
    print("Drücke Ctrl+C zum Beenden\n")
    
    check_interval = 5  # Sekunden zwischen den Checks
    last_status = None
    uptime_start = None
    downtime_start = None
    
    try:
        while True:
            current_status = check_internet_connection()
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")
            
            # Status hat sich geändert
            if current_status != last_status:
                log_entry = log_status(current_status)
                print(log_entry.strip())
                
                if current_status:
                    uptime_start = datetime.datetime.now()
                    if downtime_start:
                        downtime_duration = datetime.datetime.now() - downtime_start
                        print(f"  └─ Ausfall dauerte: {downtime_duration}")
                else:
                    downtime_start = datetime.datetime.now()
                    if uptime_start:
                        uptime_duration = datetime.datetime.now() - uptime_start
                        print(f"  └─ Uptime war: {uptime_duration}")
            
            # Statusanzeige alle 30 Sekunden wenn verbunden
            elif current_status and uptime_start:
                uptime_duration = datetime.datetime.now() - uptime_start
                if int(uptime_duration.total_seconds()) % 30 == 0:
                    print(f"[{timestamp}] Verbunden seit: {uptime_duration}")
            
            last_status = current_status
            time.sleep(check_interval)
            
    except KeyboardInterrupt:
        print("\n\nMonitor gestoppt.")
        if uptime_start and last_status:
            total_uptime = datetime.datetime.now() - uptime_start
            print(f"Letzte Uptime: {total_uptime}")

if __name__ == "__main__":
    main()
