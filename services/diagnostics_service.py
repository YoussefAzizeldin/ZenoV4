"""
System Diagnostics Service - Gathers PC health information.

Provides:
- CPU usage
- Memory usage
- Disk usage
- Network connectivity
- Process summary
- System uptime
- OS information
- Battery status (if applicable)
"""
import platform
import psutil
import socket
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class DiagnosticsService:
    """Performs system health diagnostics."""

    @staticmethod
    def get_system_health() -> Dict[str, Any]:
        """
        Gather comprehensive system health information.
        
        Returns:
            Dictionary with categorized system metrics
        """
        try:
            return {
                "timestamp": datetime.now().isoformat(),
                "status": "healthy",
                "sections": {
                    "system": DiagnosticsService._get_system_info(),
                    "cpu": DiagnosticsService._get_cpu_info(),
                    "memory": DiagnosticsService._get_memory_info(),
                    "disk": DiagnosticsService._get_disk_info(),
                    "network": DiagnosticsService._get_network_info(),
                    "processes": DiagnosticsService._get_process_summary(),
                    "battery": DiagnosticsService._get_battery_info(),
                }
            }
        except Exception as e:
            logger.error(f"Error gathering diagnostics: {e}")
            return {
                "timestamp": datetime.now().isoformat(),
                "status": "error",
                "error": str(e),
                "sections": {}
            }

    @staticmethod
    def _get_system_info() -> Dict[str, str]:
        """Get OS and system information."""
        try:
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot_time
            uptime_str = str(uptime).split(".")[0]  # Remove microseconds
            
            return {
                "os_name": platform.system(),
                "os_version": platform.version(),
                "architecture": platform.machine(),
                "hostname": socket.gethostname(),
                "boot_time": boot_time.isoformat(),
                "uptime": uptime_str,
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_cpu_info() -> Dict[str, Any]:
        """Get CPU usage and information."""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count(logical=False) or 1
            logical_count = psutil.cpu_count(logical=True)
            
            return {
                "usage_percent": cpu_percent,
                "physical_cores": cpu_count,
                "logical_cores": logical_count,
                "frequency_mhz": psutil.cpu_freq().current if psutil.cpu_freq() else None,
                "status": "healthy" if cpu_percent < 80 else "warning" if cpu_percent < 95 else "critical",
            }
        except Exception as e:
            logger.error(f"Error getting CPU info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_memory_info() -> Dict[str, Any]:
        """Get memory (RAM) usage."""
        try:
            mem = psutil.virtual_memory()
            
            return {
                "total_gb": round(mem.total / (1024**3), 2),
                "used_gb": round(mem.used / (1024**3), 2),
                "available_gb": round(mem.available / (1024**3), 2),
                "percent_used": mem.percent,
                "status": "healthy" if mem.percent < 80 else "warning" if mem.percent < 90 else "critical",
            }
        except Exception as e:
            logger.error(f"Error getting memory info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_disk_info() -> Dict[str, Any]:
        """Get disk usage for all mounted partitions."""
        try:
            disks = {}
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disks[partition.device] = {
                        "mountpoint": partition.mountpoint,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent_used": usage.percent,
                        "status": "healthy" if usage.percent < 80 else "warning" if usage.percent < 90 else "critical",
                    }
                except (PermissionError, OSError):
                    continue
            
            return disks if disks else {"status": "no disks accessible"}
        except Exception as e:
            logger.error(f"Error getting disk info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_network_info() -> Dict[str, Any]:
        """Get network connectivity information."""
        try:
            # Try to connect to a reliable DNS server
            try:
                socket.create_connection(("8.8.8.8", 53), timeout=3)
                internet_connectivity = True
            except (socket.timeout, socket.error):
                internet_connectivity = False
            
            # Get network interfaces
            if_addrs = psutil.net_if_addrs()
            interfaces = {}
            for iface, addrs in if_addrs.items():
                interfaces[iface] = [f"{addr.family.name}: {addr.address}" for addr in addrs]
            
            return {
                "internet_connectivity": internet_connectivity,
                "interfaces": interfaces if len(interfaces) < 10 else f"{len(interfaces)} interfaces",
                "status": "connected" if internet_connectivity else "disconnected",
            }
        except Exception as e:
            logger.error(f"Error getting network info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_process_summary() -> Dict[str, Any]:
        """Get summary of running processes."""
        try:
            process_count = len(psutil.pids())
            
            # Get top processes by memory usage
            processes = [p for p in psutil.process_iter(['pid', 'name', 'memory_percent']) 
                        if p.info['memory_percent'] is not None]
            processes.sort(key=lambda x: x.info.get('memory_percent', 0), reverse=True)
            
            top_5 = [
                {
                    "name": p.info['name'],
                    "pid": p.info['pid'],
                    "memory_percent": round(p.info.get('memory_percent', 0), 2)
                }
                for p in processes[:5]
            ]
            
            return {
                "total_processes": process_count,
                "top_by_memory": top_5,
            }
        except Exception as e:
            logger.error(f"Error getting process info: {e}")
            return {"error": str(e)}

    @staticmethod
    def _get_battery_info() -> Dict[str, Any]:
        """Get battery status if applicable."""
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                return {"status": "no battery detected (desktop)"}
            
            return {
                "percent": battery.percent,
                "is_plugged_in": battery.power_plugged,
                "seconds_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else "unlimited",
                "status": "charging" if battery.power_plugged else "discharging",
            }
        except Exception as e:
            logger.error(f"Error getting battery info: {e}")
            return {"status": "battery info unavailable"}

    @staticmethod
    def format_for_display() -> str:
        """
        Get formatted diagnostics report for display.
        
        Returns:
            Readable string formatted for chat display
        """
        health = DiagnosticsService.get_system_health()
        
        lines = [
            "🔍 **SYSTEM DIAGNOSTICS REPORT**",
            "=" * 50,
        ]
        
        # System
        if "system" in health.get("sections", {}):
            sys_info = health["sections"]["system"]
            lines.append(f"\n🖥️  **SYSTEM**")
            lines.append(f"  OS: {sys_info.get('os_name')} {sys_info.get('os_version')}")
            lines.append(f"  Architecture: {sys_info.get('architecture')}")
            lines.append(f"  Hostname: {sys_info.get('hostname')}")
            lines.append(f"  Uptime: {sys_info.get('uptime')}")
        
        # CPU
        if "cpu" in health.get("sections", {}):
            cpu_info = health["sections"]["cpu"]
            status_icon = "✅" if cpu_info.get('status') == 'healthy' else "⚠️"
            lines.append(f"\n{status_icon} **CPU**")
            lines.append(f"  Usage: {cpu_info.get('usage_percent')}%")
            lines.append(f"  Cores: {cpu_info.get('physical_cores')} physical, {cpu_info.get('logical_cores')} logical")
        
        # Memory
        if "memory" in health.get("sections", {}):
            mem_info = health["sections"]["memory"]
            status_icon = "✅" if mem_info.get('status') == 'healthy' else "⚠️"
            lines.append(f"\n{status_icon} **MEMORY**")
            lines.append(f"  Usage: {mem_info.get('used_gb')}GB / {mem_info.get('total_gb')}GB ({mem_info.get('percent_used')}%)")
            lines.append(f"  Available: {mem_info.get('available_gb')}GB")
        
        # Disk
        if "disk" in health.get("sections", {}):
            disk_info = health["sections"]["disk"]
            lines.append(f"\n💾 **DISK**")
            for device, info in disk_info.items():
                if isinstance(info, dict) and 'mountpoint' in info:
                    status_icon = "✅" if info.get('status') == 'healthy' else "⚠️"
                    lines.append(f"  {status_icon} {device}: {info.get('used_gb')}GB / {info.get('total_gb')}GB ({info.get('percent_used')}%)")
        
        # Network
        if "network" in health.get("sections", {}):
            net_info = health["sections"]["network"]
            status_icon = "🌐" if net_info.get('status') == 'connected' else "❌"
            lines.append(f"\n{status_icon} **NETWORK**")
            lines.append(f"  Status: {net_info.get('status').upper()}")
        
        # Processes
        if "processes" in health.get("sections", {}):
            proc_info = health["sections"]["processes"]
            lines.append(f"\n⚙️  **PROCESSES**")
            lines.append(f"  Total: {proc_info.get('total_processes')}")
            if proc_info.get('top_by_memory'):
                lines.append(f"  Top by memory:")
                for p in proc_info['top_by_memory'][:3]:
                    lines.append(f"    - {p['name']}: {p['memory_percent']}%")
        
        lines.append("\n" + "=" * 50)
        lines.append(f"✅ Report generated at {health.get('timestamp')}")
        
        return "\n".join(lines)
