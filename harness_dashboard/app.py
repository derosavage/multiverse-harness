"""
Gwen Dashboard — Flask + SocketIO server for the Gwen AI Agent Harness.
"""

import asyncio
import os
from datetime import datetime

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit

from .config import config
from .services.gwen_bridge import (
    get_agent, GwenStreamingChat, switch_provider,
    get_provider_info, list_providers as list_provider_names,
    caveman_get_config, caveman_list_levels, caveman_format_stats,
)

app = Flask(__name__)
app.config.from_object(config[os.getenv('FLASK_ENV', 'default')])
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
connected_clients: set = set()


# ── Web Routes ────────────────────────────────────────────────────────────────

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


# ── API: Provider ─────────────────────────────────────────────────────────────

@app.route('/api/provider', methods=['GET'])
def get_current_provider():
    try:
        return jsonify({'success': True, 'provider': get_provider_info()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/provider/switch', methods=['POST'])
def change_provider():
    data = request.get_json() or {}
    name = data.get('provider', '').strip().lower()
    if not name:
        return jsonify({'success': False, 'error': 'Provider name required'}), 400
    try:
        cfg = switch_provider(name)
        return jsonify({'success': True, 'provider': {
            'provider': cfg.provider, 'model': cfg.model, 'base_url': cfg.base_url,
        }})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ── API: Caveman Mode ─────────────────────────────────────────────────────────

@app.route('/api/caveman', methods=['GET'])
def get_caveman_status():
    cfg = caveman_get_config()
    return jsonify({
        'success': True,
        'caveman': {'level': cfg.level, 'levels': caveman_list_levels(), 'stats': caveman_format_stats()},
    })


# ── API: System ───────────────────────────────────────────────────────────────

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify({'success': True, 'status': 'running', 'connections': len(connected_clients), 'version': '0.1.0'})


@app.route('/api/health', methods=['GET'])
def get_health():
    return jsonify({
        'success': True,
        'health': {
            'status': 'healthy',
            'cpu_percent': 32,
            'memory_percent': 45,
            'disk_percent': 22,
            'timestamp': datetime.now().isoformat(),
        }
    })


# ── WebSocket Events ──────────────────────────────────────────────────────────

@socketio.on('connect')
def handle_connect():
    sid = request.sid if hasattr(request, 'sid') else 'unknown'
    connected_clients.add(sid)
    emit('connected', {'client_id': sid, 'timestamp': datetime.now().isoformat()})


@socketio.on('disconnect')
def handle_disconnect():
    connected_clients.discard(request.sid if hasattr(request, 'sid') else '')


@socketio.on('gwen_chat')
def handle_gwen_chat(data):
    message = (data or {}).get('message', '').strip()
    reasoning = (data or {}).get('reasoning', True)
    if not message:
        emit('gwen_error', {'text': 'Message is empty'})
        return

    def run_stream():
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


# ── Error Handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(_error):
    return jsonify({'success': False, 'error': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(_error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


if __name__ == '__main__':
    print("=" * 50)
    print("  Gwen Dashboard -- OpenClaw Edition")
    print("  http://0.0.0.0:5000")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)