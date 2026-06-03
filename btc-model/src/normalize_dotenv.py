"""
Create a proper repo-root `.env` from `.env.txt` or normalize line endings.

Windows often saves `env` as `Notepad Text Document` with UTF-16 BOM or `.env.txt`.
This writes UTF-8 (no BOM), LF newlines, only SUPABASE_* assignments.

Usage:
  python btc-model/src/normalize_dotenv.py
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    src = REPO_ROOT / ".env.txt"
    dst = REPO_ROOT / ".env"
    if not src.is_file() and dst.is_file():
        print(f"Only {dst} exists; normalizing in place.")
        lines = dst.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    elif src.is_file():
        lines = src.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    else:
        print("No .env.txt or .env found.")
        return

    out_lines = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("SUPABASE_URL=") or s.startswith("SUPABASE_KEY="):
            out_lines.append(s)

    if len(out_lines) < 2:
        print("Expected SUPABASE_URL and SUPABASE_KEY lines.")
        return

    body = "\n".join(out_lines) + "\n"
    dst.write_bytes(body.encode("utf-8"))
    print(f"Wrote {dst} ({len(body)} bytes, UTF-8 no BOM).")


if __name__ == "__main__":
    main()
