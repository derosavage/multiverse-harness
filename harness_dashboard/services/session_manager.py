import uuid
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional, Dict, Any


@dataclass
class Session:
    id: str
    name: str
    status: str = 'idle'
    channels: int = 0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    created: str = ''
    last_activity: str = ''
    config: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def update_activity(self):
        self.last_activity = datetime.now().strftime('%Y-%m-%d %H:%M:%S')


class SessionManager:
    """Manages harness sessions and configs."""

    def __init__(self):
        self._sessions: Dict[str, Session] = {}
        self._configs: Dict[str, Dict[str, Any]] = {}
        self._initialize_default_sessions()
        self._initialize_default_configs()

    def _initialize_default_sessions(self):
        default_sessions = [
            {
                'name': 'Production API',
                'status': 'active',
                'channels': 12,
                'cpu_usage': 34.5,
                'memory_usage': 2.4,
            },
            {
                'name': 'Development Env',
                'status': 'idle',
                'channels': 5,
                'cpu_usage': 12.3,
                'memory_usage': 1.1,
            },
            {
                'name': 'Testing Suite',
                'status': 'processing',
                'channels': 8,
                'cpu_usage': 67.8,
                'memory_usage': 3.2,
            },
        ]

        for sess_data in default_sessions:
            session = Session(
                id=f'sess_{uuid.uuid4().hex[:8]}',
                created=datetime.now().strftime('%Y-%m-%d %H:%M'),
                last_activity='Just now',
                **sess_data,
            )
            self._sessions[session.id] = session

    def _initialize_default_configs(self):
        self._configs = {
            'cfg_1': {
                'id': 'cfg_1',
                'name': 'Primary Harness',
                'description': 'Main production configuration',
                'type': 'harness',
                'lastModified': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'status': 'active',
                'data': {
                    'channels': {'max': 50, 'timeout': 30000},
                    'retries': {'maxAttempts': 3, 'backoff': 'exponential'},
                    'logging': {'level': 'info', 'format': 'json'},
                },
            },
            'cfg_2': {
                'id': 'cfg_2',
                'name': 'Development Override',
                'description': 'Local development settings',
                'type': 'override',
                'lastModified': '2024-01-14 09:15',
                'status': 'draft',
                'data': {
                    'channels': {'max': 10, 'timeout': 5000},
                    'retries': {'maxAttempts': 1, 'backoff': 'linear'},
                    'logging': {'level': 'debug', 'format': 'text'},
                },
            },
        }

    def get_all_sessions(self) -> List[Session]:
        return list(self._sessions.values())

    def get_session(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def create_session(self, name: str) -> Session:
        session = Session(
            id=f'sess_{uuid.uuid4().hex[:8]}',
            name=name,
            created=datetime.now().strftime('%Y-%m-%d %H:%M'),
            last_activity='Just now',
        )
        self._sessions[session.id] = session
        return session

    def delete_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def perform_action(self, session_id: str, action: str) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            return {'success': False, 'error': 'Session not found'}

        action_results = {
            'start': {'status': 'active', 'message': 'Session started'},
            'stop': {'status': 'stopped', 'message': 'Session stopped'},
            'pause': {'status': 'idle', 'message': 'Session paused'},
            'restart': {'status': 'processing', 'message': 'Session restarting...'},
            'reset': {'status': 'idle', 'message': 'Session reset to default state'},
        }

        if action in action_results:
            session.status = action_results[action]['status']
            session.update_activity()
            return {
                'success': True,
                'message': action_results[action]['message'],
                'session': session.to_dict(),
            }

        return {'success': False, 'error': f'Unknown action: {action}'}

    def get_all_configs(self) -> List[Dict[str, Any]]:
        return list(self._configs.values())

    def get_config(self, config_id: str) -> Optional[Dict[str, Any]]:
        return self._configs.get(config_id)

    def save_config(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        config_id = config_data.get('id') or f'cfg_{uuid.uuid4().hex[:8]}'
        config_data['id'] = config_id
        config_data['lastModified'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        self._configs[config_id] = config_data
        return {'success': True, 'config': config_data}

    def update_config(self, config_id: str, config_data: Dict[str, Any]) -> Dict[str, Any]:
        if config_id in self._configs:
            self._configs[config_id].update(config_data)
            self._configs[config_id]['lastModified'] = datetime.now().strftime('%Y-%m-%d %H:%M')
            return {'success': True, 'config': self._configs[config_id]}
        return {'success': False, 'error': 'Config not found'}

    def delete_config(self, config_id: str) -> Dict[str, Any]:
        if config_id in self._configs:
            del self._configs[config_id]
            return {'success': True}
        return {'success': False, 'error': 'Config not found'}

    def process_command(self, message: str) -> Dict[str, Any]:
        message = (message or '').lower().strip()

        if 'list sessions' in message or 'show sessions' in message:
            sessions = self.get_all_sessions()
            content = f"📋 Active Sessions ({len(sessions)}):\n" + "\n".join(
                [f"• {s.name} ({s.status})" for s in sessions]
            )
            return {'type': 'success', 'content': content}

        if message == 'status' or 'status' in message:
            sessions = self.get_all_sessions()
            active = sum(1 for s in sessions if s.status == 'active')
            return {
                'type': 'info',
                'content': f"System Status:\n• Total Sessions: {len(sessions)}\n• Active: {active}\n• Idle: {len(sessions) - active}",
            }

        if 'help' in message:
            return {
                'type': 'info',
                'content': """Available Commands:\n• list sessions - Show all active sessions\n• status - Display system status\n• create session <name> - Create new session\n• delete session <id> - Delete a session\n• restart <session_id> - Restart a session\n• config - View configurations\n• health - Check system health""",
            }

        if 'create session' in message:
            name = message.replace('create session', '').strip() or f'Session_{int(time.time())}'
            session = self.create_session(name)
            return {'type': 'success', 'content': f"✅ Created session: {name} [{session.id}]"}

        return {
            'type': 'info',
            'content': f"Processing: {message}\n✅ Command received. Use 'help' for available commands.",
        }

