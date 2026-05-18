from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from .models import Post

@receiver(post_save, sender=Post)
def invalidate_post_cache(sender, instance, **kwargs):
    cache.delete("all_posts")
    cache.delete(f"post_{instance.pk}")
    cache.delete(f"user_{instance.author_id}_posts")

@receiver(post_delete, sender=Post)
def invalidate_on_delete(sender, instance, **kwargs):
    cache.delete("all_posts")
    cache.delete(f"post_{instance.pk}")
    cache.delete(f"user_{instance.author_id}_posts")