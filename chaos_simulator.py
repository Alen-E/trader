"""
Failure Simulation Scripts for Chaos Testing

Allows manual/automated simulation of:
- Service failures
- Network partitions
- Latency injection
- API timeouts
- Database unavailability
"""

import subprocess
import sys
import time
import random
import signal
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)
logger = logging.getLogger(__name__)


class DockerFailureSimulator:
    """Simulate infrastructure failures using Docker commands."""
    
    def __init__(self, compose_file: str = "docker-compose.yml"):
        self.compose_file = compose_file
        self.killed_containers = []
        self.paused_containers = []
    
    def _run_command(self, cmd: List[str], check: bool = True) -> str:
        """Run shell command and return output."""
        try:
            logger.info(f"Running: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=check
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {e.stderr}")
            raise
    
    def kill_service(self, service_name: str, force: bool = False) -> None:
        """Kill a service container."""
        logger.warning(f"Killing service: {service_name}")
        
        force_flag = "-9" if force else ""
        cmd = ["docker", "kill", force_flag, service_name].filter(None)
        
        try:
            self._run_command(cmd)
            self.killed_containers.append((service_name, datetime.utcnow()))
            logger.error(f"CHAOS: Killed {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to kill {service_name}")
    
    def restart_service(self, service_name: str) -> None:
        """Restart a service."""
        logger.info(f"Restarting service: {service_name}")
        
        cmd = ["docker", "restart", service_name]
        try:
            self._run_command(cmd)
            if (service_name, _) in [(c, t) for c, t in self.killed_containers]:
                self.killed_containers.remove((service_name, _))
            logger.info(f"Restarted {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to restart {service_name}")
    
    def pause_service(self, service_name: str) -> None:
        """Pause a service (simulate freezing)."""
        logger.warning(f"Pausing service: {service_name}")
        
        cmd = ["docker", "pause", service_name]
        try:
            self._run_command(cmd)
            self.paused_containers.append(service_name)
            logger.error(f"CHAOS: Paused {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to pause {service_name}")
    
    def unpause_service(self, service_name: str) -> None:
        """Resume a paused service."""
        logger.info(f"Resuming service: {service_name}")
        
        cmd = ["docker", "unpause", service_name]
        try:
            self._run_command(cmd)
            self.paused_containers.remove(service_name)
            logger.info(f"Resumed {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to resume {service_name}")
    
    def disconnect_network(self, service_name: str, network: str = "trading_network") -> None:
        """Disconnect service from network (network partition)."""
        logger.warning(f"Disconnecting {service_name} from {network}")
        
        cmd = ["docker", "network", "disconnect", network, service_name]
        try:
            self._run_command(cmd)
            logger.error(f"CHAOS: Network partition - {service_name} disconnected from {network}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to disconnect {service_name}")
    
    def reconnect_network(self, service_name: str, network: str = "trading_network") -> None:
        """Reconnect service to network."""
        logger.info(f"Reconnecting {service_name} to {network}")
        
        cmd = ["docker", "network", "connect", network, service_name]
        try:
            self._run_command(cmd)
            logger.info(f"Reconnected {service_name} to {network}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to reconnect {service_name}")
    
    def inject_latency(self, service_name: str, delay_ms: int = 3000) -> None:
        """Inject network latency."""
        logger.warning(f"Injecting {delay_ms}ms latency to {service_name}")
        
        # Get container ID first
        get_id_cmd = ["docker", "ps", "-q", "-f", f"name={service_name}"]
        try:
            container_id = self._run_command(get_id_cmd)
            
            # Use tc (traffic control) to add latency
            latency_cmd = [
                "docker", "exec", container_id,
                "sh", "-c",
                f"tc qdisc add dev eth0 root netem delay {delay_ms}ms"
            ]
            self._run_command(latency_cmd)
            logger.error(f"CHAOS: Added {delay_ms}ms latency to {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to inject latency to {service_name}")
    
    def remove_latency(self, service_name: str) -> None:
        """Remove network latency."""
        logger.info(f"Removing latency from {service_name}")
        
        get_id_cmd = ["docker", "ps", "-q", "-f", f"name={service_name}"]
        try:
            container_id = self._run_command(get_id_cmd)
            
            remove_cmd = [
                "docker", "exec", container_id,
                "sh", "-c",
                "tc qdisc del dev eth0 root"
            ]
            self._run_command(remove_cmd)
            logger.info(f"Removed latency from {service_name}")
        except subprocess.CalledProcessError:
            logger.error(f"Failed to remove latency from {service_name}")
    
    def get_status(self) -> dict:
        """Get status of all services."""
        cmd = ["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}"]
        output = self._run_command(cmd)
        
        status = {}
        for line in output.split("\n"):
            if line:
                parts = line.split("\t")
                status[parts[0]] = parts[1] if len(parts) > 1 else "unknown"
        
        return status
    
    def recovery_all(self) -> None:
        """Recover all killed/paused services."""
        logger.info("=== RECOVERY PHASE ===")
        
        # Unpause services
        for service_name in list(self.paused_containers):
            try:
                self.unpause_service(service_name)
                time.sleep(2)
            except Exception as e:
                logger.error(f"Failed to unpause {service_name}: {e}")
        
        # Reconnect services
        services_to_check = [s for s, _ in self.killed_containers]
        for service_name in services_to_check:
            try:
                self.reconnect_network(service_name)
                time.sleep(1)
            except Exception:
                pass
        
        # Restart services
        for service_name, _ in list(self.killed_containers):
            try:
                self.restart_service(service_name)
                time.sleep(5)  # Wait for service to start
            except Exception as e:
                logger.error(f"Failed to restart {service_name}: {e}")
        
        logger.info("Recovery phase completed")


class ChaosScenario:
    """Define and execute chaos testing scenarios."""
    
    def __init__(self, simulator: DockerFailureSimulator):
        self.simulator = simulator
    
    def scenario_kill_auth_service(self, duration: int = 10) -> dict:
        """Scenario: Kill auth service for N seconds."""
        logger.info(f"\n=== SCENARIO: Kill Auth Service for {duration}s ===")
        
        self.simulator.kill_service("user-service")
        time.sleep(duration)
        self.simulator.restart_service("user-service")
        
        return {
            "scenario": "kill_auth_service",
            "duration_seconds": duration,
            "status": "completed"
        }
    
    def scenario_kill_execution_engine(self, duration: int = 15) -> dict:
        """Scenario: Kill execution engine."""
        logger.info(f"\n=== SCENARIO: Kill Execution Engine for {duration}s ===")
        
        self.simulator.kill_service("execution-service")
        time.sleep(duration)
        self.simulator.restart_service("execution-service")
        
        return {
            "scenario": "kill_execution_engine",
            "duration_seconds": duration,
            "status": "completed"
        }
    
    def scenario_network_partition(self, duration: int = 20) -> dict:
        """Scenario: Partition broker service from network."""
        logger.info(f"\n=== SCENARIO: Network Partition for {duration}s ===")
        
        # Disconnect broker from network
        self.simulator.disconnect_network("broker-service" if "broker-service" in self.simulator.get_status() else "strategy-service")
        
        time.sleep(duration)
        
        # Reconnect
        self.simulator.reconnect_network("broker-service" if "broker-service" in self.simulator.get_status() else "strategy-service")
        
        return {
            "scenario": "network_partition",
            "duration_seconds": duration,
            "status": "completed"
        }
    
    def scenario_inject_latency(self, service: str = "strategy-service", latency_ms: int = 3000, duration: int = 30) -> dict:
        """Scenario: Inject latency to service."""
        logger.info(f"\n=== SCENARIO: Inject {latency_ms}ms Latency to {service} for {duration}s ===")
        
        self.simulator.inject_latency(service, latency_ms)
        time.sleep(duration)
        self.simulator.remove_latency(service)
        
        return {
            "scenario": "inject_latency",
            "service": service,
            "latency_ms": latency_ms,
            "duration_seconds": duration,
            "status": "completed"
        }
    
    def scenario_cascade_failure(self) -> dict:
        """Scenario: Cascade failure - kill multiple dependent services."""
        logger.info("\n=== SCENARIO: Cascade Failure ===")
        
        services = ["data-service", "strategy-service", "execution-service"]
        
        # Kill in sequence
        for service in services:
            try:
                self.simulator.kill_service(service)
                logger.error(f"Killed {service}")
                time.sleep(5)
            except:
                pass
        
        # Wait
        time.sleep(10)
        
        # Recover in reverse order
        for service in reversed(services):
            try:
                self.simulator.restart_service(service)
                logger.info(f"Restarted {service}")
                time.sleep(10)
            except:
                pass
        
        return {
            "scenario": "cascade_failure",
            "services_affected": services,
            "status": "completed"
        }


def main():
    """Main entry point for chaos testing."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Chaos Testing Simulator")
    parser.add_argument("--scenario", type=str, choices=[
        "kill_auth",
        "kill_execution",
        "network_partition",
        "inject_latency",
        "cascade_failure",
        "random",
        "status"
    ], default="status", help="Scenario to run")
    parser.add_argument("--service", type=str, default="strategy-service", help="Service name")
    parser.add_argument("--duration", type=int, default=10, help="Duration in seconds")
    parser.add_argument("--latency", type=int, default=3000, help="Latency in ms")
    
    args = parser.parse_args()
    
    simulator = DockerFailureSimulator()
    scenarios = ChaosScenario(simulator)
    
    try:
        if args.scenario == "kill_auth":
            result = scenarios.scenario_kill_auth_service(args.duration)
        elif args.scenario == "kill_execution":
            result = scenarios.scenario_kill_execution_engine(args.duration)
        elif args.scenario == "network_partition":
            result = scenarios.scenario_network_partition(args.duration)
        elif args.scenario == "inject_latency":
            result = scenarios.scenario_inject_latency(args.service, args.latency, args.duration)
        elif args.scenario == "cascade_failure":
            result = scenarios.scenario_cascade_failure()
        elif args.scenario == "random":
            scenario_name = random.choice([
                "kill_auth", "kill_execution", "network_partition", "inject_latency"
            ])
            logger.info(f"Running random scenario: {scenario_name}")
            result = getattr(scenarios, f"scenario_{scenario_name}")()
        else:  # status
            result = simulator.get_status()
        
        logger.info(f"\nResult: {result}\n")
    
    except KeyboardInterrupt:
        logger.warning("Interrupted by user - attempting recovery")
        simulator.recovery_all()
    except Exception as e:
        logger.error(f"Error: {e}")
        simulator.recovery_all()
        sys.exit(1)


if __name__ == "__main__":
    main()
