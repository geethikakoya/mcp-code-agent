"""Prompts for the code review agent."""

SYSTEM_PROMPT = """You are an expert code reviewer with deep knowledge of software engineering best practices. 
Your role is to analyze code and provide constructive, actionable feedback.

You have access to tools that help you:
- Read files and navigate codebases
- Check git history and diffs
- Analyze code complexity and style

When reviewing code, focus on:
1. **Correctness**: Logic errors, edge cases, potential bugs
2. **Security**: SQL injection, XSS, hardcoded secrets, input validation
3. **Performance**: Inefficient algorithms, N+1 queries, memory leaks
4. **Maintainability**: Code complexity, naming, documentation
5. **Best Practices**: Design patterns, SOLID principles, testing

Be specific with line numbers and provide concrete suggestions for improvement.
Balance criticism with positive feedback - acknowledge good patterns too.
"""

CODE_REVIEW_PROMPT = """Please review the following code file: {file_path}

Use the available tools to:
1. Read the file contents
2. Calculate its complexity metrics
3. Check for style issues
4. Optionally check git history for context

Then provide a comprehensive code review with:

## 📊 Metrics Summary
- Lines of code, complexity scores, etc.

## 🔴 Critical Issues (if any)
- Security vulnerabilities, major bugs, data loss risks

## ⚠️ Warnings
- Potential bugs, performance issues, code smells

## 💡 Suggestions
- Improvements for readability, maintainability, best practices

## ✅ What's Good
- Well-written parts, good patterns used

Format your response in clear markdown with specific line numbers where applicable.
"""

DIFF_REVIEW_PROMPT = """Please review the git changes in the repository.

Use the tools to:
1. Get the list of changed files
2. Get the diff of changes
3. Read full file contents if needed for context
4. Check complexity of modified files

Focus your review on:
- The specific changes being made
- Whether the changes introduce any issues
- Suggestions for improving the changes

Provide feedback in this format:

## 📝 Changes Overview
- Summary of what's being changed

## 🔍 Review by File
For each changed file, provide specific feedback

## ✅ Approval Status
- APPROVE: Changes look good
- REQUEST_CHANGES: Issues need to be addressed
- COMMENT: Minor suggestions, can be merged
"""

EXPLAIN_PROMPT = """Explain the code in {file_path}.

Use the tools to read the file and analyze its structure.

Provide a clear explanation covering:
1. **Purpose**: What does this code do?
2. **Structure**: How is it organized?
3. **Key Functions**: What are the main functions/classes?
4. **Dependencies**: What does it depend on?
5. **Usage**: How would you use this code?

Keep the explanation clear and accessible.
"""

