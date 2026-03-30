#!/usr/bin/env python3
"""
JARVIS Android Client - Universal app for phones, tablets, and smart watches
"""

import os
import sys
import json
import threading
import time
import socketio
import speech_recognition as sr
from datetime import datetime

# Android-specific imports
try:
    from android import activity, mActivity
    from android.permissions import request_permissions, Permission
    import androidhelper as android
    ANDROID = True
except ImportError:
    ANDROID = False
    # Emulation mode for testing
    class AndroidEmulator:
        def makeToast(self, text): print(f"[TOAST] {text}")
        def vibrate(self, ms): print(f"[VIBRATE] {ms}ms")
        def ttsSpeak(self, text): print(f"[TTS] {text}")
        def ttsStop(self): print("[TTS] Stopped")
        def getLastKnownLocation(self): return {'latitude': 55.7558, 'longitude': 37.6173}
        def toggleWifiState(self, state): print(f"[WIFI] {'ON' if state else 'OFF'}")
        def toggleBluetoothState(self, state): print(f"[BLUETOOTH] {'ON' if state else 'OFF'}")
        def setMediaVolume(self, level): print(f"[VOLUME] {level}%")
    android = AndroidEmulator()

import tkinter as tk
from tkinter import scrolledtext, messagebox, font
import queue

class JarvisUniversalClient:
    def __init__(self, server_url='http://192.168.1.100:5000'):
        # Core components
        self.sio = socketio.Client()
        self.server_url = server_url
        self.droid = android
        
        # Queues and threads
        self.message_queue = queue.Queue()
        self.is_speaking = False
        self.awaiting_confirmation = False
        self.pending_action = None
        
        # Device information
        self.device_info = self.collect_device_info()
        
        # GUI
        self.root = None
        self.text_area = None
        self.status_label = None
        
        # Setup
        self.request_permissions()
        self.setup_socket_handlers()
        
    def collect_device_info(self):
        """Collect comprehensive device information"""
        info = {
            'type': self.get_device_type(),
            'android_version': self.get_android_version(),
            'screen_size': self.get_screen_size(),
            'battery': self.get_battery_info(),
            'storage': self.get_storage_info(),
            'network': self.get_network_info(),
            'capabilities': self.get_capabilities()
        }
        return info
    
    def get_device_type(self):
        """Determine device type based on screen size"""
        try:
            if ANDROID:
                import jnius
                PythonActivity = jnius.autoclass('org.kivy.android.PythonActivity')
                context = PythonActivity.mActivity
                
                DisplayMetrics = jnius.autoclass('android.util.DisplayMetrics')
                metrics = DisplayMetrics()
                window_manager = context.getSystemService('window')
                display = window_manager.getDefaultDisplay()
                display.getMetrics(metrics)
                
                width = metrics.widthPixels
                
                if width < 400:
                    return 'smart_watch'
                elif width < 800:
                    return 'phone'
                else:
                    return 'tablet'
        except:
            pass
        return 'unknown'
    
    def get_android_version(self):
        """Get Android version"""
        try:
            if ANDROID:
                import jnius
                Build = jnius.autoclass('android.os.Build')
                return {
                    'release': Build.VERSION.RELEASE,
                    'sdk': Build.VERSION.SDK_INT,
                    'model': Build.MODEL,
                    'manufacturer': Build.MANUFACTURER
                }
        except:
            pass
        return {'release': 'unknown', 'sdk': 0}
    
    def get_screen_size(self):
        """Get screen dimensions"""
        try:
            if ANDROID:
                import jnius
                PythonActivity = jnius.autoclass('org.kivy.android.PythonActivity')
                context = PythonActivity.mActivity
                
                DisplayMetrics = jnius.autoclass('android.util.DisplayMetrics')
                metrics = DisplayMetrics()
                window_manager = context.getSystemService('window')
                display = window_manager.getDefaultDisplay()
                display.getMetrics(metrics)
                
                return {
                    'width': metrics.widthPixels,
                    'height': metrics.heightPixels,
                    'density': metrics.densityDpi
                }
        except:
            pass
        return {'width': 0, 'height': 0}
    
    def get_battery_info(self):
        """Get battery information"""
        try:
            if ANDROID:
                battery = self.droid.getBatteryState()
                return {
                    'level': battery.get('level', 0),
                    'temperature': battery.get('temperature', 0),
                    'charging': battery.get('plugged', 0) != 0
                }
        except:
            pass
        return {'level': 0, 'charging': False}
    
    def get_storage_info(self):
        """Get storage information"""
        try:
            import os
            stat = os.statvfs('/sdcard')
            return {
                'total': stat.f_blocks * stat.f_bsize,
                'free': stat.f_bavail * stat.f_bsize,
                'used': (stat.f_blocks - stat.f_bavail) * stat.f_bsize
            }
        except:
            pass
        return {'total': 0, 'free': 0}
    
    def get_network_info(self):
        """Get network information"""
        try:
            import socket
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            return {
                'hostname': hostname,
                'ip': local_ip,
                'connected': self.check_internet()
            }
        except:
            pass
        return {'connected': False}
    
    def get_capabilities(self):
        """Get device capabilities"""
        return {
            'can_call': ANDROID,
            'can_sms': ANDROID,
            'can_camera': self.check_camera(),
            'can_notifications': ANDROID,
            'can_apps': ANDROID,
            'can_location': ANDROID
        }
    
    def check_camera(self):
        """Check if camera is available"""
        try:
            if ANDROID:
                import jnius
                PythonActivity = jnius.autoclass('org.kivy.android.PythonActivity')
                context = PythonActivity.mActivity
                
                PackageManager = jnius.autoclass('android.content.pm.PackageManager')
                return context.getPackageManager().hasSystemFeature(
                    PackageManager.FEATURE_CAMERA
                )
        except:
            pass
        return False
    
    def check_internet(self):
        """Check internet connectivity"""
        try:
            import socket
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except:
            return False
    
    def request_permissions(self):
        """Request Android permissions"""
        if ANDROID:
            try:
                permissions = [
                    Permission.INTERNET,
                    Permission.RECORD_AUDIO,
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.ACCESS_FINE_LOCATION,
                    Permission.READ_CONTACTS,
                    Permission.CALL_PHONE,
                    Permission.SEND_SMS,
                    Permission.CAMERA
                ]
                request_permissions(permissions)
                self.show_notification("✅ Permissions granted")
            except Exception as e:
                print(f"Permission error: {e}")
    
    def setup_socket_handlers(self):
        """Setup Socket.IO handlers"""
        
        @self.sio.on('connect')
        def on_connect():
            self.update_status("Connected")
            self.show_notification("JARVIS connected")
            
            # Send device info to server
            self.sio.emit('device_info', self.device_info)
        
        @self.sio.on('response')
        def on_response(data):
            text = data.get('text', '')
            action = data.get('action', '')
            emotion = data.get('emotion', 'neutral')
            need_confirmation = data.get('need_confirmation', False)
            
            # Add to GUI
            self.message_queue.put(('jarvis', text))
            
            # Handle confirmation
            if need_confirmation:
                self.awaiting_confirmation = True
                self.pending_action = {
                    'action': action,
                    'params': data.get('params', {})
                }
                text = f"{text}\n\nPlease confirm this action."
            
            # Speak with emotion
            self.speak_with_emotion(text, emotion)
        
        @self.sio.on('system_update')
        def on_system_update(data):
            self.message_queue.put(('system', "🔄 System information updated"))
        
        @self.sio.on('command_result')
        def on_command_result(data):
            result = data.get('result', '')
            self.message_queue.put(('system', f"✅ {result}"))
        
        @self.sio.on('disconnect')
        def on_disconnect():
            self.update_status("Disconnected")
            self.message_queue.put(('system', "❌ Disconnected from server"))
    
    def speak_with_emotion(self, text, emotion='neutral'):
        """Speak text with emotional tone"""
        if self.is_speaking:
            self.droid.ttsStop()
        
        self.is_speaking = True
        
        # Add intonation markers
        if '?' in text:
            text = text.replace('?', '? (rising)')
        if '!' in text:
            text = text.replace('!', '! (excited)')
        
        # Speak
        self.droid.ttsSpeak(text)
        
        # Reset flag after speaking
        def reset_speaking():
            time.sleep(len(text) * 0.1)  # Rough estimate
            self.is_speaking = False
        
        threading.Thread(target=reset_speaking).start()
    
    def show_notification(self, text):
        """Show toast notification"""
        self.droid.makeToast(text)
        if 'error' not in text.lower():
            self.droid.vibrate(50)
    
    # ========== GUI METHODS ==========
    
    def setup_gui(self):
        """Create adaptive GUI based on device type"""
        self.root = tk.Tk()
        self.root.title(f"JARVIS - {self.device_info['type']}")
        
        # Adaptive window size
        if self.device_info['type'] == 'smart_watch':
            self.root.geometry("200x200")
            self.root.attributes('-fullscreen', True)
            font_size = 10
        elif self.device_info['type'] == 'phone':
            self.root.geometry("360x640")
            font_size = 12
        else:  # tablet
            self.root.geometry("800x480")
            font_size = 14
        
        # Configure colors
        self.root.configure(bg='#0a0a0a')
        
        # Main frame
        main_frame = tk.Frame(self.root, bg='#0a0a0a')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Header with device info
        header = tk.Frame(main_frame, bg='#1a1a1a', height=40)
        header.pack(fill=tk.X, pady=(0, 5))
        
        tk.Label(
            header,
            text=f"📱 {self.device_info['type'].upper()}",
            bg='#1a1a1a',
            fg='#00ff00',
            font=('Arial', font_size, 'bold')
        ).pack(side=tk.LEFT, padx=10)
        
        battery = self.device_info.get('battery', {})
        battery_text = f"🔋 {battery.get('level', 0)}%"
        if battery.get('charging'):
            battery_text += " ⚡"
        
        tk.Label(
            header,
            text=battery_text,
            bg='#1a1a1a',
            fg='#00ff00',
            font=('Arial', font_size)
        ).pack(side=tk.RIGHT, padx=10)
        
        # Chat area
        chat_frame = tk.Frame(main_frame, bg='#0a0a0a')
        chat_frame.pack(fill=tk.BOTH, expand=True)
        
        self.text_area = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            bg='#1a1a1a',
            fg='#00ff00',
            insertbackground='#00ff00',
            font=('Courier', font_size),
            height=15
        )
        self.text_area.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_label = tk.Label(
            main_frame,
            text="Status: Ready",
            bg='#1a1a1a',
            fg='#00ff00',
            font=('Arial', font_size-1)
        )
        self.status_label.pack(fill=tk.X, pady=(5, 0))
        
        # Button frame
        button_frame = tk.Frame(main_frame, bg='#0a0a0a')
        button_frame.pack(fill=tk.X, pady=5)
        
        # Adaptive button sizes
        button_width = 15 if self.device_info['type'] != 'smart_watch' else 8
        
        tk.Button(
            button_frame,
            text="🎤 Speak",
            command=self.start_listening,
            bg='#00aa00',
            fg='white',
            font=('Arial', font_size-1),
            width=button_width
        ).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        
        tk.Button(
            button_frame,
            text="⏹️ Stop",
            command=self.stop_speaking,
            bg='#aa0000',
            fg='white',
            font=('Arial', font_size-1),
            width=button_width
        ).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        
        tk.Button(
            button_frame,
            text="🔊 Volume",
            command=self.show_volume_control,
            bg='#0000aa',
            fg='white',
            font=('Arial', font_size-1),
            width=button_width
        ).pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
        
        # Quick commands for watches
        if self.device_info['type'] == 'smart_watch':
            quick_frame = tk.Frame(main_frame, bg='#0a0a0a')
            quick_frame.pack(fill=tk.X, pady=2)
            
            for cmd in ["Time", "Battery", "Call"]:
                tk.Button(
                    quick_frame,
                    text=cmd,
                    command=lambda c=cmd: self.quick_command(c),
                    bg='#2a2a2a',
                    fg='#00ff00',
                    font=('Arial', font_size-2)
                ).pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        
        # Start message processing
        self.process_queue()
        
        # Welcome message
        self.message_queue.put(('system', "🤖 JARVIS initialized"))
        self.message_queue.put(('system', f"📱 Device: {self.device_info['type']}"))
        
        # Connect to server
        self.connect_to_server()
    
    def show_volume_control(self):
        """Show volume control dialog"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Volume Control")
        dialog.geometry("300x150")
        dialog.configure(bg='#0a0a0a')
        
        tk.Label(
            dialog,
            text="Set Volume Level",
            bg='#0a0a0a',
            fg='#00ff00',
            font=('Arial', 14)
        ).pack(pady=10)
        
        volume_var = tk.IntVar(value=50)
        
        scale = tk.Scale(
            dialog,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=volume_var,
            bg='#1a1a1a',
            fg='#00ff00',
            length=200
        )
        scale.pack(pady=10)
        
        tk.Button(
            dialog,
            text="Set",
            command=lambda: self.set_volume(volume_var.get(), dialog),
            bg='#00aa00',
            fg='white'
        ).pack(pady=5)
    
    def set_volume(self, level, dialog):
        """Set device volume"""
        self.droid.setMediaVolume(level)
        self.show_notification(f"Volume set to {level}%")
        dialog.destroy()
    
    def quick_command(self, cmd):
        """Quick command for smart watches"""
        if cmd == "Time":
            now = datetime.now().strftime("%H:%M")
            self.message_queue.put(('jarvis', f"Current time: {now}"))
        elif cmd == "Battery":
            battery = self.device_info.get('battery', {})
            level = battery.get('level', 0)
            self.message_queue.put(('jarvis', f"Battery: {level}%"))
        elif cmd == "Call":
            self.start_listening()
    
    def connect_to_server(self):
        """Connect to JARVIS server"""
        def connect():
            try:
                self.sio.connect(self.server_url)
                self.update_status(f"Connected to {self.server_url}")
            except:
                self.update_status("Connection failed")
                self.message_queue.put(('system', f"❌ Cannot connect to {self.server_url}"))
        
        threading.Thread(target=connect).start()
    
    def update_status(self, status):
        """Update status bar"""
        if self.status_label:
            self.status_label.config(text=f"Status: {status}")
    
    def process_queue(self):
        """Process message queue"""
        try:
            while True:
                msg_type, msg = self.message_queue.get_nowait()
                
                if msg_type == 'jarvis':
                    self.text_area.insert(tk.END, f"\n🤖 JARVIS: {msg}\n")
                elif msg_type == 'system':
                    self.text_area.insert(tk.END, f"\nℹ️ {msg}\n")
                
                self.text_area.see(tk.END)
                
        except queue.Empty:
            pass
        
        if self.root:
            self.root.after(100, self.process_queue)
    
    def start_listening(self):
        """Start voice recognition"""
        self.update_status("Listening...")
        self.droid.vibrate(100)
        
        def listen():
            r = sr.Recognizer()
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source)
                
                try:
                    audio = r.listen(source, timeout=5, phrase_time_limit=5)
                    text = r.recognize_google(audio, language="ru-RU")
                    
                    self.text_area.insert(tk.END, f"\n👤 You: {text}\n")
                    
                    # Send to server
                    self.sio.emit('command', {
                        'text': text,
                        'device': self.device_info['type'],
                        'device_info': self.device_info
                    })
                    
                    self.update_status("Command sent")
                    
                except sr.UnknownValueError:
                    self.update_status("Could not understand")
                except sr.RequestError:
                    self.update_status("Recognition service error")
                except Exception as e:
                    self.update_status(f"Error: {str(e)}")
        
        threading.Thread(target=listen).start()
    
    def stop_speaking(self):
        """Stop current speech"""
        self.is_speaking = False
        self.droid.ttsStop()
        self.sio.emit('stop_response')
        self.update_status("Stopped")
    
    def run(self):
        """Run the application"""
        self.setup_gui()
        self.root.mainloop()

# ========== MAIN ==========
if __name__ == '__main__':
    # Get server IP
    if len(sys.argv) > 1:
        server_ip = sys.argv[1]
    else:
        # Try to find server automatically
        import socket
        try:
            # Try common local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            server_ip = local_ip
        except:
            server_ip = input("Enter JARVIS server IP: ")
    
    # Create and run client
    client = JarvisUniversalClient(f'http://{server_ip}:5000')
    client.run()