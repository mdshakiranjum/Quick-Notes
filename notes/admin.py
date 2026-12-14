from django.contrib import admin

from .models import Note, NoteCategory


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'category', 'is_public', 'created_at')
    list_filter = ('category', 'is_public', 'created_at')
    search_fields = ('title', 'content', 'tags', 'user__username')


@admin.register(NoteCategory)
class NoteCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'slug')
    search_fields = ('name', 'user__username')
