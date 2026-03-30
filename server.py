#!/usr/bin/env python3
"""
JARVIS Self-Modifying AI Assistant Server
"""

import os
import sys
import json
import threading
from flask import Flask, request, jsonify
from flask_socketio import SocketIO, emit
import logging

# Добавляем пути для импорта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.brain import SelfModifyingBrain
from core.voice import VoiceHandler
from core.executor import CommandExecutor
from core.security import SecurityManager
from device.info_collector import DeviceInfoCollector

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class JarvisServer:
    def __init__(self, config_file='config.json'):
        # Загрузка конфигурации
        self.config = self.load_config(config_file)
        
        # Инициализация компонентов
        self.brain = SelfModifyingBrain(api_key=self.config.get('api_key'))
        self.voice = VoiceHandler()
        self.executor = CommandExecutor()
        self.security = SecurityManager()
        self.device_info = DeviceInfoCollector()
        
        # Flask приложение
        self.app = Flask(__name__)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # Настройка маршрутов
        self.setup_routes()
        
        # Информация об устройстве
        self.system_info = self.device_info.collect_all()
        logger.info(f"System info collected: {json.dumps(self.system_info, indent=2)}")
        
    def load_config(self, config_file):
        """Загрузка конфигурации"""
        default_config = {
            'api_key': 'sk-8f4716eea63644dd8a2045677865032d',  # ← замени на свой ключ
            'host': '0.0.0.0',
            'port': 5000,
            'debug': False,
            'voice_language': 'ru',
            'max_modifications_per_session': 10
        }
        
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                # Объединяем с default_config, чтобы все поля были
                config = {**default_config, **loaded_config}
        else:
            config = default_config
            # Создаем конфиг по умолчанию
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=2)
        
        # Проверяем что ключ не дефолтный
        if config['api_key'] == 'YOUR_DEEPSEEK_API_KEY':
            print("⚠️  WARNING: Using default API key. Please set your key in config.json")
        
        return config
    
    def setup_routes(self):
        """Настройка маршрутов Flask"""
        
        @self.app.route('/')
        def index():
            return """
            <html>
                <head>
                    <title>JARVIS Self-Modifying AI</title>
                    <style>
                        body { font-family: Arial; margin: 40px; background: #0a0a0a; color: #00ff00; }
                        h1 { color: #00ff00; border-bottom: 2px solid #00ff00; }
                        .info { background: #1a1a1a; padding: 20px; border-radius: 10px; }
                        .status { color: #00ff00; font-weight: bold; }
                    </style>
                </head>
                <body>
                    <h1>🚀 JARVIS Self-Modifying AI Server</h1>
                    <div class="info">
                        <p>Status: <span class="status">RUNNING</span></p>
                        <p>Device: {}</p>
                        <p>Capabilities: {}</p>
                        <p>Version Control: ACTIVE</p>
                        <p>Self-Modification: ENABLED</p>
                    </div>
                </body>
            </html>
            """.format(
                self.system_info.get('system', {}).get('hostname', 'Unknown'),
                len(self.system_info.get('capabilities', {}))
            )
        
        @self.app.route('/api/info')
        def get_info():
            """Получение информации о системе"""
            return jsonify(self.system_info)
        
        @self.app.route('/api/versions')
        def get_versions():
            """Получение истории версий"""
            versions = self.brain.version_control.list_versions()
            return jsonify(versions)
        
        @self.app.route('/api/restore/<version_id>')
        def restore_version(version_id):
            """Восстановление версии"""
            success = self.brain.version_control.restore_version(version_id)
            return jsonify({'success': success})
        
        @self.socketio.on('connect')
        def handle_connect():
            """Обработка подключения клиента"""
            client_info = {
                'sid': request.sid,
                'address': request.remote_addr
            }
            logger.info(f"Client connected: {client_info}")
            emit('connected', {'status': 'connected', 'server_info': self.system_info})
        
        @self.socketio.on('command')
        def handle_command(data):
            """Обработка команд от клиента"""
            text = data.get('text', '')
            device = data.get('device', 'unknown')
            
            logger.info(f"Command from {device}: {text}")
            
            # Обработка через мозг
            response = self.brain.process_command(text)
            
            # Выполнение действия
            if response['action'] != 'chat':
                result = self.executor.execute(response['action'], response.get('params', {}))
                response['result'] = result
            
            # Отправка ответа
            emit('response', response)
            
            # Если это была команда само-модификации, обновляем информацию
            if self.brain.modification_in_progress:
                self.update_system_info()
        
        @self.socketio.on('stop_response')
        def handle_stop():
            """Остановка текущего ответа"""
            self.brain.stop_current_response()
            emit('response_stopped')
        
        @self.socketio.on('get_device_info')
        def handle_get_device_info():
            """Запрос информации об устройстве"""
            emit('device_info', self.system_info)
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Обработка отключения клиента"""
            logger.info(f"Client disconnected: {request.sid}")
    
    def update_system_info(self):
        """Обновление информации о системе после модификаций"""
        self.system_info = self.device_info.collect_all()
        logger.info("System info updated after modification")
        
        # Уведомляем всех клиентов
        self.socketio.emit('system_update', self.system_info)
    
    def run(self):
        """Запуск сервера"""
        logger.info("""
        ╔═══════════════════════════════════════════════════════════╗
        ║     JARVIS SELF-MODIFYING AI ASSISTANT v2.0              ║
        ║     by Tony Stark (with AI self-improvement)              ║
        ╚═══════════════════════════════════════════════════════════╝
        """)
        
        logger.info(f"Starting server on {self.config['host']}:{self.config['port']}")
        logger.info(f"Self-modification: ENABLED")
        logger.info(f"Version control: ACTIVE")
        logger.info(f"Device capabilities: {json.dumps(self.system_info.get('capabilities', {}), indent=2)}")
        
        self.socketio.run(
            self.app,
            host=self.config['host'],
            port=self.config['port'],
            debug=self.config['debug']
        )

if __name__ == '__main__':
    server = JarvisServer()
    server.run()