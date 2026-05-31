# 📌 MathPDF-to-Word Converter: PDF & Image to Word (.docx) with Math OCR

[![License: MIT](https://img.shields.io/badge/License-MIT-red.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-v0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-v18-cyan.svg)](https://react.dev/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-v3-ruby.svg)](https://tailwindcss.com/)

**MathPDF-to-Word Converter** là một ứng dụng mã nguồn mở (open-source) chuyên nghiệp và hiện đại, giúp chuyển đổi tài liệu PDF và hình ảnh (JPG, PNG) sang định dạng Microsoft Word (.docx). Điểm nổi bật vượt trội của ứng dụng này so với các công cụ chuyển đổi thông thường là **khả năng nhận diện và chuyển đổi công thức toán học (Equations)** từ hình ảnh thành định dạng công thức Word chỉnh sửa được (OMML) thay vì chỉ nhét ảnh tĩnh.

Ứng dụng sở hữu thiết kế giao diện SaaS cao cấp, hiện đại với tông màu **Đỏ và Trắng (Red & White)** sang trọng, tối giản và mượt mà.

---

## ✨ Các Tính Năng Nổi Bật

1. **Tải lên & Xem trước Tối giản**: Hỗ trợ kéo thả (Drag & Drop) tệp PDF và Hình ảnh với thanh tiến trình trực quan.
2. **Lựa chọn Trang Thông minh**: Cho phép người dùng chọn các trang cụ thể cần chuyển đổi từ tệp PDF (ví dụ: `1, 3, 5-7` hoặc `Tất cả`).
3. **Phân tích Bố cục Tài liệu (Document Layout Analysis)**: Nhận diện chính xác đâu là khối văn bản thông thường, đâu là hình ảnh minh họa và đâu là công thức toán học.
4. **Nhận diện Công thức Toán học (Math OCR)**: Tích hợp mô hình AI **LaTeX-OCR (`pix2tex`)** để chuyển đổi hình ảnh công thức thành mã LaTeX, sau đó dịch tự động sang định dạng OMML XML chuẩn của Microsoft Word để có thể chỉnh sửa trực tiếp (Native Equations).
5. **Trích xuất Hình ảnh Nguyên bản**: Cắt và giữ nguyên các hình ảnh minh họa trong tệp PDF/Ảnh nguồn và chèn đúng vị trí tương đối trong tệp Word đầu ra.
6. **Cơ chế Fallback Bền bỉ (Robust Fallback)**: Tự động chuyển sang chế độ OCR thông thường và chèn ảnh công thức nếu tài nguyên máy chủ bị giới hạn hoặc không tải được mô hình AI.

---

## 🛠️ Kiến trúc & Công nghệ Sử dụng

### Backend (Python - FastAPI)
- **FastAPI**: Cung cấp API bất đồng bộ hiệu năng cao và tự động sinh Swagger UI.
- **pdf2image**: Trích xuất hình ảnh từ các trang của file PDF bằng thư viện Poppler.
- **python-docx**: Tạo và chỉnh sửa tệp Word (.docx) ở mức cấu trúc XML sâu.
- **EasyOCR / PyTesseract**: Nhận diện văn bản tiếng Việt và tiếng Anh có độ chính xác cao.
- **pix2tex (LaTeX-OCR)**: Mô hình Deep Learning dịch hình ảnh công thức toán học sang LaTeX.
- **latex2mathml & lxml**: Chuyển đổi mã LaTeX thành MathML và sử dụng XSLT để ánh xạ sang OMML XML cho Microsoft Word.

### Frontend (React + Vite + Tailwind CSS)
- **Vite**: Môi trường phát triển cực nhanh cho React.
- **Tailwind CSS**: Thiết kế giao diện Red & White SaaS hiện đại, tối giản và đáp ứng (Responsive) tốt trên cả PC & Mobile.
- **Lucide Icons**: Bộ icon hiện đại, đồng nhất.
- **Axios**: Kết nối API, theo dõi tiến trình tải lên thời gian thực.

---

## 📁 Cấu trúc Thư mục Dự án

```text
pdf2docx-math-ocr/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── endpoints.py      # Định nghĩa các API endpoints
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py         # Quản lý cấu hình toàn hệ thống
│   │   │   ├── layout.py         # Phân tích bố cục tài liệu (Layout Analysis)
│   │   │   ├── math_ocr.py       # Nhận diện công thức toán học (pix2tex)
│   │   │   ├── text_ocr.py       # Nhận diện văn bản thường (EasyOCR)
│   │   │   ├── docx_generator.py # Biên dịch kết quả OCR thành tệp .docx hoàn chỉnh
│   │   │   └── latex_omml.py     # Dịch LaTeX sang định dạng OMML của Microsoft Word
│   │   └── main.py               # File chạy chính của FastAPI
│   ├── requirements.txt          # Khai báo các thư viện Python
│   └── run.py                    # Script khởi động nhanh backend
├── frontend/
│   ├── src/
│   │   ├── components/           # Các component UI tái sử dụng
│   │   ├── App.jsx               # Giao diện chính của ứng dụng
│   │   ├── index.css             # Cấu hình Tailwind & Custom Styles
│   │   └── main.jsx              # Khởi tạo React
│   ├── package.json              # Khai báo thư viện Frontend
│   ├── tailwind.config.js        # Cấu hình Theme Đỏ - Trắng
│   └── vite.config.js            # Cấu hình Vite dev server
├── README.md                     # Tài liệu giới thiệu dự án
└── LICENSE                       # Giấy phép mã nguồn mở MIT
```

---

## ⚙️ Hướng dẫn Cài đặt & Chạy thử

### Yêu cầu hệ thống (Prerequisites)
- **Python**: Phiên bản 3.9 trở lên.
- **Node.js**: Phiên bản 16 trở lên.
- **Poppler**: Yêu cầu bắt buộc đối với thư viện `pdf2image`.
  - *Windows*: Tải xuống từ [Poppler for Windows](http://blog.alivate.com.ua/poppler-windows/) hoặc thông qua Chocolatey: `choco install poppler`. Cần thêm thư mục `bin` của Poppler vào biến môi trường `PATH`.
  - *Ubuntu/Debian*: `sudo apt-get install poppler-utils`.
  - *macOS*: `brew install poppler`.

---

### 1. Cấu hình & Chạy Backend

1. Di chuyển vào thư mục backend:
   ```bash
   cd backend
   ```

2. Tạo môi trường ảo Python và kích hoạt:
   ```bash
   python -m venv .venv
   
   # Windows:
   .venv\Scripts\activate
   
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. Cài đặt các thư viện phụ thuộc:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Khởi chạy Backend Server:
   ```bash
   python run.py
   ```
   *Mặc định, Backend sẽ chạy tại địa chỉ: `http://localhost:8000`. Bạn có thể truy cập `http://localhost:8000/docs` để xem tài liệu API Swagger trực quan.*

---

### 2. Cấu hình & Chạy Frontend

1. Di chuyển vào thư mục frontend:
   ```bash
   cd ../frontend
   ```

2. Cài đặt các gói phụ thuộc npm:
   ```bash
   npm install
   ```

3. Chạy môi trường phát triển (Dev server):
   ```bash
   npm run dev
   ```
   *Mặc định, Frontend sẽ chạy tại địa chỉ: `http://localhost:5173`.*

---

## 💡 Hướng dẫn Đóng góp (Contribution Guidelines)

Chúng tôi rất hoan nghênh các đóng góp từ cộng đồng để cải thiện dự án này!
1. **Fork** dự án này trên GitHub.
2. Tạo một **Branch** mới cho tính năng của bạn: `git checkout -b feature/AmazingFeature`.
3. **Commit** các thay đổi của bạn với thông điệp rõ ràng: `git commit -m 'Add some AmazingFeature'`.
4. **Push** lên branch của bạn: `git push origin feature/AmazingFeature`.
5. Tạo một **Pull Request** mới và mô tả chi tiết những cải tiến của bạn.

---

## 📄 Giấy phép (License)

Dự án này được cấp phép dưới **MIT License** - xem tệp [LICENSE](file:///d:/Project/pdf2docx-math-ocr/LICENSE) để biết thêm thông tin chi tiết.

---

*Phát triển bởi Đội ngũ Chuyên gia Công nghệ Hệ thống & Full-stack - Tận hưởng trải nghiệm số hóa tài liệu toán học tối ưu!*
