from pathlib import Path
from pypdf import PdfReader


THEORY_FOLDER = Path("theory")
OUTPUT_FILE = Path("theory.txt")


def extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages_text = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()

        if text:
            pages_text.append(
                f"\n\n--- Source: {pdf_path.name}, page {page_number} ---\n{text}"
            )

    return "\n".join(pages_text)


def main():
    all_text = []

    pdf_files = list(THEORY_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in theory/ folder.")
        return

    for pdf_path in pdf_files:
        print(f"Reading {pdf_path}...")
        text = extract_pdf_text(pdf_path)
        all_text.append(text)

    OUTPUT_FILE.write_text("\n\n".join(all_text), encoding="utf-8")

    print(f"Done. Extracted theory text saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()