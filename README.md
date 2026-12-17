You can read [my article](https://blog.shauwthen.fr/blog/badge-dump)
# clone_badge

Clone a **MIFARE Classic 1K** badge onto a **gen2 / CUID** card using an **ACR122U** reader (PC/SC interface).

The script reads a 1024-byte dump (`badge_original.mfd`) and rewrites it block by block onto a blank card, UID included where the card allows it.

> ⚠️ **Lawful use only.** This tool is meant to duplicate **your own** badges (backup copy, testing a system you are responsible for, security research). Cloning a badge without the authorization of the access-system owner is illegal in most jurisdictions.

---

## Hardware required

- An **ACR122U** reader/encoder (or a PC/SC-compatible NFC reader).
- A target **MIFARE Classic 1K gen2 (CUID)** card — rewritable block 0.
  A **gen1a ("magic")** card is required if the CUID's block 0 is locked.
- The source dump: `badge_original.mfd` (exactly 1024 bytes).

## Software requirements

- Python 3
- The **pcscd** daemon running and the **ACS** driver installed
- The **pyscard** Python library

### Installation (Debian / Ubuntu)

```bash
sudo apt install pcscd pcsc-tools libacsccid1
pip install pyscard
sudo systemctl start pcscd
```

Check that the reader is detected:

```bash
pcsc_scan
```

## Usage

1. Place the `badge_original.mfd` dump in the same folder as the script.
2. Put the target (blank) card on the reader.
3. Run:

On a second terminal :
```bash
sudo pcscd -f -d
```
Then run
```bash
python3 clone_badge.py
```

The dump must be exactly **1024 bytes**, otherwise the script aborts.

## How it works

Cloning runs in two passes:

| Pass | Blocks | Authentication key | Details |
|------|--------|--------------------|---------|
| **1** | All blocks **except block 0** | Default key A (`FF FF FF FF FF FF`) | Writes data + sector trailers. A retry with re-authentication is attempted on failure. |
| **2** | **Block 0** (UID) | Sector 0 custom key B | Rewrites the UID. Fails if block 0 is locked (non-CUID card). |

Keys used in the script:

- `DEF = FF FF FF FF FF FF` — default key (clean card).
- `KB = 53 66 53 64 4C 65` — original badge's custom key B (sector 0).

Adjust these to match your badge.

## Troubleshooting

| Message | Likely cause | Fix |
|---------|--------------|-----|
| `Aucun lecteur PC/SC` | pcscd not running | `sudo systemctl start pcscd` then `pcsc_scan` |
| `auth defaut ECHOUE` | Sector not blank / different key | Start from a clean card or adjust the keys |
| `bloc 0 verrouillé (pas une CUID)` | gen2 card with a fixed UID | Use a **gen1a** card |
| `auth cle B ECHOUE` (block 0) | Wrong sector 0 key B | Correct `KB` |

At the end of the run, the script prints `Terminé.` or the list of failed blocks.

## Limitations

- Designed for **MIFARE Classic 1K** (16 sectors, 64 blocks). No 4K support.
- Keys are hardcoded: edit them in the script for each badge.
- Does not recover unknown keys (no nested / darkside cracking) — use a dedicated tool (e.g. `mfoc`, `mfcuk`) or a Proxmark3 to obtain the dump beforehand.
