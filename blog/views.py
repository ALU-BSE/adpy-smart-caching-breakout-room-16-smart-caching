from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Post
from .serializers import PostSerializer


class PostListView(APIView):
    """GET: all published posts (cached). POST: create a new post (invalidates cache)."""

    def get(self, request):
        # Level 2 — shared cache for public data
        data = cache.get("all_posts")
        if data is None:
            posts = Post.objects.filter(
                status=Post.STATUS_PUBLISHED
            ).select_related("author")
            data = PostSerializer(posts, many=True).data
            cache.set("all_posts", data, timeout=300)
        return Response(data)

    def post(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user)
            # Level 4 — invalidate the list cache so the new post appears immediately
            cache.delete("all_posts")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PostDetailView(APIView):
    """GET: single published post by ID (cached per post)."""

    def get(self, request, post_id):
        # Level 2 — per-post cache
        cache_key = f"post_{post_id}"
        data = cache.get(cache_key)
        if data is None:
            try:
                post = Post.objects.select_related("author").get(
                    pk=post_id, status=Post.STATUS_PUBLISHED
                )
            except Post.DoesNotExist:
                return Response(
                    {"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND
                )
            data = PostSerializer(post).data
            cache.set(cache_key, data, timeout=300)
        return Response(data)


class MyDraftsView(APIView):
    """GET: the authenticated user's own drafts — user-isolated cache."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Level 3 — user-specific cache key prevents one user from seeing another's drafts
        cache_key = f"drafts:{request.user.id}"
        data = cache.get(cache_key)
        if data is None:
            drafts = Post.objects.filter(
                author=request.user, status=Post.STATUS_DRAFT
            ).select_related("author")
            data = PostSerializer(drafts, many=True).data
            cache.set(cache_key, data, timeout=120)
        return Response(data)


class BrokenDraftsView(APIView):
    """
    BUG STUDY — do NOT use in production.

    Bug: the cache key "all_drafts" is shared across all users.
    Whoever hits this endpoint first populates the cache with THEIR drafts.
    Every subsequent user receives those cached drafts regardless of who they are,
    leaking private data across authentication boundaries.

    Fix: replace "all_drafts" with f"drafts:{request.user.id}"
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        cache_key = "all_drafts"  # ← BUG: shared key, not user-specific
        data = cache.get(cache_key)
        if data is None:
            drafts = Post.objects.filter(
                author=request.user, status=Post.STATUS_DRAFT
            ).select_related("author")
            data = PostSerializer(drafts, many=True).data
            cache.set(cache_key, data, timeout=120)
        return Response(data)
