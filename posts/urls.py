from django.urls import path
from .views import (
    UserListCreate,
    UserDetailView,
    PostListCreate,
    PostDetailView,
    LikePostView,
    CommentPostView,
    LoginView,
    ProtectedView,
    FeedView,
    TaskListCreate,
    TaskDetailView,
)

urlpatterns = [
    # Users
    path('users/', UserListCreate.as_view(), name='user-list-create'),

    # Posts
    path('posts/', PostListCreate.as_view(), name='post-list-create'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('posts/<int:pk>/', PostDetailView.as_view(), name='post-detail'),
    path('posts/<int:pk>/like/', LikePostView.as_view(), name='post-like'),
    path('posts/<int:pk>/comment/', CommentPostView.as_view(), name='post-comment'),

    # Feed
    path('feed/', FeedView.as_view(), name='feed'),

    # Auth
    path('login/', LoginView.as_view(), name='login'),
    path('protected/', ProtectedView.as_view(), name='protected'),

    # ✅ Tasks
    path('tasks/', TaskListCreate.as_view(), name='task-list'),
    path('tasks/<int:pk>/', TaskDetailView.as_view(), name='task-detail'),
]

