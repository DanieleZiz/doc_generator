import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import os
from pathlib import Path
import io

class WatermarkManager:
    @staticmethod
    def rasterize_and_watermark(pdf_path, output_path, recipient=None, corporate_text="BeeOps - Confidential"):
        """
        Converts PDF to images, applies watermark to each image, 
        and re-assembles into a non-selectable PDF.
        """
        with fitz.open(pdf_path) as doc:
            new_doc = fitz.open()
            
            for page_index in range(len(doc)):
                page = doc[page_index]
                # Increase zoom for higher quality rasterization
                zoom = 3.0 
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                # Apply Watermark using Pillow
                img = WatermarkManager._apply_pillow_watermark(img, recipient, corporate_text)
                
                # Convert back to PDF page
                img_byte_arr = io.BytesIO()
                img.save(img_byte_arr, format='JPEG', quality=90)
                img_bytes = img_byte_arr.getvalue()
                
                new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
                new_page.insert_image(new_page.rect, stream=img_bytes)
            
            new_doc.save(output_path)
            new_doc.close()

    @staticmethod
    def _apply_pillow_watermark(image, recipient, corporate_text):
        """Internal helper to draw watermark on an image."""
        width, height = image.size
        
        # 1. Prepare fonts
        def get_font(size):
            try:
                # Windows standard paths
                paths = [
                    "C:\\Windows\\Fonts\\arialbd.ttf", # Bold
                    "C:\\Windows\\Fonts\\arial.ttf",
                    "C:\\Windows\\Fonts\\segoeui.ttf"
                ]
                for p in paths:
                    if os.path.exists(p):
                        return ImageFont.truetype(p, size)
                print(f"DEBUG: Font not found in standard paths, using default.")
                return ImageFont.load_default()
            except Exception as e:
                print(f"DEBUG: Font loading error: {e}")
                return ImageFont.load_default()

        # Create overlay
        overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Corporate Watermark (Bottom Left) - Very visible
        corp_font = get_font(int(80 * (width/2400)))
        draw.text((100, height - 200), corporate_text, fill=(80, 80, 80, 180), font=corp_font)
        
        # Recipient Watermark (Diagonal) - RED and BOLD
        if recipient:
            recipient_text = f"ESCLUSIVO PER: {recipient.upper()}"
            recip_font = get_font(int(120 * (width/2400)))
            
            # Create a larger temporary surface for the text to avoid rotation cropping
            txt_w, txt_h = draw.textbbox((0, 0), recipient_text, font=recip_font)[2:4]
            txt_img = Image.new('RGBA', (txt_w + 100, txt_h + 100), (0, 0, 0, 0))
            txt_draw = ImageDraw.Draw(txt_img)
            # Bright Red with 120/255 opacity
            txt_draw.text((50, 50), recipient_text, fill=(200, 0, 0, 120), font=recip_font)
            
            # Rotate the text image
            rotated_txt = txt_img.rotate(45, expand=True, resample=Image.BICUBIC)
            
            # Paste the rotated text in the center
            rw, rh = rotated_txt.size
            overlay.paste(rotated_txt, (int((width - rw)/2), int((height - rh)/2)), rotated_txt)
            
        # Composite
        combined = Image.alpha_composite(image.convert("RGBA"), overlay)
        return combined.convert("RGB")

    @staticmethod
    def get_watermark_latex(recipient=None, corporate_text="BeeOps - Confidential"):
        """Generates LaTeX code for background watermarks (Safe Mode)."""
        latex_lines = [
            r"\usepackage{draftwatermark}",
            r"\SetWatermarkText{%s}" % corporate_text,
            r"\SetWatermarkScale{0.4}",
            r"\SetWatermarkColor[gray]{0.95}",
        ]
        return "\n".join(latex_lines)

    @staticmethod
    def get_safe_metadata_latex(author="BeeOps AI", title="Corporate Document"):
        """Generates LaTeX code for PDF metadata."""
        return r"""
\usepackage{hyperref}
\hypersetup{
    pdfauthor={%s},
    pdftitle={%s},
    pdfsubject={BeeOps Corporate Documentation},
    pdfkeywords={BeeOps, AgriTech, Defense},
    hidelinks
}
""" % (author, title)
