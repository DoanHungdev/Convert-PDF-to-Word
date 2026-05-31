import logging
import numpy as np
from PIL import Image

# Thiết lập Logger
logger = logging.getLogger("TextOCR")

_easyocr_reader = None
_easyocr_failed = False

def get_easyocr_reader():
    """
    Khởi tạo hoặc trả về bộ EasyOCR Reader.
    Hỗ trợ cả Tiếng Việt ('vi') và Tiếng Anh ('en').
    """
    global _easyocr_reader, _easyocr_failed
    
    if _easyocr_failed:
        return None
        
    if _easyocr_reader is not None:
        return _easyocr_reader
        
    try:
        logger.info("Đang khởi tạo EasyOCR Reader (Tiếng Việt và Tiếng Anh)...")
        import easyocr
        # Khởi tạo reader (không chạy GPU nếu không có CUDA để tránh lỗi)
        _easyocr_reader = easyocr.Reader(['vi', 'en'], gpu=False)
        logger.info("Đã tải EasyOCR Reader thành công.")
        return _easyocr_reader
    except ImportError:
        logger.warning("Thư viện `easyocr` chưa được cài đặt. Kích hoạt chế độ Fallback Tesseract/Mock.")
        _easyocr_failed = True
        return None
    except Exception as e:
        logger.error(f"Lỗi khởi tạo EasyOCR: {e}. Sử dụng chế độ Fallback.")
        _easyocr_failed = True
        return None

def recognize_text(image: Image.Image) -> str:
    """
    Nhận diện văn bản trong một hình ảnh (hoặc vùng cắt).
    Trả về chuỗi văn bản sạch đã được ghép từ các dòng.
    """
    reader = get_easyocr_reader()
    
    # 1. Trực tiếp chạy EasyOCR nếu có
    if reader is not None:
        try:
            # Chuyển đổi PIL Image sang numpy array phục vụ EasyOCR
            img_np = np.array(image.convert("RGB"))
            results = reader.readtext(img_np)
            # Sắp xếp các đoạn text theo thứ tự tọa độ Y tăng dần để đảm bảo đúng dòng đọc
            # easyocr trả về định dạng: [([x1, y1], [x2, y2], [x3, y3], [x4, y4]), text, confidence]
            sorted_results = sorted(results, key=lambda x: (x[0][0][1], x[0][0][0]))
            
            # Kết hợp các chuỗi văn bản nhận diện được
            text_lines = [res[1] for res in sorted_results]
            return "\n".join(text_lines)
        except Exception as e:
            logger.error(f"EasyOCR nhận diện thất bại: {e}. Chuyển sang PyTesseract.")
            
    # 2. Fallback sang PyTesseract
    try:
        import pytesseract
        # Cấu hình tiếng Việt + tiếng Anh nếu có
        # Nếu máy người dùng chưa có tesseract, sẽ sinh lỗi và sang Mock
        text = pytesseract.image_to_string(image, lang='vie+eng')
        return text.strip()
    except Exception as e:
        logger.warning(f"PyTesseract không hoạt động hoặc chưa cấu hình PATH: {e}")
        
    # 3. Trả về thông báo lỗi hữu ích
    return "[Không thể chạy OCR văn bản: Vui lòng cài đặt EasyOCR hoặc Tesseract]"
