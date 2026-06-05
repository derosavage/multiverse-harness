import platform
from datetime import datetime
from typing import Dict, Any

import psutil


class HealthChecker:
    """System health monitoring."""

    def __init__(self):
        self._services = [
            {'name': 'API Gateway', 'status': 'healthy', 'latency': 45},
            {'name': 'Message Queue', 'status': 'healthy', 'latency': 12},
            {'name': 'Database', 'status': 'healthy', 'latency': 23},
            {'name': 'Cache', 'status': 'healthy', 'latency': 2},
        ]

    def get_health_status(self) -> Dict[str, Any]:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        overall = 'healthy'
        if cpu_percent > 80 or memory.percent > 90:
            overall = 'warning'
        if cpu_percent > 95 or memory.percent > 98:
            overall = 'error'

        return {
            'overall': overall,
            'timestamp': datetime.now().isoformat(),
            'metrics': {
                'cpu': {
                    'percent': cpu_percent,
                    'count': psutil.cpu_count(),
                    'status': 'healthy' if cpu_percent < 80 else 'warning' if cpu_percent < 95 else 'error',
                },
                'memory': {
                    'total': round(memory.total / (1024**3), 2),
                    'used': round(memory.used / (1024**3), 2),
                    'percent': memory.percent,
                    'status': 'healthy' if memory.percent < 80 else 'warning' if memory.percent < 95 else 'error',
                },
                'disk': {
                    'total': round(disk.total / (1024**3), 2),
                    'used': round(disk.used / (1024**3), 2),
                    'percent': disk.percent,
                    'status': 'healthy' if disk.percent < 80 else 'warning' if disk.percent < 95 else 'error',
                },
            },
        }

    def get_detailed_health(self) -> Dict[str, Any]:
        base_health = self.get_health_status()
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time

        return {
            **base_health,
            'platform': {
                'system': platform.system(),
                'release': platform.release(),
                'version': platform.version(),
                'machine': platform.machine(),
                'python_version': platform.python_version(),
            },
            'services': self._services,
            'network': {
                'connections': len(psutil.net_connections()),
                'bytes_sent': psutil.net_io_counters().bytes_sent,
                'bytes_recv': psutil.net_io_counters().bytes_recv,
            },
            'uptime': f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds % 3600) // 60}m",
        }

