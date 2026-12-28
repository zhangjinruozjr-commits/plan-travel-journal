"""Render local previews and compare body text and URI targets for visual-only edits."""
import argparse
from pathlib import Path
import ctypes as ct
import pypdfium2 as pdf
from pypdfium2 import raw as r

def urls(page):
    index = ct.c_int(0)
    link = r.FPDF_LINK()
    result = []
    while r.FPDFLink_Enumerate(page, ct.byref(index), ct.byref(link)):
        action = r.FPDFLink_GetAction(link)
        if not action or r.FPDFAction_GetType(action) != r.PDFACTION_URI:
            continue
        size = r.FPDFAction_GetURIPath(page.pdf, action, None, 0)
        buf = ct.create_string_buffer(size)
        r.FPDFAction_GetURIPath(page.pdf, action, buf, size)
        result.append(buf.value)
    return sorted(result)

def signature(page):
    t = page.get_textpage()
    text = ''.join(t.get_text_range().split())
    t.close()
    return text, urls(page)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    parser.add_argument("out", type=Path)
    parser.add_argument("--scale", type=float, default=1.35)
    parser.add_argument("--baseline")
    args = parser.parse_args()
    doc = pdf.PdfDocument(args.pdf)
    base = pdf.PdfDocument(args.baseline) if args.baseline else None
    if base is not None and len(base) != len(doc):
        parser.error("Page count changed")
    args.out.mkdir(parents=True, exist_ok=False)
    links = 0
    diff = []
    for i in range(len(doc)):
        page = doc[i]
        bitmap = page.render(scale=args.scale)
        im = bitmap.to_pil()
        im.save(args.out / f"{i+1:03}.png")
        if im.convert('L').getextrema()[0] > 245:
            print("Review pale or blank page", i+1)
        im.close()
        bitmap.close()
        sig = signature(page)
        links += len(sig[1])
        if base is not None and i:
            old = base[i]
            if sig != signature(old):
                diff.append(i+1)
            old.close()
        page.close()
    print(len(doc), "pages,", links, "URI links")
    doc.close()
    if base is not None:
        base.close()
    if diff:
        raise SystemExit(f"Review text or URI changes on pages {diff}")

if __name__ == "__main__":
    main()
