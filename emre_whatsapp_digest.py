import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "product_outputs"
INDEX_PATH = OUT / "emre_tailored_resume_index.json"
WA_PATH = OUT / "emre_gunluk_whatsapp.txt"

def main() -> None:
    if not INDEX_PATH.exists():
        print("[whatsapp] index bulunamadi")
        return
    items = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        items = []
    # En yuksek puandan asagi sirala
    items.sort(key=lambda x: float(x.get("score") or 0), reverse=True)
    today = datetime.now().strftime("%d.%m.%Y")

    lines = [
        f"Emre — Günlük Uygun İş İlanları ({today})",
        "Tıklayıp doğrudan başvurabilirsin:",
        "",
    ]
    for i, item in enumerate(items[:15], 1):
        title = str(item.get("title") or "").strip()
        company = str(item.get("company") or "").strip()
        url = str(item.get("apply_url") or "").strip()
        score = item.get("score", "")
        if not url:
            continue
        lines.append(f"{i}) [{score} puan] {company} — {title}")
        lines.append(url)
        lines.append("")

    WA_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print(f"[whatsapp] generated={min(len(items), 15)} links -> {WA_PATH.name}")

if __name__ == "__main__":
    main()
