from .models import Post, Comment, Like, Task   # ✅ Task included here
from .serializers import UserSerializer, PostSerializer, CommentSerializer, TaskSerializer

import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.generics import ListAPIView  # ✅ FIX: missing import

from .models import Post, Comment, Like
from django.contrib.auth.models import User
from .serializers import UserSerializer, PostSerializer, CommentSerializer

from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from .permissions import IsPostAuthor

from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from django.http import HttpResponse  # ✅ FIX: moved import here

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .permissions import IsAdminUserCustom

from django.core.cache import cache

TASK_API_BASE = "http://localhost:8001"

def call_task_api(endpoint, method="GET", data=None, token=None):
    """
    Helper function to call the Task API.
    - endpoint: the Task API path (e.g., "/tasks/")
    - method: HTTP method ("GET", "POST", "PUT", "DELETE")
    - data: dictionary of data to send (for POST/PUT)
    - token: JWT token for authentication
    """
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    url = f"{TASK_API_BASE}{endpoint}"

    if method == "GET":
        response = requests.get(url, headers=headers)
    elif method == "POST":
        response = requests.post(url, json=data, headers=headers)
    elif method == "PUT":
        response = requests.put(url, json=data, headers=headers)
    elif method == "DELETE":
        response = requests.delete(url, headers=headers)
    else:
        raise ValueError("Unsupported HTTP method")

    return response.json()


class FeedView(ListAPIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = PostSerializer

    def get_queryset(self):
        return Post.objects.all().order_by('-created_at')

    def list(self, request, *args, **kwargs):
        page = request.query_params.get('page', 1)
        cache_key = f'feed_page_{page}'

        cached_data = cache.get(cache_key)

        if cached_data:
            print("✅ CACHE HIT")
            return Response(cached_data)

        print("❌ CACHE MISS (DB HIT)")

        response = super().list(request, *args, **kwargs)

        # Cache full paginated response (includes next/previous/results)
        cache.set(cache_key, response.data, timeout=60)

        return response

# ---------- FEED ---------- #
class FeedView(ListAPIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = PostSerializer

    def get_queryset(self):
        return Post.objects.all().order_by('-created_at')

    def list(self, request, *args, **kwargs):
        page = request.query_params.get('page', 1)
        cache_key = f'feed_page_{page}'

        cached_data = cache.get(cache_key)

        if cached_data:
            print("✅ CACHE HIT")
            return Response(cached_data)

        print("❌ CACHE MISS (DB HIT)")
        response = super().list(request, *args, **kwargs)

        cache.set(cache_key, response.data, timeout=60)

        return response
    
# ---------- POSTS ---------- #
class PostDetailView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsPostAuthor]

    def get(self, request, pk):
        if pk == 0:
            posts = Post.objects.all()
            serializer = PostSerializer(posts, many=True)
            return Response(serializer.data)
        post = get_object_or_404(Post, pk=pk)
        self.check_object_permissions(request, post)
        serializer = PostSerializer(post)
        return Response(serializer.data)

    def post(self, request, pk=None):
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        self.check_object_permissions(request, post)
        serializer = PostSerializer(post, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response({"message": "Post deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


class PostListCreate(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        posts = Post.objects.all().order_by('-created_at')
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)

    def post(self, request):
        task_id = request.data.get("task_id")
        if task_id:
            try:
                # Fetch task from Task API
                task = call_task_api(f"/tasks/?id={task_id}", method="GET")
                
                # Make sure task is a dict
                if isinstance(task, dict):
                    content = f"Task: {task.get('title', 'Untitled')} (Status: {task.get('status', 'unknown')})"
                else:
                    content = f"Task {task_id} shared."
                
                data = {"content": content, "privacy": "public"}
            except Exception as e:
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            data = request.data

        serializer = PostSerializer(data=data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------- COMMENTS ---------- #
class CommentListCreate(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        comments = Comment.objects.all()
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CommentPostView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user, post=post)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------- LIKES ---------- #
class LikePostView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        like, created = Like.objects.get_or_create(user=request.user, post=post)
        if not created:
            return Response({"error": "You already liked this post."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"message": f"Post {pk} liked."}, status=status.HTTP_201_CREATED)


# ---------- USERS ---------- #
class UserListCreate(APIView):
    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------- LOGIN ---------- #
@method_decorator(csrf_exempt, name='dispatch')
class LoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)

        if user is not None:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                "token": token.key,
                "user_id": user.pk,
                "email": user.email,
                "message": "Login successful!"
            })

        return Response({"error": "Invalid credentials"}, status=401)


# ---------- PROTECTED ---------- #
class ProtectedView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "Authenticated!"})



# ---------- HOME ---------- #
def home(request):
    return HttpResponse("Welcome to Connectly API!")

# ---------- TASKS ---------- #
class TaskListCreate(APIView):
    def get(self, request):
        tasks = Task.objects.all()
        serializer = TaskSerializer(tasks, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TaskSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TaskDetailView(APIView):
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        serializer = TaskSerializer(task)
        return Response(serializer.data)

from django.shortcuts import get_object_or_404

class UserDetailView(APIView):
    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = UserSerializer(user)
        return Response(serializer.data)
