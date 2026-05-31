import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { 
  Upload, 
  FileText, 
  Settings, 
  CheckCircle, 
  AlertCircle, 
  Download, 
  RefreshCw, 
  ArrowRight, 
  Info,
  Maximize2,
  FileSignature,
  FileCheck
} from 'lucide-react';

const API_BASE_URL = 'http://localhost:8000';

function App() {
  // Trạng thái tệp tải lên
  const [file, setFile] = useState(null);
  const [pagesSelection, setPagesSelection] = useState('');
  
  // Trạng thái tác vụ chuyển đổi
  const [taskId, setTaskId] = useState(null);
  const [taskStatus, setTaskStatus] = useState('idle'); // idle, uploading, processing, completed, failed
  const [progress, setProgress] = useState(0);
  const [message, setMessage] = useState('');
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  
  const fileInputRef = useRef(null);
  const pollingIntervalRef = useRef(null);

  // Dọn dẹp polling khi unmount
  useEffect(() => {
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, []);

  // Xử lý kéo thả tệp
  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    validateAndSetFile(droppedFile);
  };

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    validateAndSetFile(selectedFile);
  };

  const validateAndSetFile = (selectedFile) => {
    if (!selectedFile) return;
    
    const ext = selectedFile.name.split('.').pop().toLowerCase();
    const validExtensions = ['pdf', 'png', 'jpg', 'jpeg'];
    
    if (!validExtensions.includes(ext)) {
      alert('Định dạng tệp không được hỗ trợ. Vui lòng tải lên tệp PDF, PNG, hoặc JPG.');
      return;
    }
    
    setFile(selectedFile);
    // Reset các trạng thái cũ
    setTaskStatus('idle');
    setTaskId(null);
    setProgress(0);
    setMessage('');
    setErrorMsg('');
  };

  // Trình kích hoạt bấm vùng chọn tệp
  const triggerFileInput = () => {
    fileInputRef.current.click();
  };

  // Hủy tệp đã chọn
  const handleRemoveFile = () => {
    setFile(null);
    setPagesSelection('');
    setTaskStatus('idle');
    setTaskId(null);
    setProgress(0);
    setMessage('');
    setErrorMsg('');
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
    }
  };

  // Bắt đầu quá trình tải lên và convert tài liệu
  const handleStartConversion = async () => {
    if (!file) return;

    setTaskStatus('uploading');
    setProgress(10);
    setMessage('Đang tải tệp tin lên máy chủ...');

    const formData = new FormData();
    formData.append('file', file);
    if (file.name.endsWith('.pdf') && pagesSelection) {
      formData.append('pages', pagesSelection);
    }

    try {
      const response = await axios.post(`${API_BASE_URL}/api/convert`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      const { task_id } = response.data;
      setTaskId(task_id);
      setTaskStatus('processing');
      setProgress(20);
      setMessage('Đang xếp hàng xử lý tệp...');

      // Bắt đầu polling tiến trình ngầm từ máy chủ
      startPollingProgress(task_id);

    } catch (err) {
      console.error(err);
      setTaskStatus('failed');
      setErrorMsg(
        err.response?.data?.detail || 
        'Không thể kết nối đến máy chủ. Vui lòng kiểm tra lại backend có đang chạy không.'
      );
    }
  };

  // Polling tiến trình thời gian thực
  const startPollingProgress = (id) => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
    }

    pollingIntervalRef.current = setInterval(async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/api/status/${id}`);
        const data = response.data;

        setProgress(data.progress);
        setMessage(data.message);

        if (data.status === 'completed') {
          setTaskStatus('completed');
          setDownloadUrl(`${API_BASE_URL}${data.download_url}`);
          clearInterval(pollingIntervalRef.current);
        } else if (data.status === 'failed') {
          setTaskStatus('failed');
          setErrorMsg(data.message || 'Chuyển đổi thất bại do lỗi không xác định.');
          clearInterval(pollingIntervalRef.current);
        }
      } catch (err) {
        console.error('Lỗi khi kiểm tra tiến trình:', err);
      }
    }, 1500); // Polling mỗi 1.5 giây
  };

  // Định dạng kích thước file sang định dạng dễ đọc
  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="min-h-screen flex flex-col bg-white text-gray-800">
      
      {/* HEADER SECTION */}
      <header className="border-b border-gray-100 bg-white sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="w-10 h-10 rounded-lg bg-brand-500 flex items-center justify-center text-white shadow-md shadow-brand-200">
              <FileSignature className="w-5.5 h-5.5" />
            </div>
            <div>
              <span className="text-xl font-bold tracking-tight text-gray-900">
                Math<span className="text-brand-500">PDF</span>
              </span>
              <span className="ml-1.5 px-2 py-0.5 text-xs font-semibold bg-brand-50 text-brand-500 rounded-full border border-brand-100">
                PRO v1.0
              </span>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            <a 
              href="http://localhost:8000/docs" 
              target="_blank" 
              rel="noopener noreferrer" 
              className="text-sm font-medium text-gray-500 hover:text-brand-500 transition-colors"
            >
              API Swagger
            </a>
            <span className="h-4 w-px bg-gray-200"></span>
            <a 
              href="#about"
              className="text-sm font-medium text-gray-500 hover:text-brand-500 transition-colors"
            >
              Giới thiệu
            </a>
            <button className="px-4 py-2 text-xs font-semibold text-white bg-brand-500 rounded-lg hover:bg-brand-600 shadow-sm shadow-brand-100 hover:scale-[1.02] active:scale-[0.98] transition-all">
              GitHub Repo
            </button>
          </div>
        </div>
      </header>

      {/* MAIN LAYOUT */}
      <main className="flex-grow">
        
        {/* HERO SECTION */}
        <section className="bg-gradient-to-b from-brand-50/50 to-white pt-14 pb-12 text-center px-4">
          <div className="max-w-3xl mx-auto">
            <h1 className="text-4xl sm:text-5xl font-black text-gray-900 tracking-tight leading-tight">
              Chuyển Đổi PDF & Ảnh Sang Word <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-500 to-red-600">
                Tích Hợp AI Math OCR
              </span>
            </h1>
            <p className="mt-4 text-base sm:text-lg text-gray-500 max-w-2xl mx-auto font-medium">
              Giải pháp nguồn mở mạnh mẽ giúp trích xuất văn bản tiếng Việt và nhận diện các công thức toán học phức tạp thành định dạng Word chỉnh sửa được nguyên bản.
            </p>
          </div>
        </section>

        {/* WORKSPACE & CONVERTER CARD */}
        <section className="max-w-4xl mx-auto px-4 pb-20">
          <div className="bg-white border border-gray-150 rounded-2xl shadow-xl shadow-gray-100/50 overflow-hidden p-6 sm:p-8">
            
            {/* TRẠNG THÁI: CHƯA CHỌN FILE & ĐANG IDLE */}
            {(taskStatus === 'idle' || taskStatus === 'uploading' || taskStatus === 'processing') && !file && (
              <div 
                onDragOver={handleDragOver}
                onDrop={handleDrop}
                onClick={triggerFileInput}
                className="border-2 border-dashed border-gray-250 hover:border-brand-300 rounded-xl p-10 flex flex-col items-center justify-center cursor-pointer transition-all duration-300 bg-gray-50/30 hover:bg-brand-50/10 group"
              >
                <input 
                  type="file" 
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  accept=".pdf,.png,.jpg,.jpeg"
                  className="hidden"
                />
                <div className="w-16 h-16 rounded-full bg-white border border-gray-100 flex items-center justify-center text-gray-400 group-hover:text-brand-500 group-hover:scale-110 shadow-sm shadow-gray-100/50 transition-all duration-300">
                  <Upload className="w-8 h-8" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-gray-900 group-hover:text-brand-500 transition-colors">
                  Kéo thả tài liệu vào đây
                </h3>
                <p className="mt-1.5 text-sm text-gray-400 font-medium">
                  Hoặc bấm để duyệt tệp tin từ máy tính của bạn
                </p>
                <div className="mt-6 flex flex-wrap justify-center gap-3 text-xs font-semibold text-gray-500">
                  <span className="px-2.5 py-1 bg-white border border-gray-150 rounded-full shadow-sm">PDF tài liệu</span>
                  <span className="px-2.5 py-1 bg-white border border-gray-150 rounded-full shadow-sm">Ảnh PNG/JPG</span>
                  <span className="px-2.5 py-1 bg-white border border-gray-150 rounded-full shadow-sm">Math Formulas</span>
                </div>
              </div>
            )}

            {/* TRẠNG THÁI: FILE ĐÃ ĐƯỢC CHỌN (CHUẨN BỊ CONVERT HOẶC ĐANG CHẠY) */}
            {file && (
              <div className="animate-fade-in space-y-6">
                
                {/* THÔNG TIN FILE TẢI LÊN */}
                <div className="flex items-center justify-between p-4 bg-gray-50 border border-gray-100 rounded-xl">
                  <div className="flex items-center space-x-3.5 min-w-0">
                    <div className="w-12 h-12 rounded-lg bg-brand-50 flex items-center justify-center text-brand-500 shrink-0 border border-brand-100">
                      <FileText className="w-6 h-6" />
                    </div>
                    <div className="min-w-0">
                      <h4 className="text-sm font-bold text-gray-900 truncate">
                        {file.name}
                      </h4>
                      <p className="text-xs text-gray-400 font-medium mt-0.5">
                        {formatFileSize(file.size)} • Định dạng {file.name.split('.').pop().toUpperCase()}
                      </p>
                    </div>
                  </div>
                  
                  {taskStatus === 'idle' && (
                    <button 
                      onClick={handleRemoveFile}
                      className="text-xs font-bold text-gray-400 hover:text-brand-500 transition-colors px-3 py-1.5 hover:bg-brand-50 rounded-lg"
                    >
                      Hủy bỏ
                    </button>
                  )}
                </div>

                {/* TÙY CHỌN CHỌN TRANG (CHỈ DÀNH CHO FILE PDF) */}
                {file.name.endsWith('.pdf') && taskStatus === 'idle' && (
                  <div className="p-4 border border-gray-150 rounded-xl bg-white space-y-3.5">
                    <div className="flex items-center space-x-2">
                      <Settings className="w-4 h-4 text-brand-500" />
                      <h4 className="text-sm font-bold text-gray-900">Cấu hình Trang Chuyển Đổi</h4>
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-gray-500 mb-1.5">
                        Nhập các trang muốn dịch:
                      </label>
                      <input 
                        type="text"
                        value={pagesSelection}
                        onChange={(e) => setPagesSelection(e.target.value)}
                        placeholder="Để trống để dịch tất cả, hoặc ví dụ: 1, 3, 5-7"
                        className="w-full text-sm px-3 py-2 bg-white border border-gray-250 rounded-lg focus:outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-500/10 placeholder-gray-300 font-medium transition-all"
                      />
                      <p className="mt-1.5 text-xs text-gray-400 font-medium flex items-center space-x-1">
                        <Info className="w-3.5 h-3.5 shrink-0" />
                        <span>Mặc định sẽ tự động xử lý toàn bộ các trang tài liệu.</span>
                      </p>
                    </div>
                  </div>
                )}


                {/* TRÌNH THEO DÕI TIẾN TRÌNH CHẠY OCR (ĐANG CHUYỂN ĐỔI) */}
                {(taskStatus === 'uploading' || taskStatus === 'processing') && (
                  <div className="p-5 border border-brand-100 rounded-xl bg-brand-50/5 space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <RefreshCw className="w-4.5 h-4.5 text-brand-500 animate-spin" />
                        <span className="text-sm font-bold text-gray-900">
                          {taskStatus === 'uploading' ? 'Đang gửi dữ liệu...' : 'Hệ thống AI đang xử lý...'}
                        </span>
                      </div>
                      <span className="text-sm font-black text-brand-500">{progress}%</span>
                    </div>
                    
                    {/* Thanh tiến trình */}
                    <div className="w-full h-2.5 bg-gray-100 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-brand-500 rounded-full transition-all duration-500 ease-out shadow-sm shadow-brand-300"
                        style={{ width: `${progress}%` }}
                      ></div>
                    </div>

                    <p className="text-xs font-semibold text-gray-500 italic">
                      {message || 'Vui lòng giữ tab này hoạt động...'}
                    </p>
                  </div>
                )}

                {/* NÚT BẮT ĐẦU CHUYỂN ĐỔI */}
                {taskStatus === 'idle' && (
                  <button
                    onClick={handleStartConversion}
                    className="w-full py-3.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-bold text-sm tracking-wide shadow-md shadow-brand-100 flex items-center justify-center space-x-2 hover:scale-[1.01] active:scale-[0.99] transition-all cursor-pointer"
                  >
                    <span>Bắt đầu chuyển đổi sang Word (.docx)</span>
                    <ArrowRight className="w-4.5 h-4.5" />
                  </button>
                )}
              </div>
            )}

            {/* TRẠNG THÁI: CHUYỂN ĐỔI THÀNH CÔNG */}
            {taskStatus === 'completed' && (
              <div className="animate-fade-in text-center py-6 space-y-6">
                <div className="w-16 h-16 rounded-full bg-green-50 border border-green-100 flex items-center justify-center text-green-500 mx-auto shadow-md shadow-green-100">
                  <CheckCircle className="w-9 h-9" />
                </div>
                <div className="space-y-1.5">
                  <h3 className="text-2xl font-black text-gray-900">Chuyển Đổi Thành Công!</h3>
                  <p className="text-sm text-gray-500 font-semibold max-w-md mx-auto">
                    Tài liệu đã được biên dịch xong với các công thức toán học native và hình ảnh được cắt chèn chính xác.
                  </p>
                </div>
                
                <div className="flex flex-col sm:flex-row justify-center items-center gap-3.5 pt-4">
                  <a
                    href={downloadUrl}
                    download
                    className="w-full sm:w-auto px-8 py-3.5 bg-brand-500 hover:bg-brand-600 text-white font-bold text-sm tracking-wide rounded-xl shadow-md shadow-brand-100 flex items-center justify-center space-x-2.5 hover:scale-[1.02] active:scale-[0.98] transition-all"
                  >
                    <Download className="w-4.5 h-4.5" />
                    <span>Tải xuống tệp Word (.docx)</span>
                  </a>
                  
                  <button
                    onClick={handleRemoveFile}
                    className="w-full sm:w-auto px-6 py-3.5 bg-white border border-gray-250 hover:bg-gray-50 text-gray-700 font-bold text-sm rounded-xl flex items-center justify-center space-x-2 transition-all"
                  >
                    <RefreshCw className="w-4 h-4" />
                    <span>Chuyển đổi tệp khác</span>
                  </button>
                </div>
              </div>
            )}

            {/* TRẠNG THÁI: GẶP LỖI */}
            {taskStatus === 'failed' && (
              <div className="animate-fade-in text-center py-6 space-y-6">
                <div className="w-16 h-16 rounded-full bg-brand-50 border border-brand-100 flex items-center justify-center text-brand-500 mx-auto shadow-md shadow-brand-100">
                  <AlertCircle className="w-9 h-9" />
                </div>
                <div className="space-y-2">
                  <h3 className="text-2xl font-black text-gray-900">Đã Có Lỗi Xảy Ra</h3>
                  <p className="text-sm text-brand-600 bg-brand-50 px-4 py-2.5 rounded-lg border border-brand-100 max-w-xl mx-auto font-mono text-left text-xs break-all">
                    {errorMsg}
                  </p>
                </div>
                
                <button
                  onClick={handleRemoveFile}
                  className="px-6 py-3 bg-brand-500 hover:bg-brand-600 text-white font-bold text-sm rounded-xl shadow-md shadow-brand-100 flex items-center justify-center space-x-2 mx-auto transition-all hover:scale-[1.01]"
                >
                  <RefreshCw className="w-4 h-4" />
                  <span>Quay lại Thử lại</span>
                </button>
              </div>
            )}

          </div>
        </section>

        {/* FEATURES & EXPLANATION SECTION */}
        <section id="about" className="border-t border-gray-100 bg-gray-50/50 py-20 px-4">
          <div className="max-w-6xl mx-auto space-y-14">
            <div className="text-center max-w-2xl mx-auto space-y-2">
              <h2 className="text-3xl font-black text-gray-900">Tính năng & Quy trình Hoạt động</h2>
              <p className="text-gray-500 text-sm font-semibold">
                Được xây dựng dựa trên sự tối ưu hóa của các mô hình học máy xử lý ngôn ngữ và chuyển đổi XML sâu.
              </p>
            </div>

            <div className="grid md:grid-cols-3 gap-8">
              
              <div className="bg-white border border-gray-150 p-6 rounded-2xl shadow-sm space-y-4 hover:shadow-md transition-shadow">
                <div className="w-12 h-12 rounded-xl bg-brand-50 border border-brand-100 flex items-center justify-center text-brand-500 shadow-sm">
                  <Maximize2 className="w-5.5 h-5.5" />
                </div>
                <h3 className="text-lg font-bold text-gray-900">1. Phân tích bố cục bằng CV</h3>
                <p className="text-sm text-gray-500 leading-relaxed font-medium">
                  Thuật toán OpenCV phân tích trang, tự động phân cụm tách biệt vùng văn bản, cắt ảnh minh họa và khoanh vùng các công thức toán học đứng độc lập.
                </p>
              </div>

              <div className="bg-white border border-gray-150 p-6 rounded-2xl shadow-sm space-y-4 hover:shadow-md transition-shadow">
                <div className="w-12 h-12 rounded-xl bg-brand-50 border border-brand-100 flex items-center justify-center text-brand-500 shadow-sm">
                  <FileCheck className="w-5.5 h-5.5" />
                </div>
                <h3 className="text-lg font-bold text-gray-900">2. Math OCR & Dịch LaTeX</h3>
                <p className="text-sm text-gray-500 leading-relaxed font-medium">
                  Mô hình mạng nơ-ron **LaTeX-OCR** giải mã vùng công thức sang mã LaTeX. Trình biên dịch sẽ chuyển mã LaTeX sang MathML XML rồi dịch sang cấu trúc OMML Word.
                </p>
              </div>

              <div className="bg-white border border-gray-150 p-6 rounded-2xl shadow-sm space-y-4 hover:shadow-md transition-shadow">
                <div className="w-12 h-12 rounded-xl bg-brand-50 border border-brand-100 flex items-center justify-center text-brand-500 shadow-sm">
                  <Download className="w-5.5 h-5.5" />
                </div>
                <h3 className="text-lg font-bold text-gray-900">3. Xuất tài liệu Word Native</h3>
                <p className="text-sm text-gray-500 leading-relaxed font-medium">
                  Trình tạo python-docx đóng gói tài liệu, chèn trực tiếp XML OMML vào file .docx. Cho phép người dùng mở tài liệu trên Word và nhấn đúp để chỉnh sửa công thức bình thường.
                </p>
              </div>

            </div>
          </div>
        </section>

      </main>

      {/* FOOTER SECTION */}
      <footer className="bg-white border-t border-gray-100 py-10 text-center px-4">
        <div className="max-w-7xl mx-auto space-y-3.5">
          <p className="text-xs font-semibold text-gray-400">
            Dự án MathPDF-to-Word Converter được phân phối tự do dưới giấy phép mã nguồn mở MIT.
          </p>
          <p className="text-xs text-gray-400 font-medium">
            © 2026 • Được xây dựng bởi Chuyên gia Kiến trúc Hệ thống & Lập trình Full-stack.
          </p>
        </div>
      </footer>

    </div>
  );
}

export default App;
