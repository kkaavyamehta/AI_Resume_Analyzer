# AI Resume Analyzer (Streamlit)

Small Streamlit app that extracts text from a PDF resume and asks an LLM to produce an ATS-style evaluation.

## Run (Windows / PowerShell)

Create + activate a virtual environment (optional if you use the included `venv`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Set your Hugging Face token:

```powershell
$env:HUGGINGFACEHUB_API_TOKEN = "YOUR_TOKEN_HERE"
```

Start the app:

```powershell
streamlit run app.py
```

## Notes

- The app will still start without a token, but analysis will fail until you provide one (env var) or paste it into `HF_ACCESS_TOKEN` in `analyzer.py`.
- If text extraction returns empty, your PDF is likely scanned (image-based). OCR fallback is supported (see below).
- **Proxy Issues**: The app automatically bypasses system proxy settings that might cause connection errors. If you still encounter network issues, check your firewall settings or internet connection.

## Interview practice

After analysis, you can enable **Interview practice**:

- Enter the **position** you’re applying for
- Practice project-based questions from **basic → advanced**
- Download your Q/A + feedback using **Download practice history (.txt)**

## OCR (optional, for scanned PDFs)

If your resume PDF is scanned (image-based), the app can try OCR. This requires:

- **Tesseract OCR** installed and available in PATH
- **Poppler** installed (needed by `pdf2image` on Windows)
- Python packages: `pdf2image` and `pytesseract`

If OCR dependencies are missing, the app will simply fall back (no crash) and text extraction may be empty.
