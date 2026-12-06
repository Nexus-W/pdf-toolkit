# PDF Toolkit

**Version 1.1** · 2026-12-06

Two small command-line tools for working with password-protected PDFs on Windows.

- **Unlock** — decrypt PDFs with a shared password and save password-free copies
- **Trim** — remove pages (default: the first page) and save new files

Both accept either a single PDF or a whole folder (recursively). Originals are never modified.

## Why this exists

Most "unlock PDF" tools are online services that want your file uploaded.
These two scripts run entirely offline and handle whole folders at once.

## Requirements

- Windows (the launchers are `.bat`; the Python scripts themselves are cross-platform)
- Python 3.8+
- [`pypdf`](https://pypi.org/project/pypdf/)
- `cryptography` — only needed for AES-encrypted PDFs

```bash
pip install pypdf cryptography
```

## Usage

### Double-click

- `解密.bat` — unlock (decrypt)
- `删首页.bat` — trim (remove pages)

Then paste a file or folder path when prompted. You can also drag a file or folder
directly onto the `.bat` icon.

### Terminal

```bash
python pdf_unlock.py "D:\path\to\file.pdf"
python pdf_unlock.py "D:\path\to\folder"

python pdf_trim.py   "D:\path\to\file.pdf"
python pdf_trim.py   "D:\path\to\folder"
```

### Password prompt

When encrypted files are found, you are asked once and the password is used for the
whole batch:

- **Nothing is echoed while you type** — this is intentional, not a freeze
- The password is verified against the first encrypted file, up to 3 attempts
- Press Enter with no input to skip encrypted files
- **Full-width digits typed with a Chinese IME (`１２３４`) are converted to half-width
  automatically** — they look identical to `1234` but have completely different bytes,
  and this is the most common reason a "correct" password gets rejected
- On failure the prompt reports how many characters it received

> Console messages are in Simplified Chinese. Edit the strings if you need another language.

## Output

| Input | Where it goes |
|---|---|
| Single file · unlock | `name_unlocked.pdf` next to the original |
| Single file · trim | `name_no1.pdf` next to the original |
| Folder · unlock | `输出/` inside the folder, original structure preserved |
| Folder · trim | `输出/` inside the folder, original structure preserved |

Existing files are never overwritten — duplicates get `_2`, `_3`, and so on.

## Configuration

Edit the block at the top of each script:

```python
PASSWORD = ""        # leave empty to be prompted at runtime
REMOVE_PAGES = [1]   # 1-based page numbers to remove
OUT_SUBDIR = "输出"   # output folder name for folder mode
SUFFIX = "_unlocked" # filename suffix for single-file mode
```

## How the launcher finds Python

`python` is often missing from `PATH`, especially when Python ships inside another
application. The `.bat` tries, in order:

1. `python` on `PATH`, but only if `python --version` actually runs
2. `%USERPROFILE%\.workbuddy\binaries\python\versions\*` — newest version folder
3. Common install paths: `C:\Python3xx`, `%LOCALAPPDATA%\Programs\Python\Python3xx`

The first line of output shows which interpreter was picked:

```
Using: C:\...\python.exe
```

Edit `set "PY="` inside the `.bat` to hard-code a path.

## Known limitations

- PDFs with a badly broken cross-reference table can fail to decrypt with `pypdf`
  even though other readers open them fine. Re-save the file with any PDF editor first.
- Bookmarks and form fields may be lost after page removal.
- Large files (100 MB+) are slow, and a broken xref table makes it slower —
  `pypdf` rescans the file for every bad entry.

## Notes on the code

- The `.bat` files are pure ASCII on purpose: `cmd.exe` reads batch files using the
  system ANSI code page, so UTF-8 Chinese text inside them turns into garbage and
  produces `'xx' is not recognized as an internal command`.
- `pypdf` logging is raised to `ERROR` so that hundreds of
  `Ignoring wrong pointing object` warnings do not bury the progress output.

## Changelog

### v1.1 — 2026-12-06

**Fixed**

- Passwords typed with a Chinese IME were rejected even when correct.
  Full-width digits (`１２３４`) render almost identically to half-width (`1234`)
  but have different UTF-8 bytes, so `pypdf` derived a wrong RC4 key.

**Changed**

- The password prompt now tries the raw input first, then a half-width
  transliteration, and reports which one matched.
- Prompt hints to switch to an English IME before typing.
- Both READMEs (EN / ZH) document the pitfall and the auto-conversion.

**Tested**

- Half-width password + half-width input → passes directly.
- Half-width password + full-width input → auto-converted, passes.
- Full-width password + full-width input → passes without conversion.

### v1.0 — 2026-12-06

Initial release.

- `pdf_unlock.py` — batch decrypt with one shared password
- `pdf_trim.py` — batch remove pages (default: the first page)
- Windows `.bat` launchers that locate Python without PATH setup
- Accepts a single file or a whole folder; never overwrites originals

## License

MIT — see [LICENSE](LICENSE).

中文说明见 [README.zh-CN.md](README.zh-CN.md)。
