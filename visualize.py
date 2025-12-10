import datetime
import matplotlib
matplotlib.use('Agg')  # Verwende non-interactive Backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path
import webbrowser
import os

def parse_log_file(log_file="uptime_log.txt"):
    """Liest die Log-Datei und extrahiert Zeitstempel und Status"""
    if not Path(log_file).exists():
        print(f"Fehler: {log_file} wurde nicht gefunden!")
        return [], []
    
    timestamps = []
    statuses = []
    
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                # Parse: [2025-12-10 15:30:45] VERBUNDEN
                try:
                    timestamp_str = line.split("]")[0].strip("[")
                    status_str = line.split("]")[1].strip()
                    
                    timestamp = datetime.datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                    # Prüfe zuerst auf NICHT VERBUNDEN, dann auf VERBUNDEN
                    status = 0 if "NICHT VERBUNDEN" in status_str else 1
                    
                    timestamps.append(timestamp)
                    statuses.append(status)
                except:
                    continue
    
    return timestamps, statuses

def calculate_downtime_periods(timestamps, statuses):
    """Berechnet Downtime-Perioden"""
    downtime_periods = []
    
    for i in range(len(timestamps)):
        if statuses[i] == 0:  # Nicht verbunden
            # Finde Start: entweder aktueller Zeitpunkt oder vorheriger falls dieser noch verbunden war
            if i == 0:
                start = timestamps[i]
            else:
                # Wenn vorheriger Status verbunden war, beginnt Downtime jetzt
                # Wenn vorheriger Status auch nicht verbunden war, ist es dieselbe Downtime-Periode
                start = timestamps[i]
            
            # Finde Ende: nächster "VERBUNDEN" Status oder letzter Eintrag
            end = None
            for j in range(i + 1, len(timestamps)):
                if statuses[j] == 1:  # Verbunden
                    end = timestamps[j]
                    break
            
            if end is None:
                end = timestamps[-1]
            
            # Füge nur hinzu wenn nicht bereits Teil einer existierenden Periode
            if not downtime_periods or downtime_periods[-1][1] != end:
                downtime_periods.append((start, end))
    
    # Entferne Duplikate und merge überlappende Perioden
    merged_periods = []
    for start, end in downtime_periods:
        if not merged_periods:
            merged_periods.append((start, end))
        else:
            last_start, last_end = merged_periods[-1]
            if start <= last_end:
                # Merge überlappende Perioden
                merged_periods[-1] = (last_start, max(end, last_end))
            else:
                merged_periods.append((start, end))
    
    return merged_periods

def visualize_uptime(log_file="uptime_log.txt"):
    """Erstellt einen Graph der Uptime/Downtime"""
    timestamps, statuses = parse_log_file(log_file)
    
    if not timestamps:
        print("Keine Daten zum Visualisieren gefunden!")
        return
    
    if len(timestamps) < 2:
        print("Nicht genügend Datenpunkte für Visualisierung (mindestens 2 benötigt)!")
        return
    
    downtime_periods = calculate_downtime_periods(timestamps, statuses)
    
    # Erstelle Figure und Axes
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8))
    fig.suptitle('WLAN Uptime Monitor - Übersicht', fontsize=16, fontweight='bold')
    
    # Graph 1: Status über Zeit
    ax1.plot(timestamps, statuses, linewidth=2, color='#2ecc71', marker='o', markersize=3)
    ax1.fill_between(timestamps, 0, statuses, alpha=0.3, color='#2ecc71')
    ax1.set_ylabel('Status', fontsize=12)
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(['Nicht Verbunden', 'Verbunden'])
    ax1.grid(True, alpha=0.3)
    ax1.set_title('Verbindungsstatus über Zeit', fontsize=12)
    
    # Markiere Downtime-Perioden rot
    for start, end in downtime_periods:
        ax1.axvspan(start, end, alpha=0.3, color='red')
    
    # Format x-axis
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    ax1.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')
    
    # Graph 2: Downtime-Balken
    if downtime_periods:
        downtime_durations = [(end - start).total_seconds() for start, end in downtime_periods]
        downtime_labels = [start.strftime('%H:%M:%S') for start, _ in downtime_periods]
        
        bars = ax2.bar(range(len(downtime_periods)), downtime_durations, 
                       color='#e74c3c', alpha=0.7, edgecolor='black')
        ax2.set_xlabel('Downtime-Ereignis', fontsize=12)
        ax2.set_ylabel('Dauer (Sekunden)', fontsize=12)
        ax2.set_title('Downtime-Perioden', fontsize=12)
        ax2.set_xticks(range(len(downtime_periods)))
        ax2.set_xticklabels(downtime_labels, rotation=45, ha='right')
        ax2.grid(True, alpha=0.3, axis='y')
        
        # Füge Werte auf den Balken hinzu
        for i, (bar, duration) in enumerate(zip(bars, downtime_durations)):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{duration:.1f}s',
                    ha='center', va='bottom', fontsize=9)
    else:
        ax2.text(0.5, 0.5, 'Keine Downtime-Ereignisse!', 
                ha='center', va='center', transform=ax2.transAxes,
                fontsize=14, color='green')
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
    
    # Statistiken anzeigen
    total_time = (timestamps[-1] - timestamps[0]).total_seconds()
    total_downtime = sum((end - start).total_seconds() for start, end in downtime_periods)
    uptime_percentage = ((total_time - total_downtime) / total_time * 100) if total_time > 0 else 100
    
    # Formatiere Zeit-Einheiten
    if total_time < 120:
        time_str = f"{total_time:.0f} Sekunden"
        downtime_str = f"{total_downtime:.0f} Sekunden"
    else:
        time_str = f"{total_time/60:.1f} Minuten"
        downtime_str = f"{total_downtime/60:.1f} Minuten"
    
    stats_text = f"""
    Zeitraum: {timestamps[0].strftime('%Y-%m-%d %H:%M:%S')} bis {timestamps[-1].strftime('%Y-%m-%d %H:%M:%S')}
    Gesamtzeit: {time_str}
    Downtime: {downtime_str} ({len(downtime_periods)} Ereignisse)
    Uptime: {uptime_percentage:.2f}%
    """
    
    fig.text(0.5, 0.02, stats_text, ha='center', fontsize=10, 
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout(rect=[0, 0.08, 1, 0.96])
    
    # Speichere als PNG und öffne im Browser
    output_file = "uptime_graph.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✅ Graph gespeichert als: {output_file}")
    
    # Öffne die Datei im Standard-Bildbetrachter
    abs_path = os.path.abspath(output_file)
    webbrowser.open(f'file://{abs_path}')
    
    print(f"\n📊 Statistiken:")
    print(f"   Uptime: {uptime_percentage:.2f}%")
    print(f"   Downtime-Ereignisse: {len(downtime_periods)}")
    if total_downtime < 120:
        print(f"   Gesamte Downtime: {total_downtime:.0f} Sekunden")
    else:
        print(f"   Gesamte Downtime: {total_downtime/60:.1f} Minuten")

if __name__ == "__main__":
    print("WLAN Uptime Visualisierung wird erstellt...\n")
    visualize_uptime()
