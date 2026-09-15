from django.test import TestCase
from django.contrib.auth.models import User

from rest_framework.test import APIClient

from .models import Person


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

