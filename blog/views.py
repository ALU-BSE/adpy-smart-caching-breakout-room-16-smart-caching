from django.core.cache import cache
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_posts(request):
    user = request.user
    cache_key = f"user_{user.id}_posts"
    data = cache.get(cache_key)

    if data is None:
        posts = Post.objects.filter(author=user).select_related('author')
        data = PostSerializer(posts, many=True).data
        cache.set(cache_key, data, timeout=120)

    return Response(data)