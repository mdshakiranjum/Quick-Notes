from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import NoteCategoryForm, NoteForm, RegistrationForm
from .models import Note, NoteCategory


def _category_choices(user):
    categories = list(Note.Category.choices)
    categories.extend(
        (category.value, category.name)
        for category in NoteCategory.objects.filter(user=user)
    )
    return categories


def _set_note_display(note, categories):
    note.tag_list = [tag.strip() for tag in note.tags.split(',') if tag.strip()]
    note.category_label = dict(categories).get(
        note.category,
        note.get_category_display(),
    )


def register(request):
    if request.user.is_authenticated:
        return redirect('notes:dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('notes:dashboard')
    return render(request, 'notes/register.html', {'form': form})


@login_required
def dashboard(request):
    notes = Note.objects.filter(user=request.user)
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    categories = _category_choices(request.user)
    category_values = {value for value, _label in categories}

    if query:
        notes = notes.filter(
            Q(title__icontains=query)
            | Q(content__icontains=query)
            | Q(tags__icontains=query)
        )
    if category in category_values:
        notes = notes.filter(category=category)
    else:
        category = ''

    notes = list(notes.order_by('-updated_at'))
    for note in notes:
        _set_note_display(note, categories)

    return render(
        request,
        'notes/dashboard.html',
        {
            'notes': notes,
            'query': query,
            'selected_category': category,
            'categories': categories,
        },
    )


@login_required
def note_create(request):
    form = NoteForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        note = form.save(commit=False)
        note.user = request.user
        note.save()
        return redirect('notes:note_detail', pk=note.pk)
    return render(request, 'notes/note_form.html', {'form': form, 'is_edit': False})


@login_required
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    _set_note_display(note, _category_choices(request.user))
    return render(request, 'notes/note_detail.html', {'note': note})


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    form = NoteForm(request.POST or None, user=request.user, instance=note)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('notes:note_detail', pk=note.pk)
    return render(
        request,
        'notes/note_form.html',
        {'form': form, 'note': note, 'is_edit': True},
    )


@login_required
def category_list(request):
    categories = list(NoteCategory.objects.filter(user=request.user))
    for category in categories:
        category.note_count = Note.objects.filter(
            user=request.user,
            category=category.value,
        ).count()
    return render(
        request,
        'notes/category_list.html',
        {'categories': categories},
    )


@login_required
def category_create(request):
    form = NoteCategoryForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        category = form.save(commit=False)
        category.user = request.user
        category.save()
        return redirect('notes:category_list')
    return render(
        request,
        'notes/category_form.html',
        {'form': form, 'is_edit': False},
    )


@login_required
def category_edit(request, pk):
    category = get_object_or_404(NoteCategory, pk=pk, user=request.user)
    old_value = category.value
    form = NoteCategoryForm(
        request.POST or None,
        user=request.user,
        instance=category,
    )
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            category = form.save()
            if old_value != category.value:
                Note.objects.filter(
                    user=request.user,
                    category=old_value,
                ).update(category=category.value)
        return redirect('notes:category_list')
    return render(
        request,
        'notes/category_form.html',
        {'form': form, 'category': category, 'is_edit': True},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(NoteCategory, pk=pk, user=request.user)
    notes_count = Note.objects.filter(
        user=request.user,
        category=category.value,
    ).count()
    if request.method == 'POST':
        with transaction.atomic():
            Note.objects.filter(
                user=request.user,
                category=category.value,
            ).update(category=Note.Category.GENERAL_NOTE)
            category.delete()
        return redirect('notes:category_list')
    return render(
        request,
        'notes/category_confirm_delete.html',
        {'category': category, 'notes_count': notes_count},
    )


@login_required
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk, user=request.user)
    if request.method == 'POST':
        note.delete()
        return redirect('notes:dashboard')
    return render(request, 'notes/note_confirm_delete.html', {'note': note})


def public_share(request, share_id):
    note = get_object_or_404(Note, share_id=share_id, is_public=True)
    _set_note_display(note, _category_choices(note.user))
    return render(request, 'notes/public_share.html', {'note': note})
