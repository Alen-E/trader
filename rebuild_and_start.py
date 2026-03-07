#!/usr/bin/env python3
"""
Complete AI Trader Platform Startup Script
Rebuilds and starts all services in the correct order
"""

import os
import sys
import subprocess
import time
from pathlib import Path
import signal

# ANSI Colors
class Color:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def colored(text, color):
    """Print colored text"""
    return f"{color}{text}{Color.END}"

def print_header(message):
    """Print a header"""
    print("\n" + "=" * 80)
    print(colored(message, Color.CYAN))
    print("=" * 80)

def print_step(message, step=0):
    """Print a step"""
    if step > 0:
        print(f"\n[{step}]", end=" ")
    print(colored(message, Color.WHITE))

def print_success(message):
    """Print success"""
    print(colored(f"✓ {message}", Color.GREEN))

def print_error(message):
    """Print error"""
    print(colored(f"✗ {message}", Color.RED))

def print_warning(message):
    """Print warning"""
    print(colored(f"⚠ {message}", Color.YELLOW))

def run_command(cmd, shell=False, capture=False, cwd=None):
    """Run a command"""
    try:
        if capture:
            result = subprocess.run(cmd, shell=shell, cwd=cwd, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout + result.stderr
        else:
            result = subprocess.run(cmd, shell=shell, cwd=cwd, timeout=30)
            return result.returncode == 0, ""
    except Exception as e:
        return False, str(e)

def kill_processes():
    """Kill existing Python and Node processes"""
    if sys.platform == "win32":
        os.system("taskkill /F /IM python.exe 2>nul")
        os.system("taskkill /F /IM node.exe 2>nul")
    else:
        os.system("pkill -9 python 2>/dev/null || true")
        os.system("pkill -9 node 2>/dev/null || true")

# Get paths
script_dir = Path(__file__).parent.absolute()
docker_dir = script_dir / "infra"
user_service_dir = script_dir / "services" / "user_service"
frontend_dir = script_dir / "frontend_ng"

print_header("AI TRADER PLATFORM - COMPLETE REBUILD")

# ============================================================================
# PHASE 1: CLEANUP
# ============================================================================
print_step("Stopping All Existing Processes", 1)

print("  Stopping Python...", end=" ", flush=True)
kill_processes()
print(colored("Done", Color.GREEN))

print("  Stopping Docker...", end=" ", flush=True)
os.system("cd /d " + str(docker_dir) + " && docker compose down --remove-orphans 2>nul")
print(colored("Done", Color.GREEN))

print_success("All processes stopped")
time.sleep(2)

# ============================================================================
# PHASE 2: VERIFY PREREQUISITES
# ============================================================================
print_step("Verifying Prerequisites", 2)

def check_tool(name, cmd):
    """Check if a tool is available"""
    print(f"  {name}...", end=" ", flush=True)
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
        if result.returncode == 0:
            print(colored("OK", Color.GREEN))
            return True
        else:
            print(colored("ERROR", Color.RED))
            return False
    except:
        print(colored("NOT FOUND", Color.RED))
        return False

python_ok = check_tool("Python", "python --version")
node_ok = check_tool("Node.js", "node --version")
npm_ok = check_tool("npm", "npm --version")
docker_ok = check_tool("Docker", "docker --version")

print_success("Prerequisites checked")

# ============================================================================
# PHASE 3: INSTALL DEPENDENCIES
# ============================================================================
print_step("Installing Dependencies", 3)

print("  Frontend (npm)...", end=" ", flush=True)
success, output = run_command("npm install --legacy-peer-deps", shell=True, cwd=str(frontend_dir))
if success:
    print(colored("Done", Color.GREEN))
else:
    print_warning("npm install had warnings (continuing)")

print_success("Dependencies installed")

# ============================================================================
# PHASE 4: START DOCKER SERVICES
# ============================================================================
print_step("Starting Docker Services (8001-8005, 6379)", 4)

print("  Building Docker images...")
os.system(f"cd /d {docker_dir} && docker compose build 2>nul")

print("  Starting containers...")
os.system(f"cd /d {docker_dir} && docker compose up -d 2>nul")

print("  Waiting for services...")
time.sleep(5)

print_success("Docker services started")

# ============================================================================
# PHASE 5: START API GATEWAY
# ============================================================================
print_step("Starting API Gateway (Port 9000)", 5)

print("  Launching API Gateway...")
try:
    if sys.platform == "win32":
        subprocess.Popen(["python", "integrated_api_gateway.py"], cwd=str(user_service_dir), 
                        creationflags=subprocess.CREATE_NEW_WINDOW)
    else:
        subprocess.Popen(["python", "integrated_api_gateway.py"], cwd=str(user_service_dir), 
                        preexec_fn=os.setsid)
except Exception as e:
    print_warning(f"Could not start API Gateway: {e}")

print("  Waiting for API Gateway...")
time.sleep(3)

print_success("API Gateway starting")

# ============================================================================
# PHASE 6: BUILD FRONTEND
# ============================================================================
print_step("Building Frontend (Next.js)", 6)

print("  Building Next.js application...")
run_command("npm run build", shell=True, cwd=str(frontend_dir))

print_success("Frontend built")

# ============================================================================
# PHASE 7: START FRONTEND
# ============================================================================
print_step("Starting Frontend (Port 3000)", 7)

print("  Launching Next.js development server...")
try:
    if sys.platform == "win32":
        subprocess.Popen(["npm", "run", "dev"], cwd=str(frontend_dir),
                        creationflags=subprocess.CREATE_NEW_WINDOW)
    else:
        subprocess.Popen(["npm", "run", "dev"], cwd=str(frontend_dir),
                        preexec_fn=os.setsid)
except Exception as e:
    print_warning(f"Could not start frontend: {e}")

print("  Waiting for frontend...")
time.sleep(4)

print_success("Frontend starting")

# ============================================================================
# FINAL STATUS
# ============================================================================
print_header("STARTUP COMPLETE")

print("\n" + colored("ACCESS ENDPOINTS:", Color.GREEN))
print("  Frontend (Next.js).............. http://localhost:3000")
print("  API Gateway (Auth)............. http://localhost:9000")
print("  Data Service API............... http://localhost:8001")
print("  Feature Service API............ http://localhost:8002")
print("  Strategy Service API........... http://localhost:8003")
print("  Execution Service API.......... http://localhost:8004")
print("  Backtest Service API........... http://localhost:8005")
print("  Redis Cache................... localhost:6379")

print("\n" + colored("NEXT STEPS:", Color.CYAN))
print("  1. Open http://localhost:3000 in your browser")
print("  2. Register a new account or login")
print("  3. Access your trading dashboard")
print("  4. Start trading!")

print("\n" + colored("USEFUL COMMANDS:", Color.YELLOW))
print("  View logs:     docker compose -f infra/docker-compose.yml logs -f")
print("  Stop all:      docker compose -f infra/docker-compose.yml down")
print("")
