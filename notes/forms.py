from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify

from .models import Note, NoteCategory


class RegistrationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ('username',)


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ('title', 'category', 'tags', 'content', 'is_public')
        widgets = {
            'content': forms.Textarea(attrs={'rows': 12}),
            'tags': forms.TextInput(attrs={'placeholder': 'Comma-separated tags'}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        categories = list(Note.Category.choices)
        categories.extend(
            (category.value, category.name)
            for category in NoteCategory.objects.filter(user=user)
        )
        self.fields['category'].choices = categories


class NoteCategoryForm(forms.ModelForm):
    class Meta:
        model = NoteCategory
        fields = ('name',)

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        reserved_names = {
            value.casefold() for value, _label in Note.Category.choices
        } | {
            label.casefold() for _value, label in Note.Category.choices
        }
        if name.casefold() in reserved_names:
            raise forms.ValidationError('That name is already a built-in category.')
        if not slugify(name):
            raise forms.ValidationError('Enter a category name with letters or numbers.')

        duplicates = NoteCategory.objects.filter(user=self.user, name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError('You already have a category with this name.')
        return name
