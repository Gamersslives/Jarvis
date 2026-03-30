"""
Device capabilities detection module
"""

import platform
import os
import subprocess
from typing import Dict, Any, List

class DeviceCapabilities:
    def __init__(self):
        self.system = platform.system()
        self.capabilities = self.detect_all()
        
    def detect_all(self) -> Dict[str, Any]:
        """Detect all device capabilities"""
        return {
            'hardware': self.detect_hardware(),
            'software': self.detect_software(),
            'network': self.detect_network(),
            'multimedia': self.detect_multimedia(),
            'security': self.detect_security()
        }
    
    def detect_hardware(self) -> Dict[str, bool]:
        """Detect hardware capabilities"""
        caps = {
            'camera': self.check_camera(),
            'microphone': self.check_microphone(),
            'speakers': self.check_speakers(),
            'bluetooth': self.check_bluetooth(),
            'wifi': self.check_wifi(),
            'gps': self.check_gps(),
            'touchscreen': self.check_touchscreen(),
            'fingerprint': self.check_fingerprint(),
            'accelerometer': self.check_sensor('accelerometer'),
            'gyroscope': self.check_sensor('gyroscope'),
            'light_sensor': self.check_sensor('light'),
            'proximity': self.check_sensor('proximity')
        }
        return caps
    
    def detect_software(self) -> Dict[str, bool]:
        """Detect software capabilities"""
        return {
            'voice_recognition': True,  # Always true if we have microphone
            'face_recognition': self.check_face_recognition(),
            'ocr': self.check_ocr(),
            'text_to_speech': True,  # Always true
            'speech_to_text': True,  # Always true
            'object_detection': self.check_tensorflow(),
            'natural_language': True  # Always true (using LLM)
        }
    
    def detect_network(self) -> Dict[str, bool]:
        """Detect network capabilities"""
        return {
            'internet': self.check_internet(),
            'local_network': self.check_local_network(),
            'bluetooth': self.check_bluetooth(),
            'nfc': self.check_nfc()
        }
    
    def detect_multimedia(self) -> Dict[str, bool]:
        """Detect multimedia capabilities"""
        return {
            'audio_playback': True,
            'audio_recording': self.check_microphone(),
            'video_playback': True,
            'video_recording': self.check_camera(),
            'screen_capture': True,
            'image_capture': self.check_camera()
        }
    
    def detect_security(self) -> Dict[str, bool]:
        """Detect security capabilities"""
        return {
            'biometric': self.check_biometric(),
            'encryption': True,
            'secure_boot': self.check_secure_boot(),
            'antivirus': self.check_antivirus()
        }
    
    # Detection methods
    def check_camera(self) -> bool:
        """Check if camera is available"""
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
        """Check if microphone is available"""
        try:
            import pyaudio
            p = pyaudio.PyAudio()
            info = p.get_host_api_info(0)
            if info.get('maxInputChannels') > 0:
                return True
        except:
            pass
        return False
    
    def check_speakers(self) -> bool:
        """Check if speakers are available"""
        # Assume speakers available on all devices
        return True
    
    def check_bluetooth(self) -> bool:
        """Check Bluetooth availability"""
        try:
            import bluetooth
            return bluetooth.discover_devices(duration=1, lookup_names=False) is not None
        except:
            return False
    
    def check_wifi(self) -> bool:
        """Check WiFi availability"""
        if self.system == 'Windows':
            try:
                result = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], 
                                      capture_output=True, text=True)
                return 'SSID' in result.stdout
            except:
                pass
        return True  # Assume WiFi is available
    
    def check_gps(self) -> bool:
        """Check GPS availability"""
        if self.system == 'Windows':
            try:
                import win32com.client
                wmi = win32com.client.GetObject("winmgmts:")
                for sensor in wmi.InstancesOf("Win32_Sensor"):
                    if 'GPS' in sensor.Name:
                        return True
            except:
                pass
        return False
    
    def check_touchscreen(self) -> bool:
        """Check touchscreen availability"""
        if self.system == 'Windows':
            try:
                import ctypes
                return ctypes.windll.user32.GetSystemMetrics(0x4E) != 0
            except:
                pass
        return False
    
    def check_fingerprint(self) -> bool:
        """Check fingerprint sensor availability"""
        # Simplified - would need platform-specific detection
        return False
    
    def check_sensor(self, sensor_type: str) -> bool:
        """Check specific sensor availability"""
        # Simplified sensor detection
        return False
    
    def check_face_recognition(self) -> bool:
        """Check if face recognition is available"""
        try:
            import face_recognition
            return True
        except:
            return False
    
    def check_ocr(self) -> bool:
        """Check if OCR is available"""
        try:
            import pytesseract
            return True
        except:
            return False
    
    def check_tensorflow(self) -> bool:
        """Check if TensorFlow is available"""
        try:
            import tensorflow as tf
            return True
        except:
            return False
    
    def check_internet(self) -> bool:
        """Check internet connectivity"""
        try:
            import socket
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except:
            return False
    
    def check_local_network(self) -> bool:
        """Check local network connectivity"""
        try:
            import socket
            socket.gethostbyname(socket.gethostname())
            return True
        except:
            return False
    
    def check_nfc(self) -> bool:
        """Check NFC availability"""
        # Simplified - would need platform-specific detection
        return False
    
    def check_biometric(self) -> bool:
        """Check biometric authentication availability"""
        return self.check_fingerprint() or self.check_face_recognition()
    
    def check_secure_boot(self) -> bool:
        """Check secure boot status"""
        if self.system == 'Windows':
            try:
                result = subprocess.run(['powershell', 'Confirm-SecureBootUEFI'], 
                                      capture_output=True, text=True)
                return 'True' in result.stdout
            except:
                pass
        return False
    
    def check_antivirus(self) -> bool:
        """Check if antivirus is installed"""
        if self.system == 'Windows':
            try:
                import wmi
                c = wmi.WMI()
                for product in c.Win32_Product():
                    if 'antivirus' in product.Name.lower():
                        return True
            except:
                pass
        return False
    
    def get_summary(self) -> Dict[str, Any]:
        """Get capabilities summary"""
        return {
            'has_camera': self.capabilities['hardware']['camera'],
            'has_microphone': self.capabilities['hardware']['microphone'],
            'has_bluetooth': self.capabilities['hardware']['bluetooth'],
            'has_internet': self.capabilities['network']['internet'],
            'can_biometric': self.capabilities['security']['biometric'],
            'total_capabilities': sum([
                sum(v.values()) for v in self.capabilities.values() if isinstance(v, dict)
            ])
        }