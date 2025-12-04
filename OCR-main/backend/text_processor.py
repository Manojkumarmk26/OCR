import re
from typing import Dict, List

class TextProcessor:
    @staticmethod
    def clean_text(text: str) -> str:
        if not text:
            return ""
        lines = text.split('\n')
        cleaned = [re.sub(r'[ \t]+', ' ', line).strip() for line in lines if line.strip()]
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
