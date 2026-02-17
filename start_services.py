#!/usr/bin/env python3
"""Simple service starter - starts notification service first, then allows manual starting of others."""
import subprocess
import sys
import time
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICES_DIR = os.path.join(BASE_DIR, "services")

SERVICES = [
    ("notification_service", 8015, "app.main:app"),
    ("user_service", 8010, "app.main:app"),
    ("wallet_service", 8011, "app.main:app"),
    ("accounting_service", 8012, "app.main:app"),
    ("fee_service", 8013, "app.main:app"),
    ("risk_service", 8014, "app.main:app"),
    ("audit_service", 8016, "app.main:app"),
    ("strategy_service", 8020, "app.main:app"),
]

def main():
    print("=" * 70)
    print("🚀 AI Trader Platform - Service Manager")
    print("=" * 70)
    print("\nAvailable services:")
    for i, (name, port, _) in enumerate(SERVICES, 1):
        print(f"  {i}. {name} (port {port})")
    
    print("\nEnter service numbers to start (comma-separated, e.g., '1,2,3')")
    print("Or press Enter to start all services: ")
    
    user_input = input().strip()
    
    if not user_input:
        indices = list(range(len(SERVICES)))
    else:
        try:
            indices = [int(x.strip()) - 1 for x in user_input.split(",")]
            indices = [i for i in indices if 0 <= i < len(SERVICES)]
        except:
            print("Invalid input!")
            return 1
    
    if not indices:
        print("No valid services selected!")
        return 1
    
    # Ensure notification service is always first
    if 0 not in indices:
        indices.insert(0, 0)
        print("\n✅ Notification service added (required as first service)")
    
    services_to_start = [SERVICES[i] for i in sorted(set(indices))]
    
    print(f"\nStarting {len(services_to_start)} services...")
    print("-" * 70)
    
    processes = []
    for service_name, port, app_path in services_to_start:
        service_dir = os.path.join(SERVICES_DIR, service_name)
        
        if not os.path.exists(service_dir):
            print(f"❌ {service_name}: Directory not found at {service_dir}")
            continue
        
        print(f"🚀 Starting {service_name} on port {port}...")
        
        try:
            cmd = [
                sys.executable, "-m", "uvicorn",
                app_path, "--host", "0.0.0.0", "--port", str(port)
            ]
            
            process = subprocess.Popen(
                cmd,
                cwd=service_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Wait a bit to see if it starts successfully
            time.sleep(2)
            
            if process.poll() is None:
                print(f"✅ {service_name} started (PID {process.pid})")
                processes.append((service_name, process))
            else:
                stdout, stderr = process.communicate()
                print(f"❌ {service_name} failed to start")
                if stderr:
                    print(f"   Error: {stderr[:200]}")
        except Exception as e:
            print(f"❌ {service_name}: {e}")
    
    if not processes:
        print("\n❌ No services started!")
        return 1
    
    print("\n" + "=" * 70)
    print("✅ Services are running!")
    print("=" * 70)
    print(f"\n✅ Started {len(processes)} services:")
    for name, proc in processes:
        print(f"   • {name} (PID {proc.pid})")
    
    print("\nPress Ctrl+C to stop all services...")
    
    try:
        while True:
            time.sleep(1)
            # Check if any process died
            for i in range(len(processes) - 1, -1, -1):
                name, proc = processes[i]
                if proc.poll() is not None:
                    print(f"\n⚠️  {name} stopped (exit code {proc.returncode})")
                    processes.pop(i)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping all services...")
        for name, proc in processes:
            try:
                proc.terminate()
                proc.wait(timeout=3)
                print(f"  ✅ {name} stopped")
            except subprocess.TimeoutExpired:
                proc.kill()
                print(f"  ⚠️  {name} killed")
        print("\n🎉 All services stopped!")
        return 0

if __name__ == "__main__":
    sys.exit(main())
