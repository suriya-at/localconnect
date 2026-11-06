from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    home_view,
    PeopleView,
    person_form,
    edit_person,
    register,
    login_view,
    logout_view,
    PersonDetailView,
    PersonCreateView,
    PersonUpdateView,
    PersonDeleteView,
    DeleteAccountView,
    set_theme,
    PersonViewSet,
    ChatView,
    ConversationListAPI,
    ChatMessageHistoryAPI,
    ChatMessageUploadAPI,
    send_follow_request,
    accept_follow_request,
    reject_follow_request,
    cancel_follow_request,
    skill_search,
    skill_create,
    setup_admin,
)


# =========================
# REST API ROUTER
# =========================

router = DefaultRouter()

router.register(
    "api/people",
    PersonViewSet,
    basename="people-api"
)


# =========================
# WEBSITE URLS
# =========================

urlpatterns = [
    path("", home_view, name="home"),

    path(
        "people/",
        PeopleView.as_view(),
        name="people"
    ),

    path("skills/search/", skill_search, name="skill_search"),
    path("skills/create/", skill_create, name="skill_create"),

    path(
        "person-form/",
        person_form,
        name="person_form"
    ),

    path(
        "edit/",
        edit_person,
        name="edit_person"
    ),

    path(
        "register/",
        register,
        name="register"
    ),

    path(
        "login/",
        login_view,
        name="login"
    ),

    path(
        "logout/",
        logout_view,
        name="logout"
    ),

    path(
        "person/<int:pk>/",
        PersonDetailView.as_view(),
        name="person_detail"
    ),

    path(
        "person-form/",
        PersonCreateView.as_view(),
        name="person_form_cbv"
    ),

    path(
        "edit/<int:pk>/",
        PersonUpdateView.as_view(),
        name="edit_person_cbv"
    ),

    path(
        "delete/<int:pk>/",
        PersonDeleteView.as_view(),
        name="delete_person"
    ),

    path(
        "delete-account/",
        DeleteAccountView.as_view(),
        name="delete_account"
    ),

    path(
        "set-theme/",
        set_theme,
        name="set_theme"
    ),
    path("chat/", ChatView.as_view(), name="chat"),
    path("chat/<str:username>/", ChatView.as_view(), name="chat_user"),
    path("follow/<int:user_id>/", send_follow_request, name="send_follow_request"),
    path("follow/accept/<int:request_id>/", accept_follow_request, name="accept_follow_request"),
    path("follow/reject/<int:request_id>/", reject_follow_request, name="reject_follow_request"),
    path("follow/cancel/<int:user_id>/", cancel_follow_request, name="cancel_follow_request"),
    path("api/conversations/", ConversationListAPI.as_view(), name="api_conversations"),
    path("api/messages/upload/", ChatMessageUploadAPI.as_view(), name="api_message_upload"),
    path("api/messages/<str:username>/", ChatMessageHistoryAPI.as_view(), name="api_messages"),
    path("setup-admin/<str:secret>/", setup_admin, name="setup_admin"),
    path("setup-admin/<str:secret>", setup_admin),
]

# Optional SimpleJWT authentication routes
try:
    from rest_framework_simplejwt.views import (
        TokenObtainPairView,
        TokenRefreshView,
    )
    urlpatterns += [
        path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
        path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    ]
except ImportError:
    pass

# Optional Spectacular Swagger API routes
try:
    from drf_spectacular.views import (
        SpectacularAPIView,
        SpectacularSwaggerView,
    )
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/docs/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
    ]
except ImportError:
    pass

# Add REST API URLs
urlpatterns += router.urls
