"""CLI interface for the MCP Code Review Agent."""

import os
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = typer.Typer(
    name="mcp-review",
    help="🔍 AI-powered code review agent using Claude and MCP",
    add_completion=False,
)
console = Console()


def check_api_key():
    """Check if Anthropic API key is set."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        console.print(
            Panel(
                "[red]Error: ANTHROPIC_API_KEY not set![/red]\n\n"
                "Please set your Anthropic API key:\n"
                "  [cyan]export ANTHROPIC_API_KEY=your_key_here[/cyan]\n\n"
                "Get your API key at: https://console.anthropic.com/",
                title="⚠️ API Key Required",
            )
        )
        raise typer.Exit(1)


@app.command()
def review(
    file_path: str = typer.Argument(..., help="Path to the file to review"),
    streaming: bool = typer.Option(False, "--stream", "-s", help="Stream output"),
):
    """
    Review a code file for issues and improvements.
    
    Example:
        mcp-review review src/main.py
        mcp-review review --stream src/main.py
    """
    check_api_key()
    
    # Import here to avoid import errors if dependencies missing
    from ..agent.reviewer import CodeReviewAgent
    
    path = Path(file_path)
    if not path.exists():
        console.print(f"[red]Error: File not found: {file_path}[/red]")
        raise typer.Exit(1)
    
    console.print(Panel(f"🔍 Reviewing: [cyan]{file_path}[/cyan]", title="MCP Code Review Agent"))
    
    try:
        agent = CodeReviewAgent()
        
        if streaming:
            console.print("\n[dim]Analyzing code...[/dim]\n")
            for chunk in agent.review_file_streaming(str(path.resolve())):
                console.print(chunk, end="")
            console.print()
        else:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Analyzing code...", total=None)
                result = agent.review_file(str(path.resolve()))
                progress.remove_task(task)
            
            if result.success:
                console.print(Markdown(result.review))
                
                # Print summary
                if result.metrics.get("success"):
                    console.print(
                        Panel(
                            f"📊 Lines: {result.metrics.get('total_lines', 'N/A')} | "
                            f"Code: {result.metrics.get('code_lines', 'N/A')} | "
                            f"Issues: {result.issues_count}",
                            title="Summary",
                        )
                    )
            else:
                console.print(f"[red]Error: {result.error}[/red]")
                raise typer.Exit(1)
                
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def diff(
    repo_path: str = typer.Argument(".", help="Path to the git repository"),
    staged: bool = typer.Option(False, "--staged", help="Review only staged changes"),
):
    """
    Review git changes in a repository.
    
    Example:
        mcp-review diff
        mcp-review diff --staged
        mcp-review diff /path/to/repo
    """
    check_api_key()
    
    from ..agent.reviewer import CodeReviewAgent
    
    path = Path(repo_path)
    if not path.exists():
        console.print(f"[red]Error: Directory not found: {repo_path}[/red]")
        raise typer.Exit(1)
    
    console.print(Panel(f"🔍 Reviewing changes in: [cyan]{repo_path}[/cyan]", title="MCP Code Review Agent"))
    
    try:
        agent = CodeReviewAgent()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing changes...", total=None)
            result = agent.review_diff(str(path.resolve()))
            progress.remove_task(task)
        
        if result.success:
            console.print(Markdown(result.review))
        else:
            console.print(f"[red]Error: {result.error}[/red]")
            raise typer.Exit(1)
            
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def explain(
    file_path: str = typer.Argument(..., help="Path to the file to explain"),
):
    """
    Explain what a code file does.
    
    Example:
        mcp-review explain src/utils.py
    """
    check_api_key()
    
    from ..agent.reviewer import CodeReviewAgent
    
    path = Path(file_path)
    if not path.exists():
        console.print(f"[red]Error: File not found: {file_path}[/red]")
        raise typer.Exit(1)
    
    console.print(Panel(f"📖 Explaining: [cyan]{file_path}[/cyan]", title="MCP Code Review Agent"))
    
    try:
        agent = CodeReviewAgent()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing code...", total=None)
            explanation = agent.explain_file(str(path.resolve()))
            progress.remove_task(task)
        
        console.print(Markdown(explanation))
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def analyze(
    file_path: str = typer.Argument(..., help="Path to the file to analyze"),
):
    """
    Quick analysis without AI - just metrics and style checks.
    
    Example:
        mcp-review analyze src/main.py
    """
    from ..mcp_server.tools import analysis_tools, file_tools
    
    path = Path(file_path)
    if not path.exists():
        console.print(f"[red]Error: File not found: {file_path}[/red]")
        raise typer.Exit(1)
    
    console.print(Panel(f"📊 Analyzing: [cyan]{file_path}[/cyan]", title="Quick Analysis"))
    
    # Line counts
    lines = analysis_tools.count_lines(str(path.resolve()))
    if lines.get("success"):
        console.print("\n[bold]📏 Line Counts:[/bold]")
        console.print(f"  Total Lines: {lines['total_lines']}")
        console.print(f"  Code Lines: {lines['code_lines']}")
        console.print(f"  Comments: {lines['comment_lines']} ({lines['comment_ratio']}%)")
        console.print(f"  Blank Lines: {lines['blank_lines']}")
    
    # Complexity (Python only)
    if path.suffix == ".py":
        complexity = analysis_tools.calculate_complexity(str(path.resolve()))
        if complexity.get("success"):
            console.print("\n[bold]🧮 Complexity:[/bold]")
            console.print(f"  Total Complexity: {complexity.get('total_complexity', 'N/A')}")
            console.print(f"  Average: {complexity.get('average_complexity', 'N/A')}")
            console.print(f"  High Complexity Functions: {complexity.get('high_complexity_count', 0)}")
            
            if complexity.get("functions"):
                console.print("\n  [dim]Top complex functions:[/dim]")
                for func in complexity["functions"][:5]:
                    risk_color = {"high": "red", "moderate": "yellow", "low": "green"}.get(func["risk"], "white")
                    console.print(f"    [{risk_color}]●[/{risk_color}] {func['name']}: {func['complexity']} ({func['risk']})")
    
    # Style issues
    style = analysis_tools.check_code_style(str(path.resolve()))
    if style.get("success"):
        console.print("\n[bold]🎨 Style Issues:[/bold]")
        by_sev = style.get("by_severity", {})
        console.print(f"  [red]Errors: {by_sev.get('error', 0)}[/red]")
        console.print(f"  [yellow]Warnings: {by_sev.get('warning', 0)}[/yellow]")
        console.print(f"  [blue]Info: {by_sev.get('info', 0)}[/blue]")
        
        if style.get("issues"):
            console.print("\n  [dim]Issues:[/dim]")
            for issue in style["issues"][:10]:
                sev_color = {"error": "red", "warning": "yellow", "info": "blue"}.get(issue["severity"], "white")
                console.print(f"    Line {issue['line']}: [{sev_color}]{issue['message']}[/{sev_color}]")
    
    console.print()


@app.command()
def tools():
    """
    List all available tools.
    """
    from ..mcp_server.server import get_server
    
    server = get_server()
    console.print(Panel("🔧 Available Tools", title="MCP Code Review Agent"))
    
    for tool in server.list_tools():
        console.print(f"\n[bold cyan]{tool['name']}[/bold cyan]")
        console.print(f"  {tool['description']}")


def main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()

