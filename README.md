# OPLPS2/PS1

> Automated pipeline for preparing FAT32 USB/HD devices compatible with PlayStation 2.

## 🎯 Project Goal

Provide a fully automated workflow to:

- Organize PS2 ISOs for OPL
- Convert and prepare PS1 games for PopStarter (POPS)
- Structure FAT32 drives properly
- Minimize manual intervention

---

## 📦 Current Version

**v0.8-alpha**  
Snapshot Date: 2026-02-14

| Module | Status |
|--------|--------|
| PS2 Listing | ✅ Stable |
| PS2 Writing | ⚠ UL pending |
| PS1 Listing | ✅ Stable |
| PS1 Conversion | ✅ Functional |
| Metadata Validation | ⚠ Partial |

---

## 🏗 Architecture Overview

Pipeline model:

```
Listing → JSON Snapshot → Execution → Final Destination
```

State is centralized in JSON files for persistence and reprocessing.

---

## 🔁 System Flow (PS2)

```mermaid
flowchart TD
    A[formatar.py] --> B[jogos PS2.py]
    B --> C[ps2.json]
    C --> D[Gravar PS2.py]
    D --> E[FAT32 Destination]
```

---

## 🔁 System Flow (PS1)

```mermaid
flowchart TD
    A[jogos PS1.py] --> B[ps1.json]
    B --> C[Gravar PS1.py]
    C -->|BIN/CUE| D[convert_to_vcd.bat]
    D --> E[CDMage_Macro.vbs]
    E --> F[VCD Generated]
    C -->|VCD| F
    F --> G[POPS Folder]
```

---

## 📂 Project Structure

```
OPLPS2-PS1/
│
├── formatar.py
├── jogos PS2.py
├── Gravar PS2.py
├── jogos PS1.py
├── Gravar PS1.py
│
├── convert_to_vcd.bat
├── CDMage_Macro.vbs
│
├── json/
│   ├── ps2.json
│   └── ps1.json
│
├── logs/
│
├── README.md
├── DOCUMENTACAO_TECNICA.md
├── ARQUITETURA.md
├── FLUXO.md
├── ROADMAP.md
├── CHANGELOG.md
└── LICENSE
```

---

## 🚀 Planned Improvements

- UL generation for PS2
- JSON refactor for PS1 (grouped by game)
- MD5 verification
- Structured logging
- Unified main.py interface
- Future GUI

---

## 📜 License

MIT License (see LICENSE file)
