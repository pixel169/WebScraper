#!/usr/bin/env python3
"""
Enhanced CAPTCHA Solver for SCI Website
Handles mathematical captchas (addition, subtraction)
"""

import re
import logging
from PIL import Image
import pytesseract
import cv2
import numpy as np
import easyocr

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MathCaptchaSolver:
    """Solves mathematical captchas like '8 - 3' or '4 + 1'"""
    
    def __init__(self):
        try:
            self.reader = easyocr.Reader(['en'], gpu=False)
            logger.info("EasyOCR initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize EasyOCR: {e}")
            self.reader = None
            
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR accuracy"""
        # Convert PIL Image to OpenCV format
        img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply different thresholding to get black text on white background
        # Use adaptive threshold for better results with varying lighting
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                      cv2.THRESH_BINARY, 11, 2)
        
        # Invert if needed (we want black text on white background)
        if np.mean(thresh) < 127:
            thresh = cv2.bitwise_not(thresh)
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
        
        # Apply morphological operations to connect broken characters
        kernel = np.ones((2,2), np.uint8)
        morph = cv2.morphologyEx(denoised, cv2.MORPH_CLOSE, kernel)
        
        # Resize image for better OCR
        scale_factor = 3  # Increased scale for better detail
        width = int(morph.shape[1] * scale_factor)
        height = int(morph.shape[0] * scale_factor)
        resized = cv2.resize(morph, (width, height), interpolation=cv2.INTER_CUBIC)
        
        # Convert back to PIL Image
        return Image.fromarray(resized)
        
    def extract_math_expression(self, text: str) -> str:
        """Extract and clean math expression from OCR text"""
        # Keep original for debugging
        original = text
        
        # Common OCR mistakes for math operators - expanded list
        replacements = {
            '`': '-',  # Backtick often confused with minus
            '_': '-',
            '—': '-',
            '–': '-',
            '−': '-',
            '~': '-',
            '..': '-',
            '--': '-',
            'x': '*',
            '×': '*',
            '÷': '/',
            'plus': '+',
            'minus': '-',
            'add': '+',
            'subtract': '-',
            '\\': '/',
            '|': '/',
            ':': '/',
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        # Remove spaces for cleaner processing
        text = text.replace(' ', '')
        
        # First, check for patterns with backtick or similar in original
        # Look for patterns like "6 ` 4" or "6_4" in the original text
        # Include patterns where backtick might have spaces around it
        patterns_to_check = [
            r'(\d+)\s*`\s*(\d+)',   # backtick with spaces
            r'(\d+)\s*_\s*(\d+)',   # underscore
            r'(\d+)\s*~\s*(\d+)',   # tilde
            r'(\d+)\s+\s+(\d+)',    # just spaces (likely minus)
        ]
        
        for pattern in patterns_to_check:
            match = re.search(pattern, original)
            if match:
                # Default to subtraction for these ambiguous operators
                return f"{match.group(1)}-{match.group(2)}"
        
        # Special handling for expressions that start with operator (like "-4")
        # This is likely a misread of "6-4" where 6 was missed
        if re.match(r'^[\-+*/]\d+$', text):
            # Look for any preceding digit in original
            preceding_digit = re.search(r'(\d+)\s*[^\d]', original)
            if preceding_digit:
                return f"{preceding_digit.group(1)}{text}"
            
        # Try to find a math expression pattern
        patterns = [
            r'(\d+)\s*([+\-*/])\s*(\d+)',  # Basic math: 8-3, 4+1
            r'(\d+)\s*([+\-*/])\s*(\d+)\s*=',  # With equals: 8-3=
            r'what\s*is\s*(\d+)\s*([+\-*/])\s*(\d+)',  # Question format
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if 'what' in pattern:
                    return f"{match.group(1)}{match.group(2)}{match.group(3)}"
                else:
                    return f"{match.group(1)}{match.group(2)}{match.group(3)}"
                    
        # If no pattern matches, try to extract any math-like expression
        # Look for digit operator digit
        simple_match = re.search(r'(\d+)([+\-*/])(\d+)', text)
        if simple_match:
            return simple_match.group(0)
            
        return text
        
    def solve_math(self, expression: str) -> str:
        """Solve the mathematical expression"""
        try:
            # Clean the expression
            expression = expression.strip()
            
            # Security check - only allow digits and basic operators
            if not re.match(r'^[\d\s+\-*/()]+$', expression):
                logger.warning(f"Invalid expression format: {expression}")
                return None
                
            # Evaluate the expression
            result = eval(expression)
            return str(int(result))
            
        except Exception as e:
            logger.error(f"Failed to solve math expression '{expression}': {e}")
            return None
            
    def solve(self, image: Image.Image) -> str:
        """Main solving method"""
        try:
            # Preprocess image
            processed = self.preprocess_image(image)
            
            # Try multiple OCR methods
            ocr_results = []
            
            # Method 1: EasyOCR
            if self.reader:
                try:
                    result = self.reader.readtext(np.array(processed), detail=0)
                    if result:
                        text = ' '.join(result)
                        logger.info(f"EasyOCR result: {text}")
                        ocr_results.append(text)
                except Exception as e:
                    logger.error(f"EasyOCR failed: {e}")
                    
            # Method 2: Pytesseract with different configs
            try:
                # Config for math expressions
                configs = [
                    '--psm 7 -c tessedit_char_whitelist=0123456789+-*/',
                    '--psm 8 -c tessedit_char_whitelist=0123456789+-*/',
                    '--psm 11',
                    '--psm 13'
                ]
                
                for config in configs:
                    text = pytesseract.image_to_string(processed, config=config).strip()
                    if text:
                        logger.info(f"Tesseract result (config: {config}): {text}")
                        ocr_results.append(text)
            except Exception as e:
                logger.error(f"Pytesseract failed: {e}")
                
            # Also try to combine results if individual ones fail
            # Sometimes EasyOCR gets the numbers and Tesseract gets the operator
            combined_results = []
            
            # Look for patterns across all results
            all_text = ' '.join(ocr_results)
            
            # Extract all numbers found
            numbers = re.findall(r'\d+', all_text)
            
            # If we have exactly 2 numbers, try common operations
            if len(numbers) >= 2:
                # Take the first two numbers found
                num1, num2 = int(numbers[0]), int(numbers[1])
                # Prioritize subtraction and addition (most common in captchas)
                for op in ['-', '+', '*', '/']:
                    combined_results.append(f"{num1}{op}{num2}")
            
            # Also check if any result looks like "6 ` 4" pattern
            for result in ocr_results:
                if '`' in result or '_' in result:
                    # Move this to front of attempts
                    combined_results.insert(0, result)
            
            # Add original results
            all_attempts = ocr_results + combined_results
            
            # Try to solve each interpretation
            for text in all_attempts:
                # Extract math expression
                expression = self.extract_math_expression(text)
                logger.info(f"Extracted expression: {expression}")
                
                # Solve the math
                solution = self.solve_math(expression)
                if solution:
                    # Validate the solution is reasonable (between -100 and 100)
                    try:
                        sol_int = int(solution)
                        if -100 <= sol_int <= 100:
                            logger.info(f"Solved: {expression} = {solution}")
                            return solution
                    except:
                        pass
                    
            # If all methods fail, return None
            logger.error("Could not solve captcha")
            return None
            
        except Exception as e:
            logger.error(f"Error solving captcha: {e}")
            return None
            
    def solve_from_text(self, text: str) -> str:
        """Solve a math expression directly from text (for testing)"""
        expression = self.extract_math_expression(text)
        return self.solve_math(expression)


# For backward compatibility
CaptchaSolver = MathCaptchaSolver


if __name__ == "__main__":
    # Test the solver
    solver = MathCaptchaSolver()
    
    # Test with text
    test_cases = [
        "8 - 3",
        "4 + 1",
        "5-2",
        "3+4",
        "what is 8 - 3?",
        "8_3",  # OCR mistake
        "8—3",  # Different dash
    ]
    
    for test in test_cases:
        result = solver.solve_from_text(test)
        print(f"'{test}' -> {result}")