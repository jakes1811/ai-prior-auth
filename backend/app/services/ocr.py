from pathlib import Path

from PIL import Image
import pytesseract


class OCRService:
    def extract(self, path: Path) -> tuple[str, float | None]:
        with Image.open(path) as image:
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            words = [word.strip() for word in data["text"] if word.strip()]
            confidence_values = [float(value) for value in data["conf"] if value not in {"-1", "-1.0"}]
        confidence = sum(confidence_values) / len(confidence_values) if confidence_values else None
        return " ".join(words), confidence
