import logging
from PIL import Image

# Thiết lập Logger
logger = logging.getLogger("MathOCR")

# Biến toàn cục để lưu trữ instance của mô hình LatexOCR
_latex_ocr_model = None
_model_failed = False

def get_math_ocr_model():
    """
    Khởi tạo hoặc trả về mô hình LaTeX-OCR đã tải sẵn.
    Hỗ trợ cơ chế tải trễ (lazy loading) để tối ưu RAM.
    """
    global _latex_ocr_model, _model_failed
    
    if _model_failed:
        return None
        
    if _latex_ocr_model is not None:
        return _latex_ocr_model
        
    try:
        logger.info("Đang khởi tạo mô hình LaTeX-OCR (pix2tex)...")
        from pix2tex.cli import LatexOCR
        # Khởi tạo mô hình
        _latex_ocr_model = LatexOCR()
        logger.info("Đã khởi tạo thành công mô hình LaTeX-OCR.")
        return _latex_ocr_model
    except ImportError:
        logger.warning("Thư viện `pix2tex` chưa được cài đặt hoặc import thất bại. Kích hoạt chế độ Fallback.")
        _model_failed = True
        return None
    except Exception as e:
        logger.error(f"Không thể khởi tạo mô hình LaTeX-OCR do lỗi: {e}. Sử dụng chế độ Fallback.")
        _model_failed = True
        return None

def recognize_equation(image: Image.Image) -> str:
    """
    Nhận diện một ảnh công thức toán học đơn lẻ và trả về chuỗi LaTeX.
    Nếu mô hình bị lỗi hoặc không cài đặt, trả về None để hệ thống kích hoạt fallback (chèn ảnh).
    """
    model = get_math_ocr_model()
    if model is None:
        logger.debug("Mô hình Math OCR không khả dụng, bỏ qua nhận diện (Fallback sang chèn ảnh).")
        return None
        
    try:
        # Nhận diện công thức toán từ PIL Image
        # Đảm bảo ảnh ở định dạng RGB hoặc L (Greyscale) theo yêu cầu của pix2tex
        if image.mode not in ('L', 'RGB'):
            image = image.convert('RGB')
            
        latex_code = model(image)
        logger.info(f"Đã nhận diện công thức toán học thành công: {latex_code}")
        return latex_code
    except Exception as e:
        logger.error(f"Lỗi xảy ra trong quá trình chạy mô hình OCR toán học: {e}")
        return None
