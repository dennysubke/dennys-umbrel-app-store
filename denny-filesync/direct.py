"""Use direct WebRTC candidates only. No relay runs on this host."""
from api.main import app
from api import signaling


def direct_only(ws, peer_id):
    return {"iceServers": [], "ttl": 3600}


signaling._ice_config = direct_only
