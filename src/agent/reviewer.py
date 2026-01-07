"""Code Review Agent using Claude and MCP-style tools."""

import json
import os
from dataclasses import dataclass
from typing import Optional, Generator, List, Dict, Any

from anthropic import Anthropic

from ..mcp_server.server import get_server
from .prompts import SYSTEM_PROMPT, CODE_REVIEW_PROMPT, DIFF_REVIEW_PROMPT, EXPLAIN_PROMPT


@dataclass
class ReviewResult:
    """Result of a code review."""
    file_path: str
    review: str
    metrics: Dict[str, Any]
    issues_count: int
    success: bool
    error: Optional[str] = None


class CodeReviewAgent:
    """AI-powered code review agent using Claude."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
    ):
        """
        Initialize the code review agent.
        
        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Claude model to use
            max_tokens: Maximum tokens for response
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.client = Anthropic(api_key=self.api_key)
        self.model = model
        self.max_tokens = max_tokens
        
        # Get tools from MCP server
        self.server = get_server()
        self.tools = self.server.list_tools()
    
    def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute a tool and return the result as JSON string."""
        return self.server.call_tool(tool_name, tool_input)
    
    def review_file(self, file_path: str) -> ReviewResult:
        """
        Review a single file.
        
        Args:
            file_path: Path to the file to review
            
        Returns:
            ReviewResult with the review content and metrics
        """
        from ..mcp_server.tools import analysis_tools
        
        prompt = CODE_REVIEW_PROMPT.format(file_path=file_path)
        
        try:
            review_text = self._run_agent_loop(prompt)
            
            # Get metrics for the result
            metrics = analysis_tools.count_lines(file_path)
            style_issues = analysis_tools.check_code_style(file_path)
            
            return ReviewResult(
                file_path=file_path,
                review=review_text,
                metrics=metrics,
                issues_count=style_issues.get("total_issues", 0) if style_issues.get("success") else 0,
                success=True,
            )
        except Exception as e:
            return ReviewResult(
                file_path=file_path,
                review="",
                metrics={},
                issues_count=0,
                success=False,
                error=str(e),
            )
    
    def review_diff(self, repo_path: str = ".") -> ReviewResult:
        """
        Review git changes in a repository.
        
        Args:
            repo_path: Path to the git repository
            
        Returns:
            ReviewResult with the review content
        """
        from ..mcp_server.tools import git_tools
        
        try:
            review_text = self._run_agent_loop(DIFF_REVIEW_PROMPT)
            
            changed = git_tools.get_changed_files(repo_path)
            
            return ReviewResult(
                file_path=repo_path,
                review=review_text,
                metrics={"changed_files": changed.get("total_changed", 0)},
                issues_count=0,
                success=True,
            )
        except Exception as e:
            return ReviewResult(
                file_path=repo_path,
                review="",
                metrics={},
                issues_count=0,
                success=False,
                error=str(e),
            )
    
    def explain_file(self, file_path: str) -> str:
        """
        Explain what a file does.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Explanation of the code
        """
        prompt = EXPLAIN_PROMPT.format(file_path=file_path)
        return self._run_agent_loop(prompt)
    
    def _run_agent_loop(self, user_prompt: str) -> str:
        """
        Run the agent loop with tool use.
        
        This is the core agent loop:
        1. Send message to Claude with available tools
        2. If Claude wants to use a tool, execute it
        3. Send tool result back to Claude
        4. Repeat until Claude gives final answer
        
        Args:
            user_prompt: The user's prompt/request
            
        Returns:
            Final response text from the agent
        """
        messages = [{"role": "user", "content": user_prompt}]
        
        while True:
            # Call Claude with tools
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT,
                tools=self.tools,
                messages=messages,
            )
            
            # Check if we're done (no more tool use)
            if response.stop_reason == "end_turn":
                # Extract text from response
                text_parts = []
                for block in response.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)
                return "\n".join(text_parts)
            
            # Handle tool use
            if response.stop_reason == "tool_use":
                # Add assistant's response to messages
                messages.append({"role": "assistant", "content": response.content})
                
                # Process each tool use
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        # Execute the tool
                        result = self._execute_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })
                
                # Add tool results as user message
                messages.append({"role": "user", "content": tool_results})
            else:
                # Unexpected stop reason
                break
        
        return "Review could not be completed."
    
    def review_file_streaming(self, file_path: str) -> Generator[str, None, None]:
        """
        Review a file with streaming output.
        
        Args:
            file_path: Path to the file to review
            
        Yields:
            Chunks of the review as they're generated
        """
        prompt = CODE_REVIEW_PROMPT.format(file_path=file_path)
        messages = [{"role": "user", "content": prompt}]
        
        while True:
            with self.client.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT,
                tools=self.tools,
                messages=messages,
            ) as stream:
                response = stream.get_final_message()
                
                # Check if we're done
                if response.stop_reason == "end_turn":
                    for block in response.content:
                        if hasattr(block, "text"):
                            yield block.text
                    return
                
                # Handle tool use
                if response.stop_reason == "tool_use":
                    messages.append({"role": "assistant", "content": response.content})
                    
                    tool_results = []
                    for block in response.content:
                        if block.type == "tool_use":
                            yield f"\n🔧 Using tool: {block.name}...\n"
                            result = self._execute_tool(block.name, block.input)
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            })
                    
                    messages.append({"role": "user", "content": tool_results})
                else:
                    return
