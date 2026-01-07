"""Git-related tools for the MCP server."""

import subprocess
from pathlib import Path
from typing import Optional


def git_diff(
    repo_path: str = ".",
    staged: bool = False,
    file_path: Optional[str] = None,
    commit: Optional[str] = None,
) -> dict:
    """
    Get git diff for the repository.
    
    Args:
        repo_path: Path to the git repository
        staged: Whether to show staged changes only
        file_path: Optional specific file to diff
        commit: Optional commit hash to diff against (e.g., "HEAD~1")
    
    Returns:
        Dictionary containing the diff output
    """
    try:
        path = Path(repo_path).resolve()
        
        cmd = ["git", "-C", str(path), "diff"]
        
        if staged:
            cmd.append("--cached")
        
        if commit:
            cmd.append(commit)
        
        if file_path:
            cmd.append("--")
            cmd.append(file_path)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode != 0 and "not a git repository" in result.stderr.lower():
            return {"error": "Not a git repository", "success": False}
        
        diff_output = result.stdout
        
        # Parse diff to get summary
        files_changed = []
        additions = 0
        deletions = 0
        
        for line in diff_output.split("\n"):
            if line.startswith("diff --git"):
                parts = line.split(" b/")
                if len(parts) > 1:
                    files_changed.append(parts[1])
            elif line.startswith("+") and not line.startswith("+++"):
                additions += 1
            elif line.startswith("-") and not line.startswith("---"):
                deletions += 1
        
        return {
            "success": True,
            "diff": diff_output,
            "files_changed": files_changed,
            "additions": additions,
            "deletions": deletions,
            "summary": f"{len(files_changed)} files changed, {additions} insertions(+), {deletions} deletions(-)",
        }
    except subprocess.TimeoutExpired:
        return {"error": "Git command timed out", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}


def git_log(
    repo_path: str = ".",
    num_commits: int = 10,
    file_path: Optional[str] = None,
    author: Optional[str] = None,
) -> dict:
    """
    Get git commit history.
    
    Args:
        repo_path: Path to the git repository
        num_commits: Number of commits to retrieve
        file_path: Optional file to get history for
        author: Optional author to filter by
    
    Returns:
        Dictionary containing commit history
    """
    try:
        path = Path(repo_path).resolve()
        
        cmd = [
            "git", "-C", str(path), "log",
            f"-{num_commits}",
            "--pretty=format:%H|%an|%ae|%ad|%s",
            "--date=iso",
        ]
        
        if author:
            cmd.append(f"--author={author}")
        
        if file_path:
            cmd.append("--")
            cmd.append(file_path)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode != 0:
            return {"error": result.stderr or "Git command failed", "success": False}
        
        commits = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|")
            if len(parts) >= 5:
                commits.append({
                    "hash": parts[0],
                    "author_name": parts[1],
                    "author_email": parts[2],
                    "date": parts[3],
                    "message": parts[4],
                })
        
        return {
            "success": True,
            "commits": commits,
            "total": len(commits),
        }
    except subprocess.TimeoutExpired:
        return {"error": "Git command timed out", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}


def get_changed_files(
    repo_path: str = ".",
    include_staged: bool = True,
    include_unstaged: bool = True,
    include_untracked: bool = False,
) -> dict:
    """
    Get list of changed files in the repository.
    
    Args:
        repo_path: Path to the git repository
        include_staged: Include staged files
        include_unstaged: Include unstaged modified files
        include_untracked: Include untracked files
    
    Returns:
        Dictionary containing lists of changed files
    """
    try:
        path = Path(repo_path).resolve()
        
        result = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode != 0:
            return {"error": result.stderr or "Git command failed", "success": False}
        
        staged = []
        unstaged = []
        untracked = []
        
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            
            status = line[:2]
            file_name = line[3:]
            
            # Index status (staged)
            if status[0] in "MADRCU":
                staged.append({"file": file_name, "status": status[0]})
            
            # Working tree status (unstaged)
            if status[1] in "MADRCU":
                unstaged.append({"file": file_name, "status": status[1]})
            
            # Untracked
            if status == "??":
                untracked.append(file_name)
        
        files = {}
        if include_staged:
            files["staged"] = staged
        if include_unstaged:
            files["unstaged"] = unstaged
        if include_untracked:
            files["untracked"] = untracked
        
        return {
            "success": True,
            **files,
            "total_changed": len(staged) + len(unstaged),
        }
    except subprocess.TimeoutExpired:
        return {"error": "Git command timed out", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}


def git_blame(repo_path: str, file_path: str, start_line: int = 1, end_line: Optional[int] = None) -> dict:
    """
    Get git blame information for a file.
    
    Args:
        repo_path: Path to the git repository
        file_path: Path to the file
        start_line: Starting line number
        end_line: Optional ending line number
    
    Returns:
        Dictionary containing blame information
    """
    try:
        path = Path(repo_path).resolve()
        
        cmd = ["git", "-C", str(path), "blame", "--line-porcelain"]
        
        if end_line:
            cmd.extend(["-L", f"{start_line},{end_line}"])
        
        cmd.append(file_path)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode != 0:
            return {"error": result.stderr or "Git blame failed", "success": False}
        
        # Parse blame output
        blame_info = []
        current_entry = {}
        
        for line in result.stdout.split("\n"):
            if line.startswith("author "):
                current_entry["author"] = line[7:]
            elif line.startswith("author-time "):
                current_entry["timestamp"] = line[12:]
            elif line.startswith("summary "):
                current_entry["commit_message"] = line[8:]
            elif line.startswith("\t"):
                current_entry["code"] = line[1:]
                blame_info.append(current_entry.copy())
                current_entry = {}
        
        return {
            "success": True,
            "file": file_path,
            "blame": blame_info[:50],  # Limit results
            "total_lines": len(blame_info),
        }
    except subprocess.TimeoutExpired:
        return {"error": "Git command timed out", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}

