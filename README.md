# State Lock Overlay

![State Lock Overlay](assets/presentation.png)


A lightweight **always-on-top Windows overlay** that displays the real-time state of **Caps Lock**, **Num Lock**, and **Scroll Lock** using a minimal, draggable UI built with **PyQt6**.

## ✨ Features

* 🔒 Displays **Caps Lock**, **Num Lock**, and **Scroll Lock** states
* 🪟 Frameless, transparent, always-on-top overlay
* 🖱️ Drag & drop positioning (with optional axis lock using **Shift**)
* 📌 Position locking (middle mouse click)
* 💾 Persistent position & lock state (saved as JSON)
* 📐 Relative screen positioning (resolution-independent)
* 🖥️ Automatically adapts to screen resolution changes
* 🎨 Automatic Windows **light/dark theme** detection
* 🎯 Windows accent color integration
* ⚡ Very low CPU usage

---

## 🧠 How It Works

The application:

1. Reads the state of keyboard locks using **Win32 API** (`GetKeyState`)
2. Draws circular indicators using `QPainter`
3. Periodically refreshes:
   * Key states (150 ms)
   * Windows theme & accent color (5 seconds)
4. Saves its relative screen position so it adapts to resolution changes

---

## 🖥️ Requirements

* **Windows 10 / 11**
* **Python 3.10+** (recommended)
* Python packages:

  * `PyQt6`

> ⚠️ **Compatibility notice**
>
> This application has **only been tested on Windows 11**. It has **not been tested on other Windows versions** nor on non-Windows operating systems. While it may work on Windows 10, compatibility is **not guaranteed**.

Install dependencies:

```bash
pip install PyQt6
```

---

## ▶️ Running the Application

```bash
python state_lock_overlay.py
```

On first launch, the overlay will appear near the bottom-right of the primary screen.

---

## 🖱️ Mouse Controls

| Action                 | Mouse Button                  |
| ---------------------- | ----------------------------- |
| Move overlay           | Left click + drag             |
| Lock / unlock movement | Middle click                  |
| Save & exit            | Right click                   |
| Axis-constrained move  | Hold **Shift** while dragging |

---

## 💾 Configuration File

The app stores its state in:

```
~/Documents/.state_lock_settings.json
```

### Stored values

```json
{
  "rel_x": 0.759,
  "rel_y": 0.962,
  "locked": false
}
```

* `rel_x`, `rel_y`: Relative screen position (0.0 – 1.0)
* `locked`: Prevents accidental movement

---

## 🎨 Theme Handling

The overlay automatically adapts to Windows settings:

* Detects **dark / light mode**
* Uses the system **accent color**
* Adjusts inactive indicator contrast accordingly

This is done via Windows Registry:

* `HKCU\\Software\\Microsoft\\Windows\\DWM`
* `HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize`

## 🚀 Future Improvements (Planned-Friendly)

The codebase is intentionally structured to allow:

* 🖼️ Multiple monitor support
* ⚙️ Context menu (instead of mouse buttons)
* 🎛️ Settings dialog

---

## 📜 License

This project is provided as-is for personal or educational use.

You are free to modify and extend it.