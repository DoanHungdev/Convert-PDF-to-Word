import os
import uuid
import shutil
import logging
import re
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image
from pdf2image import convert_from_path

from app.core.config import UPLOAD_DIR, OUTPUT_DIR, GEMINI_API_KEY
from app.core.docx_generator import compile_document

router = APIRouter()
logger = logging.getLogger("API")

# Từ điển toàn cục để lưu trạng thái các tác vụ xử lý (Task state manager)
# Phục vụ tính năng hiển thị tiến trình thời gian thực ở Frontend
tasks_status = {}

def parse_pages_selection(pages_str: str, max_pages: int) -> list:
    """
    Phân tích chuỗi lựa chọn trang (ví dụ: '1, 3, 5-7') thành danh sách các trang (0-indexed).
    """
    if not pages_str or pages_str.strip().lower() in ("all", "tất cả", "tat ca", ""):
        return list(range(max_pages))
        
    pages = set()
    parts = re.split(r'[,\s]+', pages_str.strip())
    
    for part in parts:
        if not part:
            continue
            
        if '-' in part:
            try:
                start, end = part.split('-')
                start_idx = max(1, int(start.strip())) - 1
                end_idx = min(max_pages, int(end.strip())) - 1
                for idx in range(start_idx, end_idx + 1):
                    pages.add(idx)
            except ValueError:
                logger.warning(f"Không thể parse khoảng trang: {part}")
        else:
            try:
                page_idx = int(part.strip()) - 1
                if 0 <= page_idx < max_pages:
                    pages.add(page_idx)
            except ValueError:
                logger.warning(f"Không thể parse số trang đơn lẻ: {part}")
                
    return sorted(list(pages)) if pages else list(range(max_pages))

def run_conversion_task(task_id: str, file_path: str, is_pdf: bool, pages_selection: Optional[str], gemini_api_key: Optional[str] = None):
    """
    Tác vụ chạy ngầm xử lý chuyển đổi PDF/Ảnh sang Word (.docx).
    """
    # Sử dụng API Key bảo mật từ backend nếu client không truyền
    if not gemini_api_key or not gemini_api_key.strip():
        gemini_api_key = GEMINI_API_KEY

    tasks_status[task_id] = {
        "status": "processing",
        "progress": 5.0,
        "message": "Đang phân tích cấu trúc tệp đầu vào...",
        "filename": "",
        "download_url": None
    }
    
    selected_indices = None
    try:
        pages_images = []
        
        # 1. Xử lý tệp PDF
        if is_pdf:
            logger.info(f"[{task_id}] Đang convert các trang PDF thành ảnh...")
            # Đọc tổng số trang PDF trước
            # Chỉ render các trang được yêu cầu để tiết kiệm RAM & CPU
            # pdf2image cho phép truyền tham số first_page và last_page
            # Nhưng để parse được các trang rời rạc (e.g. 1, 3), chúng ta convert toàn bộ 
            # hoặc convert có tối ưu hóa. Dưới đây là cách an toàn và tương thích:
            images = convert_from_path(file_path)
            total_pdf_pages = len(images)
            
            selected_indices = parse_pages_selection(pages_selection, total_pdf_pages)
            logger.info(f"[{task_id}] Tổng số trang: {total_pdf_pages}. Các trang được chọn: {selected_indices}")
            
            if not selected_indices:
                raise ValueError("Không có trang hợp lệ nào được chọn để chuyển đổi.")
                
            for idx in selected_indices:
                pages_images.append(images[idx])
        
        # 2. Xử lý tệp ảnh đơn
        else:
            logger.info(f"[{task_id}] Đọc tệp ảnh nguồn...")
            img = Image.open(file_path)
            pages_images.append(img)
            
        # Cập nhật trạng thái
        tasks_status[task_id]["progress"] = 20.0
        tasks_status[task_id]["message"] = "Đang chạy OCR phân tích tài liệu..."
        
        # Callback cập nhật tiến trình trong khi xử lý trang
        def progress_callback(page_idx, step_type, step_msg):
            # Tính toán tiến trình tương đối
            # Khoảng tiến trình chạy OCR chiếm từ 20% đến 90%
            total_pages = len(pages_images)
            page_weight = 70.0 / total_pages
            
            current_progress = 20.0 + (page_idx * page_weight)
            if step_type == "text_ocr":
                current_progress += page_weight * 0.3
            elif step_type == "math_ocr":
                current_progress += page_weight * 0.7
            elif step_type == "extract_image":
                current_progress += page_weight * 0.9
                
            tasks_status[task_id]["progress"] = round(min(90.0, current_progress), 1)
            tasks_status[task_id]["message"] = step_msg
            
        # 3. Biên dịch tài liệu thành DOCX
        output_filename = f"{task_id}.docx"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        
        compile_document(
            pages_images=pages_images,
            output_path=output_path,
            progress_callback=progress_callback,
            pdf_path=file_path if is_pdf else None,
            selected_indices=selected_indices,
            gemini_api_key=gemini_api_key
        )
        
        # 4. Hoàn thành
        tasks_status[task_id]["progress"] = 100.0
        tasks_status[task_id]["status"] = "completed"
        tasks_status[task_id]["message"] = "Chuyển đổi thành công! Sẵn sàng tải xuống."
        tasks_status[task_id]["filename"] = output_filename
        tasks_status[task_id]["download_url"] = f"/api/download/{task_id}"
        logger.info(f"[{task_id}] Tác vụ xử lý hoàn tất thành công.")
        
    except Exception as e:
        logger.error(f"[{task_id}] Lỗi xử lý tác vụ chuyển đổi: {e}")
        tasks_status[task_id]["status"] = "failed"
        tasks_status[task_id]["progress"] = 100.0
        tasks_status[task_id]["message"] = f"Lỗi: {str(e)}"
        
    finally:
        # Xóa file upload tạm thời để giải phóng dung lượng ổ cứng
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as ex:
                logger.warning(f"Không thể xóa file upload tạm {file_path}: {ex}")

@router.post("/convert")
async def convert_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    gemini_api_key: Optional[str] = Form(None)
):
    """
    Endpoint tải lên tệp PDF hoặc ảnh JPG, PNG và bắt đầu tác vụ chạy ngầm chuyển đổi.
    """
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in (".pdf", ".png", ".jpg", ".jpeg"):
        raise HTTPException(
            status_code=400,
            detail="Định dạng tệp không được hỗ trợ. Vui lòng tải lên file PDF, PNG hoặc JPG/JPEG."
        )
        
    # Tạo mã ID định danh duy nhất cho tác vụ
    task_id = str(uuid.uuid4())
    
    # Lưu tệp tải lên tạm thời
    temp_filename = f"{task_id}{file_ext}"
    temp_filepath = os.path.join(UPLOAD_DIR, temp_filename)
    
    try:
        with open(temp_filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Không thể lưu tệp tạm thời: {str(e)}")
        
    is_pdf = (file_ext == ".pdf")
    
    # Đăng ký tác vụ xử lý chạy ngầm
    background_tasks.add_task(
        run_conversion_task,
        task_id=task_id,
        file_path=temp_filepath,
        is_pdf=is_pdf,
        pages_selection=pages,
        gemini_api_key=gemini_api_key
    )
    
    # Khởi tạo trạng thái ban đầu
    tasks_status[task_id] = {
        "status": "pending",
        "progress": 0.0,
        "message": "Đang xếp hàng xử lý tệp...",
        "filename": "",
        "download_url": None
    }
    
    return {
        "task_id": task_id,
        "message": "Tệp đã được tải lên và đang được đưa vào hàng đợi xử lý.",
        "status_url": f"/api/status/{task_id}"
    }

@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """
    Lấy trạng thái tiến độ thời gian thực của tác vụ chuyển đổi theo task_id.
    """
    status = tasks_status.get(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ yêu cầu.")
    return status

@router.get("/download/{task_id}")
async def download_converted_file(task_id: str):
    """
    Endpoint tải về file Word .docx kết quả sau khi chuyển đổi thành công.
    """
    status = tasks_status.get(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ yêu cầu.")
        
    if status["status"] != "completed":
        raise HTTPException(status_code=400, detail="Tác vụ chưa hoàn thành hoặc đã thất bại.")
        
    output_filename = status["filename"]
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="Tệp Word kết quả không còn tồn tại trên máy chủ.")
        
    # Trả về tệp tin Word dạng tải xuống trực tiếp
    # Trả về file với tên đẹp cho người dùng
    original_display_name = f"MathOCR_Converted_{task_id[:8]}.docx"
    return FileResponse(
        path=output_path,
        filename=original_display_name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
