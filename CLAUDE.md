# CLAUDE.md - AI Assistant Guide

This document provides guidance for AI assistants (like Claude) working with this codebase.

## Project Overview

**Purpose**: Extract PDF comments/annotations and export to threaded Markdown format

**Key capabilities**:
- Extracts all comment types from PDFs (highlights, text annotations, sticky notes)
- Detects conversation threads (replies to comments)
- Extracts and displays highlighted text with proper spacing
- Generates well-formatted Markdown with table of contents

## Architecture

### Main Components

1. **CommentExtractor class** (`extract_comments.py`)
   - `extract_annotations()`: Gets all PDF annotations using PyPDF2
   - `extract_highlighted_text()`: Uses pdfplumber for character-level text extraction
   - `build_threads()`: Organizes comments into conversation threads
   - `generate_markdown()`: Creates formatted Markdown output

### Key Design Decisions

**Why character-level extraction?**
- PDF text extraction often loses spaces between words
- pdfplumber's `.chars` gives precise character positioning
- We rebuild text with proper spacing based on character positions

**Why PyPDF2 + pdfplumber?**
- PyPDF2: Best for annotation metadata (coordinates, reply-to references)
- pdfplumber: Best for accurate text extraction
- Neither is perfect alone; they complement each other

**Threading algorithm:**
- Uses `/IRT` (In-Reply-To) PDF annotation field
- Maps object references to comment indices
- BFS to build complete conversation threads
- Some PDFs lack threading metadata → all comments appear standalone

## Common Tasks

### Adding a new comment type

1. Check if PyPDF2 exposes it via `/Subtype`
2. Add handling in `extract_annotations()`
3. If it needs special text extraction, add to `extract_highlighted_text()`

### Improving text extraction

The character-level extraction in `extract_highlighted_text()` handles spacing by:
```python
# Check for gaps between characters
vertical_gap = abs(char['top'] - prev_char['top']) > 2
horizontal_gap = char['x0'] - prev_char['x1'] > 1
```

Adjust thresholds if spacing is too tight/loose.

### Debugging threading issues

Enable debug output:
```python
# In build_threads(), add:
print(f"Comment {comment['idx']}: replies to {comment['in_reply_to_idx']}")
```

Check if PDF includes `/IRT` references:
```python
# In extract_annotations():
print(f"IRT: {annot_obj.get('/IRT')}")
```

## Testing

### Quick test
```bash
python extract_comments.py test.pdf
```

### Check output quality
1. Compare comment count: PDF viewer vs extracted
2. Verify threading: Check reply indentation in output
3. Inspect highlighted text: Should match PDF highlights

### Edge cases to test
- PDFs with no comments
- PDFs with only standalone comments (no threads)
- PDFs with complex layouts (multi-column, tables)
- PDFs with rotated or angled text
- Large PDFs (100+ pages, 500+ comments)

## Common Issues

### Issue: "No comments found"
**Cause**: PDF annotations stored in unsupported format
**Debug**: Check if PDF has `/Annots` in page objects
**Solution**: Try different PDF viewer/editor that uses standard annotations

### Issue: Highlighted text is concatenated without spaces
**Cause**: pdfplumber's text extraction lost word boundaries
**Fix**: The character-level approach should handle this
**Debug**: Check `horizontal_gap` threshold in `extract_highlighted_text()`

### Issue: Threading not detected
**Cause**: PDF lacks `/IRT` metadata
**Debug**: Check `in_reply_to_obj` values during extraction
**Solution**: Not fixable in code; PDF metadata is missing

### Issue: Some highlights missing text
**Cause**: Invalid or missing `/Rect` coordinates
**Solution**: Gracefully skip with try-except; comment content still extracted

## Performance Considerations

- **Small PDFs (<50 pages)**: Near-instant
- **Large PDFs (100-500 pages)**: 5-30 seconds
- **Very large PDFs (1000+ pages)**: May take minutes

Bottleneck is character-level extraction for highlights. Could optimize:
```python
# Only extract text for highlights with comments
if comment['type'] == 'Highlight' and comment['content']:
    # extract...
```

## Extension Ideas

### Add filtering options
```python
parser.add_argument('--page-range', help='Only extract from specific pages')
parser.add_argument('--author', help='Only extract comments by specific author')
parser.add_argument('--type', choices=['highlight', 'text', 'all'])
```

### Export to other formats
```python
def generate_json(self) -> str:
    """Export as JSON for programmatic use"""
    
def generate_html(self) -> str:
    """Export as HTML with styling"""
```

### Batch processing
```python
def batch_process(pdf_dir: Path, output_dir: Path):
    """Process all PDFs in a directory"""
```

## Dependencies

```
PyPDF2>=3.0.0      # PDF parsing and annotation extraction
pdfplumber>=0.11.0 # Character-level text extraction
```

Both are pure Python (no compiled dependencies), making deployment easy.

## Code Style

- Type hints on public methods
- Docstrings for classes and non-obvious functions
- Fail gracefully: try-except around text extraction
- Print progress for user feedback

## Questions?

For AI assistants helping users:
1. Check if the issue is in PDF metadata (not fixable) vs extraction logic (fixable)
2. Suggest `--output-dir` for organizing multiple PDF extractions
3. Remind users that some PDFs lack threading metadata
4. Point to character-level extraction code for spacing issues
