import asyncio
import os
import time
from datetime import datetime

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room

from .config import config
from .services.session_manager import SessionManager
from .services.channel_monitor import ChannelMonitor
from .services.health_checker import HealthChecker
from .services.gwen_bridge import get_agent, GwenStreamingChat, switch_provider, get_provider_info, list_providers as list_provider_names
from .services.gwen_bridge import caveman_get_config, caveman_list_levels, caveman_format_stats


# Initialize Flask app
app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'default')])

# Initialize extensions
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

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
    return render_template('index.html')


@app.route('/chat')
def chat():
    return render_template('chat.html')


@app.route('/sessions')
def sessions():
    return render_template('sessions.html')


@app.route('/channels')
def channels():
    return render_template('channels.html')


@app.route('/config')
def config_page():
    return render_template('config.html')


@app.route('/health')
def health():
    return render_template('health.html')


# ============================================================================
# API Routes - Sessions
# ============================================================================

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    sessions = session_manager.get_all_sessions()
    return jsonify({'success': True, 'sessions': [s.to_dict() for s in sessions]})


@app.route('/api/sessions', methods=['POST'])
def create_session():
    data = request.get_json() or {}
    name = data.get('name') or f'Session_{int(time.time())}'
    new_session = session_manager.create_session(name)
    return jsonify({'success': True, 'session': new_session.to_dict()}), 201


@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session(session_id):
    session = session_manager.get_session(session_id)
    if session:
        return jsonify({'success': True, 'session': session.to_dict()})
    return jsonify({'success': False, 'error': 'Session not found'}), 404


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    success = session_manager.delete_session(session_id)
    if success:
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Session not found'}), 404


@app.route('/api/sessions/<session_id>/action', methods=['POST'])
def session_action(session_id):
    data = request.get_json() or {}
    action = data.get('action') or ''
    return jsonify(session_manager.perform_action(session_id, action))



# ============================================================================
# API Routes - Channels
# ============================================================================

@app.route('/api/channels', methods=['GET'])
def get_channels():
    status_filter = request.args.get('status', 'all')
    channels = channel_monitor.get_all_channels(status_filter)
    return jsonify({
        'success': True,
        'channels': [c.to_dict() for c in channels],
        'stats': channel_monitor.get_stats(),
    })


@app.route('/api/channels/<channel_id>', methods=['GET'])
def get_channel(channel_id):
    channel = channel_monitor.get_channel(channel_id)
    if channel:
        return jsonify({'success': True, 'channel': channel.to_dict()})
    return jsonify({'success': False, 'error': 'Channel not found'}), 404


@app.route('/api/channels/<channel_id>/restart', methods=['POST'])
def restart_channel(channel_id):
    return jsonify(channel_monitor.restart_channel(channel_id))


# ============================================================================
# API Routes - Configuration
# ============================================================================

@app.route('/api/configs', methods=['GET'])
def get_configs():
    configs = session_manager.get_all_configs()
    return jsonify({'success': True, 'configs': configs})


@app.route('/api/configs', methods=['POST'])
def create_config():
    data = request.get_json() or {}
    return jsonify(session_manager.save_config(data))


@app.route('/api/configs/<config_id>', methods=['GET'])
def get_config(config_id):
    cfg = session_manager.get_config(config_id)
    if cfg:
        return jsonify({'success': True, 'config': cfg})
    return jsonify({'success': False, 'error': 'Config not found'}), 404


@app.route('/api/configs/<config_id>', methods=['PUT'])
def update_config(config_id):
    data = request.get_json() or {}
    return jsonify(session_manager.update_config(config_id, data))


@app.route('/api/configs/<config_id>', methods=['DELETE'])
def delete_config(config_id):
    return jsonify(session_manager.delete_config(config_id))


# ============================================================================
# API Routes - Health
# ============================================================================

@app.route('/api/health', methods=['GET'])
def get_health():
    health_data = health_checker.get_health_status()
    return jsonify({'success': True, 'health': health_data})


@app.route('/api/health/detailed', methods=['GET'])
def get_detailed_health():
    health_data = health_checker.get_detailed_health()
    return jsonify({'success': True, 'health': health_data})


# ============================================================================
# API Routes - Provider
# ============================================================================

@app.route('/api/provider', methods=['GET'])
def get_current_provider():
    """Get current LLM provider info."""
    try:
        info = get_provider_info()
        return jsonify({'success': True, 'provider': info})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/provider/switch', methods=['POST'])
def change_provider():
    """Switch to a different LLM provider."""
    data = request.get_json() or {}
    provider_name = data.get('provider', '').strip().lower()
    if not provider_name:
        return jsonify({'success': False, 'error': 'Provider name required'}), 400
    try:
        cfg = switch_provider(provider_name)
        return jsonify({
            'success': True,
            'provider': {
                'provider': cfg.provider,
                'model': cfg.model,
                'base_url': cfg.base_url,
            }
        })
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# API Routes - Caveman Mode
# ============================================================================

@app.route('/api/caveman', methods=['GET'])
def get_caveman_status():
    """Get current caveman mode status."""
    cfg = caveman_get_config()
    return jsonify({
        'success': True,
        'caveman': {
            'level': cfg.level,
            'levels': caveman_list_levels(),
            'stats': caveman_format_stats(),
        }
    })


# ============================================================================
# API Routes - Chat
# ============================================================================

@app.route('/api/chat/send', methods=['POST'])
def send_message():
    data = request.get_json() or {}
    message = data.get('message', '')
    response = session_manager.process_command(message)
    return jsonify({'success': True, 'response': response})


# ============================================================================
# WebSocket Events
# ============================================================================

@socketio.on('connect')
def handle_connect():
    client_id = request.sid if hasattr(request, 'sid') else 'unknown'
    connected_clients.add(client_id)
    emit('connected', {'client_id': client_id, 'timestamp': datetime.now().isoformat()})


@socketio.on('gwen_chat')
def handle_gwen_chat(data):
    """Stream a GwenAgent chat response via SocketIO events."""
    message = (data or {}).get('message', '').strip()
    reasoning = (data or {}).get('reasoning', True)
    if not message:
        emit('gwen_error', {'text': 'Message is empty'})
        return

    # Run the async streaming generator in a background task,
    # emitting events back to the client as they arrive.
    def run_stream():
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            agent = get_agent()
            chat = GwenStreamingChat(agent)
            async def stream_and_emit():
                async for event in chat.stream(message, reasoning=reasoning):
                    socketio.emit('gwen_event', event, room=request.sid)
                socketio.emit('gwen_event', {'type': 'done'}, room=request.sid)
            loop.run_until_complete(stream_and_emit())
        finally:
            loop.close()

    import threading
    thread = threading.Thread(target=run_stream, daemon=True)
    thread.start()


@socketio.on('disconnect')
def handle_disconnect():
    connected_clients.discard(request.sid)


@socketio.on('join_session')
def handle_join_session(data):
    session_id = (data or {}).get('session_id')
    if session_id:
        room = f'session_{session_id}'
        join_room(room)
        emit('joined', {'room': room})



@socketio.on('leave_session')
def handle_leave_session(data):
    session_id = (data or {}).get('session_id')
    if session_id:
        room = f'session_{session_id}'
        leave_room(room)


@socketio.on('subscribe_channels')
def handle_subscribe_channels():
    join_room('channels')


@socketio.on('unsubscribe_channels')
def handle_unsubscribe_channels():
    leave_room('channels')


# ============================================================================
# Background Tasks
# ============================================================================

def emit_channel_updates():
    while True:
        socketio.sleep(5)
        channels = channel_monitor.get_all_channels()
        socketio.emit('channel_update', {
            'channels': [c.to_dict() for c in channels],
            'stats': channel_monitor.get_stats(),
            'timestamp': datetime.now().isoformat()
        }, room='channels')


def emit_health_updates():
    while True:
        socketio.sleep(10)
        health = health_checker.get_health_status()
        socketio.emit('health_update', {
            'health': health,
            'timestamp': datetime.now().isoformat()
        })




def emit_session_updates():
    while True:
        socketio.sleep(3)
        sessions = session_manager.get_all_sessions()
        for sess in sessions:
            room = f'session_{sess.id}'
            socketio.emit('session_update', {
                'session': sess.to_dict(),
                'timestamp': datetime.now().isoformat()
            }, room=room)




socketio.start_background_task(emit_channel_updates)
socketio.start_background_task(emit_health_updates)
socketio.start_background_task(emit_session_updates)


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(_error):
    return jsonify({'success': False, 'error': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(_error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


if __name__ == '__main__':
    print("=" * 65)
    print("  OpenClaw Harness Dashboard - Python Edition")
    print("  Starting server on http://0.0.0.0:5000")
    print("=" * 65)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)

