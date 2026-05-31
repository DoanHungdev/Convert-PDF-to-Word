import os
from pathlib import Path

# Thư mục gốc của Backend
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Thư mục lưu trữ tạm thời
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

# Đảm bảo các thư mục tồn tại
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Cấu hình CORS
ALLOWED_ORIGINS = [
    "http://localhost:5173",  # Vite Dev Server
    "http://127.0.0.1:5173",
    "http://localhost:3000",  # Next.js / Khác
    "*",
]

# Tải trước các mô hình AI khi khởi chạy (True/False)
PRELOAD_MODELS = False

# Tải tệp cấu hình môi trường bảo mật .env (Không đưa lên git)
env_path = BASE_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

# Khóa API Gemini bảo mật trên Backend (Không lộ ở giao diện)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
