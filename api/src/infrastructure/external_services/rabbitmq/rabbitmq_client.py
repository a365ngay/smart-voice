from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class RabbitMQConnectionInfo:
    scheme: str
    host: str
    port: int | None
    vhost: str


def parse_rabbitmq_url(url: str) -> RabbitMQConnectionInfo:
    parsed = urlparse(url)
    vhost = parsed.path[1:] if parsed.path and parsed.path != "/" else "/"
    return RabbitMQConnectionInfo(
        scheme=parsed.scheme,
        host=parsed.hostname or "",
        port=parsed.port,
        vhost=vhost,
    )
