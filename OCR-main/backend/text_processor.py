import re
from typing import Dict, List

class TextProcessor:
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean text while preserving structure"""
        if not text:
            return ""
        # Split into lines and clean each line individually
        lines = text.split('\n')
        cleaned = []
        for line in lines:
            # Remove excessive whitespace within line but keep structure
            cleaned_line = re.sub(r'[ \t]+', ' ', line).strip()
            cleaned.append(cleaned_line)
        # Join lines, preserving empty lines for paragraph breaks
        return "\n".join(cleaned)

    @staticmethod
    def generate_summary(text: str, max_length: int = 500) -> str:
        if not text:
            return ""
        sentences = re.split(r'[.!?\n]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        if not sentences:
            return text[:max_length]
        summary = sentences[0]
        for s in sentences[1:]:
            if len(summary) + len(s) < max_length:
                summary += ". " + s
            else:
                break
        return summary[:max_length].rstrip() + "..."

    @staticmethod
    def extract_key_information(text: str) -> Dict[str, str]:
        lines = [l for l in text.split('\n') if l.strip()]
        words = [w for l in lines for w in l.split()]
        return {
            "total_lines": len(lines),
            "word_count": len(words),
            "character_count": len(text),
            "first_100_chars": text[:100],
        }
