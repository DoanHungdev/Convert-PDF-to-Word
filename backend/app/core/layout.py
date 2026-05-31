import cv2
import numpy as np
from PIL import Image
import logging

logger = logging.getLogger("LayoutAnalysis")

def analyze_page_layout(pil_image: Image.Image) -> list:
    """
    Phân tích bố cục một trang ảnh và chia nhỏ thành các khối:
    - 'text': Khối văn bản thường
    - 'equation': Khối công thức toán học đứng độc lập
    - 'image': Khối hình vẽ, ảnh minh họa
    Trả về danh sách các dict chứa type, box (x, y, w, h) và ảnh cắt (pil_image) được xếp từ trên xuống.
    """
    # Chuyển PIL Image sang OpenCV format
    img = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    
    # Kích thước ảnh gốc
    img_h, img_w = gray.shape
    
    # 1. Nhị phân hóa ảnh để tìm các vùng nét chữ / hình ảnh
    # Sử dụng Otsu threshold hoặc Adaptive Thresholding
    _, thresh = cv2.threshold(gray, 220, 255, cv2.THRESH_BINARY_INV)
    
    # 2. Giãn các nét chữ sát lại thành khối lớn bằng Morphology
    # Kernel ngang nhỏ hơn giúp tránh ghép nối các khối văn bản bên trái với hình vẽ bên phải (side-by-side)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 6))
    dilated = cv2.dilate(thresh, kernel, iterations=1)
    
    # 3. Tìm contours
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    blocks = []
    
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        
        # Bỏ qua các contour quá nhỏ (nhiễu hoặc dấu câu nhỏ lẻ)
        if w < 15 or h < 10:
            continue
            
        # Trích xuất vùng ảnh cắt từ PIL Image
        cropped_pil = pil_image.crop((x, y, x + w, y + h))
        
        # 4. Phân loại khối (Heuristics Classifier)
        block_type = "text"
        
        # a. Khối ảnh minh họa / biểu đồ / sơ đồ vẽ kỹ thuật / bảng biểu
        # Đặc điểm: Kích thước lớn hơn chữ thường, có thể có mật độ nét vẽ cao hoặc thấp (biểu đồ đường)
        roi_thresh = thresh[y:y+h, x:x+w]
        black_density = np.sum(roi_thresh == 255) / (w * h)
        
        # Xác định xem khối có phải hình vẽ/đồ thị/bảng dựa trên tỉ lệ khung hình (aspect ratio)
        # Các dòng chữ thường rất dẹt (w/h > 3.5), đồ thị hoặc bảng vuông vắn hơn (w/h < 3.2)
        is_drawing = False
        if w > 50 and h > 45:
            aspect_ratio = w / h
            if aspect_ratio < 3.2:
                is_drawing = True
        
        # Nếu khối đủ rộng/cao hoặc thỏa mãn điều kiện hình vẽ/đồ thị/bảng biểu
        if (w > img_w * 0.25 and h > img_h * 0.08) or (w > img_w * 0.4 and h > 120) or is_drawing:
            block_type = "image"
        # b. Khối công thức toán học (Thường có độ cao vừa phải, chiều rộng không quá dài, 
        #    căn giữa trang tài liệu và mật độ nét chữ thưa hơn do chứa nhiều ký hiệu toán học)
        elif h < 80 and w < img_w * 0.75:
            # Kiểm tra xem khối có xu hướng nằm ở vùng căn lề giữa của trang không
            center_x = x + w / 2
            page_center_x = img_w / 2
            is_centered = abs(center_x - page_center_x) < (img_w * 0.2)
            
            # Mật độ nét vẽ của công thức toán học thường thưa hơn văn bản bình thường
            if is_centered and black_density < 0.05:
                block_type = "equation"
            else:
                block_type = "text"
        else:
            block_type = "text"
            
        blocks.append({
            "type": block_type,
            "box": (x, y, w, h),
            "image": cropped_pil
        })
        
    # 5. Sắp xếp các khối từ trên xuống dưới theo thứ tự đọc (Y trước, X sau)
    # Gom các khối nằm trên cùng một dòng ngang rồi xếp từ trái sang phải
    # Ở đây chúng ta sắp xếp cơ bản theo chiều Y (từ trên xuống dưới)
    blocks = sorted(blocks, key=lambda b: b["box"][1])
    
    # Gom cụm các khối text quá sát nhau theo chiều dọc để tránh tách dòng vụn vặt
    merged_blocks = []
    for current in blocks:
        if not merged_blocks:
            merged_blocks.append(current)
            continue
            
        prev = merged_blocks[-1]
        
        # Nếu cả 2 khối đều là 'text', khoảng cách dọc nhỏ, gom thành 1 khối text
        px, py, pw, ph = prev["box"]
        cx, cy, cw, ch = current["box"]
        
        if prev["type"] == "text" and current["type"] == "text" and (cy - (py + ph)) < 25:
            # Gom ảnh cắt
            min_x = min(px, cx)
            min_y = min(py, cy)
            max_x = max(px + pw, cx + cw)
            max_y = max(py + ph, cy + ch)
            
            new_w = max_x - min_x
            new_h = max_y - min_y
            
            merged_pil = pil_image.crop((min_x, min_y, max_x, max_y))
            
            prev["box"] = (min_x, min_y, new_w, new_h)
            prev["image"] = merged_pil
        else:
            merged_blocks.append(current)
            
    logger.info(f"Đã phân tích bố cục trang. Tìm thấy {len(merged_blocks)} khối phần tử.")
    return merged_blocks
