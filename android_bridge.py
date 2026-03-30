"""
Модуль для получения информации об Android устройстве
"""

import json
import subprocess
from typing import Dict, Any, Optional

class AndroidInfoCollector:
    def __init__(self):
        self.info = {}
        
    def collect_android_info(self) -> Dict[str, Any]:
        """Сбор информации об Android устройстве через ADB"""
        
        # Проверяем доступность ADB
        if not self.check_adb():
            return {'error': 'ADB not available'}
        
        info = {
            'device': self.get_device_props(),
            'battery': self.get_battery_info(),
            'network': self.get_network_info_android(),
            'apps': self.get_installed_apps(),
            'storage': self.get_storage_info_android(),
            'sensors': self.get_sensor_info(),
            'display': self.get_display_info()
        }
        
        return info
    
    def check_adb(self) -> bool:
        """Проверка доступности ADB"""
        try:
            result = subprocess.run(['adb', 'version'], 
                                   capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False
    
    def adb_command(self, command: str) -> Optional[str]:
        """Выполнение ADB команды"""
        try:
            result = subprocess.run(['adb', 'shell', command],
                                   capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        return None
    
    def get_device_props(self) -> Dict[str, str]:
        """Получение свойств устройства"""
        props = {}
        
        # Основные свойства
        properties = [
            'ro.product.model',
            'ro.product.manufacturer',
            'ro.build.version.release',
            'ro.build.version.sdk',
            'ro.product.cpu.abi',
            'ro.product.board',
            'ro.build.display.id'
        ]
        
        for prop in properties:
            value = self.adb_command(f'getprop {prop}')
            if value:
                props[prop.split('.')[-1]] = value
        
        return props
    
    def get_battery_info(self) -> Dict[str, Any]:
        """Информация о батарее"""
        info = {}
        
        # Уровень заряда
        level = self.adb_command('dumpsys battery | grep level')
        if level:
            info['level'] = int(level.split(':')[1].strip())
        
        # Статус зарядки
        status = self.adb_command('dumpsys battery | grep status')
        if status:
            status_map = {
                '1': 'unknown',
                '2': 'charging',
                '3': 'discharging',
                '4': 'not charging',
                '5': 'full'
            }
            status_code = status.split(':')[1].strip()
            info['status'] = status_map.get(status_code, 'unknown')
        
        # Температура
        temp = self.adb_command('dumpsys battery | grep temperature')
        if temp:
            info['temperature'] = int(temp.split(':')[1].strip()) / 10
        
        return info
    
    def get_network_info_android(self) -> Dict[str, Any]:
        """Сетевая информация для Android"""
        info = {}
        
        # Wi-Fi информация
        wifi_info = self.adb_command('dumpsys wifi | grep "SSID:"')
        if wifi_info:
            info['wifi_ssid'] = wifi_info.split('SSID:')[1].strip()
        
        # IP адрес
        ip = self.adb_command('ip addr show wlan0 | grep inet')
        if ip:
            import re
            match = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', ip)
            if match:
                info['ip_address'] = match.group(1)
        
        return info
    
    def get_installed_apps(self) -> list:
        """Список установленных приложений"""
        packages = self.adb_command('pm list packages -3')
        if packages:
            return [pkg.replace('package:', '') for pkg in packages.split('\n') if pkg]
        return []
    
    def get_storage_info_android(self) -> Dict[str, Any]:
        """Информация о хранилище"""
        info = {}
        
        # Внутренняя память
        df = self.adb_command('df /data')
        if df:
            lines = df.split('\n')
            if len(lines) > 1:
                parts = lines[1].split()
                if len(parts) >= 4:
                    info['internal_total'] = parts[1]
                    info['internal_used'] = parts[2]
                    info['internal_free'] = parts[3]
        
        # SD карта
        sdcard = self.adb_command('df /sdcard')
        if sdcard:
            lines = sdcard.split('\n')
            if len(lines) > 1:
                parts = lines[1].split()
                if len(parts) >= 4:
                    info['sdcard_total'] = parts[1]
                    info['sdcard_used'] = parts[2]
                    info['sdcard_free'] = parts[3]
        
        return info
    
    def get_sensor_info(self) -> list:
        """Информация о сенсорах"""
        sensors = []
        
        sensor_list = self.adb_command('dumpsys sensorservice | grep -A 1 "Sensor:"')
        if sensor_list:
            import re
            for line in sensor_list.split('\n'):
                match = re.search(r'Sensor: (\w+).*?type=(\d+)', line)
                if match:
                    sensors.append({
                        'name': match.group(1),
                        'type': match.group(2)
                    })
        
        return sensors
    
    def get_display_info(self) -> Dict[str, Any]:
        """Информация о дисплее"""
        info = {}
        
        # Разрешение
        size = self.adb_command('wm size')
        if size:
            info['resolution'] = size.replace('Physical size: ', '').strip()
        
        # Плотность пикселей
        density = self.adb_command('wm density')
        if density:
            info['density'] = density.replace('Physical density: ', '').strip()
        
        return info