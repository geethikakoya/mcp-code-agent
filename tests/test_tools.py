"""Tests for MCP tools."""

import os
import tempfile
from pathlib import Path

import pytest

from src.mcp_server.tools import file_tools, analysis_tools


class TestFileTools:
    """Tests for file operation tools."""
    
    def test_read_file_success(self, tmp_path):
        """Test reading an existing file."""
        test_file = tmp_path / "test.py"
        test_file.write_text("print('hello')\nprint('world')\n")
        
        result = file_tools.read_file(str(test_file))
        
        assert result["success"] is True
        assert "print('hello')" in result["content"]
        assert result["total_lines"] == 2
        assert result["language"] == "python"
    
    def test_read_file_not_found(self):
        """Test reading a non-existent file."""
        result = file_tools.read_file("/nonexistent/file.py")
        
        assert result["success"] is False
        assert "error" in result
    
    def test_read_file_with_line_range(self, tmp_path):
        """Test reading specific lines."""
        test_file = tmp_path / "test.py"
        test_file.write_text("line1\nline2\nline3\nline4\nline5\n")
        
        result = file_tools.read_file(str(test_file), start_line=2, end_line=4)
        
        assert result["success"] is True
        assert "line2" in result["content"]
        assert "line3" in result["content"]
        assert "line1" not in result["content"]
    
    def test_list_directory(self, tmp_path):
        """Test listing directory contents."""
        # Create some files
        (tmp_path / "file1.py").write_text("# python file")
        (tmp_path / "file2.js").write_text("// js file")
        (tmp_path / "subdir").mkdir()
        
        result = file_tools.list_directory(str(tmp_path))
        
        assert result["success"] is True
        assert result["total_files"] == 2
        assert result["total_directories"] == 1
    
    def test_search_code(self, tmp_path):
        """Test searching for patterns in code."""
        test_file = tmp_path / "test.py"
        test_file.write_text("def hello():\n    print('hello')\n\ndef world():\n    pass\n")
        
        result = file_tools.search_code(str(tmp_path), r"def \w+", "*.py")
        
        assert result["success"] is True
        assert result["total_matches"] == 2


class TestAnalysisTools:
    """Tests for code analysis tools."""
    
    def test_count_lines(self, tmp_path):
        """Test line counting."""
        test_file = tmp_path / "test.py"
        test_file.write_text("# Comment\ndef foo():\n    pass\n\n")
        
        result = analysis_tools.count_lines(str(test_file))
        
        assert result["success"] is True
        assert result["total_lines"] == 4
        assert result["blank_lines"] == 1
    
    def test_check_code_style(self, tmp_path):
        """Test style checking."""
        test_file = tmp_path / "test.py"
        # Create a file with style issues
        test_file.write_text("x = 1   \n" + "a" * 150 + "\n# TODO: fix this\n")
        
        result = analysis_tools.check_code_style(str(test_file))
        
        assert result["success"] is True
        assert result["total_issues"] > 0
    
    def test_calculate_complexity_simple(self, tmp_path):
        """Test complexity calculation for simple function."""
        test_file = tmp_path / "test.py"
        test_file.write_text("def simple():\n    return 1\n")
        
        result = analysis_tools.calculate_complexity(str(test_file))
        
        assert result["success"] is True
        assert result["total_complexity"] >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

