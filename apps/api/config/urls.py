from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from accounts.views import (
    change_password_view,
    csrf_view,
    delete_account_view,
    login_view,
    logout_view,
    me_view,
    password_reset_confirm_view,
    password_reset_request_view,
    register_view,
    verify_confirm_view,
    verify_resend_view,
)
from worldpet.views import (
    archive_conversation_view,
    ask_view,
    care_view,
    concepts_view,
    delete_my_memory_view,
    get_conversation_view,
    health_view,
    list_conversations_view,
    list_messages_view,
    my_memories_view,
    pet_history_view,
    pet_view,
    teach_view,
)

urlpatterns = [
    path("health", health_view, name="health"),
    path("api/auth/csrf", csrf_view, name="auth-csrf"),
    path("api/auth/register", register_view, name="auth-register"),
    path("api/auth/login", login_view, name="auth-login"),
    path("api/auth/logout", logout_view, name="auth-logout"),
    path("api/auth/change-password", change_password_view, name="auth-change-password"),
    path("api/auth/verify/resend", verify_resend_view, name="auth-verify-resend"),
    path("api/auth/verify/confirm", verify_confirm_view, name="auth-verify-confirm"),
    path(
        "api/auth/password-reset/request",
        password_reset_request_view,
        name="auth-password-reset-request",
    ),
    path(
        "api/auth/password-reset/confirm",
        password_reset_confirm_view,
        name="auth-password-reset-confirm",
    ),
    path("api/auth/me", me_view, name="me"),
    path("api/auth/delete-account", delete_account_view, name="auth-delete-account"),
    path("api/me/memories", my_memories_view, name="my-memories"),
    path(
        "api/me/memories/<uuid:pk>",
        delete_my_memory_view,
        name="my-memory-detail",
    ),
    path("api/pet", pet_view, name="pet"),
    path("api/pet/history", pet_history_view, name="pet-history"),
    path("api/concepts", concepts_view, name="concepts"),
    path("api/care/<str:action>", care_view, name="care"),
    path("api/ask", ask_view, name="ask"),
    path("api/interactions/teach", teach_view, name="teach"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/conversations", list_conversations_view, name="conversations-collection"),
    path(
        "api/conversations/<uuid:pk>",
        get_conversation_view,
        name="conversations-detail",
    ),
    path(
        "api/conversations/<uuid:pk>/messages",
        list_messages_view,
        name="conversations-messages",
    ),
    path(
        "api/conversations/<uuid:pk>/archive",
        archive_conversation_view,
        name="conversations-archive",
    ),
]
