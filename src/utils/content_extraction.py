"""
Content Extraction Utilities

Utilities for extracting text from various file formats (PDF, DOCX, TXT).
"""

import io
from typing import BinaryIO
from pypdf import PdfReader
from docx import Document


def extract_text_from_pdf(file: BinaryIO) -> str:
    """
    Extract text from a PDF file.
    
    Args:
        file: Binary file object
        
    Returns:
        Extracted text content
    """
    try:
        pdf_reader = PdfReader(file)
        text_parts = []
        
        for page_num, page in enumerate(pdf_reader.pages):
            text = page.extract_text()
            if text.strip():
                text_parts.append(f"--- Page {page_num + 1} ---\n{text}")
        
        return "\n\n".join(text_parts)
    except Exception as e:
        raise ValueError(f"Failed to extract text from PDF: {str(e)}")


def extract_text_from_docx(file: BinaryIO) -> str:
    """
    Extract text from a DOCX file.
    
    Args:
        file: Binary file object
        
    Returns:
        Extracted text content
    """
    try:
        doc = Document(file)
        text_parts = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        return "\n\n".join(text_parts)
    except Exception as e:
        raise ValueError(f"Failed to extract text from DOCX: {str(e)}")


def extract_text_from_txt(file: BinaryIO) -> str:
    """
    Extract text from a TXT file.
    
    Args:
        file: Binary file object
        
    Returns:
        Extracted text content
    """
    try:
        content = file.read()
        # Try UTF-8 first, fallback to latin-1
        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            return content.decode('latin-1')
    except Exception as e:
        raise ValueError(f"Failed to extract text from TXT: {str(e)}")


def extract_text_from_file(file: BinaryIO, filename: str) -> str:
    """
    Extract text from a file based on its extension.
    
    Args:
        file: Binary file object
        filename: Name of the file (used to determine type)
        
    Returns:
        Extracted text content
        
    Raises:
        ValueError: If file type is not supported or extraction fails
    """
    filename_lower = filename.lower()
    
    if filename_lower.endswith('.pdf'):
        return extract_text_from_pdf(file)
    elif filename_lower.endswith('.docx'):
        return extract_text_from_docx(file)
    elif filename_lower.endswith('.txt'):
        return extract_text_from_txt(file)
    else:
        raise ValueError(
            f"Unsupported file type: {filename}. "
            "Supported formats: PDF, DOCX, TXT"
        )
