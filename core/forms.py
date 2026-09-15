from django import forms
from .models import Person
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password



class PersonForm(forms.ModelForm):

    class Meta:
        model = Person
        fields = ["name","location", "skills", "profile_picture"]
        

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