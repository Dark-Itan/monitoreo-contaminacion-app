from slowapi import Limiter
from slowapi.util import get_remote_address

# Limite global por defecto: 100 req/min por IP para toda la API.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"],
    application_limits=["100/minute"],
)
