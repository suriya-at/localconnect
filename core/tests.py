from django.test import TestCase
from django.contrib.auth.models import User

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

