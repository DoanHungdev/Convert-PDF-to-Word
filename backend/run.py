import uvicorn
import os
import sys

# Thêm thư mục hiện tại vào PATH để import app hoạt động đúng
sys.path.append(os.path.join(os.path.dirname(__file__), "app"))

if __name__ == "__main__":
    print("------------------------------------------------------------------")
    print("      Starting MathPDF-to-Word Converter API Server (FastAPI)")
    print("      Swagger API Docs: http://localhost:8000/docs")
    print("------------------------------------------------------------------")
    
    # Khởi động Uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
