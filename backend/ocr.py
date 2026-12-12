"""Local PDF OCR for supported Windows hosts. Input and output use private pipes."""
import base64
import json
import os
from pathlib import Path
import subprocess
from threading import BoundedSemaphore


_slots = BoundedSemaphore(2)


class OcrUnavailable(ValueError):
    pass


def recognize_pages(data: bytes, pages: list[int]) -> list[str]:
    if len(pages) > 5:
        raise OcrUnavailable("Choose up to five scanned pages per upload, or paste their text.")
    if os.name != "nt":
        raise OcrUnavailable("Scan recognition requires Windows with a local OCR language installed. Paste the text instead.")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    if not _slots.acquire(blocking=False):
        raise OcrUnavailable("Scan recognition is busy. Try again shortly.")
    request = json.dumps({"document": base64.b64encode(data).decode("ascii"), "pages": pages})
    try:
        result = subprocess.run(
            [str(shell), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "RemoteSigned", "-File", str(Path(__file__).with_name("windows_ocr.ps1"))],
            input=request, capture_output=True, encoding="utf-8", timeout=40, check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        texts = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise OcrUnavailable("Local scan recognition was unavailable. Paste the text or upload a searchable PDF.") from None
    finally:
        _slots.release()
    if not isinstance(texts, list) or len(texts) != len(pages) or not all(isinstance(t, str) and t.strip() for t in texts):
        raise OcrUnavailable("A scanned page had no readable text. Paste the missing text or upload a clearer scan.")
    return texts
