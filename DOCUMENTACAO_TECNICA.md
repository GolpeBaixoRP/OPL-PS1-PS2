# DOCUMENTAÇÃO TÉCNICA

## Architecture Model

Listing → JSON Snapshot → Execution → Destination

## Core Philosophy

- Decoupled modules
- Persistent state via JSON
- Reprocessing capability
- Scalable structure

## Critical Dependencies

- Windows environment (BAT/VBS)
- CDMage automation
- FAT32 filesystem

## Known Limitations

- UL not implemented (PS2)
- JSON PS1 not grouped per game
- No integrity verification yet
