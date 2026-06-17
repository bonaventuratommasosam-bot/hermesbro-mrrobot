#!/usr/bin/env python3
"""
Frank / MR.ROBOT Dev Tools — Code analysis, deployment, infrastructure checks.
Deploy: {{HERMES_HOME}}/profiles/frank/skills/frank-tools/scripts/frank_tools.py
Also deploy to mr-robot profile.
"""
import sys, json, argparse, os, subprocess
from datetime import datetime
from pathlib import Path

def code_review(file_path: str, language: str = "auto") -> dict:
    """Quick code review checklist for a file."""
    try:
        content = Path(file_path).read_text()
    except:
        return {"error": f"Cannot read {file_path}"}
    
    lines = content.split("\n")
    issues = []
    
    # Generic checks
    if len(lines) > 500:
        issues.append({"severity": "LOW", "type": "file_length", "detail": f"File has {len(lines)} lines. Consider splitting."})
    
    for i, line in enumerate(lines, 1):
        if len(line) > 120:
            issues.append({"severity": "LOW", "type": "line_length", "detail": f"Line {i} exceeds 120 chars"})
        if line.rstrip() != line:
            issues.append({"severity": "LOW", "type": "trailing_whitespace", "detail": f"Line {i} has trailing whitespace"})
        if "TODO" in line or "FIXME" in line:
            issues.append({"severity": "MEDIUM", "type": "todo", "detail": f"Line {i}: {line.strip()[:80]}"})
        if "print(" in line and "python" in (language or "").lower():
            issues.append({"severity": "LOW", "type": "debug_print", "detail": f"Line {i}: debug print detected"})
        if "except:" in line or "except Exception:" in line:
            issues.append({"severity": "HIGH", "type": "bare_except", "detail": f"Line {i}: bare except swallows all errors"})
        if "password" in line.lower() or "secret" in line.lower() or "token" in line.lower():
            if "=" in line and not "ENV" in line.upper() and not "os.environ" in line:
                issues.append({"severity": "CRITICAL", "type": "hardcoded_secret", "detail": f"Line {i}: Possible hardcoded secret/credential"})
    
    return {
        "tool": "code_review",
        "timestamp": datetime.now().isoformat(),
        "file": file_path,
        "lines": len(lines),
        "chars": len(content),
        "issues_found": len(issues),
        "issues": sorted(issues, key=lambda x: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}.get(x["severity"], 99)),
        "summary": f"CRITICAL:{sum(1 for i in issues if i['severity']=='CRITICAL')} HIGH:{sum(1 for i in issues if i['severity']=='HIGH')} MEDIUM:{sum(1 for i in issues if i['severity']=='MEDIUM')} LOW:{sum(1 for i in issues if i['severity']=='LOW')}"
    }


def deploy_check(service_name: str) -> dict:
    """Check if a systemd service is running and healthy."""
    checks = {}
    
    # Systemd status
    r = subprocess.run(["systemctl", "is-active", service_name], capture_output=True, text=True)
    checks["active"] = r.stdout.strip() if r.returncode == 0 else f"FAILED: {r.stderr.strip()}"
    
    # Recent logs
    r = subprocess.run(["journalctl", "-u", service_name, "--no-pager", "-n", "5"], capture_output=True, text=True, timeout=10)
    checks["recent_logs"] = r.stdout.strip()[-500:] if r.stdout else "No logs"
    
    # Restart count
    r = subprocess.run(["systemctl", "show", service_name, "-p", "NRestarts"], capture_output=True, text=True)
    checks["restart_count"] = r.stdout.strip() if r.stdout else "N/A"
    
    return {
        "tool": "deploy_check",
        "timestamp": datetime.now().isoformat(),
        "service": service_name,
        "checks": checks,
        "status": "HEALTHY" if checks.get("active") == "active" else "UNHEALTHY"
    }


def infra_audit() -> dict:
    """Quick infrastructure audit: disk, memory, services."""
    audit = {}
    
    # Disk
    r = subprocess.run(["df", "-h", "/"], capture_output=True, text=True)
    audit["disk"] = r.stdout.strip().split("\n")[-1] if r.stdout else "N/A"
    
    # Memory
    r = subprocess.run(["free", "-h"], capture_output=True, text=True)
    audit["memory"] = r.stdout.strip()[:200] if r.stdout else "N/A"
    
    # Hermes services
    r = subprocess.run(["systemctl", "list-units", "--type=service", "--state=running", "--no-legend"], capture_output=True, text=True)
    audit["running_services"] = len([l for l in r.stdout.split("\n") if "hermes" in l.lower()]) if r.stdout else 0
    
    # Load
    r = subprocess.run(["uptime"], capture_output=True, text=True)
    audit["load"] = r.stdout.strip() if r.stdout else "N/A"
    
    return {
        "tool": "infra_audit",
        "timestamp": datetime.now().isoformat(),
        "audit": audit
    }


def project_scaffold(project_name: str, project_type: str = "python", description: str = "") -> dict:
    """Generate project scaffolding structure."""
    if project_type == "python":
        structure = {
            f"{project_name}/": "Project root",
            f"{project_name}/main.py": "# Entry point",
            f"{project_name}/core/": "Core logic",
            f"{project_name}/core/__init__.py": "",
            f"{project_name}/core/config.py": "Configuration",
            f"{project_name}/core/tools.py": "Tool definitions",
            f"{project_name}/core/brain.py": "LLM orchestration",
            f"{project_name}/storage/": "Data layer",
            f"{project_name}/storage/__init__.py": "",
            f"{project_name}/storage/db.py": "Database operations",
            f"{project_name}/tests/": "Tests",
            f"{project_name}/tests/__init__.py": "",
            f"{project_name}/tests/test_core.py": "Core tests",
            f"{project_name}/requirements.txt": "# Dependencies",
            f"{project_name}/README.md": f"# {project_name}\n\n{description}",
            f"{project_name}/.env.example": "API_KEY=\nDEBUG=false",
        }
    elif project_type == "telegram_bot":
        structure = {
            f"{project_name}/": "Bot root",
            f"{project_name}/bot.py": "Main bot entry",
            f"{project_name}/handlers/": "Message handlers",
            f"{project_name}/handlers/__init__.py": "",
            f"{project_name}/handlers/commands.py": "Command handlers",
            f"{project_name}/handlers/messages.py": "Message handlers",
            f"{project_name}/config.py": "Bot configuration",
            f"{project_name}/requirements.txt": "python-telegram-bot\npython-dotenv",
            f"{project_name}/.env.example": "TELEGRAM_BOT_TOKEN=\nAPI_KEY=",
        }
    else:
        structure = {f"{project_name}/": "Root", f"{project_name}/README.md": f"# {project_name}"}
    
    return {
        "tool": "project_scaffold",
        "timestamp": datetime.now().isoformat(),
        "project_name": project_name,
        "type": project_type,
        "files": list(structure.keys()),
        "structure": structure,
        "init_commands": [
            f"mkdir -p {project_name}",
            f"cd {project_name} && python3 -m venv venv",
            f"source venv/bin/activate && pip install -r requirements.txt",
        ]
    }


# ═══════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════
def main():
    parser = argparse.ArgumentParser(description="Frank / MR.ROBOT Dev Tools")
    parser.add_argument("tool", help="code_review, deploy_check, infra_audit, project_scaffold")
    parser.add_argument("--file", help="File path for code review")
    parser.add_argument("--service", help="Service name for deploy check")
    parser.add_argument("--project_name", help="New project name")
    parser.add_argument("--project_type", default="python")
    parser.add_argument("--description", default="")
    
    args = parser.parse_args()
    
    if args.tool == "code_review":
        result = code_review(args.file or "")
    elif args.tool == "deploy_check":
        result = deploy_check(args.service or "hermes-contabile")
    elif args.tool == "infra_audit":
        result = infra_audit()
    elif args.tool == "project_scaffold":
        result = project_scaffold(args.project_name or "new-project", args.project_type, args.description)
    else:
        result = {"error": f"Unknown: {args.tool}", "available": ["code_review", "deploy_check", "infra_audit", "project_scaffold"]}
    
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
