<p align="center">
  <img src="assets/banner.svg" alt="The Detective — Noir Fake-News and Credibility Investigator" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-e9a825?style=for-the-badge&logo=python&logoColor=121113" alt="Python">
  <img src="https://img.shields.io/badge/Works-Online_%2B_Offline-2a9d8f?style=for-the-badge" alt="Online and Offline">
  <img src="https://img.shields.io/badge/Languages-English_%7C_Arabic-435066?style=for-the-badge" alt="Languages">
  <img src="https://img.shields.io/badge/Explainable-Forensic_Clues-d64545?style=for-the-badge" alt="Explainable Clues">
  <img src="https://img.shields.io/badge/License-CC_BY--NC--SA_4.0-5e4632?style=for-the-badge" alt="License">
</p>

<p align="center">
  <a href="#-inside-the-case-file">🔎 Capabilities</a> •
  <a href="#-online-vs-offline--how-the-detective-investigates">🌐 Online vs Offline</a> •
  <a href="#-one-click-installation-no-terminal-needed">🚀 Quick Start</a> •
  <a href="#-how-to-operate-the-detective">🧭 User Guide</a> •
  <a href="#-troubleshooting">🧯 FAQ</a>
</p>

---

## 🕵️ Welcome to The Detective's Desk

> *“In a city flooded with viral rumors and midnight clickbait, nobody trusts a black box. **The Detective** doesn't just stamp FAKE or REAL — he lays out every fingerprint, red flag, and verification lead right on your desk.”*

**The Detective** is a calm, noir-themed desktop application built for everyday readers, journalists, students, and researchers who want to **evaluate news headlines and articles** for misinformation signals — with **explainable evidence** and zero command-line friction.

---

## 🔎 Inside the Case File

| Feature | What The Detective Delivers |
|---|---|
| **🎯 Clear Verdict & Score** | Color-coded verdict banner (**✅ LIKELY REAL**, **⚠️ SUSPICIOUS**, or **🚨 LIKELY FAKE**) paired with a **0–100 Credibility Score Meter**. |
| **🚩 Explainable Forensic Clues** | Highlights exact **Red Flags** (clickbait/sensationalist hooks in English & Arabic, ALL-CAPS shouting, punctuation abuse, conspiracy urgency) and **🟢 Trust Signals** (direct quotes, dates, institutional/media attribution). |
| **🧭 Verification Checklist** | Actionable next steps to independently verify any claim. |
| **🧪 Built-In Sample Cases** | One-click **Load Sample Case** button lets anyone test both a blatant clickbait hoax and a well-sourced article immediately. |
| **📁 Case History & Exports** | Logs every investigated article in your session with 1-click **📋 Copy Dossier**, **💾 Export TXT**, and **📊 Export Excel-Friendly CSV** (`utf-8-sig` Arabic-safe!). |

---

## 🌐 Online vs. 🔌 Offline — How The Detective Investigates

**The Detective** works reliably **both Online and 100% Offline**:

| Feature | 🌐 Online Mode (Google Gemini AI) | 🔌 Offline Mode (100% Local NLP) |
|---|---|---|
| **Internet / API Key Needed?** | Yes (free `GOOGLE_API_KEY` from Google AI Studio) | **None** — works with Wi-Fi completely turned off! |
| **Engine** | `google-genai` (`gemini-3.8-flash` + automatic Flash fallback) + Local Forensic Clues | Pretrained **RoBERTa Fake-News Classifier** + Instant **Forensic Linguistic Engine** |
| **Best For** | Deep contextual reasoning on long English or Arabic articles & tailored verification steps | Instant private checks, air-gapped PCs, or zero-API-key everyday use |

### ⚡ Engine Mode Switcher (Inside the GUI)
- **`⚡ Auto (Online → Offline)`** *(Default)*: Uses Online Gemini AI when an API key and internet are available, and **seamlessly falls back to 100% Offline local analysis** if disconnected or unconfigured.
- **`🌐 Online (Gemini AI)`**: Forces Online mode.
- **`🔌 Offline (100% Local)`**: Runs 100% locally — never sends article text over the network.

---

## 🚀 One-Click Installation (No Terminal Needed!)

### 🪄 Option A: Windows One-Click Launch *(Recommended for Non-Technical Users)*

1. Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/) *(tick **"Add python.exe to PATH"** during setup)*.
2. Click the green **Code** button above → **Download ZIP**, then extract the folder.
3. Double-click **`Start_The_Detective.bat`**.
4. On first run, The Detective automatically creates its own isolated `venv`, installs dependencies, and opens the noir desktop window! 🕵️✨

### 💻 Option B: Terminal Setup (Windows / macOS / Linux)

```bash
git clone https://github.com/Salt73/The-Detective.git
cd The-Detective
python -m venv venv
# Windows: .\venv\Scripts\activate  |  macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python the_detective.pyw
```

---

## 🧭 How to Operate The Detective

### 🌐 Operating Online (Deep English & Arabic AI Analysis)
1. Launch via `Start_The_Detective.bat`.
2. Click **🔑 API Key** in the top-right corner, paste a free key from [Google AI Studio](https://aistudio.google.com/apikey), and click **💾 Save Key**.
3. Paste any headline or article (or click **🧪 Load Sample Case**) and press **🔍 INVESTIGATE EVIDENCE**.

### 🔌 Operating 100% Offline (Zero Internet, Zero API Key)
1. **Instant Forensic Mode:** Works immediately out of the box with zero downloads!
2. **Full Neural Offline Mode (one-time setup while online):** Click **📦 Download Offline Model** in the top-right corner to cache the local RoBERTa fake-news classifier (~500 MB) once.
3. Set **ENGINE** to **`🔌 Offline (100% Local)`** (or leave on **`⚡ Auto`**) — every future investigation runs completely on your PC!

---

## 🗂️ Inside the Detective's Office

```text
The-Detective/
├── Start_The_Detective.bat   🚀 One-click Windows setup & launcher
├── the_detective.pyw         🕵️ Noir amber & charcoal desktop GUI
├── detective_engine.py       🧠 Online + Offline AI & Forensic Engine
├── requirements.txt          📦 Python dependencies
├── .env.example              🔑 Optional Online API key template
├── assets/banner.svg         🎨 Noir banner artwork
├── tests/test_detective.py   ✅ Automated test suite
└── LICENSE                   ⚖️ CC BY-NC-SA 4.0 (Non-Commercial)
```

---

## 🧯 Troubleshooting

<details>
<summary><b>Can The Detective guarantee 100% factual truth on breaking events?</b></summary>
<br>
No automated tool is an infallible oracle. The Detective combines ML/AI scoring with transparent linguistic clues and verification steps to help you spot red flags fast — always cross-check major claims against trusted primary sources.
</details>

<details>
<summary><b>Offline mode says "Local transformer model not cached"</b></summary>
<br>
The Detective still evaluates the article immediately using its Forensic Linguistic Engine. To add the local RoBERTa neural classifier, connect once and click <b>📦 Download Offline Model</b>.
</details>

---

## 📜 License

Licensed under [CC BY-NC-SA 4.0](LICENSE) — free for personal, academic, and non-commercial use with attribution; commercial use and resale are prohibited.

---

<h3 align="center">🕵️ Follow the Evidence. Question the Hype.</h3>
<p align="center">Made with 🕵️ and Python by <b>Mohammed Sultan</b></p>
<p align="center">
  <img src="https://forthebadge.com/images/badges/built-with-love.svg" alt="Built with Love">
  <img src="https://forthebadge.com/images/badges/powered-by-coffee.svg" alt="Powered by Coffee">
</p>
