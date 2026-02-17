#!/usr/bin/env python3
"""
Docker Utility Script - AI Trading Platform
Simplifies common Docker operations for local development and testing
"""

import subprocess
import sys
import os
import argparse
from pathlib import Path
from typing import List, Optional

class DockerHelper:
    """Helper class for Docker operations"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.repo_root = Path(__file__).parent
        
    def run(self, command: List[str], check: bool = True) -> subprocess.CompletedProcess:
        """Run shell command"""
        if self.verbose:
            print(f"$ {' '.join(command)}")
        return subprocess.run(command, cwd=self.repo_root, check=check)
    
    def run_output(self, command: List[str]) -> str:
        """Run command and capture output"""
        result = subprocess.run(
            command, 
            cwd=self.repo_root, 
            capture_output=True, 
            text=True,
            check=True
        )
        return result.stdout.strip()
    
    def start_all(self):
        """Start all services"""
        print("🚀 Starting all services...")
        self.run(["docker-compose", "up", "-d"])
        print("✅ Services started. Use 'docker-compose ps' to check status.")
    
    def stop_all(self):
        """Stop all services"""
        print("🛑 Stopping all services...")
        self.run(["docker-compose", "down"])
        print("✅ Services stopped.")
    
    def restart_service(self, service: str):
        """Restart a specific service"""
        print(f"🔄 Restarting {service}...")
        self.run(["docker-compose", "restart", service])
        print(f"✅ {service} restarted.")
    
    def logs(self, service: Optional[str] = None, follow: bool = True):
        """View logs"""
        cmd = ["docker-compose", "logs"]
        if follow:
            cmd.append("-f")
        if service:
            cmd.append(service)
        self.run(cmd, check=False)
    
    def status(self):
        """Show service status"""
        print("\n📊 Service Status:")
        print("-" * 80)
        self.run(["docker-compose", "ps"], check=False)
        print("-" * 80)
    
    def health_check(self):
        """Check health of all services"""
        print("\n🏥 Health Check:")
        services = [
            ("Data Service", "http://localhost:8000/health"),
            ("Strategy Service", "http://localhost:8001/health"),
            ("Execution Service", "http://localhost:8002/health"),
            ("User Service", "http://localhost:8007/health"),
            ("Wallet Service", "http://localhost:8008/health"),
            ("Accounting Service", "http://localhost:8009/health"),
            ("Risk Service", "http://localhost:8011/health"),
            ("Notification Service", "http://localhost:8300/health"),
            ("Health Service", "http://localhost:8400/health"),
            ("Feature Service", "http://localhost:8500/health"),
            ("Audit Service", "http://localhost:8600/health"),
            ("Backtest Service", "http://localhost:8700/health"),
        ]
        
        for name, url in services:
            try:
                result = subprocess.run(
                    ["curl", "-s", url],
                    capture_output=True,
                    text=True,
                    timeout=3
                )
                if result.returncode == 0:
                    print(f"✅ {name:<25} {url}")
                else:
                    print(f"❌ {name:<25} {url}")
            except Exception as e:
                print(f"⚠️  {name:<25} {url} (Error: {str(e)[:30]})")
    
    def build_all(self, no_cache: bool = False):
        """Build all service images"""
        print("🔨 Building all services...")
        cmd = ["docker-compose", "build"]
        if no_cache:
            cmd.append("--no-cache")
        self.run(cmd)
        print("✅ All services built.")
    
    def build_service(self, service: str, no_cache: bool = False):
        """Build specific service"""
        print(f"🔨 Building {service}...")
        cmd = ["docker-compose", "build"]
        if no_cache:
            cmd.append("--no-cache")
        cmd.append(service)
        self.run(cmd)
        print(f"✅ {service} built.")
    
    def clean(self, volumes: bool = False, images: bool = False):
        """Clean up containers and resources"""
        print("🧹 Cleaning up...")
        cmd = ["docker-compose", "down"]
        if volumes:
            cmd.append("-v")
            print("  (including volumes)")
        if images:
            cmd.extend(["--rmi", "all"])
            print("  (including images)")
        self.run(cmd)
        print("✅ Cleanup complete.")
    
    def stats(self):
        """Show resource usage"""
        print("\n📈 Resource Usage:")
        self.run(["docker", "stats", "--no-stream"], check=False)

def main():
    parser = argparse.ArgumentParser(
        description="Docker utility script for AI Trading Platform"
    )
    parser.add_argument(
        "command",
        choices=[
            "start", "stop", "restart", "status", "health",
            "logs", "build", "clean", "stats"
        ],
        help="Docker operation to perform"
    )
    parser.add_argument(
        "service",
        nargs="?",
        help="Service name (optional for most commands)"
    )
    parser.add_argument(
        "-f", "--follow",
        action="store_true",
        default=True,
        help="Follow logs (default: True)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Build without cache"
    )
    parser.add_argument(
        "--volumes",
        action="store_true",
        help="Remove volumes (for clean command)"
    )
    parser.add_argument(
        "--images",
        action="store_true",
        help="Remove images (for clean command)"
    )
    
    args = parser.parse_args()
    helper = DockerHelper(verbose=args.verbose)
    
    try:
        if args.command == "start":
            helper.start_all()
        elif args.command == "stop":
            helper.stop_all()
        elif args.command == "restart":
            if not args.service:
                print("Error: Service name required for restart")
                sys.exit(1)
            helper.restart_service(args.service)
        elif args.command == "status":
            helper.status()
        elif args.command == "health":
            helper.health_check()
        elif args.command == "logs":
            helper.logs(args.service, args.follow)
        elif args.command == "build":
            if args.service:
                helper.build_service(args.service, args.no_cache)
            else:
                helper.build_all(args.no_cache)
        elif args.command == "clean":
            helper.clean(args.volumes, args.images)
        elif args.command == "stats":
            helper.stats()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"❌ Command failed with exit code {e.returncode}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
