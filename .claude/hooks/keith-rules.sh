#!/bin/bash
# Puts Keith's rules (CLAUDE.md) in front of Claude on every message he sends.
RULES="$(cat "${CLAUDE_PROJECT_DIR:-.}/CLAUDE.md" 2>/dev/null)"
jq -n --arg ctx "$RULES" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $ctx}}'
