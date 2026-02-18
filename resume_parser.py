from pypdf import PdfReader

def extract_text_from_pdf(uploaded_file):
    reader = PdfReader(uploaded_file)
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            # Leave it encrypted; downstream extraction will likely be empty.
            pass
    text = ""
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text:
            text += page_text + "\n"
    text = text.strip()
    if text:
        return text

    # Optional OCR fallback for scanned (image-based) PDFs.
    # This only runs if dependencies are installed AND the environment supports it.
    try:
        from pdf2image import convert_from_bytes  # type: ignore
        import pytesseract  # type: ignore

        file_bytes = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else None
        if not file_bytes:
            return ""

        images = convert_from_bytes(file_bytes)
        ocr_text_parts: list[str] = []
        for img in images:
            ocr_text_parts.append(pytesseract.image_to_string(img))
        return "\n".join(t for t in ocr_text_parts if t).strip()
    except Exception:
        return ""