import uuid
import random
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional


@dataclass
class Channel:
    id: str
    name: str
    status: str = 'active'
    messages: int = 0
    errors: int = 0
    latency: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ChannelMonitor:
    """Monitors communication channels"""
    
    def __init__(self):
        self._channels: Dict[str, Channel] = {}
        self._initialize_default_channels()
    
    def _initialize_default_channels(self):
        """Initialize with default channels"""
        default_channels = [
            {'name': 'webhooks', 'status': 'active', 'messages': 1247, 'errors': 0, 'latency': 45},
            {'name': 'api-gateway', 'status': 'active', 'messages': 8934, 'errors': 2, 'latency': 78},
            {'name': 'auth-service', 'status': 'active', 'messages': 3421, 'errors': 0, 'latency': 23},
            {'name': 'data-pipeline', 'status': 'degraded', 'messages': 567, 'errors': 12, 'latency': 234},
            {'name': 'notification', 'status': 'active', 'messages': 2314, 'errors': 1, 'latency': 56},
        ]
        
        for i, ch_data in enumerate(default_channels, 1):
            channel = Channel(
                id=f'ch_{i}',
                **ch_data
            )
            self._channels[channel.id] = channel
    
    def get_all_channels(self, status_filter: str = 'all') -> List[Channel]:
        if status_filter == 'all':
            return list(self._channels.values())
        return [c for c in self._channels.values() if c.status == status_filter]
    
    def get_channel(self, channel_id: str) -> Optional[Channel]:
        return self._channels.get(channel_id)
    
    def get_stats(self) -> Dict[str, Any]:
        channels = list(self._channels.values())
        return {
            'total': len(channels),
            'active': sum(1 for c in channels if c.status == 'active'),
            'degraded': sum(1 for c in channels if c.status == 'degraded'),
            'error': sum(1 for c in channels if c.status == 'error'),
            'total_messages': sum(c.messages for c in channels),
            'total_errors': sum(c.errors for c in channels),
            'avg_latency': int(sum(c.latency for c in channels) / len(channels)) if channels else 0
        }
    
    def restart_channel(self, channel_id: str) -> Dict:
        channel = self.get_channel(channel_id)
        if channel:
            channel.status = 'active'
            channel.errors = 0
            return {'success': True, 'message': f'Channel {channel.name} restarted'}
        return {'success': False, 'error': 'Channel not found'}
    
    def add_channel(self, name: str) -> Channel:
        channel = Channel(
            id=f'ch_{uuid.uuid4().hex[:8]}',
            name=name
        )
        self._channels[channel.id] = channel
        return channel
    
    def remove_channel(self, channel_id: str) -> bool:
        if channel_id in self._channels:
            del self._channels[channel_id]
            return True
        return False
    
    def update_channel_metrics(self):
        """Simulate metric updates for demo purposes"""
        for channel in self._channels.values():
            channel.messages += random.randint(1, 50)
            if random.random() < 0.05:  # 5% chance of error
                channel.errors += 1
            # Simulate latency changes
            if channel.status == 'degraded':
                channel.latency = max(200, channel.latency + random.randint(-20, 50))
            else:
                channel.latency = max(10, channel.latency + random.randint(-10, 10))
