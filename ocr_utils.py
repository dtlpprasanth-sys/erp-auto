import pytesseract
from PIL import Image
import io
import PyPDF2
from pdf2image import convert_from_bytes

# For Windows users:
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text_from_attachment(attachment_data, filename):
    try:
        filename = filename.lower()

        if filename.endswith(('.png', '.jpg', '.jpeg', '.tif', '.tiff')):
            image = Image.open(io.BytesIO(attachment_data))
            return pytesseract.image_to_string(image).strip()

        elif filename.endswith('.pdf'):
            try:
                reader = PyPDF2.PdfReader(io.BytesIO(attachment_data))
                text = ''.join([page.extract_text() or '' for page in reader.pages])
                if text.strip():
                    return text.strip()
                raise ValueError("PyPDF2 found no readable text.")
            except:
                images = convert_from_bytes(attachment_data)
                text = ''
                for img in images:
                    text += pytesseract.image_to_string(img) + '\n'
                return text.strip()

        else:
            print(f"⚠️ Unsupported file type: {filename}")
            return None

    except Exception as e:
        print(f"❌ Error extracting from {filename}: {e}")
        return None
