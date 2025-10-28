#source pymupdf-venv/bin/activate
import pymupdf
import json
import os
import re
from datetime import datetime

def extract_issue_date(text):
    """
    Tries to find the 'date issue' or 'issue date' in the document text.
    Returns the found date as YYYY-MM-DD or None.
    """
    # Common date patterns (supports many formats)
    date_patterns = [
        r"(?:Tanggal\s*issue|issue\s*date)[:\s]*([0-9]{4}[-/][0-9]{1,2}[-/][0-9]{1,2})",  # 2025-10-10 or 2025/10/10
        r"(?:Tanggal\s*issue|issue\s*date)[:\s]*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})", # 10/10/2025 or 10-10-2025
        r"(?:Tanggal\s*issue|issue\s*date)[:\s]*([0-9]{1,2}\s+[A-Za-z]+\s+[0-9]{4})",       # 10 October 2025
    ]

    for pattern in date_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            raw_date = match.group(1).strip()
            try:
                # Try parsing to ISO format
                parsed = datetime.strptime(raw_date, "%d %B %Y")
            except ValueError:
                try:
                    parsed = datetime.strptime(raw_date, "%Y-%m-%d")
                except ValueError:
                    try:
                        parsed = datetime.strptime(raw_date, "%Y/%m/%d")
                    except ValueError:
                        try:
                            parsed = datetime.strptime(raw_date, "%d/%m/%Y")
                        except ValueError:
                            try:
                                parsed = datetime.strptime(raw_date, "%d-%m-%Y")
                            except ValueError:
                                return raw_date  # fallback raw text if format unknown
            return parsed.strftime("%Y-%m-%d")
    return None

def extract_field(text, field_name):
    """
    Searches the text for the pattern "field_name: <value>" (case-insensitive),
    returns the value if found, otherwise empty string.
    """
    pattern = rf"{field_name}\s*[:\-]\s*(.+)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if match:
        # capture until line break
        value = match.group(1).strip()
        # optional: cut off at next newline or field separator
        value = re.split(r"\r?\n", value)[0].strip().replace(":", "").replace("  ", "")
        return value
    return ""


def pdf_to_json(pdf_path, document_type=None, model=None, engine=None, reference=None, chunk_size=100):
    
    # find category     
    file_name = os.path.basename(pdf_path)
    document_id = str(file_name[:12])
    title_name = str(file_name[13:].replace("_"," ")).removesuffix(".pdf")

    # find category
    doc = pymupdf.open(pdf_path)
    cover = doc[0].get_text()

    # Detect "Date Issue"
    issue_date = extract_issue_date(cover)
    if not issue_date:
        issue_date = datetime.now().strftime("%Y-%m-%d")   

    document_type = "Technical Service Bulletin"
    summary = extract_field(cover, "perihal")
    model = extract_field(cover, "Model")
    engine = extract_field(cover, "Engine")
    reference = extract_field(cover, "Referensi")
    
    # Open and extract text from PDF
    doc = pymupdf.open(pdf_path)
    full_text = ""
    for page in doc[1:]:
        full_text += page.get_text("text")

    # Split text into chunks
    words = full_text.split()
    chunks = []
    for i in range(0, len(words), chunk_size):
        chunk_text = " ".join(words[i:i + chunk_size])
        chunks.append({
            "chunk_id": f"{document_id[5:]}-{i}",
            "content": chunk_text
        })

    # Build the structured JSON
    pdf_json = {
        "document_id": document_id,
        "file_name": file_name,
        "title" : title_name,
        "date": issue_date,
        "document_type": document_type,
        "summary": summary,
        "Extra_Information": {
            "Model": model or "",
            "Engine": engine or "",
            "Reference": reference or ""
        },
        "chunks": chunks
    }

    return pdf_json


def save_json(pdf_path, output_folder="output", **kwargs):
    # Create output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)

    # Convert to JSON structure
    result = pdf_to_json(pdf_path, **kwargs)

    # Define output filename
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    output_path = os.path.join("output", f"{base_name}.json")

    # Save JSON file
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"✅ Saved: {output_path}")


# Example usage
if __name__ == "__main__":
    pdf_path = "docs/NMDI-TSB-001-Penanganan_Noise_pada_Striker_assy_RR_Seat.pdf"
    save_json(pdf_path)
