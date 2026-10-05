from rest_framework import serializers
from .models import Person, Skill, Message, MAX_PROFILE_SKILLS
from django.contrib.auth.models import User



class SkillSerializer(serializers.ModelSerializer):

    class Meta:
        model = Skill
        fields = ["id", "name"]



class PersonSerializer(serializers.ModelSerializer):

    # Display complete skill information
    skills = SkillSerializer(
        many=True,
        read_only=True
    )
    skill_count = serializers.SerializerMethodField()
    # Accept skill IDs when creating/updating
    skill_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Skill.objects.all(),
        source="skills",
        write_only=True
    )

    class Meta:
        model = Person
        fields = [
            "id",
            "name",
            "location",
            "skills",
            "skill_ids",
            "skill_count",
            "profile_picture",
            "user",
        ]
        read_only_fields = ["id", "user"]

    # -------------------------
    # NAME VALIDATION
    # -------------------------

    def validate_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Name cannot be empty."
            )

        if len(value) < 2:
            raise serializers.ValidationError(
                "Name must contain at least 2 characters."
            )

        if len(value) > 50:
            raise serializers.ValidationError(
                "Name cannot exceed 50 characters."
            )

        if not all(
            char.isalpha() or char.isspace()
            for char in value
        ):
            raise serializers.ValidationError(
                "Name can contain only letters and spaces."
            )

        return value

    # -------------------------
    # LOCATION VALIDATION
    # -------------------------

    def validate_location(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Location cannot be empty."
            )

        if len(value) < 2:
            raise serializers.ValidationError(
                "Location must contain at least 2 characters."
            )

        if len(value) > 100:
            raise serializers.ValidationError(
                "Location cannot exceed 100 characters."
            )

        return value

    # -------------------------
    # OBJECT-LEVEL VALIDATION
    # -------------------------

    def validate(self, data):

        request = self.context.get("request")

        # Get submitted values.
        # For PATCH, use existing values if
        # the field was not included.

        name = data.get(
            "name",
            getattr(self.instance, "name", None)
        )

        location = data.get(
            "location",
            getattr(self.instance, "location", None)
        )

        skills = data.get("skills")
        if skills is not None and len(skills) > MAX_PROFILE_SKILLS:
            raise serializers.ValidationError({
                "skill_ids": f"You can add up to {MAX_PROFILE_SKILLS} skills to your profile."
            })

        # Check duplicate name + location

        if name and location:

            qs = Person.objects.filter(
                name__iexact=name,
                location__iexact=location
            )

            # Don't compare the object with itself
            if self.instance:
                qs = qs.exclude(
                    pk=self.instance.pk
                )

            if qs.exists():
                raise serializers.ValidationError({
                    "non_field_errors": [
                        "A person with this name already exists in this location."
                    ]
                })

        # -------------------------
        # ONE PROFILE PER USER
        # -------------------------

        if request and request.user.is_authenticated:

            # Only check when creating a new Person
            if not self.instance:

                if Person.objects.filter(
                    user=request.user
                ).exists():

                    raise serializers.ValidationError({
                        "user": "You already have a Person profile."
                    })

        return data
    def get_skill_count(self, obj):
     return obj.skills.count()


class MessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.ReadOnlyField(source="sender.username")
    recipient_username = serializers.ReadOnlyField(source="recipient.username")
    formatted_time = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            "id",
            "sender",
            "sender_username",
            "recipient",
            "recipient_username",
            "content",
            "attachment",
            "timestamp",
            "formatted_time",
            "is_read",
        ]
        read_only_fields = ["id", "sender", "timestamp", "formatted_time"]

    def get_formatted_time(self, obj):
        return obj.timestamp.strftime("%H:%M")