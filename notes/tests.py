from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Note, NoteCategory


class NotesAccessTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.owner = user_model.objects.create_user(
            username='owner',
            password='Safe-test-passphrase-42',
        )
        self.other_user = user_model.objects.create_user(
            username='other',
            password='Safe-test-passphrase-43',
        )
        self.note = Note.objects.create(
            user=self.owner,
            title='Private Python note',
            category=Note.Category.PYTHON,
            tags='django, testing',
            content='Remember this detail',
        )

    def test_registration_creates_and_authenticates_user(self):
        response = self.client.post(
            reverse('notes:register'),
            {
                'username': 'newuser',
                'password1': 'Safe-registration-passphrase-42',
                'password2': 'Safe-registration-passphrase-42',
            },
        )

        self.assertRedirects(response, reverse('notes:dashboard'))
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_dashboard_searches_title_content_and_tags_and_filters_category(self):
        self.client.force_login(self.owner)
        Note.objects.create(
            user=self.other_user,
            title='Private Python note',
            category=Note.Category.PYTHON,
            content='Should not appear',
        )
        sql_note = Note.objects.create(
            user=self.owner,
            title='SQL reference',
            category=Note.Category.SQL,
            tags='database',
            content='Select notes',
        )

        search_cases = (
            ({'q': 'Private Python'}, [self.note.pk]),
            ({'q': 'Remember this'}, [self.note.pk]),
            ({'q': 'django'}, [self.note.pk]),
            ({'category': Note.Category.SQL}, [sql_note.pk]),
            ({'q': 'Remember this', 'category': Note.Category.SQL}, []),
        )
        for query, expected_note_ids in search_cases:
            with self.subTest(query=query):
                response = self.client.get(reverse('notes:dashboard'), query)
                self.assertEqual(
                    [note.pk for note in response.context['notes']],
                    expected_note_ids,
                )

        self.assertContains(response, 'id="nav-search"')

    def test_detail_and_delete_pages_render_copy_and_confirmation_controls(self):
        self.client.force_login(self.owner)
        detail = self.client.get(
            reverse('notes:note_detail', args=(self.note.pk,))
        )
        delete = self.client.get(
            reverse('notes:note_delete', args=(self.note.pk,))
        )

        self.assertContains(detail, 'data-copy-target="note-content"')
        self.assertContains(detail, '<pre class="note-content">')
        self.assertContains(delete, 'data-confirm="Delete this note?')

    def test_all_crud_routes_hide_another_users_note(self):
        self.client.force_login(self.other_user)
        urls = (
            reverse('notes:note_detail', args=(self.note.pk,)),
            reverse('notes:note_edit', args=(self.note.pk,)),
            reverse('notes:note_delete', args=(self.note.pk,)),
        )

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

        edit_response = self.client.post(
            urls[1],
            {
                'title': 'Unauthorized change',
                'category': Note.Category.SQL,
                'tags': 'changed',
                'content': 'This must not be saved',
            },
        )
        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(self.client.post(urls[-1]).status_code, 404)
        self.assertTrue(Note.objects.filter(pk=self.note.pk).exists())
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, 'Private Python note')
        self.assertNotContains(
            self.client.get(reverse('notes:dashboard')),
            self.note.title,
        )

    def test_create_assigns_current_user_and_delete_requires_post(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('notes:note_create'),
            {
                'title': 'New note',
                'category': Note.Category.GENERAL_NOTE,
                'tags': '',
                'content': 'Created by the signed-in user',
            },
        )

        created_note = Note.objects.get(title='New note')
        self.assertEqual(created_note.user, self.owner)
        self.assertRedirects(
            response,
            reverse('notes:note_detail', args=(created_note.pk,)),
        )
        self.assertEqual(
            self.client.get(reverse('notes:note_delete', args=(created_note.pk,))).status_code,
            200,
        )

    def test_owner_can_edit_and_delete_a_note(self):
        self.client.force_login(self.owner)
        edit_response = self.client.post(
            reverse('notes:note_edit', args=(self.note.pk,)),
            {
                'title': 'Updated title',
                'category': Note.Category.PYTHON,
                'tags': 'updated',
                'content': 'Updated content',
                'is_public': 'on',
            },
        )

        self.assertRedirects(
            edit_response,
            reverse('notes:note_detail', args=(self.note.pk,)),
        )
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, 'Updated title')
        self.assertTrue(self.note.is_public)

        delete_response = self.client.post(
            reverse('notes:note_delete', args=(self.note.pk,))
        )
        self.assertRedirects(delete_response, reverse('notes:dashboard'))
        self.assertFalse(Note.objects.filter(pk=self.note.pk).exists())

    def test_builtin_login_and_logout_views(self):
        login_response = self.client.post(
            reverse('notes:login'),
            {'username': 'owner', 'password': 'Safe-test-passphrase-42'},
        )

        self.assertRedirects(login_response, reverse('notes:dashboard'))
        logout_response = self.client.post(reverse('notes:logout'))
        self.assertRedirects(logout_response, reverse('notes:login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_public_share_is_available_without_login(self):
        public_note = Note.objects.create(
            user=self.owner,
            title='Public note',
            category=Note.Category.GENERAL_NOTE,
            content='Visible to anyone with the link',
            is_public=True,
        )

        response = self.client.get(
            reverse('notes:public_share', args=(public_note.share_id,))
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, public_note.title)

    def test_private_share_link_returns_404_without_login(self):
        self.assertEqual(
            self.client.get(
                reverse('notes:public_share', args=(self.note.share_id,))
            ).status_code,
            404,
        )

    def test_anonymous_users_are_redirected_from_dashboard(self):
        response = self.client.get(reverse('notes:dashboard'))

        self.assertRedirects(
            response,
            f"{reverse('notes:login')}?next={reverse('notes:dashboard')}",
        )


class NoteCategoryTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.owner = user_model.objects.create_user(
            username='category_owner',
            password='Safe-category-passphrase-42',
        )
        self.other_user = user_model.objects.create_user(
            username='category_other',
            password='Safe-category-passphrase-43',
        )

    def test_categories_are_private_and_available_in_dashboard_and_note_form(self):
        self.client.force_login(self.owner)
        owner_category_response = self.client.post(
            reverse('notes:category_create'),
            {'name': 'Work'},
        )
        self.assertRedirects(
            owner_category_response,
            reverse('notes:category_list'),
        )
        owner_category = NoteCategory.objects.get(user=self.owner, name='Work')
        Note.objects.create(
            user=self.owner,
            title='Work note',
            category=owner_category.value,
            content='Owner-only category',
        )

        self.client.force_login(self.other_user)
        self.client.post(reverse('notes:category_create'), {'name': 'Personal'})
        other_category = NoteCategory.objects.get(
            user=self.other_user,
            name='Personal',
        )
        self.assertEqual(
            self.client.get(
                reverse('notes:category_edit', args=(owner_category.pk,))
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                reverse('notes:category_delete', args=(owner_category.pk,))
            ).status_code,
            404,
        )

        self.client.force_login(self.owner)
        dashboard = self.client.get(reverse('notes:dashboard'))
        note_form = self.client.get(reverse('notes:note_create'))
        self.assertContains(dashboard, 'Work')
        self.assertContains(dashboard, f'category={owner_category.value}')
        self.assertNotContains(dashboard, 'Personal')
        self.assertContains(note_form, f'value="{owner_category.value}">Work</option>')
        self.assertNotContains(note_form, other_category.value)
        self.assertContains(note_form, '<option value="python">Python</option>')
        filtered_dashboard = self.client.get(
            reverse('notes:dashboard'),
            {'category': owner_category.value},
        )
        self.assertEqual(len(filtered_dashboard.context['notes']), 1)

    def test_note_form_rejects_another_users_custom_category(self):
        other_category = NoteCategory.objects.create(
            user=self.other_user,
            name='Private',
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('notes:note_create'),
            {
                'title': 'Invalid category note',
                'category': other_category.value,
                'tags': '',
                'content': 'This category belongs to someone else',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('Select a valid choice', response.context['form']['category'].errors[0])
        self.assertFalse(Note.objects.filter(title='Invalid category note').exists())

    def test_renaming_updates_notes_and_deleting_reassigns_them_to_general(self):
        category = NoteCategory.objects.create(user=self.owner, name='Reading')
        note = Note.objects.create(
            user=self.owner,
            title='Reading list',
            category=category.value,
            content='Books to read',
        )
        self.client.force_login(self.owner)

        edit_response = self.client.post(
            reverse('notes:category_edit', args=(category.pk,)),
            {'name': 'Research & Ideas'},
        )
        self.assertRedirects(edit_response, reverse('notes:category_list'))
        category.refresh_from_db()
        note.refresh_from_db()
        self.assertEqual(category.name, 'Research & Ideas')
        self.assertEqual(note.category, category.value)

        delete_response = self.client.post(
            reverse('notes:category_delete', args=(category.pk,))
        )
        self.assertRedirects(delete_response, reverse('notes:category_list'))
        note.refresh_from_db()
        self.assertEqual(note.category, Note.Category.GENERAL_NOTE)
        self.assertFalse(NoteCategory.objects.filter(pk=category.pk).exists())

    def test_custom_category_names_cannot_duplicate_builtin_categories(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('notes:category_create'),
            {'name': 'pYtHoN'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('built-in category', response.context['form']['name'].errors[0])
