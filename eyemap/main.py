import customtkinter as ctk
import tkinter.ttk as ttk
import tkinter as tk
import socket
import concurrent.futures
import subprocess
import requests
import threading
from datetime import datetime
import re
import queue
import time
import json
import os

DEVICES_FILE = "devices.json"

def load_comments():
    if os.path.exists(DEVICES_FILE):
        try:
            with open(DEVICES_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_comments(comments):
    try:
        with open(DEVICES_FILE, "w") as f:
            json.dump(comments, f, indent=4)
    except Exception as e:
        print(f"Error saving comments: {e}")

class EyeMapApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("EyeMap by Hassouna - V2")
        self.geometry("950x700")
        self.minsize(850, 600)
        
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        
        self.comments = load_comments()
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1) # Table
        self.grid_rowconfigure(1, weight=0) # Controls
        self.grid_rowconfigure(2, weight=0) # Progress
        self.grid_rowconfigure(3, weight=1) # Logs
        
        # --- Top Frame (Device Table) ---
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="nsew")
        self.table_frame.grid_columnconfigure(0, weight=1)
        self.table_frame.grid_rowconfigure(0, weight=1)
        
        # Styling Treeview to look dark/modern
        style = ttk.Style()
        style.theme_use("default")
        
        bg_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        text_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"])
        selected_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"])

        style.configure("Treeview", 
                        background=bg_color,
                        foreground=text_color,
                        rowheight=25,
                        fieldbackground=bg_color,
                        borderwidth=0)
        style.map('Treeview', background=[('selected', selected_color)])
        style.configure("Treeview.Heading",
                        background="#333333",
                        foreground="white",
                        relief="flat",
                        font=("Roboto", 10, "bold"))
        style.map("Treeview.Heading", background=[('active', '#444444')])

        self.tree = ttk.Treeview(self.table_frame, columns=("IP", "MAC", "Vendor", "OS", "Comment"), show="headings")
        self.tree.heading("IP", text="IP Address")
        self.tree.heading("MAC", text="MAC Address")
        self.tree.heading("Vendor", text="Vendor / Device Type")
        self.tree.heading("OS", text="OS (Guessed)")
        self.tree.heading("Comment", text="Name / Comment")
        
        self.tree.column("IP", width=120)
        self.tree.column("MAC", width=140)
        self.tree.column("Vendor", width=200)
        self.tree.column("OS", width=150)
        self.tree.column("Comment", width=200)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        
        scrollbar = ttk.Scrollbar(self.table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        # --- Middle Frame (Controls) ---
        self.controls_frame = ctk.CTkFrame(self)
        self.controls_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        # Edit Comment Button
        self.edit_btn = ctk.CTkButton(self.controls_frame, text="Edit Comment", command=self.edit_comment, width=120)
        self.edit_btn.grid(row=0, column=0, padx=10, pady=10)
        
        # Refresh Network Button
        self.refresh_btn = ctk.CTkButton(self.controls_frame, text="Refresh Network", command=self.start_discovery, width=120)
        self.refresh_btn.grid(row=0, column=1, padx=10, pady=10)
        
        # Scan Options
        self.scan_mode = ctk.IntVar(value=1) # 1 = Custom, 2 = All
        
        self.radio_custom = ctk.CTkRadioButton(self.controls_frame, text="Custom Range:", variable=self.scan_mode, value=1, command=self.toggle_port_inputs)
        self.radio_custom.grid(row=0, column=2, padx=10, pady=10)
        
        self.start_port_entry = ctk.CTkEntry(self.controls_frame, width=60)
        self.start_port_entry.insert(0, "1")
        self.start_port_entry.grid(row=0, column=3, padx=(0, 5), pady=10)
        
        self.dash_label = ctk.CTkLabel(self.controls_frame, text="-")
        self.dash_label.grid(row=0, column=4, padx=0, pady=10)
        
        self.end_port_entry = ctk.CTkEntry(self.controls_frame, width=60)
        self.end_port_entry.insert(0, "1024")
        self.end_port_entry.grid(row=0, column=5, padx=(5, 10), pady=10)
        
        self.radio_all = ctk.CTkRadioButton(self.controls_frame, text="All Ports (1-65535)", variable=self.scan_mode, value=2, command=self.toggle_port_inputs)
        self.radio_all.grid(row=0, column=6, padx=10, pady=10)
        
        self.scan_button = ctk.CTkButton(self.controls_frame, text="Scan Selected Device", command=self.start_scan, fg_color="#2FA572", hover_color="#106A43")
        self.scan_button.grid(row=0, column=7, padx=10, pady=10)
        
        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="ew")
        self.progress_bar.set(0)
        
        # --- Bottom Frame (Results) ---
        self.results_textbox = ctk.CTkTextbox(self, state="disabled", font=("Consolas", 12))
        self.results_textbox.grid(row=3, column=0, padx=20, pady=(0, 20), sticky="nsew")
        
        # State
        self.is_scanning = False
        self.is_discovering = False
        self.log_queue = queue.Queue()
        self.tree_queue = queue.Queue()
        
        # Update queue poller
        self.after(100, self.process_queues)
        
        # Start initial discovery
        self.start_discovery()

    def toggle_port_inputs(self):
        if self.scan_mode.get() == 1:
            self.start_port_entry.configure(state="normal")
            self.end_port_entry.configure(state="normal")
        else:
            self.start_port_entry.configure(state="disabled")
            self.end_port_entry.configure(state="disabled")

    def edit_comment(self):
        selected = self.tree.selection()
        if not selected:
            self.log("Please select a device from the list first.")
            return
            
        item_id = selected[0]
        values = self.tree.item(item_id, "values")
        mac = values[1]
        
        dialog = ctk.CTkInputDialog(text=f"Enter name/comment for MAC:\n{mac}", title="Edit Comment")
        new_comment = dialog.get_input()
        
        if new_comment is not None:
            self.comments[mac] = new_comment
            save_comments(self.comments)
            # Update tree
            self.tree.item(item_id, values=(values[0], values[1], values[2], values[3], new_comment))
            self.log(f"Comment updated for {mac}")

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_msg = f"[{timestamp}] {message}"
        self.log_queue.put(full_msg)
        
        try:
            with open("eyemap_scan_logs.txt", "a") as f:
                f.write(full_msg + "\n")
        except Exception:
            pass

    def process_queues(self):
        while not self.log_queue.empty():
            msg = self.log_queue.get()
            self.results_textbox.configure(state="normal")
            self.results_textbox.insert("end", msg + "\n")
            self.results_textbox.see("end")
            self.results_textbox.configure(state="disabled")
            
        while not self.tree_queue.empty():
            action, data = self.tree_queue.get()
            if action == "clear":
                for item in self.tree.get_children():
                    self.tree.delete(item)
            elif action == "insert":
                ip, mac, vendor, os_guess, comment = data
                # check if exist and update or insert
                exists = False
                for item in self.tree.get_children():
                    if self.tree.item(item, "values")[1] == mac:
                        self.tree.item(item, values=(ip, mac, vendor, os_guess, comment))
                        exists = True
                        break
                if not exists:
                    self.tree.insert("", "end", values=(ip, mac, vendor, os_guess, comment))
            elif action == "update":
                mac, col_idx, val = data
                for item in self.tree.get_children():
                    values = list(self.tree.item(item, "values"))
                    if values[1] == mac:
                        values[col_idx] = val
                        self.tree.item(item, values=values)
                        break

        self.after(100, self.process_queues)

    def start_discovery(self):
        if self.is_discovering:
            return
        self.is_discovering = True
        self.refresh_btn.configure(state="disabled", text="Discovering...")
        self.tree_queue.put(("clear", None))
        self.log("Starting network discovery...")
        
        threading.Thread(target=self.discovery_task, daemon=True).start()
        
    def guess_os(self, ip):
        if ip == "127.0.0.1" or ip == socket.gethostbyname(socket.gethostname()):
            return "This Machine"
        try:
            # ping with count 1, timeout 500ms
            output = subprocess.check_output(['ping', '-n', '1', '-w', '500', ip], text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            match = re.search(r'TTL=(\d+)', output, re.IGNORECASE)
            if match:
                ttl = int(match.group(1))
                if ttl <= 64:
                    return "Linux/Mac/Mobile (TTL<=64)"
                elif ttl <= 128:
                    return "Windows (TTL<=128)"
                else:
                    return "Network Gear (TTL>128)"
            return "Unknown"
        except Exception:
            return "Unreachable"

    def discovery_task(self):
        try:
            # Localhost entry
            local_ip = socket.gethostbyname(socket.gethostname())
            self.tree_queue.put(("insert", ("127.0.0.1", "00:00:00:00:00:00", "Localhost", "This PC", self.comments.get("00:00:00:00:00:00", ""))))
            
            output = subprocess.check_output(['arp', '-a'], text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            
            devices = []
            for line in output.splitlines():
                # regex to find ip and mac
                match = re.search(r'(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}[:-]){5}([0-9a-fA-F]{2})', line)
                if match:
                    ip = match.group(1)
                    mac = match.group(0).split()[1].replace("-", ":").upper()
                    
                    # ignore broadcast/multicast
                    if ip.startswith("224.") or ip.startswith("239.") or ip.endswith(".255"):
                        continue
                        
                    devices.append((ip, mac))
            
            # Initial insertion
            for ip, mac in devices:
                comment = self.comments.get(mac, "")
                self.tree_queue.put(("insert", (ip, mac, "Resolving...", "Resolving...", comment)))
            
            # Detailed resolving
            for ip, mac in devices:
                # Get OS
                os_guess = self.guess_os(ip)
                self.tree_queue.put(("update", (mac, 3, os_guess)))
                
                # Get Vendor
                try:
                    response = requests.get(f"https://api.macvendors.com/{mac.replace(':', '-')}", timeout=2)
                    if response.status_code == 200:
                        vendor = response.text
                    else:
                        vendor = "Unknown"
                except Exception:
                    vendor = "API Offline"
                    
                self.tree_queue.put(("update", (mac, 2, vendor)))
                
        except Exception as e:
            self.log(f"Discovery error: {e}")
            
        finally:
            self.is_discovering = False
            self.refresh_btn.configure(state="normal", text="Refresh Network")
            self.log("Discovery complete.")

    def start_scan(self):
        if self.is_scanning:
            self.log("Scan is already running.")
            return

        selected = self.tree.selection()
        if not selected:
            self.log("Please select a device from the list to scan.")
            return
            
        target_ip = self.tree.item(selected[0], "values")[0]

        if self.scan_mode.get() == 1:
            try:
                start_port = int(self.start_port_entry.get().strip())
                end_port = int(self.end_port_entry.get().strip())
            except ValueError:
                self.log("Error: Invalid port range.")
                return
        else:
            start_port = 1
            end_port = 65535
            
        if start_port > end_port or start_port < 1 or end_port > 65535:
            self.log("Error: Invalid port range. Must be 1-65535.")
            return

        self.is_scanning = True
        self.scan_button.configure(state="disabled", text="Scanning...")
        self.progress_bar.set(0)
        
        self.results_textbox.configure(state="normal")
        self.results_textbox.delete("1.0", "end")
        self.results_textbox.configure(state="disabled")
        
        self.log(f"Starting scan on {target_ip} (Ports {start_port}-{end_port})...")
        
        threading.Thread(target=self.scan_task, args=(target_ip, start_port, end_port), daemon=True).start()

    def scan_task(self, target_ip, start_port, end_port):
        ports_to_scan = list(range(start_port, end_port + 1))
        total_ports = len(ports_to_scan)
        scanned_ports = 0
        open_ports = []
        
        def scan_port(port):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.5) 
                result = sock.connect_ex((target_ip, port))
                sock.close()
                return port, result == 0
            except Exception:
                return port, False

        with concurrent.futures.ThreadPoolExecutor(max_workers=500) as executor:
            future_to_port = {executor.submit(scan_port, port): port for port in ports_to_scan}
            for future in concurrent.futures.as_completed(future_to_port):
                port = future_to_port[future]
                try:
                    p, is_open = future.result()
                    if is_open:
                        open_ports.append(p)
                        self.log(f"[*] Port {p}: OPEN")
                except Exception:
                    pass
                finally:
                    scanned_ports += 1
                    if scanned_ports % 100 == 0 or scanned_ports == total_ports:
                        try:
                            self.progress_bar.set(scanned_ports / total_ports)
                        except:
                            pass
                    
        self.log(f"Scan complete. Found {len(open_ports)} open ports.")
        if not open_ports:
            self.log("No open ports found.")
        self.is_scanning = False
        self.scan_button.configure(state="normal", text="Scan Selected Device")

if __name__ == "__main__":
    app = EyeMapApp()
    app.mainloop()
