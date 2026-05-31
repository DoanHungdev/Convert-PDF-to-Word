import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import ALLOWED_ORIGINS
from app.api.endpoints import router as api_router

# Thiết lập hệ thống log ghi nhận thông tin hệ thống
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("AppMain")

# Khởi tạo ứng dụng FastAPI với tiêu đề và mô tả chuyên nghiệp
app = FastAPI(
    title="MathPDF-to-Word Converter API",
    description="API hệ thống chuyển đổi PDF/Hình ảnh sang Word tích hợp mô hình AI Math OCR nhận diện công thức toán học.",
    version="1.0.0"
)

# Cấu hình CORS Middleware để cho phép Frontend React/Next.js truy cập API
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Liên kết router chính của API
app.include_router(api_router, prefix="/api", tags=["Conversion"])

# Endpoint kiểm tra sức khỏe hệ thống (Health check)
@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "online",
        "message": "Chào mừng bạn đến với MathPDF-to-Word Converter API! Hệ thống đã sẵn sàng.",
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    # Chạy uvicorn trực tiếp
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
