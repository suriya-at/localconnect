from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from secrets import token_urlsafe
from unittest.mock import patch

from rest_framework.test import APIClient

from .models import Person, Skill, MAX_PROFILE_SKILLS


class PersonAPITest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123"
        )

        self.person = Person.objects.create(
            user=self.user,
            name="Arun",
            location="Coimbatore"
        )

        self.client = APIClient()

        # Login/authenticate user for API testing
        self.client.force_authenticate(user=self.user)


    # --------------------------------------------------
    # GET TEST
    # --------------------------------------------------

    def test_get_people(self):
        response = self.client.get("/api/people/")

        self.assertEqual(response.status_code, 200)


    # --------------------------------------------------
    # PUT TEST
    # --------------------------------------------------

    def test_put_person(self):
        response = self.client.put(
            f"/api/people/{self.person.id}/",
            {
                "name": "Arun Kumar",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        self.person.refresh_from_db()

        self.assertEqual(self.person.name, "Arun Kumar")
        self.assertEqual(self.person.location, "Chennai")


    # --------------------------------------------------
    # PATCH TEST
    # --------------------------------------------------

    def test_patch_person(self):
        response = self.client.patch(
            f"/api/people/{self.person.id}/",
            {
                "location": "Chennai"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        self.person.refresh_from_db()

        self.assertEqual(self.person.location, "Chennai")


    # --------------------------------------------------
    # DELETE TEST
    # --------------------------------------------------

    def test_delete_person(self):
        response = self.client.delete(
            f"/api/people/{self.person.id}/"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Person.objects.filter(id=self.person.id).exists()
        )


    # --------------------------------------------------
    # UNAUTHENTICATED USER TEST
    # --------------------------------------------------

    def test_unauthenticated_user(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            f"/api/people/{self.person.id}/"
        )

        self.assertEqual(response.status_code, 401)


    # --------------------------------------------------
    # AUTHENTICATED USER GET TEST
    # --------------------------------------------------

    def test_authenticated_user_can_get_person(self):
        response = self.client.get(
            f"/api/people/{self.person.id}/"
        )

        self.assertEqual(response.status_code, 200)


    # --------------------------------------------------
    # OWNER UPDATE TEST
    # --------------------------------------------------

    def test_owner_can_update_person(self):
        response = self.client.patch(
            f"/api/people/{self.person.id}/",
            {
                "location": "Chennai"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)


    # --------------------------------------------------
    # NON-OWNER UPDATE TEST
    # --------------------------------------------------

    def test_non_owner_cannot_update_person(self):

        other_user = User.objects.create_user(
            username="otheruser",
            password="testpass123"
        )

        self.client.force_authenticate(
            user=other_user
        )

        response = self.client.patch(
            f"/api/people/{self.person.id}/",
            {
                "location": "Chennai"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 403)


    # --------------------------------------------------
    # INVALID NAME - EMPTY
    # --------------------------------------------------

    def test_invalid_name(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # INVALID NAME - NUMBERS
    # --------------------------------------------------

    def test_name_with_numbers(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Arun123",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # INVALID NAME - SPECIAL CHARACTERS
    # --------------------------------------------------

    def test_name_with_special_characters(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Arun@123",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # NAME TOO SHORT
    # --------------------------------------------------

    def test_name_too_short(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "A",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # EMPTY LOCATION
    # --------------------------------------------------

    def test_empty_location(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Kumar",
                "location": "",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # LOCATION TOO SHORT
    # --------------------------------------------------

    def test_location_too_short(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Kumar",
                "location": "C",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # DUPLICATE PERSON TEST
    # --------------------------------------------------

    def test_duplicate_person(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Arun",
                "location": "Coimbatore",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # DUPLICATE USER PROFILE TEST
    # --------------------------------------------------

    def test_duplicate_user_profile(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Another Person",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # INVALID SKILL ID TEST
    # --------------------------------------------------

    def test_invalid_skill_id(self):

        response = self.client.post(
            "/api/people/",
            {
                "name": "Kumar",
                "location": "Chennai",
                "skill_ids": [9999]
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    # --------------------------------------------------
    # VALID POST TEST
    # --------------------------------------------------

    def test_create_person(self):

        # Create a new user because
        # testuser already has a Person profile

        new_user = User.objects.create_user(
            username="newuser",
            password="testpass123"
        )

        self.client.force_authenticate(
            user=new_user
        )

        response = self.client.post(
            "/api/people/",
            {
                "name": "Kumar",
                "location": "Chennai",
                "skill_ids": []
            },
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Person.objects.filter(
                user=new_user,
                name="Kumar",
                location="Chennai"
            ).exists()
        )


class DeleteAccountViewTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="accountdeluser",
            password="password123"
        )

    def test_delete_account_get_confirmation(self):
        self.client.login(username="accountdeluser", password="password123")
        response = self.client.get("/delete-account/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/confirm_delete_account.html")
        self.assertContains(response, "Delete Account")
        self.assertContains(response, "@accountdeluser")

    def test_delete_account_post_deletes_user(self):
        self.client.login(username="accountdeluser", password="password123")
        response = self.client.post("/delete-account/")
        self.assertRedirects(response, "/login/")
        self.assertFalse(User.objects.filter(id=self.user.id).exists())


class LocationFeatureTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="locationuser",
            password="password123"
        )

    def test_person_form_valid_location(self):
        from .forms import PersonForm
        form = PersonForm(data={
            "name": "Location Test",
            "location": "Bengaluru, Karnataka, India"
        })
        self.assertTrue(form.is_valid())

    def test_person_form_empty_location(self):
        from .forms import PersonForm
        form = PersonForm(data={
            "name": "Location Test",
            "location": "   "
        })
        self.assertFalse(form.is_valid())
        self.assertIn("location", form.errors)

    def test_create_person_with_location(self):
        self.client.login(username="locationuser", password="password123")
        response = self.client.post("/person-form/", {
            "name": "New Person",
            "location": "Mumbai, Maharashtra, India"
        })
        self.assertEqual(response.status_code, 302)
        person = Person.objects.get(user=self.user)
        self.assertEqual(person.location, "Mumbai, Maharashtra, India")

    def test_edit_person_location(self):
        person = Person.objects.create(
            user=self.user,
            name="Original Person",
            location="Old Location"
        )
        self.client.login(username="locationuser", password="password123")
        response = self.client.post(f"/edit/{person.id}/", {
            "name": "Updated Person",
            "location": "New York, NY, USA"
        })
        self.assertEqual(response.status_code, 302)
        person.refresh_from_db()
        self.assertEqual(person.location, "New York, NY, USA")

    def test_create_person_with_manual_location(self):
        self.client.login(username="locationuser", password="password123")
        response = self.client.post("/person-form/", {
            "name": "Manual Location Person",
            "location": "Custom Typed Location 123 Street"
        })
        self.assertEqual(response.status_code, 302)
        person = Person.objects.get(name="Manual Location Person")
        self.assertEqual(person.location, "Custom Typed Location 123 Street")


class ProfileContactDetailsTest(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password123")
        self.other_user = User.objects.create_user(username="other", password="password123")
        self.person = Person.objects.create(
            user=self.owner,
            name="Profile Owner",
            location="Chennai"
        )

    def test_owner_can_save_contact_details(self):
        self.client.login(username="owner", password="password123")
        response = self.client.post(f"/edit/{self.person.id}/", {
            "name": "Profile Owner",
            "location": "Chennai",
            "email": "owner@example.com",
            "linkedin_url": "https://www.linkedin.com/in/profile-owner",
        })
        self.assertEqual(response.status_code, 302)
        self.person.refresh_from_db()
        self.assertEqual(self.person.email, "owner@example.com")
        self.assertEqual(self.person.linkedin_url, "https://www.linkedin.com/in/profile-owner")

    def test_contact_details_render_only_when_present(self):
        self.client.login(username="owner", password="password123")
        response = self.client.get(f"/person/{self.person.id}/")
        self.assertNotContains(response, "View LinkedIn Profile")

        self.person.email = "owner@example.com"
        self.person.linkedin_url = "https://www.linkedin.com/in/profile-owner"
        self.person.save()
        response = self.client.get(f"/person/{self.person.id}/")
        self.assertContains(response, 'href="mailto:owner@example.com"')
        self.assertContains(response, 'target="_blank"')
        self.assertContains(response, 'rel="noopener noreferrer"')

    def test_other_user_cannot_edit_owner_contact_details(self):
        self.client.login(username="other", password="password123")
        response = self.client.post(f"/edit/{self.person.id}/", {
            "name": "Changed",
            "location": "Mumbai",
            "email": "other@example.com",
            "linkedin_url": "https://www.linkedin.com/in/other",
        })
        self.assertEqual(response.status_code, 404)
        self.person.refresh_from_db()
        self.assertIsNone(self.person.email)


class SkillSelectorTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="skillowner", password="password123")
        self.person = Person.objects.create(user=self.user, name="Skill Owner", location="Chennai")
        self.client.login(username="skillowner", password="password123")

    def test_search_and_create_skill_reuses_case_insensitive_match(self):
        Skill.objects.get_or_create(name="Machine Learning")
        response = self.client.get("/skills/search/?q=machine")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["skills"][0]["name"], "Machine Learning")

        response = self.client.post("/skills/create/", {"name": "Astrophotography"})
        self.assertEqual(response.status_code, 200)
        skill_id = response.json()["id"]

        response = self.client.post("/skills/create/", {"name": " astrophotography "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], skill_id)
        self.assertEqual(Skill.objects.filter(name__iexact="astrophotography").count(), 1)

    def test_form_enforces_maximum_skill_limit(self):
        skills = [Skill.objects.create(name=f"Skill {index}") for index in range(MAX_PROFILE_SKILLS + 1)]
        from .forms import PersonForm
        form = PersonForm(data={
            "name": self.person.name,
            "location": self.person.location,
            "skills": [skill.id for skill in skills],
        }, instance=self.person)
        self.assertFalse(form.is_valid())
        self.assertIn("skills", form.errors)

    def test_people_search_matches_user_created_skill(self):
        skill = Skill.objects.create(name="Astrophotography")
        self.person.skills.add(skill)
        response = self.client.get("/people/?skill=astrophotography")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Skill Owner")


class ProvisionAdminCommandTest(TestCase):

    def test_command_is_disabled_without_the_deployment_gate(self):
        with patch.dict("os.environ", {"BOOTSTRAP_ADMIN_ON_DEPLOY": "false"}, clear=False):
            with self.assertRaises(CommandError):
                call_command("provision_admin")

    def test_command_creates_and_updates_one_administrator(self):
        username = f"deployment-admin-{token_urlsafe(8)}"
        password = f"{token_urlsafe(24)}Aa1!"
        environment = {
            "BOOTSTRAP_ADMIN_ON_DEPLOY": "true",
            "DJANGO_ADMIN_USERNAME": username,
            "DJANGO_ADMIN_PASSWORD": password,
        }
        with patch.dict("os.environ", environment, clear=False):
            call_command("provision_admin")
            call_command("provision_admin")

        users = User.objects.filter(username=username)
        self.assertEqual(users.count(), 1)
        user = users.get()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password(password))


class SetupAdminEndpointTest(TestCase):

    def setUp(self):
        self.secret = "test-secure-setup-token-987"
        self.username = "render_admin"
        self.email = "admin@example.com"
        self.password = "SuperSecurePassword123!"

    def test_returns_404_when_disabled_or_missing(self):
        # 1. When variable is missing
        with patch.dict("os.environ", {}, clear=True):
            response = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(response.status_code, 404)

        # 2. When variable is explicitly false
        with patch.dict("os.environ", {"ADMIN_SETUP_ENABLED": "false"}, clear=True):
            response = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(response.status_code, 404)

    def test_returns_403_when_secret_invalid_or_missing(self):
        env = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": self.username,
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": self.password,
        }
        with patch.dict("os.environ", env, clear=True):
            # Wrong secret in URL
            response = self.client.get("/setup-admin/wrong-token/")
            self.assertEqual(response.status_code, 403)

        # Missing secret in environment
        env_no_secret = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_USERNAME": self.username,
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": self.password,
        }
        with patch.dict("os.environ", env_no_secret, clear=True):
            response = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(response.status_code, 403)

    def test_returns_403_when_credentials_missing_in_env(self):
        env = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": "",
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": "",
        }
        with patch.dict("os.environ", env, clear=True):
            response = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(response.status_code, 403)

    def test_creates_superuser_successfully(self):
        env = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": self.username,
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": self.password,
        }
        with patch.dict("os.environ", env, clear=True):
            response = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(response.status_code, 200)

            # Check required response text
            content = response.content.decode("utf-8")
            self.assertIn("Admin account created successfully.", content)
            self.assertIn("You can now log in to the Django admin panel.", content)
            self.assertIn("IMPORTANT:", content)
            self.assertIn("Disable <code>ADMIN_SETUP_ENABLED</code> in Render Environment before continuing.", content)
            # NEVER expose password
            self.assertNotIn(self.password, content)

        # Verify created user in database
        User = get_user_model()
        user = User.objects.get(username=self.username)
        self.assertEqual(user.email, self.email)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password(self.password))

    def test_refuses_duplicate_and_extra_superuser_creation(self):
        env = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": self.username,
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": self.password,
        }
        with patch.dict("os.environ", env, clear=True):
            # First request creates user
            res1 = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(res1.status_code, 200)

            # Second request with same credentials refuses duplicate
            res2 = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(res2.status_code, 200)
            self.assertIn("Admin account already exists.", res2.content.decode("utf-8"))
            self.assertNotIn(self.password, res2.content.decode("utf-8"))

        User = get_user_model()
        self.assertEqual(User.objects.filter(username=self.username).count(), 1)

        # Attempt to create another admin under a different username when superuser exists
        env_another = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": "second_admin",
            "ADMIN_EMAIL": "second@example.com",
            "ADMIN_PASSWORD": "SecondPassword123!",
        }
        with patch.dict("os.environ", env_another, clear=True):
            res3 = self.client.get(f"/setup-admin/{self.secret}/")
            self.assertEqual(res3.status_code, 200)
            self.assertIn("Admin account already exists.", res3.content.decode("utf-8"))
            self.assertEqual(User.objects.filter(username="second_admin").count(), 0)

    def test_supports_both_with_and_without_trailing_slash(self):
        env = {
            "ADMIN_SETUP_ENABLED": "true",
            "ADMIN_SETUP_SECRET": self.secret,
            "ADMIN_USERNAME": self.username,
            "ADMIN_EMAIL": self.email,
            "ADMIN_PASSWORD": self.password,
        }
        with patch.dict("os.environ", env, clear=True):
            # Without trailing slash
            response = self.client.get(f"/setup-admin/{self.secret}")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Admin account created successfully.", response.content.decode("utf-8"))


