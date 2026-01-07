"""
MCP-style Server implementation for code review tools.

This module provides a simplified MCP-compatible interface for the tools.
The tools can be used directly by the agent or exposed via MCP protocol.

Note: For full MCP protocol support, Python 3.10+ is required.
This implementation provides the same tool interface without the MCP library.
"""

import json
from typing import Any, Dict, List, Callable

from .tools import file_tools, git_tools, analysis_tools


class ToolDefinition:
    """Definition of a tool that can be called by an AI agent."""
    
    def __init__(
        self,
        name: str,
        description: str,
        input_schema: Dict[str, Any],
        function: Callable,
    ):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.function = function
    
    def to_anthropic_format(self) -> Dict[str, Any]:
        """Convert to Anthropic's tool format."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }
    
    def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given arguments."""
        return self.function(**kwargs)


class MCPToolServer:
    """
    A simplified MCP-compatible tool server.
    
    Provides tools for code review operations that can be used by AI agents.
    """
    
    def __init__(self):
        self.tools: Dict[str, ToolDefinition] = {}
        self._register_tools()
    
    def _register_tools(self):
        """Register all available tools."""
        
        # File Tools
        self._add_tool(
            name="read_file",
            description="Read the contents of a file. Returns file content, line count, and detected language.",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to read",
                    },
                    "start_line": {
                        "type": "integer",
                        "description": "Starting line number (1-indexed, optional)",
                    },
                    "end_line": {
                        "type": "integer",
                        "description": "Ending line number (1-indexed, optional)",
                    },
                },
                "required": ["file_path"],
            },
            function=file_tools.read_file,
        )
        
        self._add_tool(
            name="list_directory",
            description="List files and directories in a path",
            input_schema={
                "type": "object",
                "properties": {
                    "dir_path": {
                        "type": "string",
                        "description": "Path to the directory",
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "Whether to list recursively",
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Glob pattern to filter files (e.g., '*.py')",
                    },
                },
                "required": ["dir_path"],
            },
            function=file_tools.list_directory,
        )
        
        self._add_tool(
            name="search_code",
            description="Search for a pattern in code files using regex",
            input_schema={
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directory to search in",
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Regex pattern to search for",
                    },
                    "file_pattern": {
                        "type": "string",
                        "description": "Glob pattern for files (e.g., '*.py')",
                    },
                },
                "required": ["directory", "pattern"],
            },
            function=file_tools.search_code,
        )
        
        # Git Tools
        self._add_tool(
            name="git_diff",
            description="Get git diff for repository changes",
            input_schema={
                "type": "object",
                "properties": {
                    "repo_path": {
                        "type": "string",
                        "description": "Path to git repository",
                    },
                    "staged": {
                        "type": "boolean",
                        "description": "Show only staged changes",
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Specific file to diff",
                    },
                    "commit": {
                        "type": "string",
                        "description": "Commit to diff against (e.g., 'HEAD~1')",
                    },
                },
            },
            function=git_tools.git_diff,
        )
        
        self._add_tool(
            name="git_log",
            description="Get git commit history",
            input_schema={
                "type": "object",
                "properties": {
                    "repo_path": {
                        "type": "string",
                        "description": "Path to git repository",
                    },
                    "num_commits": {
                        "type": "integer",
                        "description": "Number of commits to retrieve",
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Get history for specific file",
                    },
                },
            },
            function=git_tools.git_log,
        )
        
        self._add_tool(
            name="get_changed_files",
            description="Get list of changed files in repository",
            input_schema={
                "type": "object",
                "properties": {
                    "repo_path": {
                        "type": "string",
                        "description": "Path to git repository",
                    },
                    "include_staged": {
                        "type": "boolean",
                        "description": "Include staged files",
                    },
                    "include_unstaged": {
                        "type": "boolean",
                        "description": "Include unstaged files",
                    },
                },
            },
            function=git_tools.get_changed_files,
        )
        
        # Analysis Tools
        self._add_tool(
            name="calculate_complexity",
            description="Calculate cyclomatic complexity of a Python file. Returns complexity score for each function.",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the Python file",
                    },
                },
                "required": ["file_path"],
            },
            function=analysis_tools.calculate_complexity,
        )
        
        self._add_tool(
            name="count_lines",
            description="Count lines of code, comments, and blanks in a file",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file",
                    },
                },
                "required": ["file_path"],
            },
            function=analysis_tools.count_lines,
        )
        
        self._add_tool(
            name="check_code_style",
            description="Check code for style issues and anti-patterns like long lines, TODO comments, bare excepts",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to check",
                    },
                },
                "required": ["file_path"],
            },
            function=analysis_tools.check_code_style,
        )
    
    def _add_tool(
        self,
        name: str,
        description: str,
        input_schema: Dict[str, Any],
        function: Callable,
    ):
        """Add a tool to the server."""
        self.tools[name] = ToolDefinition(
            name=name,
            description=description,
            input_schema=input_schema,
            function=function,
        )
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """List all available tools in Anthropic format."""
        return [tool.to_anthropic_format() for tool in self.tools.values()]
    
    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """
        Execute a tool and return the result as JSON string.
        
        Args:
            name: Name of the tool to execute
            arguments: Arguments to pass to the tool
            
        Returns:
            JSON string with the result
        """
        if name not in self.tools:
            return json.dumps({"error": f"Unknown tool: {name}", "success": False})
        
        try:
            result = self.tools[name].execute(**arguments)
            return json.dumps(result, indent=2)
        except Exception as e:
            return json.dumps({"error": str(e), "success": False})
    
    def get_tool(self, name: str) -> ToolDefinition:
        """Get a tool by name."""
        return self.tools.get(name)


# Global server instance
_server = None


def get_server() -> MCPToolServer:
    """Get or create the global server instance."""
    global _server
    if _server is None:
        _server = MCPToolServer()
    return _server


def create_server() -> MCPToolServer:
    """Create a new server instance."""
    return MCPToolServer()
