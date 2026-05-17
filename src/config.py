import json
import os
import re
from dataclasses import dataclass
from typing import List
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()


class SecurityError(Exception):
    pass


def validate_server_url(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme in ("http", "https"):
        raise SecurityError(f"Invalid URL scheme: {parsed.scheme}. Only http/https allowed.")
    if not parsed.netloc:
        raise SecurityError("Invalid URL: no host specified.")
    if parsed.path and ".." in parsed.path:
        raise SecurityError("Invalid URL: path traversal detected.")
    return url


@dataclass
class ServerConfig:
    url: str
    username: str
    password: str
    name: str


class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    ADMIN_CHAT_ID: int = int(os.getenv("ADMIN_CHAT_ID", "0"))
    CHECK_INTERVAL_HOURS: int = int(os.getenv("CHECK_INTERVAL_HOURS", "12"))
    EXPIRY_THRESHOLD_DAYS: int = int(os.getenv("EXPIRY_THRESHOLD_DAYS", "3"))
    SSL_VERIFY: bool = os.getenv("SSL_VERIFY", "false").lower() == "true"
    RATE_LIMIT_SECONDS: int = int(os.getenv("RATE_LIMIT_SECONDS", "10"))

    _servers: List[ServerConfig] = []

    @classmethod
    def get_servers(cls) -> List[ServerConfig]:
        if not cls._servers:
            servers_json = os.getenv("SERVERS", "[]")
            try:
                servers_data = json.loads(servers_json)
                for s in servers_data:
                    validated_url = validate_server_url(s["url"])
                    cls._servers.append(ServerConfig(
                        url=validated_url,
                        username=s["username"],
                        password=s["password"],
                        name=s["name"]
                    ))
            except (json.JSONDecodeError, SecurityError) as e:
                cls._servers = []
        return cls._servers


config = Config()