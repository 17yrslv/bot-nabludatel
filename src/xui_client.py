import httpx
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from src.config import ServerConfig, Config

logger = logging.getLogger(__name__)


class XuiClient:
    def __init__(self, server: ServerConfig):
        self.server = server
        self.base_url = server.url.rstrip("/")
        self.client = httpx.Client(
            timeout=30.0,
            verify=Config.SSL_VERIFY,
            follow_redirects=False
        )
        self.session_cookie: Optional[str] = None

    def _get_login_payload(self) -> Dict[str, str]:
        return {
            "username": self.server.username,
            "password": self.server.password
        }

    def login(self) -> bool:
        try:
            response = self.client.post(
                f"{self.base_url}/login",
                json=self._get_login_payload()
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.session_cookie = response.cookies.get("session")
                    logger.info(f"Successfully logged in to {self.server.name}")
                    return True
                else:
                    logger.error(f"Login failed for {self.server.name}: {data.get('msg')}")
            else:
                logger.error(f"Login HTTP error for {self.server.name}: {response.status_code}")
        except Exception as e:
            logger.error(f"Login exception for {self.server.name}: {e}")
        return False

    def get_inbounds(self) -> List[Dict[str, Any]]:
        if not self.session_cookie:
            if not self.login():
                return []

        try:
            response = self.client.get(
                f"{self.base_url}/panel/api/inbounds/list"
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    return data.get("obj", [])
                elif response.status_code == 401:
                    if self.login():
                        return self.get_inbounds()
            elif response.status_code == 401:
                if self.login():
                    return self.get_inbounds()
        except Exception as e:
            logger.error(f"Error getting inbounds from {self.server.name}: {e}")
        return []

    def get_expiring_clients(self, days_threshold: int) -> List[Dict[str, Any]]:
        inbounds = self.get_inbounds()
        expiring = []
        now = datetime.now(timezone.utc).timestamp() * 1000

        for inbound in inbounds:
            clients = inbound.get("clientStats", [])
            if not clients:
                continue

            for client in clients:
                expiry = client.get("expiryTime", 0)
                if expiry == 0:
                    continue

                days_until_expiry = (expiry - now) / (1000 * 60 * 60 * 24)

                if 0 <= days_until_expiry <= days_threshold:
                    client["server_name"] = self.server.name
                    client["inbound_tag"] = inbound.get("remark", "Unknown")
                    client["days_until_expiry"] = int(days_until_expiry)
                    client["expiry_date"] = datetime.fromtimestamp(
                        expiry / 1000, tz=timezone.utc
                    ).strftime("%Y-%m-%d %H:%M")
                    expiring.append(client)

        return expiring

    def close(self):
        self.client.close()


class XuiManager:
    def __init__(self):
        self.clients: List[XuiClient] = []

    def add_server(self, server: ServerConfig):
        client = XuiClient(server)
        self.clients.append(client)

    def get_all_expiring(self, days_threshold: int) -> List[Dict[str, Any]]:
        all_expiring = []
        for client in self.clients:
            try:
                expiring = client.get_expiring_clients(days_threshold)
                all_expiring.extend(expiring)
            except Exception as e:
                logger.error(f"Error checking {client.server.name}: {e}")
        return all_expiring

    def close_all(self):
        for client in self.clients:
            client.close()


def create_manager() -> XuiManager:
    manager = XuiManager()
    for server in Config.get_servers():
        manager.add_server(server)
    return manager