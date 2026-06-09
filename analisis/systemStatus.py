import shutil
from typing import Dict
import psutil


def get_disk_path() -> str:
    """Devuelve la raiz de disco correcta para Windows o Linux"""
    if shutil.which("cmd") is not None:
        return "C:\\"
    return "/"


def get_system_status() -> Dict[str, float]:
    """Mide CPU, RAM y disco del host donde corre analisis"""
    cpu_percent = psutil.cpu_percent(interval=1.0)
    ram_percent = psutil.virtual_memory().percent
    disk_percent = psutil.disk_usage(get_disk_path()).percent

    return {
        "cpu_percent": round(cpu_percent, 2),
        "ram_percent": round(ram_percent, 2),
        "disk_percent": round(disk_percent, 2),
    }

