"""Render and recognize only the specified image pages in the isolated worker."""

import json
import subprocess
import sys


def recognize(page):
    scale = min(200 / 72, 3200 / max(page.get_size()))
    bitmap = page.render(scale=scale, grayscale=True)
    try:
        img = bitmap.to_pil().convert("L")
        if max(img.size) > 3201:
            raise ValueError("Unbounded page")
        payload = f"P5\n{img.width} {img.height}\n255\n".encode() + img.tobytes()
    finally:
        bitmap.close()
    try:
        r = subprocess.run(
            [
                "/usr/bin/tesseract",
                "stdin",
                "stdout",
                "--tessdata-dir",
                "/model",
                "-l",
                "chi_sim",
                "--oem",
                "1",
                "--psm",
                "3",
                "--dpi",
                str(round(scale * 72)),
            ],
            input=payload,
            capture_output=True,
            check=False,
            timeout=55,
        )
    except subprocess.TimeoutExpired:
        return "timeout", None
    if r.returncode:
        return "engine", None
    text = r.stdout.decode("utf8")
    return ("ok" if text.strip() else "empty"), text


def read(raw, total, indices):
    import pypdfium2

    doc = pypdfium2.PdfDocument(raw)
    try:
        if len(doc) != total or not all(1 <= i <= total for i in indices):
            raise ValueError("Wrong page range")
        out = []
        for index in indices:
            page = doc[index - 1]
            try:
                state, text = recognize(page)
            finally:
                page.close()
            out.append(
                {"page": index, "status": state, "chars": len("".join((text or "").split())), "text": text}
            )
        return out
    finally:
        doc.close()


if __name__ == "__main__":
    print(
        json.dumps(
            read(sys.stdin.buffer.read(), int(sys.argv[1]), list(map(int, sys.argv[2:]))), ensure_ascii=True
        )
    )
