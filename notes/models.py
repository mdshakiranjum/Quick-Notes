import uuid

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Note(models.Model):
    class Category(models.TextChoices):
        PYTHON = 'python', 'Python'
        SQL = 'sql', 'SQL'
        HTML_CSS = 'html_css', 'HTML/CSS'
        JAVASCRIPT = 'javascript', 'JavaScript'
        GIT = 'git', 'Git'
        GENERAL_NOTE = 'general_note', 'General Note'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=60, choices=Category.choices)
    tags = models.CharField(max_length=255, blank=True)
    content = models.TextField()
    is_public = models.BooleanField(default=False)
    share_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class NoteCategory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='note_categories',
    )
    name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=60)

    class Meta:
        ordering = ('name',)
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'name'),
                name='unique_note_category_name_per_user',
            ),
            models.UniqueConstraint(
                fields=('user', 'slug'),
                name='unique_note_category_slug_per_user',
            ),
        ]

    @property
    def value(self):
        return f'custom-{self.slug}'

    def save(self, *args, **kwargs):
        base_slug = slugify(self.name)[:50] or 'custom-category'
        slug = base_slug
        suffix_number = 2
        while (
            NoteCategory.objects.filter(user_id=self.user_id, slug=slug)
            .exclude(pk=self.pk)
            .exists()
        ):
            suffix = f'-{suffix_number}'
            slug = f'{base_slug[:60 - len(suffix)]}{suffix}'
            suffix_number += 1
        self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
