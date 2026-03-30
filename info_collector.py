"""
Модуль для сбора информации об устройстве
"""

import platform
import psutil
import cpuinfo
import GPUtil
import socket
import uuid
import json
import os
from datetime import datetime
from typing import Dict, Any, List
import subprocess

class DeviceInfoCollector:
    def __init__(self):
        self.info = {}
        
    def collect_all(self) -> Dict[str, Any]:
        """Сбор всей информации об устройстве"""
        self.info = {
            'system': self.get_system_info(),
            'hardware': self.get_hardware_info(),
            'network': self.get_network_info(),
            'storage': self.get_storage_info(),
            'software': self.get_software_info(),
            'performance': self.get_performance_info(),
            'capabilities': self.get_device_capabilities(),
            'timestamp': datetime.now().isoformat()
        }
        
        return self.info
    
    def get_system_info(self) -> Dict[str, Any]:
        """Информация о системе"""
        return {
            'os': platform.system(),
            'os_version': platform.version(),
            'os_release': platform.release(),
            'architecture': platform.machine(),
            'processor': platform.processor(),
            'hostname': socket.gethostname(),
            'python_version': platform.python_version(),
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat()
        }
    
    def get_hardware_info(self) -> Dict[str, Any]:
        """Информация о железе"""
        info = {}
        
        # CPU
        try:
            cpu_info = cpuinfo.get_cpu_info()
            info['cpu'] = {
                'brand': cpu_info.get('brand_raw', 'Unknown'),
                'cores': psutil.cpu_count(logical=False),
                'threads': psutil.cpu_count(logical=True),
                'frequency': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
            }
        except:
            info['cpu'] = {'error': 'Could not get CPU info'}
        
        # RAM
        try:
            mem = psutil.virtual_memory()
            info['ram'] = {
                'total': mem.total,
                'available': mem.available,
                'percent_used': mem.percent
            }
        except:
            info['ram'] = {'error': 'Could not get RAM info'}
        
        # GPU
        try:
            gpus = GPUtil.getGPUs()
            info['gpu'] = [
                {
                    'name': gpu.name,
                    'memory_total': gpu.memoryTotal,
                    'memory_used': gpu.memoryUsed,
                    'temperature': gpu.temperature
                }
                for gpu in gpus
            ]
        except:
            info['gpu'] = {'error': 'Could not get GPU info'}
        
        return info
    
    def get_network_info(self) -> Dict[str, Any]:
        """Информация о сети"""
        info = {
            'interfaces': {},
            'connections': []
        }
        
        # Сетевые интерфейсы
        for iface, addrs in psutil.net_if_addrs().items():
            info['interfaces'][iface] = []
            for addr in addrs:
                info['interfaces'][iface].append({
                    'family': str(addr.family),
                    'address': addr.address,
                    'netmask': addr.netmask
                })
        
        # Активные соединения
        try:
            for conn in psutil.net_connections():
                info['connections'].append({
                    'fd': conn.fd,
                    'family': str(conn.family),
                    'type': str(conn.type),
                    'laddr': str(conn.laddr) if conn.laddr else None,
                    'raddr': str(conn.raddr) if conn.raddr else None,
                    'status': conn.status
                })
        except:
            pass
        
        return info
    
    def get_storage_info(self) -> List[Dict[str, Any]]:
        """Информация о дисках"""
        disks = []
        
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent_used': usage.percent
                })
            except:
                continue
        
        return disks
    
    def get_software_info(self) -> Dict[str, Any]:
        """Информация о программном обеспечении"""
        info = {
            'installed_packages': []
        }
        
        # Установленные пакеты Python
        try:
            import pkg_resources
            info['installed_packages'] = [
                f"{d.project_name}=={d.version}"
                for d in pkg_resources.working_set
            ]
        except:
            pass
        
        return info
    
    def get_performance_info(self) -> Dict[str, Any]:
        """Текущая производительность"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'cpu_percent_per_core': psutil.cpu_percent(interval=1, percpu=True),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_io': psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else None,
            'network_io': psutil.net_io_counters()._asdict() if psutil.net_io_counters() else None
        }
    
    def get_device_capabilities(self) -> Dict[str, bool]:
        """Определение возможностей устройства"""
        capabilities = {
            'has_camera': self.check_camera(),
            'has_microphone': self.check_microphone(),
            'has_gpu': len(GPUtil.getGPUs()) > 0 if GPUtil else False,
            'has_internet': self.check_internet(),
            'is_laptop': self.check_is_laptop(),
            'has_touchscreen': self.check_touchscreen(),
            'has_bluetooth': self.check_bluetooth()
        }
        
        return capabilities
    
    def check_camera(self) -> bool:
        """Проверка наличия камеры"""
        try:
            import cv2
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                cap.release()
                return True
        except:
            pass
        return False
    
    def check_microphone(self) -> bool:
        """Проверка микрофона"""
        try:
            import pyaudio
            p = pyaudio.PyAudio()
            info = p.get_host_api_info(0)
            if info.get('maxInputChannels') > 0:
                return True
        except:
            pass
        return False
    
    def check_internet(self) -> bool:
        """Проверка интернет-соединения"""
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except:
            return False
    
    def check_is_laptop(self) -> bool:
        """Проверка, является ли устройство ноутбуком"""
        try:
            battery = psutil.sensors_battery()
            return battery is not None
        except:
            return False
    
    def check_touchscreen(self) -> bool:
        """Проверка наличия тачскрина (только для Windows)"""
        if platform.system() == 'Windows':
            try:
                import ctypes
                return ctypes.windll.user32.GetSystemMetrics(0x4E) != 0
            except:
                pass
        return False
    
    def check_bluetooth(self) -> bool:
        """Проверка Bluetooth"""
        try:
            import bluetooth
            return bluetooth.discover_devices(duration=1, lookup_names=False) is not None
        except:
            return False
    
    def save_to_file(self, filename: str = "device_info.json"):
        """Сохранение информации в файл"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.info, f, indent=2, ensure_ascii=False)