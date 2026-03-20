#!/usr/bin/env python3
"""
IDC机房巡检报告 Markdown → PDF 转换器
自定义 HTML 模板 + headless Chrome 生成高质量 PDF
支持状态标记：{OK} 绿色 / {WARN} 橙色 / {RISK} 红色
"""

import argparse
import subprocess
import sys
import tempfile
import os
import re
from pathlib import Path

import markdown


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
/* ==========================================
   21st.dev-inspired + status badges
   ========================================== */

@page {{
    size: A4;
    margin: 0;
}}

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    font-family: -apple-system, "PingFang SC", "SF Pro Display", "Helvetica Neue", sans-serif;
    font-size: 10pt;
    line-height: 1.7;
    color: #18181b;
    padding: 45px 55px;
    -webkit-font-smoothing: antialiased;
}}

/* === Title === */
h1 {{
    font-size: 20pt;
    font-weight: 700;
    color: #09090b;
    margin-bottom: 4px;
    letter-spacing: -0.03em;
    line-height: 1.2;
}}

/* === Meta line under title === */
h1 + p {{
    color: #a1a1aa;
    font-size: 9pt;
    margin-bottom: 8px;
    padding-bottom: 14px;
    border-bottom: 1px solid #e4e4e7;
}}

/* === Section headers with color accent === */
h2 {{
    font-size: 12pt;
    font-weight: 600;
    color: #1d4ed8;
    margin-top: 22px;
    margin-bottom: 10px;
    padding: 6px 0 6px 12px;
    border-left: 3px solid #3b82f6;
    border-bottom: none;
    letter-spacing: -0.01em;
    page-break-after: avoid;
    background: linear-gradient(90deg, #eff6ff 0%, transparent 100%);
    border-radius: 0 4px 4px 0;
}}

h3 {{
    font-size: 10pt;
    font-weight: 600;
    color: #1e40af;
    margin-top: 14px;
    margin-bottom: 6px;
}}

/* === Paragraphs === */
p {{
    margin: 5px 0;
    color: #3f3f46;
}}

/* === Tables === */
table {{
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    margin: 10px 0;
    font-size: 9pt;
    border: 1px solid #e4e4e7;
    border-radius: 8px;
    overflow: hidden;
}}

thead th {{
    background: #f8fafc;
    color: #64748b;
    font-weight: 500;
    font-size: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 7px 12px;
    text-align: left;
    border-bottom: 1px solid #e2e8f0;
}}

td {{
    padding: 7px 12px;
    border-bottom: 1px solid #f1f5f9;
    color: #18181b;
    vertical-align: middle;
}}

tbody tr:last-child td {{
    border-bottom: none;
}}

tbody tr:hover {{
    background: #f8fafc;
}}

/* First column: label style */
td:first-child {{
    color: #52525b;
    font-weight: 500;
}}

/* === Status Badges === */
.badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 10px;
    border-radius: 100px;
    font-size: 8pt;
    font-weight: 500;
    letter-spacing: 0.02em;
    white-space: nowrap;
}}

.badge::before {{
    content: "";
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 50%;
}}

.badge-ok {{
    background: #f0fdf4;
    color: #15803d;
    border: 1px solid #bbf7d0;
}}
.badge-ok::before {{
    background: #22c55e;
}}

.badge-warn {{
    background: #fffbeb;
    color: #b45309;
    border: 1px solid #fde68a;
}}
.badge-warn::before {{
    background: #f59e0b;
}}

.badge-risk {{
    background: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
}}
.badge-risk::before {{
    background: #ef4444;
}}

.badge-na {{
    background: #f4f4f5;
    color: #71717a;
    border: 1px solid #e4e4e7;
}}
.badge-na::before {{
    background: #a1a1aa;
}}

/* === Blockquotes → Callout Cards === */
blockquote {{
    border-left: 3px solid #3b82f6;
    border-radius: 0 8px 8px 0;
    background: #f0f7ff;
    margin: 12px 0;
    padding: 12px 16px;
    page-break-inside: avoid;
}}

blockquote p {{
    margin: 2px 0;
    color: #1e3a5f;
    font-size: 9pt;
    line-height: 1.65;
}}

blockquote strong {{
    color: #1d4ed8;
}}

/* === Horizontal Rules === */
hr {{
    border: none;
    border-top: 1px solid #e2e8f0;
    margin: 18px 0;
}}

/* === Bold === */
strong {{
    font-weight: 600;
    color: #18181b;
}}

/* === Lists === */
ul, ol {{
    padding-left: 1.3em;
    color: #3f3f46;
    margin: 5px 0;
}}

li {{
    margin: 2px 0;
    padding-left: 2px;
}}

li::marker {{
    color: #94a3b8;
}}

/* === Conclusion section special styling === */
h2:last-of-type {{
    color: #09090b;
}}

/* === Print helpers === */
h2, h3 {{
    page-break-after: avoid;
}}

table, blockquote {{
    page-break-inside: avoid;
}}
</style>
</head>
<body>
{content}
</body>
</html>"""


def process_badges(html: str) -> str:
    """Replace status markers with styled badge spans."""
    replacements = [
        (r'\{OK\}', '<span class="badge badge-ok">正常</span>'),
        (r'\{OK:([^}]+)\}', r'<span class="badge badge-ok">\1</span>'),
        (r'\{WARN\}', '<span class="badge badge-warn">注意</span>'),
        (r'\{WARN:([^}]+)\}', r'<span class="badge badge-warn">\1</span>'),
        (r'\{RISK\}', '<span class="badge badge-risk">风险</span>'),
        (r'\{RISK:([^}]+)\}', r'<span class="badge badge-risk">\1</span>'),
        (r'\{NA\}', '<span class="badge badge-na">未获取</span>'),
        (r'\{NA:([^}]+)\}', r'<span class="badge badge-na">\1</span>'),
    ]
    for pattern, replacement in replacements:
        html = re.sub(pattern, replacement, html)
    return html


def md_to_pdf(md_path: str, pdf_path: str) -> str:
    """Convert markdown file to PDF via custom HTML + headless Chrome."""
    md_path = Path(md_path)
    pdf_path = Path(pdf_path)

    if not md_path.exists():
        print(f"Error: {md_path} not found", file=sys.stderr)
        sys.exit(1)

    md_text = md_path.read_text(encoding='utf-8')

    # Step 1: markdown → html content
    html_content = markdown.markdown(
        md_text,
        extensions=['tables', 'smarty', 'sane_lists']
    )

    # Step 2: process status badges
    html_content = process_badges(html_content)

    # Step 3: wrap in template
    full_html = HTML_TEMPLATE.format(content=html_content)

    # Step 4: write temp HTML
    with tempfile.NamedTemporaryFile(
        suffix='.html', delete=False, mode='w', encoding='utf-8'
    ) as f:
        f.write(full_html)
        html_path = f.name

    try:
        # Step 5: headless Chrome → PDF
        chrome_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        if not os.path.exists(chrome_path):
            print(f"Chrome not found. HTML saved to: {html_path}")
            subprocess.run(['open', html_path])
            return html_path

        result = subprocess.run(
            [chrome_path,
             '--headless',
             '--disable-gpu',
             '--no-sandbox',
             '--run-all-compositor-stages-before-draw',
             '--print-to-pdf=' + str(pdf_path),
             '--no-pdf-header-footer',
             html_path],
            capture_output=True, text=True
        )
        if result.returncode != 0 and not pdf_path.exists():
            print(f"Chrome PDF error: {result.stderr}", file=sys.stderr)
            sys.exit(1)

        print(f"PDF generated: {pdf_path}")
        return str(pdf_path)

    finally:
        try:
            if pdf_path.exists():
                os.unlink(html_path)
        except OSError:
            pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='IDC巡检报告 MD→PDF')
    parser.add_argument('input', help='Markdown file path')
    parser.add_argument('-o', '--output', help='Output PDF path (default: same name .pdf)')
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = args.output or str(input_path.with_suffix('.pdf'))
    md_to_pdf(args.input, output_path)
