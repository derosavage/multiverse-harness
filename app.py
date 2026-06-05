import json
import threading
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS

from config import config
from services.session_manager import SessionManager
from services.channel_monitor import ChannelMonitor
from services.health_checker import HealthChecker

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'default')])

# Initialize extensions
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialize services
session_manager = SessionManager()
channel_monitor = ChannelMonitor()
health_checker = HealthChecker()

# Store connected clients
connected_clients = set()


# ============================================================================
# Web Routes
# ============================================================================

@app.route('/')
def index():
    """Main dashboard view"""
    return render_template('index.html')


@app.route('/chat')
def chat():
    """Chat interface view"""
    return render_template('chat.html')


@app.route('/sessions')
def sessions():
    """Session management view"""
    return render_template('sessions.html')


@app.route('/channels')
def channels():
    """Channel monitoring view"""
    return render_template('channels.html')


@app.route('/config')
def config_page():
    """Configuration management view"""
    return render_template('config.html')


@app.route('/health')
def health():
    """Health status view"""
    return render_template('health.html')


# ============================================================================
# API Routes - Sessions
# ============================================================================

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    """Get all sessions"""
    sessions = session_manager.get_all_sessions()
    return jsonify({
        'success': True,
        'sessions': [s.to_dict() for s in sessions]
    })


@app.route('/api/sessions', methods=['POST'])
def create_session():
    """Create a new session"""
    data = request.get_json()
    name = data.get('name', f'Session_{int(time.time())}')
    
    new_session = session_manager.create_session(name)
    return jsonify({
        'success': True,
        'session': new_session.to_dict()
    }), 201


@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get session by ID"""
    session = session_manager.get_session(session_id)
    if session:
        return jsonify({
            'success': True,
            'session': session.to_dict()
        })
    return jsonify({
        'success': False,
        'error': 'Session not found'
    }), 404


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    """Delete a session"""
    success = session_manager.delete_session(session_id)
    if success:
        return jsonify({'success': True})
    return jsonify({
        'success': False,
        'error': 'Session not found'
    }), 404


@app.route('/api/sessions/<session_id>/action', methods=['POST'])
def session_action(session_id):
    """Perform action on session"""
    data = request.get_json()
    action = data.get('action')
    
    result = session_manager.perform_action(session_id, action)
    return jsonify(result)


# ============================================================================
# API Routes - Channels
# ============================================================================

@app.route('/api/channels', methods=['GET'])
def get_channels():
    """Get all channels"""
    status_filter = request.args.get('status', 'all')
    channels = channel_monitor.get_all_channels(status_filter)
    return jsonify({
        'success': True,
        'channels': [c.to_dict() for c in channels],
        'stats': channel_monitor.get_stats()
    })


@app.route('/api/channels/<channel_id>', methods=['GET'])
def get_channel(channel_id):
    """Get channel by ID"""
    channel = channel_monitor.get_channel(channel_id)
    if channel:
        return jsonify({
            'success': True,
            'channel': channel.to_dict()
        })
    return jsonify({
        'success': False,
        'error': 'Channel not found'
    }), 404


@app.route('/api/channels/<channel_id>/restart', methods=['POST'])
def restart_channel(channel_id):
    """Restart a channel"""
    result = channel_monitor.restart_channel(channel_id)
    return jsonify(result)


# ============================================================================
# API Routes - Configuration
# ============================================================================

@app.route('/api/configs', methods=['GET'])
def get_configs():
    """Get all configurations"""
    configs = session_manager.get_all_configs()
    return jsonify({
        'success': True,
        'configs': configs
    })


@app.route('/api/configs', methods=['POST'])
def create_config():
    """Create a new configuration"""
    data = request.get_json()
    result = session_manager.save_config(data)
    return jsonify(result)


@app.route('/api/configs/<config_id>', methods=['GET'])
def get_config(config_id):
    """Get configuration by ID"""
    config = session_manager.get_config(config_id)
    if config:
        return jsonify({
            'success': True,
            'config': config
        })
    return jsonify({
        'success': False,
        'error': 'Config not found'
    }), 404


@app.route('/api/configs/<config_id>', methods=['PUT'])
def update_config(config_id):
    """Update configuration"""
    data = request.get_json()
    result = session_manager.update_config(config_id, data)
    return jsonify(result)


@app.route('/api/configs/<config_id>', methods=['DELETE'])
def delete_config(config_id):
    """Delete configuration"""
    result = session_manager.delete_config(config_id)
    return jsonify(result)


# ============================================================================
# API Routes - Health
# ============================================================================

@app.route('/api/health', methods=['GET'])
def get_health():
    """Get system health status"""
    health_data = health_checker.get_health_status()
    return jsonify({
        'success': True,
        'health': health_data
    })


@app.route('/api/health/detailed', methods=['GET'])
def get_detailed_health():
    """Get detailed health information"""
    health_data = health_checker.get_detailed_health()
    return jsonify({
        'success': True,
        'health': health_data
    })


# ============================================================================
# API Routes - Chat
# ============================================================================

@app.route('/api/chat/send', methods=['POST'])
def send_message():
    """Send a chat message"""
    data = request.get_json()
    message = data.get('message', '')
    
    # Process message and get response
    response = session_manager.process_command(message)
    
    return jsonify({
        'success': True,
        'response': response
    })


# ============================================================================
# WebSocket Events
# ============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    client_id = request.sid
    connected_clients.add(client_id)
    print(f'Client connected: {client_id}')
    
    # Send initial data
    emit('connected', {
        'client_id': client_id,
        'timestamp': datetime.now().isoformat()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    client_id = request.sid
    connected_clients.discard(client_id)
    print(f'Client disconnected: {client_id}')


@socketio.on('join_session')
def handle_join_session(data):
    """Join a session room for real-time updates"""
    session_id = data.get('session_id')
    if session_id:
        room = f'session_{session_id}'
        join_room(room)
        emit('joined', {'room': room})


@socketio.on('leave_session')
def handle_leave_session(data):
    """Leave a session room"""
    session_id = data.get('session_id')
    if session_id:
        room = f'session_{session_id}'
        leave_room(room)


@socketio.on('subscribe_channels')
def handle_subscribe_channels():
    """Subscribe to channel updates"""
    join_room('channels')


@socketio.on('unsubscribe_channels')
def handle_unsubscribe_channels():
    """Unsubscribe from channel updates"""
    leave_room('channels')


# ============================================================================
# Background Tasks
# ============================================================================

def emit_channel_updates():
    """Background task to emit channel updates"""
    while True:
        socketio.sleep(5)
        channels = channel_monitor.get_all_channels()
        socketio.emit('channel_update', {
            'channels': [c.to_dict() for c in channels],
            'stats': channel_monitor.get_stats(),
            'timestamp': datetime.now().isoformat()
        }, room='channels')


def emit_health_updates():
    """Background task to emit health updates"""
    while True:
        socketio.sleep(10)
        health = health_checker.get_health_status()
        socketio.emit('health_update', {
            'health': health,
            'timestamp': datetime.now().isoformat()
        })


def emit_session_updates():
    """Background task to emit session updates"""
    while True:
        socketio.sleep(3)
        sessions = session_manager.get_all_sessions()
        for sess in sessions:
            room = f'session_{sess.id}'
            socketio.emit('session_update', {
                'session': sess.to_dict(),
                'timestamp': datetime.now().isoformat()
            }, room=room)


# Register background tasks
socketio.start_background_task(emit_channel_updates)
socketio.start_background_task(emit_health_updates)
socketio.start_background_task(emit_session_updates)


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Resource not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🦞  OpenClaw Harness Dashboard - Python Edition       ║
    ║                                                           ║
    ║   Starting server on http://0.0.0.0:5000                  ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    socketio.run(
        app,
        host='0.0.0.0',
        port=5000,
        debug=True,
        allow_unsafe_werkzeug=True
    )
