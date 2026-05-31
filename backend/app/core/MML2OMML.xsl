<?xml version="1.0" encoding="utf-8"?>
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
            