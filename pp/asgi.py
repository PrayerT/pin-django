import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import drawings.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pp.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            drawings.routing.websocket_urlpatterns
        )
    ),
})