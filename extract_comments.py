#!/usr/bin/env python3
"""
PDF Comments to Markdown Extractor

Extracts comments and annotations from PDF files and exports them to
a well-formatted Markdown file with threading and highlighted text.
"""

import sys
import argparse
import logging
import re
import traceback
from collections import deque
from pathlib import Path
from typing import List, Dict, Optional, Any

# Configure logging
logger = logging.getLogger(__name__)

try:
    import PyPDF2
    import pdfplumber
except ImportError:
    print("Error: Required packages not installed.")
    print("Install with: pip install PyPDF2 pdfplumber")
    sys.exit(1)


class CommentExtractor:
    """Extracts and organizes PDF comments with threading support."""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.comments = []
        self.threads = []
        
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    def extract_annotations(self) -> None:
        """Extract all annotations from the PDF.

        Raises:
            ValueError: If the PDF file is invalid or corrupted.
        """
        try:
            with open(self.pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                obj_to_idx: Dict[str, int] = {}

                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]

                    if '/Annots' not in page:
                        continue

                    annots = page['/Annots']
                    if hasattr(annots, 'get_object'):
                        annots = annots.get_object()

                    for annot in annots:
                        annot_ref = annot if hasattr(annot, 'indirect_reference') else None
                        annot_obj = annot.get_object() if hasattr(annot, 'get_object') else annot

                        content = annot_obj.get('/Contents', '')
                        if not content:
                            continue

                        idx = len(self.comments)
                        if annot_ref:
                            obj_to_idx[str(annot_ref)] = idx

                        self.comments.append({
                            'idx': idx,
                            'page': page_num + 1,
                            'type': str(annot_obj.get('/Subtype', '')).replace('/', '') or 'Unknown',
                            'content': content,
                            'in_reply_to_obj': str(annot_obj.get('/IRT')) if annot_obj.get('/IRT') else None,
                            'in_reply_to_idx': None,
                            'rect': annot_obj.get('/Rect'),
                            'highlighted_text': None
                        })

                # Resolve reply-to references
                for comment in self.comments:
                    if comment['in_reply_to_obj']:
                        comment['in_reply_to_idx'] = obj_to_idx.get(comment['in_reply_to_obj'])

        except PyPDF2.errors.PdfReadError as e:
            raise ValueError(f"Invalid or corrupted PDF file: {self.pdf_path}") from e
    
    def extract_highlighted_text(self) -> None:
        """Extract the text that was highlighted for each annotation."""
        with pdfplumber.open(self.pdf_path) as pdf:
            for comment in self.comments:
                if comment['type'] != 'Highlight' or not comment['rect']:
                    continue
                
                try:
                    page = pdf.pages[comment['page'] - 1]
                    rect = comment['rect']
                    
                    if not rect or len(rect) < 4:
                        continue
                    
                    # Convert PDF coordinates to pdfplumber coordinates
                    page_height = page.height
                    x0, y0, x1, y1 = float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3])
                    top, bottom = page_height - y1, page_height - y0
                    
                    # Extract characters in bounding box
                    margin = 5
                    bbox = (
                        max(0, x0 - margin),
                        max(0, top - margin),
                        min(page.width, x1 + margin),
                        min(page.height, bottom + margin)
                    )
                    
                    chars = page.within_bbox(bbox).chars
                    
                    if not chars:
                        continue
                    
                    # Sort characters by position
                    chars.sort(key=lambda c: (c['top'], c['x0']))
                    
                    # Build text with proper spacing
                    text_parts = []
                    prev_char = None
                    
                    for char in chars:
                        if prev_char:
                            vertical_gap = abs(char['top'] - prev_char['top']) > 2
                            horizontal_gap = char['x0'] - prev_char['x1'] > 1
                            
                            if vertical_gap or horizontal_gap:
                                text_parts.append(' ')
                        
                        text_parts.append(char['text'])
                        prev_char = char
                    
                    text = ''.join(text_parts)
                    # Clean up spaces and fix hyphenated words
                    text = re.sub(r'\s+', ' ', text).strip()
                    text = re.sub(r'(\w+)-\s+(\w+)', r'\1\2', text)
                    
                    comment['highlighted_text'] = text
                    
                except (KeyError, IndexError, ValueError, TypeError) as e:
                    # Log but continue processing other annotations
                    logger.debug(
                        f"Could not extract highlighted text for comment on page "
                        f"{comment['page']}: {type(e).__name__}: {e}"
                    )

    def build_threads(self) -> None:
        """Organize comments into conversation threads."""
        used = set()
        
        for comment in self.comments:
            if comment['idx'] in used or comment['in_reply_to_idx'] is not None:
                continue
            
            # Build thread using BFS
            thread: List[Dict[str, Any]] = []
            queue = deque([comment])

            while queue:
                current = queue.popleft()
                if current['idx'] not in used:
                    thread.append(current)
                    used.add(current['idx'])
                    
                    # Find direct replies
                    replies = [
                        c for c in self.comments
                        if c['in_reply_to_idx'] == current['idx'] and c['idx'] not in used
                    ]
                    queue.extend(replies)
            
            self.threads.append(thread)
        
        # Sort threads by page number
        self.threads.sort(key=lambda t: t[0]['page'])
    
    def generate_markdown(self, output_path: Optional[str] = None) -> str:
        """Generate a formatted Markdown document."""
        if not output_path:
            output_path = self.pdf_path.with_suffix('.comments.md')
        
        md = []
        
        # Header
        md.append(f"# PDF Comments - {self.pdf_path.name}\n\n")
        md.append(f"**Total comments:** {len(self.comments)}  \n")
        
        conversations = [t for t in self.threads if len(t) > 1]
        standalone = [t for t in self.threads if len(t) == 1]
        
        md.append(f"**Conversation threads:** {len(conversations)}  \n")
        md.append(f"**Standalone comments:** {len(standalone)}  \n")
        md.append("\n---\n\n")
        
        # Table of Contents
        md.append("## Table of Contents\n\n")
        
        if conversations:
            md.append("### Multi-Comment Threads\n\n")
            for i, thread in enumerate(conversations, 1):
                first = thread[0]
                preview = first['content'][:60].replace('\n', ' ')
                md.append(
                    f"{i}. [Thread {i}](#thread-{i}) - Page {first['page']}: "
                    f"\"{preview}...\" ({len(thread)} comments)\n"
                )
        
        if standalone:
            md.append("\n### Standalone Comments\n\n")
            start_num = len(conversations) + 1
            for i, thread in enumerate(standalone, start_num):
                comment = thread[0]
                preview = comment['content'][:60].replace('\n', ' ')
                md.append(
                    f"{i}. [Comment {i}](#thread-{i}) - Page {comment['page']}: "
                    f"\"{preview}...\"\n"
                )
        
        md.append("\n---\n\n")
        
        # All threads
        for thread_num, thread in enumerate(self.threads, 1):
            is_conversation = len(thread) > 1
            
            md.append(f"## Thread {thread_num}\n\n")
            
            if is_conversation:
                md.append(f"**{len(thread)} comments in conversation**\n\n")
            else:
                md.append("**Standalone comment**\n\n")
            
            for depth, comment in enumerate(thread):
                indent = "  " * depth if is_conversation else ""
                
                # Header
                header = "↳ Reply" if depth > 0 else "Comment"
                md.append(
                    f"{indent}### {header} (Page {comment['page']}, {comment['type']})\n\n"
                )
                
                # Highlighted text
                if comment['highlighted_text']:
                    md.append(f"{indent}**Highlighted text:**\n\n")
                    md.append(f"{indent}> {comment['highlighted_text']}\n\n")
                
                # Comment content
                md.append(f"{indent}**Comment:**\n\n")
                paragraphs = comment['content'].split('\n\n')
                for para in paragraphs:
                    if para.strip():
                        md.append(f"{indent}{para.strip()}\n\n")
            
            md.append("---\n\n")
        
        # Write to file
        output_path = Path(output_path)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(''.join(md))
        
        return str(output_path)
    
    def run(self, output_path: Optional[str] = None) -> str:
        """Run the full extraction pipeline."""
        print(f"Extracting comments from: {self.pdf_path.name}")
        
        self.extract_annotations()
        print(f"  Found {len(self.comments)} comments")
        
        self.extract_highlighted_text()
        highlighted_count = sum(1 for c in self.comments if c['highlighted_text'])
        print(f"  Extracted highlighted text from {highlighted_count} annotations")
        
        self.build_threads()
        conversations = sum(1 for t in self.threads if len(t) > 1)
        print(f"  Organized into {len(self.threads)} threads ({conversations} conversations)")
        
        output = self.generate_markdown(output_path)
        print(f"  Saved to: {output}")
        
        return output


def main():
    parser = argparse.ArgumentParser(
        description="Extract PDF comments and annotations to Markdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s paper.pdf
  %(prog)s paper.pdf -o comments.md
  %(prog)s paper.pdf --output-dir ./output/
        """
    )
    
    parser.add_argument(
        'pdf_path',
        help='Path to the PDF file'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output markdown file path (default: PDF_NAME.comments.md)'
    )
    
    parser.add_argument(
        '--output-dir',
        help='Output directory for the markdown file'
    )
    
    args = parser.parse_args()
    
    try:
        extractor = CommentExtractor(args.pdf_path)
        
        # Determine output path
        output_path = args.output
        if args.output_dir:
            output_dir = Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if not output_path:
                output_path = output_dir / f"{Path(args.pdf_path).stem}.comments.md"
            else:
                output_path = output_dir / Path(output_path).name
        
        extractor.run(output_path)
        print("\n✓ Success!")
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        # Includes invalid/corrupted PDF errors
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except PyPDF2.errors.PdfReadError as e:
        print(f"Error: Invalid or corrupted PDF: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
