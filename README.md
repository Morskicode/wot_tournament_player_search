
A fast and user-friendly desktop tool to search for a specific player in any **World of Tanks** tournament.

---

## Features
- **Ultra-fast search** using the official WoT tournament API
- **Automatic discovery** of all confirmed teams
- **Fallback web scraping** with Selenium if API is unavailable
- **Clean GUI** with live progress and results display

---

##  Preview
**WoT Player Search Screenshot**
<img width="894" height="720" alt="image" src="https://github.com/user-attachments/assets/8d9acc3d-cb1c-49da-84a5-c953a7ec49e3" />

---

##  Usage

### Option 1 — Windows Executable
1. Download `WoT_Player_Search.exe`
2. Run the file (no installation required).
3. Enter:
   - **Tournament ID** (e.g., `5000013201`)
   - **Player Name** (e.g., `vikasus`)
4. Click **"🔍 Search Player"** and wait for results.

---

### Option 2 — Run from Source
**Requirements:**
- Python **3.7+**
- selenium>=**4.0.0**
- urllib3>=**1.26.0**
- Install dependencies:
```bash
pip install -r requirements.txt
