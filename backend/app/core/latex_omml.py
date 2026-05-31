import re
import urllib.request
import os
import logging
from pathlib import Path
from lxml import etree
import latex2mathml.commands

logger = logging.getLogger("LatexOMML")

# File XSLT cục bộ để chuyển đổi MathML sang OMML
XSLT_FILE = Path(__file__).resolve().parent / "MML2OMML.xsl"

# URL để tải XSLT chuẩn nếu không có sẵn cục bộ
MML2OMML_URL = "https://raw.githubusercontent.com/unicode-org/cldr/master/common/transforms/MathML-Presentation-to-OfficeOpenXMLMath.xsl" 
# Hoặc link fallback ổn định khác
FALLBACK_URL = "https://gist.githubusercontent.com/pissang/11267601/raw/0dc2644265cf4595e8dfb9d4e5f6e3c099dc844f/MML2OMML.xsl"

def get_xslt_transformer():
    """
    Tải stylesheet MML2OMML.xsl (nếu chưa có) và khởi tạo bộ chuyển đổi XSLT.
    """
    if not XSLT_FILE.exists():
        try:
            # Tải XSLT từ internet để tích hợp
            logger.info("Downloading MML2OMML.xsl from internet...")
            urllib.request.urlretrieve(FALLBACK_URL, str(XSLT_FILE))
            logger.info("Successfully downloaded MML2OMML.xsl.")
        except Exception as e:
            logger.warning(f"Could not download XSLT: {e}. Creating fallback stylesheet.")
            # Tạo stylesheet tối giản dự phòng để xử lý các phép toán cơ bản
            fallback_xslt = """<?xml version="1.0" encoding="utf-8"?>
            <xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
                            xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
                            xmlns:mml="http://www.w3.org/1998/Math/MathML">
              <xsl:output method="xml" indent="yes" omit-xml-declaration="yes"/>
              
              <!-- Khớp gốc math -->
              <xsl:template match="mml:math">
                <m:oMathPara>
                  <m:oMath>
                    <xsl:apply-templates/>
                  </m:oMath>
                </m:oMathPara>
              </xsl:template>

              <!-- Khớp mrow -->
              <xsl:template match="mml:mrow">
                <xsl:apply-templates/>
              </xsl:template>

              <!-- Khớp các toán tử và biến chữ số -->
              <xsl:template match="mml:mi">
                <m:r>
                  <m:t><xsl:value-of select="."/></m:t>
                </m:r>
              </xsl:template>
              
              <xsl:template match="mml:mn">
                <m:r>
                  <m:t><xsl:value-of select="."/></m:t>
                </m:r>
              </xsl:template>
              
              <xsl:template match="mml:mo">
                <m:r>
                  <m:rPr>
                    <m:sty m:val="p"/>
                  </m:rPr>
                  <m:t><xsl:value-of select="."/></m:t>
                </m:r>
              </xsl:template>

              <!-- Khớp phân số mfrac -->
              <xsl:template match="mml:mfrac">
                <m:f>
                  <m:num>
                    <xsl:apply-templates select="*[1]"/>
                  </m:num>
                  <m:den>
                    <xsl:apply-templates select="*[2]"/>
                  </m:den>
                </m:f>
              </xsl:template>

              <!-- Khớp số mũ msup -->
              <xsl:template match="mml:msup">
                <m:sSup>
                  <m:e>
                    <xsl:apply-templates select="*[1]"/>
                  </m:e>
                  <m:sup>
                    <xsl:apply-templates select="*[2]"/>
                  </m:sup>
                </m:sSup>
              </xsl:template>

              <!-- Khớp chỉ số dưới msub -->
              <xsl:template match="mml:msub">
                <m:sSub>
                  <m:e>
                    <xsl:apply-templates select="*[1]"/>
                  </m:e>
                  <m:sub>
                    <xsl:apply-templates select="*[2]"/>
                  </m:sub>
                </m:sSub>
              </xsl:template>

              <!-- Khớp căn msqrt -->
              <xsl:template match="mml:msqrt">
                <m:rad>
                  <m:radPr>
                    <m:degHide m:val="1"/>
                  </m:radPr>
                  <m:deg/>
                  <m:e>
                    <xsl:apply-templates/>
                  </m:e>
                </m:rad>
              </xsl:template>
              
              <xsl:template match="*">
                <xsl:apply-templates/>
              </xsl:template>
            </xsl:stylesheet>
            """
            with open(XSLT_FILE, "w", encoding="utf-8") as f:
                f.write(fallback_xslt)

    try:
        # Load tệp XSLT và xây dựng đối tượng Transformer
        xslt_doc = etree.parse(str(XSLT_FILE))
        return etree.XSLT(xslt_doc)
    except Exception as e:
        logger.error(f"Error initializing XSLT Transformer: {e}")
        return None

# Khởi tạo transformer (lần đầu import)
transformer = get_xslt_transformer()

def clean_latex(latex_str: str) -> str:
    """
    Làm sạch chuỗi LaTeX đầu vào trước khi dịch.
    """
    # Xóa các ký hiệu bao quanh như $, $$ nếu có
    latex_str = latex_str.strip()
    if latex_str.startswith("$$") and latex_str.endswith("$$"):
        latex_str = latex_str[2:-2]
    elif latex_str.startswith("$") and latex_str.endswith("$"):
        latex_str = latex_str[1:-1]
    elif latex_str.startswith("\\[") and latex_str.endswith("\\]"):
        latex_str = latex_str[2:-2]
    elif latex_str.startswith("\\(") and latex_str.endswith("\\)"):
        latex_str = latex_str[2:-2]
        
    return latex_str.strip()

def latex_to_omml(latex_str: str) -> str:
    """
    Chuyển đổi công thức LaTeX sang OMML XML.
    Đầu ra là chuỗi XML chứa thẻ <m:oMath> hoặc <m:oMathPara>
    """
    cleaned = clean_latex(latex_str)
    if not cleaned:
        return ""
        
    try:
        # 1. Chuyển LaTeX sang MathML
        mathml_str = latex2mathml.commands.convert(cleaned)
        
        # Thêm xmlns:mml vào MathML nếu chưa có để XPath hoạt động chính xác
        if 'xmlns="http://www.w3.org/1998/Math/MathML"' not in mathml_str:
            mathml_str = mathml_str.replace('<math', '<math xmlns="http://www.w3.org/1998/Math/MathML"')
            
        # 2. Parse MathML thành XML Element
        mathml_tree = etree.fromstring(mathml_str.encode('utf-8'))
        
        # 3. Sử dụng XSLT dịch sang OMML XML
        if transformer is not None:
            omml_tree = transformer(mathml_tree)
            omml_str = etree.tostring(omml_tree, encoding='utf-8', pretty_print=False).decode('utf-8')
            
            # Xóa các namespace thừa hoặc xử lý format
            omml_str = re.sub(r'\s*xmlns:[^=]+="[^"]+"', '', omml_str)
            omml_str = omml_str.replace('<?xml version="1.0"?>', '')
            return omml_str.strip()
        else:
            raise Exception("XSLT Transformer không khả dụng.")
            
    except Exception as e:
        logger.error(f"Error converting LaTeX to OMML: {e}")
        # Phương án dự phòng tối giản: Trả về một khối văn bản thường để tránh crash
        return f'<m:r xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:t>{cleaned}</m:t></m:r>'
