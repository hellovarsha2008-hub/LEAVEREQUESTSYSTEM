# College Leave Request Processing & Approval System

A Python + KivyMD + SQLite Android mobile application built for Data Structures & Algorithms coursework.

## Features
- **3 Roles**: Student (`STU001`–`STU003`), Class Advisor (`ADV001`–`ADV002`), HOD (`HOD001`)
- **Approval Routing**: `<= 3` days -> Advisor only; `> 3` days -> Advisor -> HOD
- **Priority Queue (`heapq`)**: Medical leaves jump ahead of Casual & On-Duty leaves
- **Two-Stack Undo / Redo**: Advisors & HODs can undo and redo decisions
- **Hand-Written Algorithms**: Bubble Sort, Merge Sort, Quick Sort (vs Timsort), Linear Search, Binary Search, Set & Interval Overlap Detection
- **Live DS Demo Screen**: Inspect Heap, FIFO Queue, Stacks, Linked List, and Sort timings live in the app
- **SQLite Persistence**: All users, leave requests, and casual balances persist across restarts

## Demo Credentials (Password: `pass123`)
| Role | User ID | Name |
| --- | --- | --- |
| Student | `STU001` | Aarav Sharma |
| Student | `STU002` | Meera Nair |
| Student | `STU003` | Kabir Verma |
| Class Advisor | `ADV001` | Prof. Priya Menon |
| Class Advisor | `ADV002` | Prof. Rajesh Iyer |
| HOD | `HOD001` | Dr. Anand Krishnan |

---

## 1. Run Unit Tests (No Kivy Needed)
```bash
python -m unittest discover -s tests -v
```

## 2. Run on Desktop (Windows / Linux / macOS)
```bash
pip install -r requirements.txt
python main.py
```

---

## 3. Build Android APK & Deploy via USB (`adb`)

> Buildozer runs on **Linux** or **Windows + WSL2 (Ubuntu)**.

### Step A: Install Buildozer & System Dependencies (Ubuntu / WSL2)
```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool \
  pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake \
  libffi-dev libssl-dev
pip install --upgrade buildozer cython==0.29.36
```

### Step B: Enable USB Debugging on Your Android Phone
1. Open **Settings -> About Phone** and tap **Build Number** 7 times to unlock **Developer Options**.
2. Open **Settings -> System -> Developer Options** and turn on **USB Debugging**.
3. Connect your phone via USB cable and tap **Allow USB debugging** on the phone popup.
4. Verify connection:
   ```bash
   adb devices
   ```
   *(If using WSL2, forward USB via `usbipd` or copy the built `.apk` from `bin/` to Windows and run `adb install bin/*.apk` from Windows PowerShell.)*

### Step C: Build & Deploy APK
```bash
cd /mnt/c/Users/HI/Desktop/DSPROJECT
buildozer android debug deploy run
```

---

## 4. Common Buildozer Error Fixes
1. **`Cython` version error / `cython: command not found`**:
   Pin `pip install cython==0.29.36` before running `buildozer`.
2. **`SDK license not accepted`**:
   Ensure `android.accept_sdk_license = True` is set in `buildozer.spec` (already set).
3. **KivyMD `icon_definitions` or `TypeError` on Android**:
   Keep `kivymd==1.2.0` and `kivy==2.3.0` as listed in `buildozer.spec`.
4. **`adb devices` shows `unauthorized`**:
   Unplug and replug USB, toggle **Revoke USB debugging authorisations** in Developer Options, then accept the RSA prompt on the phone.
5. **Clean rebuild after changing `buildozer.spec`**:
   Run `buildozer android clean` then `buildozer android debug`.
"# LEAVEREQUESTSYSTEM" 
