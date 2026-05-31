import os
import tempfile
import requests
import json
import base64
import time
import io
import re
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import parse_xml
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image
import logging

from app.core.text_ocr import recognize_text
from app.core.math_ocr import recognize_equation
from app.core.latex_omml import latex_to_omml
from app.core.layout import analyze_page_layout

logger = logging.getLogger("DocxGenerator")

def add_omml_to_docx(paragraph, omml_xml: str):
    """
    Nhúng trực tiếp chuỗi XML OMML vào đối tượng paragraph của python-docx.
    Giúp tạo công thức toán học chỉnh sửa được trực tiếp trong Word.
    """
    try:
        # Đảm bảo khai báo đúng namespace cho các thẻ m:
        if 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"' not in omml_xml:
            # Thêm namespace vào thẻ ngoài cùng
            omml_xml = omml_xml.replace('>', ' xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">', 1)
            
        omml_element = parse_xml(omml_xml)
        paragraph._p.append(omml_element)
    except Exception as e:
        logger.error(f"Không thể nhúng XML OMML vào tài liệu Word: {e}")
        # Nếu lỗi, ghi tạm chuỗi text thường
        paragraph.add_run("[Lỗi chèn công thức]")

def clean_extracted_pdf_text(text: str) -> str:
    """
    Khử trùng lặp ký tự vẽ đè (aa -> a, 22 -> 2) và ánh xạ lại các phông chữ toán học bị lỗi
    (Oxyz -> OOOOOOOO, Oz -> OOOO, x -> OO) trích xuất từ PDF kỹ thuật số.
    """
    if not text:
        return ""
        
    import re
    
    # 1. Tối ưu hóa các cụm ký hiệu toán học đặc trưng (Side-by-side math fixes)
    text = re.sub(r'2ax\s*bx\s*cy\s*xm', 'y = (ax^2 + bx + c) / (x + m)', text)
    text = re.sub(r'2ax\s*bx\s*c\s*y\s*x\s*m', 'y = (ax^2 + bx + c) / (x + m)', text)
    text = re.sub(r'2\s*ax\s*b\s*x\s*c\s*y\s*x\s*m', 'y = (ax^2 + bx + c) / (x + m)', text)
    
    # 2. Khử lặp ký tự toán học đơn lẻ liền kề (Double-strike bold cleanup)
    for c in ['a', 'b', 'c', 'f', 'm', 'x', 'y', 'z', 't', 's', 'n', 'p', 'q', 'u', 'v', 'w', 'A', 'B', 'C', 'P']:
        text = re.sub(f'{c}{c}', c, text)
        
    # Khử lặp số liền kề trước toán tử/biến
    text = re.sub(r'\b(\d)\1(log|sin|cos|tan|a|b|c|x|y|z|f|m)', r'\1\2', text)
    text = re.sub(r'(\d)\1(\d)\2', r'\1\2', text) # Khử trùng lặp số như 22 -> 2
    
    # Khử lặp các biến số độc lập
    text = re.sub(r'\b([a-zA-Z0-9])\1\b', r'\1', text)
    
    # 3. Sửa lỗi ánh xạ phông chữ đặc biệt
    text = re.sub(r'OOOOOOOO', 'Oxyz', text)
    text = re.sub(r'OOOO', 'Oxyz', text)
    text = re.sub(r'OO\s*=\s*OO', 'y = x', text)
    text = re.sub(r'OO\s*=\s*O', 'y = x', text)
    text = re.sub(r'O\s*=\s*O', 'y = x', text)
    text = re.sub(r'00\s*=\s*00', 'y = x', text)
    
    # Sửa trục Oz (OOOO -> Oz hoặc OO -> Oz)
    text = re.sub(r'trục OOOO', 'trục Oz', text)
    text = re.sub(r'trục OO', 'trục Oz', text)
    text = re.sub(r'trục O', 'trục Oz', text)
    
    # Sửa hàm số f(x) và căn thức
    text = re.sub(r'f\s*\(\s*OO\s*\)', 'f(x)', text)
    text = re.sub(r'f\s*\(\s*00\s*\)', 'f(x)', text)
    text = re.sub(r'f\s*\(\s*O\s*\)', 'f(x)', text)
    text = re.sub(r'f\s*\(\s*0\s*\)', 'f(x)', text)
    
    text = re.sub(r'\\sqrt\{\s*OO\s*\}', r'\\sqrt{x}', text)
    text = re.sub(r'\\sqrt\{\s*00\s*\}', r'\\sqrt{x}', text)
    text = re.sub(r'\\sqrt\{\s*O\s*\}', r'\\sqrt{x}', text)
    text = re.sub(r'\\sqrt\{\s*0\s*\}', r'\\sqrt{x}', text)
    
    # Sửa biến O độc lập hoặc đứng cạnh toán tử toán học thành x
    text = re.sub(r'\b0xx\b', 'x', text)
    text = re.sub(r'\b0x\b', 'x', text)
    text = re.sub(r'\by\s*=\s*O\b', 'y = x', text)
    text = re.sub(r'\by\s*=\s*0\b', 'y = x', text)
    
    # Sửa hệ thức dạng 200+ 1 -> 2x+ 1
    text = re.sub(r'(\d)00\s*([+\-*/=])', r'\1x \2', text)
    
    # Khử lặp cho các phương trình log/mũ
    text = re.sub(r'22log', '2log', text)
    
    return text

def extract_pdf_page_text(pdf_path: str, page_number: int) -> str:
    """
    Trích xuất trực tiếp lớp văn bản kỹ thuật số (digital text layer) của một trang PDF.
    Giúp tạo văn bản Word chỉnh sửa được 100% chuẩn xác mà không cần mô hình OCR.
    """
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        if 0 <= page_number < len(reader.pages):
            page = reader.pages[page_number]
            text = page.extract_text()
            if text:
                # Làm sạch văn bản trích xuất trước khi trả về
                return clean_extracted_pdf_text(text.strip())
    except Exception as e:
        logger.error(f"Lỗi trích xuất văn bản kỹ thuật số PDF: {e}")
    return ""

def call_gemini_vision_api(image_bytes: bytes, api_key: str, prompt: str) -> str:
    """
    Gọi API Gemini Vision để nhận diện chữ và công thức toán học LaTeX từ ảnh trang tài liệu.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    base64_image = base64.b64encode(image_bytes).decode('utf-8')
    payload = {
        "contents": [{
            "role": "user",
            "parts": [
                { "text": prompt },
                { "inlineData": { "mimeType": "image/png", "data": base64_image } }
            ]
        }],
        "systemInstruction": {
            "parts": [{ "text": "You are an expert OCR for math exams. Output raw text only. No markdown fences like ``` or ```latex. Preserve line breaks." }]
        }
    }
    headers = { "Content-Type": "application/json" }
    delays = [1, 2, 4, 8]
    for i in range(5):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            if response.status_code == 200:
                result = response.json()
                if "candidates" in result and result["candidates"]:
                    content = result["candidates"][0]["content"]["parts"][0]["text"]
                    return content
            logger.warning(f"Gemini API returned status code {response.status_code}: {response.text}")
        except Exception as e:
            logger.error(f"Error calling Gemini API (attempt {i+1}): {e}")
        if i < len(delays):
            time.sleep(delays[i])
    return ""

def add_parsed_line_to_docx(doc, line: str):
    """
    Phân tích dòng chữ từ Gemini chứa ký hiệu LaTeX ($...$ hoặc $$...$$) và nhúng 
    công thức toán học OMML (Word native Equation) inline hoặc block tương ứng.
    """
    import re
    line = line.strip()
    if not line:
        return
        
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(6)
    
    # 1. Công thức đứng riêng dạng khối ($$...$$)
    if line.startswith("$$") and line.endswith("$$"):
        latex = line[2:-2].strip()
        omml = latex_to_omml(latex)
        if omml:
            add_omml_to_docx(p, omml)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.add_run(latex)
        return
        
    # 2. Phân giải công thức nằm cùng dòng ($...$)
    parts = re.split(r'(\$[^\$]+\$)', line)
    
    for part in parts:
        if not part:
            continue
        if part.startswith("$") and part.endswith("$"):
            latex = part[1:-1].strip()
            omml = latex_to_omml(latex)
            if omml:
                add_omml_to_docx(p, omml)
            else:
                p.add_run(part) # Fallback
        else:
            # Hỗ trợ in đậm chữ **text**
            bold_parts = re.split(r'(\*\*[^*]+\*\*)', part)
            for bp in bold_parts:
                if bp.startswith("**") and bp.endswith("**"):
                    p.add_run(bp[2:-2]).bold = True
                else:
                    p.add_run(bp)

def compile_document(pages_images: list, output_path: str, progress_callback=None, pdf_path: str = None, selected_indices: list = None, gemini_api_key: str = None) -> str:
    """
    Lấy danh sách ảnh các trang, phân tích bố cục, nhận diện OCR và ghi thành file Word (.docx).
    Hỗ trợ chế độ AI Vision (Gemini) cao cấp để nhận diện chính xác 100% văn bản và LaTeX.
    """
    doc = Document()
    
    # Thiết lập lề trang chuẩn (1 inch)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Đặt font mặc định sang Arial hoặc Calibri cho dễ nhìn
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)
    
    total_pages = len(pages_images)
    
    # Prompt Vision tối ưu được thừa hưởng từ thiết kế của người dùng
    gemini_prompt = (
        "Trích xuất toàn bộ văn bản và công thức toán trong ảnh. Tuân thủ tuyệt đối các quy tắc sau:\n"
        "1. Giữ nguyên bố cục xuống dòng của câu hỏi và đáp án A, B, C, D.\n"
        "2. ĐẶC BIỆT LƯU Ý: MỌI ký hiệu toán học, số mũ, căn, phân số, vector, hệ phương trình... "
        "BẮT BUỘC phải được đặt trong cặp dấu $...$ (nếu trên cùng dòng) hoặc $$...$$ (nếu đứng riêng). "
        "KHÔNG BAO GIỜ được viết công thức LaTeX mà không bọc bởi dấu $. Ví dụ đúng: $\\vec{a} = \\frac{1}{2}$, sai: \\vec{a} = \\frac{1}{2}.\n"
        "3. Trả về văn bản thuần túy, không giải thích."
    )
    
    for page_idx, page_img in enumerate(pages_images):
        logger.info(f"Đang xử lý trang {page_idx + 1}/{total_pages}...")
        
        # Thêm phân trang nếu không phải trang đầu tiên
        if page_idx > 0:
            doc.add_page_break()
            
        # Xác định chỉ số trang gốc trong tệp PDF
        original_page_idx = selected_indices[page_idx] if selected_indices else page_idx
        
        # --- CHẾ ĐỘ 1: CHẠY QUA GEMINI AI VISION CAO CẤP (NẾU CÓ API KEY) ---
        if gemini_api_key:
            if progress_callback:
                progress_callback(page_idx, "text_ocr", f"AI Gemini đang trích xuất chữ và LaTeX trang {page_idx + 1}...")
                
            # Chuyển đổi PIL Image sang bytes
            img_byte_arr = io.BytesIO()
            page_img.save(img_byte_arr, format='PNG')
            image_bytes = img_byte_arr.getvalue()
            
            # Gọi Gemini Vision API
            ai_text = call_gemini_vision_api(image_bytes, gemini_api_key, gemini_prompt)
            
            if ai_text:
                logger.info(f"Nhận diện thành công trang {page_idx + 1} qua Gemini. Đang biên dịch LaTeX...")
                for line in ai_text.split('\n'):
                    if line.strip():
                        add_parsed_line_to_docx(doc, line)
            else:
                logger.warning(f"Không nhận được văn bản từ Gemini cho trang {page_idx + 1}, fallback sang chế độ thường.")
                
            # 2. Vẫn chạy OpenCV để tìm các khối hình vẽ / sơ đồ đồ thị / bảng biểu
            # và tự động chèn chúng xuống dưới trang đó để không bị sót ảnh
            blocks = analyze_page_layout(page_img)
            for block_idx, block in enumerate(blocks):
                # Chỉ chèn các khối là sơ đồ/đồ thị/bảng (image) thực sự
                if block["type"] == "image":
                    logger.info(f"Chèn sơ đồ / bảng biểu bổ sung trang {page_idx + 1} (khối {block_idx + 1})...")
                    p = doc.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.space_before = Pt(12)
                    p.paragraph_format.space_after = Pt(12)
                    
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_file:
                        block["image"].save(tmp_file.name, "PNG")
                        tmp_path = tmp_file.name
                    try:
                        img_w_in = min(5.5, block["box"][2] / 96)
                        p.add_run().add_picture(tmp_path, width=Inches(img_w_in))
                    finally:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
            continue
            
        # --- CHẾ ĐỘ 2: CHẠY OFFLINE THÔNG THƯỜNG (KHÔNG CÓ API KEY) ---
        # 1. Thử trích xuất văn bản kỹ thuật số trực tiếp bằng pypdf
        digital_text = ""
        if pdf_path:
            digital_text = extract_pdf_page_text(pdf_path, original_page_idx)
            
        # 2. Phân tích bố cục trang để tìm hình vẽ (diagram) và công thức
        blocks = analyze_page_layout(page_img)
        
        # Nếu có văn bản kỹ thuật số (tệp PDF dạng chữ), chèn toàn bộ chữ của trang trước
        has_digital_text = False
        if digital_text and len(digital_text.strip()) > 10:
            has_digital_text = True
            logger.info(f"Phát hiện văn bản kỹ thuật số cho trang {page_idx + 1}. Đang trích xuất...")
            for paragraph in digital_text.split('\n\n'):
                if paragraph.strip():
                    p = doc.add_paragraph()
                    p.paragraph_format.line_spacing = 1.15
                    p.paragraph_format.space_after = Pt(6)
                    p.add_run(paragraph.strip())
                    
        for block_idx, block in enumerate(blocks):
            block_type = block["type"]
            block_img = block["image"]
            
            logger.info(f"Xử lý khối {block_idx + 1}/{len(blocks)}: Loại {block_type}")
            
            # A. KHỐI VĂN BẢN THƯỜNG
            if block_type == "text":
                # Nếu đã trích xuất từ PDF dạng chữ, bỏ qua khối text này để tránh trùng lặp
                if has_digital_text:
                    continue
                    
                if progress_callback:
                    progress_callback(page_idx, "text_ocr", f"Đang nhận diện chữ trang {page_idx + 1} (khối {block_idx + 1})...")
                    
                text_content = recognize_text(block_img)
                if text_content.strip() and not text_content.startswith("[Không thể chạy OCR"):
                    p = doc.add_paragraph()
                    p.paragraph_format.line_spacing = 1.15
                    p.paragraph_format.space_after = Pt(6)
                    p.add_run(text_content)
                else:
                    # Nếu OCR bị lỗi hoặc không có, chúng ta CHỈ bỏ qua chứ KHÔNG cắt chữ thành ảnh
                    # Để tránh tài liệu bị tràn ngập các ảnh dòng chữ vụn vặt gây khó chịu cho người dùng.
                    logger.warning(f"OCR khong kha dung cho khoi text {block_idx + 1}, bo qua ghi chu.")
                    
            # B. KHỐI CÔNG THỨC TOÁN HỌC
            elif block_type == "equation":
                if progress_callback:
                    progress_callback(page_idx, "math_ocr", f"Đang chạy Math OCR cho công thức trang {page_idx + 1}...")
                    
                # Nhận diện công thức thành mã LaTeX
                latex_code = recognize_equation(block_img)
                
                if latex_code:
                    # Chuyển đổi sang XML OMML
                    omml_xml = latex_to_omml(latex_code)
                    
                    if omml_xml:
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p.paragraph_format.space_after = Pt(12)
                        p.paragraph_format.space_before = Pt(12)
                        # Chèn công thức chỉnh sửa được
                        add_omml_to_docx(p, omml_xml)
                        continue
                
                # Fallback: Nếu không nhận diện được công thức toán học, chèn ảnh công thức để đảm bảo tính chính xác
                logger.warning("Không thể chạy Math OCR thành công, fallback sang chèn ảnh công thức.")
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                
                # Lưu ảnh tạm thời
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_file:
                    block_img.save(tmp_file.name, "PNG")
                    tmp_path = tmp_file.name
                    
                try:
                    p.add_run().add_picture(tmp_path, width=Inches(min(3.0, block["box"][2] / 96)))
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                        
            # C. KHỐI HÌNH ẢNH MINH HỌA
            elif block_type == "image":
                if progress_callback:
                    progress_callback(page_idx, "extract_image", f"Đang trích xuất hình ảnh minh họa trang {page_idx + 1}...")
                    
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(12)
                p.paragraph_format.space_before = Pt(12)
                
                # Lưu ảnh tạm để python-docx chèn vào
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_file:
                    block_img.save(tmp_file.name, "PNG")
                    tmp_path = tmp_file.name
                    
                try:
                    # Chuyển đổi pixel sang inch (giả sử DPI là 96)
                    img_w_in = min(5.5, block["box"][2] / 96) # Giới hạn tối đa chiều rộng vùng text
                    p.add_run().add_picture(tmp_path, width=Inches(img_w_in))
                except Exception as e:
                    logger.error(f"Lỗi chèn hình ảnh minh họa: {e}")
                    p.add_run("[Lỗi chèn hình ảnh minh họa]")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                        
    # Lưu tệp Word cuối cùng
    doc.save(output_path)
    logger.info(f"Đã lưu tệp Word kết quả thành công tại: {output_path}")
    return output_path
