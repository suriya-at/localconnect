from django import forms
from .models import Person, MAX_PROFILE_SKILLS
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password



class PersonForm(forms.ModelForm):

    class Meta:
        model = Person
        fields = [
            "name",
            "location",
            "email",
            "linkedin_url",
            "skills",
            "profile_picture",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter full name"
            }),
            "location": forms.TextInput(attrs={
                "id": "id_location",
                "class": "form-control",
                "placeholder": "Type location manually or click 'Select Location'"
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "yourname@example.com"
            }),
            "linkedin_url": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://www.linkedin.com/in/username"
            }),
            "skills": forms.SelectMultiple(attrs={
                "id": "id_skills",
                "class": "skill-native-select",
            }),
        }

    def clean_location(self):
        location = self.cleaned_data.get("location", "").strip()
        if not location:
            raise forms.ValidationError("Location cannot be empty. Please select a valid location.")
        if len(location) > 100:
            # Trim formatted address if longer than model max_length
            location = location[:100]
        return location

    def clean_skills(self):
        skills = self.cleaned_data.get("skills")
        if skills and skills.count() > MAX_PROFILE_SKILLS:
            raise forms.ValidationError(
                f"You can add up to {MAX_PROFILE_SKILLS} skills to your profile."
            )
        return skills
        

class RegisterForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput
    )

    password2 = forms.CharField(
        widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ["username", "email"]

    def clean_username(self):
        username = self.cleaned_data["username"]

        if len(username) < 3:
            raise forms.ValidationError(
                "Username must contain at least 3 characters."
            )

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(
                "This username is already taken."
            )

        return username

    def clean_password(self):
        password = self.cleaned_data["password"]

        validate_password(password)

        return password

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        password2 = cleaned_data.get("password2")

        if password and password2:
            if password != password2:
                raise forms.ValidationError(
                    "Passwords do not match."
                )

        return cleaned_data
