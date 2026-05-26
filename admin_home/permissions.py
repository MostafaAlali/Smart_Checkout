from rest_framework.permissions import BasePermission
from django.conf import settings

class IsSuperUser(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_superuser
    
class AllowAIPostWithSecret(BasePermission):
    """
    يسمح لطلب POST على /bills/ai/ بدون JWT إذا الهيدر X-AI-SECRET صحيح.
    باقي الطلبات تحتاج الصلاحيات الاعتيادية.
    """
    def has_permission(self, request, view):
        if request.method == "POST" and getattr(view, "basename", "") == "bill-ai":
            secret = request.headers.get("X-AI-SECRET")
            return bool(secret) and secret == getattr(settings, "AI_INGEST_SECRET", "")
        return False