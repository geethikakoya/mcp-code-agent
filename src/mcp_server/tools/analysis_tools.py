"""Code analysis tools for the MCP server."""

import ast
import re
from pathlib import Path
from typing import Optional

# Try to import radon for complexity analysis
try:
    from radon.complexity import cc_visit
    from radon.metrics import mi_visit
    RADON_AVAILABLE = True
except ImportError:
    RADON_AVAILABLE = False


def calculate_complexity(file_path: str) -> dict:
    """
    Calculate cyclomatic complexity of a Python file.
    
    Args:
        file_path: Path to the Python file
    
    Returns:
        Dictionary containing complexity metrics
    """
    try:
        path = Path(file_path).resolve()
        
        if not path.exists():
            return {"error": f"File not found: {file_path}", "success": False}
        
        if path.suffix != ".py":
            return {"error": "Complexity analysis only supported for Python files", "success": False}
        
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()
        
        if RADON_AVAILABLE:
            # Use radon for detailed analysis
            complexity_results = cc_visit(code)
            
            functions = []
            total_complexity = 0
            
            for item in complexity_results:
                complexity = item.complexity
                total_complexity += complexity
                
                risk = "low"
                if complexity > 10:
                    risk = "high"
                elif complexity > 5:
                    risk = "moderate"
                
                functions.append({
                    "name": item.name,
                    "type": item.letter,  # F=function, M=method, C=class
                    "line": item.lineno,
                    "complexity": complexity,
                    "risk": risk,
                })
            
            # Get maintainability index
            mi_score = mi_visit(code, True)
            
            return {
                "success": True,
                "file": str(path),
                "functions": sorted(functions, key=lambda x: x["complexity"], reverse=True),
                "total_complexity": total_complexity,
                "average_complexity": round(total_complexity / len(functions), 2) if functions else 0,
                "maintainability_index": round(mi_score, 2),
                "high_complexity_count": len([f for f in functions if f["risk"] == "high"]),
            }
        else:
            # Fallback: basic AST-based analysis
            tree = ast.parse(code)
            
            functions = []
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Simple complexity estimate based on control flow statements
                    complexity = 1  # Base complexity
                    for child in ast.walk(node):
                        if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                            complexity += 1
                        elif isinstance(child, ast.BoolOp):
                            complexity += len(child.values) - 1
                    
                    risk = "low"
                    if complexity > 10:
                        risk = "high"
                    elif complexity > 5:
                        risk = "moderate"
                    
                    functions.append({
                        "name": node.name,
                        "line": node.lineno,
                        "complexity": complexity,
                        "risk": risk,
                    })
            
            total = sum(f["complexity"] for f in functions)
            
            return {
                "success": True,
                "file": str(path),
                "functions": sorted(functions, key=lambda x: x["complexity"], reverse=True),
                "total_complexity": total,
                "average_complexity": round(total / len(functions), 2) if functions else 0,
                "note": "Using basic analysis (install 'radon' for detailed metrics)",
            }
    except SyntaxError as e:
        return {"error": f"Syntax error in file: {e}", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}


def count_lines(file_path: str) -> dict:
    """
    Count lines of code in a file.
    
    Args:
        file_path: Path to the file
    
    Returns:
        Dictionary containing line count metrics
    """
    try:
        path = Path(file_path).resolve()
        
        if not path.exists():
            return {"error": f"File not found: {file_path}", "success": False}
        
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        
        total_lines = len(lines)
        blank_lines = sum(1 for line in lines if not line.strip())
        comment_lines = 0
        code_lines = 0
        
        # Language-specific comment detection
        suffix = path.suffix.lower()
        in_multiline_comment = False
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                continue
            
            # Python comments
            if suffix == ".py":
                if stripped.startswith('"""') or stripped.startswith("'''"):
                    in_multiline_comment = not in_multiline_comment
                    comment_lines += 1
                elif in_multiline_comment:
                    comment_lines += 1
                elif stripped.startswith("#"):
                    comment_lines += 1
                else:
                    code_lines += 1
            
            # JavaScript/TypeScript/Java/C++ style comments
            elif suffix in [".js", ".ts", ".tsx", ".jsx", ".java", ".cpp", ".c", ".go"]:
                if stripped.startswith("/*"):
                    in_multiline_comment = True
                    comment_lines += 1
                elif stripped.endswith("*/"):
                    in_multiline_comment = False
                    comment_lines += 1
                elif in_multiline_comment:
                    comment_lines += 1
                elif stripped.startswith("//"):
                    comment_lines += 1
                else:
                    code_lines += 1
            else:
                # Default: count non-blank as code
                code_lines += 1
        
        return {
            "success": True,
            "file": str(path),
            "total_lines": total_lines,
            "code_lines": code_lines,
            "comment_lines": comment_lines,
            "blank_lines": blank_lines,
            "comment_ratio": round(comment_lines / total_lines * 100, 1) if total_lines > 0 else 0,
        }
    except Exception as e:
        return {"error": str(e), "success": False}


def check_code_style(file_path: str) -> dict:
    """
    Check code for common style issues and anti-patterns.
    
    Args:
        file_path: Path to the file
    
    Returns:
        Dictionary containing style issues found
    """
    try:
        path = Path(file_path).resolve()
        
        if not path.exists():
            return {"error": f"File not found: {file_path}", "success": False}
        
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
            lines = content.split("\n")
        
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Long lines
            if len(line) > 120:
                issues.append({
                    "line": line_num,
                    "type": "style",
                    "severity": "warning",
                    "message": f"Line too long ({len(line)} > 120 characters)",
                })
            
            # Trailing whitespace
            if line.rstrip() != line and line.strip():
                issues.append({
                    "line": line_num,
                    "type": "style",
                    "severity": "info",
                    "message": "Trailing whitespace",
                })
            
            # TODO/FIXME comments
            if re.search(r"\b(TODO|FIXME|XXX|HACK)\b", line, re.IGNORECASE):
                issues.append({
                    "line": line_num,
                    "type": "maintainability",
                    "severity": "info",
                    "message": "Contains TODO/FIXME comment",
                })
        
        # Python-specific checks
        if path.suffix == ".py":
            issues.extend(_check_python_style(content, lines))
        
        # JavaScript/TypeScript checks
        elif path.suffix in [".js", ".ts", ".tsx", ".jsx"]:
            issues.extend(_check_js_style(content, lines))
        
        return {
            "success": True,
            "file": str(path),
            "issues": issues[:50],  # Limit results
            "total_issues": len(issues),
            "by_severity": {
                "error": len([i for i in issues if i["severity"] == "error"]),
                "warning": len([i for i in issues if i["severity"] == "warning"]),
                "info": len([i for i in issues if i["severity"] == "info"]),
            },
        }
    except Exception as e:
        return {"error": str(e), "success": False}


def _check_python_style(content: str, lines: list) -> list:
    """Check Python-specific style issues."""
    issues = []
    
    for line_num, line in enumerate(lines, 1):
        # Bare except
        if re.search(r"except\s*:", line):
            issues.append({
                "line": line_num,
                "type": "best-practice",
                "severity": "warning",
                "message": "Bare 'except:' clause - consider catching specific exceptions",
            })
        
        # print statements (might be debug code)
        if re.search(r"\bprint\s*\(", line) and "logging" not in line.lower():
            issues.append({
                "line": line_num,
                "type": "debug",
                "severity": "info",
                "message": "Print statement found - consider using logging",
            })
        
        # Magic numbers
        if re.search(r"[=<>!]=?\s*\d{2,}", line) and not re.search(r"#.*\d", line):
            issues.append({
                "line": line_num,
                "type": "maintainability",
                "severity": "info",
                "message": "Magic number detected - consider extracting to named constant",
            })
    
    return issues


def _check_js_style(content: str, lines: list) -> list:
    """Check JavaScript/TypeScript-specific style issues."""
    issues = []
    
    for line_num, line in enumerate(lines, 1):
        # var usage (prefer let/const)
        if re.search(r"\bvar\s+", line):
            issues.append({
                "line": line_num,
                "type": "best-practice",
                "severity": "warning",
                "message": "Use 'let' or 'const' instead of 'var'",
            })
        
        # console.log (debug code)
        if re.search(r"console\.(log|debug|info|warn|error)\s*\(", line):
            issues.append({
                "line": line_num,
                "type": "debug",
                "severity": "info",
                "message": "Console statement found - remove before production",
            })
        
        # == instead of === 
        if re.search(r"[^=!]==[^=]", line):
            issues.append({
                "line": line_num,
                "type": "best-practice",
                "severity": "warning",
                "message": "Use '===' instead of '==' for strict equality",
            })
    
    return issues

