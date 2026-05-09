# EyeMap by Hassouna

EyeMap is a modern, fast, and feature-rich Local Network Discovery and TCP Port Scanner built for Windows. It provides a sleek graphical user interface (GUI) to help you map out the devices on your network, identify their details, and scan them for open ports.

## Features

- **Automatic Network Discovery:** Quickly scans your local network using ARP cache to find connected devices.
- **Device Details Resolution:** 
  - Retrieves the **IP Address** and **MAC Address** for each device.
  - Automatically fetches the **Device Type / Vendor** by querying a MAC address API (`api.macvendors.com`).
  - **OS Guesser:** Analyzes Ping TTL (Time To Live) to make an educated guess about the device's Operating System (e.g., Windows, Linux/Mac/Mobile, or Network Gear).
- **Device Management & Persistence:** Add custom names or comments to any discovered device (e.g., "Living Room TV" or "My iPhone"). These comments are saved locally in `devices.json` and persist across application restarts.
- **High-Speed Port Scanning:** Multi-threaded TCP port scanning using Python's `concurrent.futures`. Choose between scanning a specific custom range (e.g., ports 1-1024) or all possible ports (1-65535).
- **Modern UI:** Built using `customtkinter` for a beautiful, dark-mode native interface that looks great on modern Windows systems.
- **Local Logging:** All scan results and actions are displayed in the app and automatically logged to `eyemap_scan_logs.txt`.

## Prerequisites

- Python 3.x installed on your system.
- Windows Operating System (the app relies on Windows-specific `arp -a` and `ping` commands).

## Installation

1. Open a terminal or command prompt in the `eyemap` directory.
2. Install the required Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Launch the application:
   ```bash
   python main.py
   ```
2. **Discovery Phase:** Upon launching, the application will automatically scan your local network and populate the device table. You can manually refresh this list by clicking **Refresh Network**.
3. **Edit Comments:** Select any device in the list and click **Edit Comment** to give it a memorable name.
4. **Scan a Device:** Select a device from the list, choose your preferred port range (Custom Range or All Ports), and click **Scan Selected Device**. The results will appear in the text box below in real-time.

## Project Files

- `main.py`: The core application logic and GUI code.
- `requirements.txt`: The Python package dependencies.
- `devices.json`: A local file created automatically to store your custom device names and comments.
- `eyemap_scan_logs.txt`: A local text file created automatically to keep a history of your port scans.

---
*Developed by Hassouna*
