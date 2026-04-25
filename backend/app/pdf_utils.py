import re
import base64
from io import BytesIO
from typing import List, Dict, Any
import fitz  # PyMuPDF
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from .chapter_data import CHAPTERS
from reportlab.lib.units import cm

QUESTION_RE = re.compile(r"(?m)^\s*(\d+)\s+[A-Z][a-z]+(\s+[a-z]+){4,}")
SUBQUESTION_RE = re.compile(r"(?m)^\s*\(([a-z])\)")
MARK_RE = re.compile(r"\[(\d+)\]")

def extract_text_from_pdf(file_bytes: bytes) -> List[Dict[str, Any]]:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages = []
    for i, page in enumerate(doc, start=1):
        text = page.get_text("text")
        
        # Extract images from the page
        image_list = page.get_images(full=True)
        images = []
        for img_index, img in enumerate(image_list):
            xref = img[0]
            base_image = doc.extract_image(xref)
            if base_image:
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                # Get image position on page
                image_rects = page.get_image_rects(xref)
                if image_rects:
                    rect = image_rects[0]
                    # Store image data with position info
                    images.append({
                        "data": base64.b64encode(image_bytes).decode(),
                        "ext": image_ext,
                        "x0": rect.x0,
                        "y0": rect.y0,
                        "x1": rect.x1,
                        "y1": rect.y1,
                        "width": rect.width,
                        "height": rect.height
                    })
        
        pages.append({"page": i, "text": text, "images": images})
    return pages

def clean_exam_text(text: str) -> str:
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        # Remove margin text
        if "DO NOT WRITE IN THIS MARGIN" in s:
            continue
        # Remove copyright and page footers
        if s.startswith("© UCLES") or s.startswith("*") or "Turn over" in s:
            continue
        # Remove paper codes like "0478/13/M/J/25"
        if re.match(r'^\d{4}/\d{2}/[A-Z]/[A-Z]/\d{2}$', s):
            continue
        # Remove page numbers
        if re.fullmatch(r'\d+', s):
            continue
        # Remove instruction sections
        if s in ["INSTRUCTIONS", "INFORMATION"]:
            continue
        if s.startswith("●"):
            continue
        # Remove working space labels
        if "Working space" in s:
            continue
        # Remove dotted lines (empty answer spaces)
        if re.fullmatch(r'[\.\s]+', s):
            continue
        # Remove barcode-like text
        if re.match(r'^\* \d+ \*$', s):
            continue
        # Remove permission text
        if "Permission to reproduce" in s or "copyright acknowledgements" in s.lower():
            continue
        if "Cambridge Assessment International Education" in s:
            continue
        # Remove lines with too many non-ASCII characters (garbled text/watermarks)
        non_ascii_count = sum(1 for c in s if ord(c) > 127)
        if non_ascii_count > len(s) * 0.5:  # If more than 50% non-ASCII, skip
            continue
        # Remove lines that are mostly special characters
        special_count = sum(1 for c in s if not c.isalnum() and not c.isspace())
        if special_count > len(s) * 0.7:  # If more than 70% special chars, skip
            continue
        # Clean individual characters - remove non-printable except common punctuation
        cleaned = ''.join(c for c in s if c.isprintable() or c in '\n\t')
        lines.append(cleaned)
    return "\n".join(lines)

def split_questions(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    combined = []
    for p in pages:
        # Don't clean first - extract raw text with question numbers
        txt = p["text"]
        if txt:
            combined.append(f"\n<<PAGE {p['page']}>>\n{txt}")
    text = "\n".join(combined)
    
    # Use a simpler regex to match question numbers
    # Questions start with a number at the beginning of a line
    QUESTION_RE = re.compile(r"(?m)^\s*(\d+)\s+[A-Z]")
    
    matches = list(QUESTION_RE.finditer(text))
    questions = []
    
    # Create a map of page numbers to images
    page_images = {}
    for p in pages:
        page_images[p["page"]] = p.get("images", [])
    
    for idx, m in enumerate(matches):
        qno = m.group(1)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        block = text[start:end].strip()
        
        # Extract page numbers
        page_nums = sorted({int(x) for x in re.findall(r"<<PAGE (\d+)>>", block)})
        block = re.sub(r"<<PAGE \d+>>", "", block).strip()
        
        # Clean the question text after extraction
        block = clean_exam_text(block)
        
        # Filter out false positives:
        # - Very short text (less than 50 characters)
        # - Question numbers that look like line numbers (01, 02, 03, etc.)
        # - Subject codes (like "200 INFO")
        # - Pseudocode lines (like "06 INPUT Mark")
        words = block.split()
        if len(block) < 50:
            continue
        if len(words) < 4:
            continue
        # Skip if question number is padded with zeros (01, 02, etc.) - these are pseudocode line numbers
        if len(qno) > 1 and qno.startswith('0'):
            continue
        # Skip if question number is very large (likely subject code like 200, 350)
        if int(qno) > 100:
            continue
        # Skip if it looks like pseudocode variable declaration
        if re.match(r'^\d+\s+[A-Z][a-z]+\s*$', block.split('\n')[0]):
            continue
        # Skip if it looks like pseudocode line (number + keyword)
        if re.match(r'^\d+\s+(INPUT|OUTPUT|IF|THEN|ELSE|ENDIF|NEXT)\s', block):
            continue
        
        # Collect images from all pages this question spans
        question_images = []
        for page_num in page_nums:
            if page_num in page_images:
                question_images.extend(page_images[page_num])
            
        marks = sum(int(x) for x in MARK_RE.findall(block))
        questions.append({
            "id": f"Q{qno}",
            "number": qno,
            "text": block,
            "pages": page_nums,
            "marks_detected": marks,
            "subquestions": SUBQUESTION_RE.findall(block),
            "images": question_images
        })
    
    return questions

def extract_solutions_from_mark_scheme(file_bytes: bytes) -> Dict[str, str]:
    """Extract solutions from mark scheme PDF and return dict mapping question numbers to solutions."""
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    solutions = {}
    
    for page in doc:
        text = page.get_text("text")
        lines = text.split('\n')
        
        current_q_num = None
        current_solution = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Match question number (e.g., "1", "2", "3(a)", etc.)
            q_match = re.match(r'^(\d+)(?:\([a-z]\))?\s*(.+)?', line)
            if q_match:
                # Save previous solution if exists
                if current_q_num and current_solution:
                    solutions[current_q_num] = '\n'.join(current_solution).strip()
                
                # Start new solution
                current_q_num = q_match.group(1)
                current_solution = []
                if q_match.group(2):
                    current_solution.append(q_match.group(2))
            elif current_q_num:
                # Add to current solution
                current_solution.append(line)
        
        # Save last solution
        if current_q_num and current_solution:
            solutions[current_q_num] = '\n'.join(current_solution).strip()
    
    return solutions

def generate_chapter_pdf(chapter: str, questions: List[Dict[str, Any]], include_answers: bool = True) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=2.5*cm, leftMargin=2.5*cm, topMargin=2.5*cm, bottomMargin=2.5*cm)
    styles = getSampleStyleSheet()
    
    # Get answer guidance for this chapter
    answer_guidance = CHAPTERS.get(chapter, {}).get("answer_guidance", "")
    
    # IGCSE exam paper style
    title_style = ParagraphStyle(
        "IGCSETitle",
        parent=styles["Title"],
        fontName="Times-Roman",
        fontSize=16,
        textColor="black",
        spaceAfter=16,
        leading=20
    )
    
    question_number_style = ParagraphStyle(
        "QuestionNumber",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=14,
        textColor="black",
        spaceBefore=16,
        spaceAfter=8,
        leading=18
    )
    
    question_text_style = ParagraphStyle(
        "QuestionText",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=11,
        textColor="black",
        leading=14,
        spaceAfter=8,
        leftIndent=0
    )
    
    guidance_style = ParagraphStyle(
        "Guidance",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=10,
        textColor="#333333",
        leading=12,
        spaceAfter=12,
        leftIndent=20
    )
    
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=9,
        textColor="#444444",
        spaceAfter=12
    )
    
    separator_style = ParagraphStyle(
        "Separator",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=8,
        textColor="#888888",
        spaceAfter=16
    )
    
    # Header
    story = []
    story.append(Spacer(1, 8))
    story.append(Paragraph(chapter, title_style))
    story.append(Spacer(1, 12))
    
    # Add answer guidance section
    if answer_guidance and include_answers:
        story.append(Paragraph("Answer Guidance:", ParagraphStyle("GuidanceTitle", parent=styles["Heading3"], fontName="Times-Bold", fontSize=12, textColor="black", spaceBefore=12, spaceAfter=8)))
        story.append(Paragraph(answer_guidance, guidance_style))
        story.append(Spacer(1, 12))
    
    for q in questions:
        # Question number (like "1", "2", etc.)
        story.append(Paragraph(q['id'], question_number_style))
        
        # Add images if available
        if q.get('images') and len(q['images']) > 0:
            for img in q['images']:
                try:
                    # Decode base64 image
                    img_data = base64.b64decode(img['data'])
                    img_buffer = BytesIO(img_data)
                    
                    # Create image with proper sizing
                    pdf_image = Image(img_buffer)
                    # Calculate appropriate width (max 12cm)
                    img_width = min(12 * cm, pdf_image.drawWidth)
                    pdf_image.drawWidth = img_width
                    pdf_image.drawHeight = pdf_image.drawHeight * (img_width / pdf_image.drawWidth)
                    
                    story.append(pdf_image)
                    story.append(Spacer(1, 8))
                except Exception as e:
                    # Skip image if there's an error
                    pass
        
        # Question text - preserve formatting
        safe_text = q["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        # Convert newlines to <br/> for proper formatting
        safe_text = safe_text.replace("\n", "<br/>")
        story.append(Paragraph(safe_text, question_text_style))
        
        # Add solution if available
        if q.get('solution') and include_answers:
            story.append(Spacer(1, 8))
            safe_solution = q["solution"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            safe_solution = safe_solution.replace("\n", "<br/>")
            story.append(Paragraph("<b>Solution:</b>", ParagraphStyle("SolutionTitle", parent=styles["Heading4"], fontName="Times-Bold", fontSize=11, textColor="#2e7d32", spaceBefore=8, spaceAfter=4)))
            story.append(Paragraph(safe_solution, ParagraphStyle("SolutionText", parent=styles["Normal"], fontName="Times-Italic", fontSize=10, textColor="#1b5e20", leading=12, leftIndent=20)))
        
        # Marks indicator
        if q.get('marks_detected', 0) > 0:
            story.append(Paragraph(f"[{q.get('marks_detected', 0)}]", meta_style))
        
        # Separator line
        story.append(Spacer(1, 8))
        story.append(Paragraph("-" * 80, separator_style))
        story.append(Spacer(1, 12))
    
    doc.build(story)
    return buf.getvalue()
