"""File operation tools for the MCP server."""

import os
import re
from pathlib import Path
from typing import Optional


def read_file(file_path: str, start_line: Optional[int] = None, end_line: Optional[int] = None) -> dict:
    """
    Read the contents of a file.
    
    Args:
        file_path: Path to the file to read
        start_line: Optional starting line number (1-indexed)
        end_line: Optional ending line number (1-indexed)
    
    Returns:
        Dictionary containing file contents and metadata
    """
    try:
        path = Path(file_path).resolve()
        
        if not path.exists():
            return {"error": f"File not found: {file_path}", "success": False}
        
        if not path.is_file():
            return {"error": f"Not a file: {file_path}", "success": False}
        
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        
        # Apply line range if specified
        if start_line is not None or end_line is not None:
            start_idx = (start_line - 1) if start_line else 0
            end_idx = end_line if end_line else total_lines
            start_idx = max(0, start_idx)
            end_idx = min(total_lines, end_idx)
            lines = lines[start_idx:end_idx]
            content = "".join(lines)
        else:
            content = "".join(lines)
        
        return {
            "success": True,
            "file_path": str(path),
            "content": content,
            "total_lines": total_lines,
            "language": _detect_language(path),
        }
    except Exception as e:
        return {"error": str(e), "success": False}


def list_directory(dir_path: str, recursive: bool = False, pattern: Optional[str] = None) -> dict:
    """
    List files and directories in a given path.
    
    Args:
        dir_path: Path to the directory
        recursive: Whether to list recursively
        pattern: Optional glob pattern to filter files (e.g., "*.py")
    
    Returns:
        Dictionary containing list of files and directories
    """
    try:
        path = Path(dir_path).resolve()
        
        if not path.exists():
            return {"error": f"Directory not found: {dir_path}", "success": False}
        
        if not path.is_dir():
            return {"error": f"Not a directory: {dir_path}", "success": False}
        
        files = []
        directories = []
        
        if recursive:
            if pattern:
                items = list(path.rglob(pattern))
            else:
                items = list(path.rglob("*"))
        else:
            if pattern:
                items = list(path.glob(pattern))
            else:
                items = list(path.iterdir())
        
        for item in items:
            # Skip hidden files and common ignore patterns
            if any(part.startswith(".") for part in item.parts):
                continue
            if any(ignore in str(item) for ignore in ["__pycache__", "node_modules", ".git"]):
                continue
            
            rel_path = str(item.relative_to(path))
            if item.is_file():
                files.append({
                    "path": rel_path,
                    "size": item.stat().st_size,
                    "language": _detect_language(item),
                })
            elif item.is_dir():
                directories.append(rel_path)
        
        return {
            "success": True,
            "directory": str(path),
            "files": sorted(files, key=lambda x: x["path"]),
            "directories": sorted(directories),
            "total_files": len(files),
            "total_directories": len(directories),
        }
    except Exception as e:
        return {"error": str(e), "success": False}


def search_code(
    directory: str,
    pattern: str,
    file_pattern: str = "*.py",
    case_sensitive: bool = False,
) -> dict:
    """
    Search for a pattern in code files.
    
    Args:
        directory: Directory to search in
        pattern: Regex pattern to search for
        file_pattern: Glob pattern for files to search (e.g., "*.py")
        case_sensitive: Whether the search is case-sensitive
    
    Returns:
        Dictionary containing search results with file paths and line numbers
    """
    try:
        path = Path(directory).resolve()
        
        if not path.exists():
            return {"error": f"Directory not found: {directory}", "success": False}
        
        flags = 0 if case_sensitive else re.IGNORECASE
        regex = re.compile(pattern, flags)
        
        results = []
        files_searched = 0
        
        for file_path in path.rglob(file_pattern):
            if any(ignore in str(file_path) for ignore in ["__pycache__", "node_modules", ".git"]):
                continue
            
            if not file_path.is_file():
                continue
            
            files_searched += 1
            
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    for line_num, line in enumerate(f, 1):
                        if regex.search(line):
                            results.append({
                                "file": str(file_path.relative_to(path)),
                                "line": line_num,
                                "content": line.strip(),
                            })
            except Exception:
                continue
        
        return {
            "success": True,
            "pattern": pattern,
            "matches": results[:100],  # Limit to 100 results
            "total_matches": len(results),
            "files_searched": files_searched,
            "truncated": len(results) > 100,
        }
    except Exception as e:
        return {"error": str(e), "success": False}


def _detect_language(file_path: Path) -> str:
    """Detect programming language from file extension."""
    extension_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".java": "java",
        ".cpp": "cpp",
        ".c": "c",
        ".h": "c",
        ".hpp": "cpp",
        ".go": "go",
        ".rs": "rust",
        ".rb": "ruby",
        ".php": "php",
        ".swift": "swift",
        ".kt": "kotlin",
        ".scala": "scala",
        ".cs": "csharp",
        ".sql": "sql",
        ".sh": "bash",
        ".bash": "bash",
        ".zsh": "zsh",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".json": "json",
        ".xml": "xml",
        ".html": "html",
        ".css": "css",
        ".md": "markdown",
    }
    return extension_map.get(file_path.suffix.lower(), "unknown")

