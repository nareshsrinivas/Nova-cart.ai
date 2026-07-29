import csv
import io


def load_text(filename: str, raw_bytes: bytes) -> str:
    """
    Extract plain text from an uploaded file based on its extension.
    Supports: .txt, .csv, .md (as text); .pdf and .docx are stubbed with a
    clear TODO since parsing them needs pypdf / python-docx, kept out of the
    minimal scaffold to avoid heavy deps not yet listed in requirements.txt.
    """
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext in ("txt", "md"):
        return raw_bytes.decode("utf-8", errors="ignore")

    if ext == "csv":
        text_io = io.StringIO(raw_bytes.decode("utf-8", errors="ignore"))
        reader = csv.reader(text_io)
        rows = [", ".join(row) for row in reader]
        return "\n".join(rows)

    raise ValueError(
        f"Unsupported file type '.{ext}'. Add a loader (e.g. pypdf/python-docx) "
        f"to backend/app/ai/loaders/loader.py before enabling it."
    )
