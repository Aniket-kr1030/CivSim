"""Social systems: trust, reputation, norms, and communication."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional


@dataclass
class Message:
    """A message sent on a communication channel."""
    sender_id: int
    msg_type: str  # "warning", "trade_offer", "social_signal", "request_help", "broadcast"
    content: str
    timestamp: int
    proximity_range: Optional[int] = None  # None for global broadcast, int for local


@dataclass
class SocialNorm:
    """A rule governing acceptable behavior."""
    name: str
    description: str
    violation_penalty: float  # Reputation penalty for violating
    enforcement_prob: float  # Probability of detection if violated


class CommunicationSystem:
    """Manages communication channels and messaging."""

    def __init__(self):
        self.global_broadcast: List[Message] = []
        self.local_chats: Dict[Tuple[int, int], List[Message]] = {}  # (x, y) -> messages
        self.message_history_max = 50

    def broadcast_message(
        self, sender_id: int, msg_type: str, content: str, timestamp: int
    ) -> None:
        """Post a message to the global broadcast."""
        msg = Message(sender_id, msg_type, content, timestamp)
        self.global_broadcast.append(msg)
        if len(self.global_broadcast) > self.message_history_max:
            self.global_broadcast.pop(0)

    def send_local_message(
        self, sender_id: int, msg_type: str, content: str, timestamp: int,
        sender_pos: Tuple[int, int], proximity_range: int = 3
    ) -> None:
        """Send a message to a specific location (proximity-based)."""
        x, y = sender_pos
        for dx in range(-proximity_range, proximity_range + 1):
            for dy in range(-proximity_range, proximity_range + 1):
                cell_pos = (x + dx, y + dy)
                if cell_pos not in self.local_chats:
                    self.local_chats[cell_pos] = []
                msg = Message(sender_id, msg_type, content, timestamp, proximity_range)
                self.local_chats[cell_pos].append(msg)
                if len(self.local_chats[cell_pos]) > self.message_history_max:
                    self.local_chats[cell_pos].pop(0)

    def get_messages_at_position(
        self, pos: Tuple[int, int], msg_types: Optional[List[str]] = None
    ) -> List[Message]:
        """Retrieve messages at a position, optionally filtered by type."""
        messages = self.local_chats.get(pos, [])
        if msg_types:
            messages = [m for m in messages if m.msg_type in msg_types]
        return messages

    def get_broadcast_messages(self, msg_types: Optional[List[str]] = None) -> List[Message]:
        """Retrieve global broadcast messages, optionally filtered by type."""
        messages = self.global_broadcast
        if msg_types:
            messages = [m for m in messages if m.msg_type in msg_types]
        return messages


class ReputationSystem:
    """Track and update reputation scores."""

    def __init__(self):
        # graph[i][j] = reputation of agent j as seen by agent i
        self.graph: Dict[int, Dict[int, float]] = {}

    def get_reputation(self, observer_id: int, subject_id: int) -> float:
        """Get observer's reputation of subject."""
        if observer_id not in self.graph:
            return 0.0
        return self.graph[observer_id].get(subject_id, 0.0)

    def update_reputation(self, observer_id: int, subject_id: int, delta: float) -> None:
        """Update observer's reputation of subject."""
        if observer_id not in self.graph:
            self.graph[observer_id] = {}
        current = self.graph[observer_id].get(subject_id, 0.0)
        self.graph[observer_id][subject_id] = max(-1.0, min(1.0, current + delta))

    def trust_level(self, observer_id: int, subject_id: int) -> str:
        """Classify reputation as trust level."""
        rep = self.get_reputation(observer_id, subject_id)
        if rep > 0.5:
            return "trusted"
        elif rep > 0.0:
            return "neutral"
        elif rep > -0.5:
            return "wary"
        else:
            return "hostile"


class NormSystem:
    """Track and enforce social norms."""

    def __init__(self):
        self.norms: Dict[str, SocialNorm] = {
            "share_excess": SocialNorm(
                name="share_excess",
                description="Agents with excess resources should share",
                violation_penalty=-0.2,
                enforcement_prob=0.3,
            ),
            "no_aggression": SocialNorm(
                name="no_aggression",
                description="Do not attack allies",
                violation_penalty=-0.5,
                enforcement_prob=0.5,
            ),
            "reciprocate_help": SocialNorm(
                name="reciprocate_help",
                description="Help others who have helped you",
                violation_penalty=-0.1,
                enforcement_prob=0.4,
            ),
        }

    def get_norm(self, norm_name: str) -> Optional[SocialNorm]:
        """Retrieve a norm by name."""
        return self.norms.get(norm_name)

    def check_compliance(self, norm_name: str, agent_action: str) -> bool:
        """Check if an action complies with a norm."""
        # Simplified: would require more context in practice
        if norm_name == "no_aggression" and "attack" in agent_action:
            return False
        return True

    def enforce_norm(self, agent_id: int, norm_name: str, reputation_sys: ReputationSystem) -> None:
        """Apply penalty for norm violation."""
        norm = self.get_norm(norm_name)
        if norm and random.random() < norm.enforcement_prob:
            # Broadcast penalty to all agents (reduces agent's reputation)
            for observer_id in list(reputation_sys.graph.keys()):
                reputation_sys.update_reputation(observer_id, agent_id, norm.violation_penalty)


import random  # Import at end to avoid circular imports
