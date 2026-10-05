from django.contrib.auth.models import User
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models.functions import Lower


MAX_PROFILE_SKILLS = 15


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_skill_name_ci"),
        ]

    def __str__(self):
        return self.name


class Person(models.Model):
    user = models.OneToOneField(
    User,
    on_delete=models.CASCADE,
    null=True,
    blank=True
)
    

    name = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    skills = models.ManyToManyField(
    Skill,
    blank=True
)
    profile_picture = models.ImageField(
    upload_to="profile_pictures/",
    blank=True,
    null=True
)

    def __str__(self):
        return self.name


class Profile(models.Model):
    person = models.OneToOneField(
        Person,
        on_delete=models.CASCADE
    )

    bio = models.TextField()
    education = models.CharField(max_length=200)

    def __str__(self):
        return self.person.name


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    content = models.TextField(blank=True, default="")
    attachment = models.ImageField(upload_to="chat_attachments/", blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["timestamp"]

    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username}: {self.content[:20]}"


class FollowRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_REJECTED = "rejected"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_REJECTED, "Rejected"),
    ]

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_follow_requests")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_follow_requests")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["sender", "receiver"], name="unique_follow_request")
        ]
        ordering = ["-created_at"]

    def clean(self):
        if self.sender_id and self.receiver_id and self.sender_id == self.receiver_id:
            raise ValidationError("Users cannot send follow requests to themselves.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sender.username} -> {self.receiver.username} ({self.status})"

    @classmethod
    def is_follow_accepted(cls, user_a, user_b):
        """Checks if an accepted follow request exists between user_a and user_b"""
        if not user_a or not user_b or user_a.is_anonymous or user_b.is_anonymous:
            return False
        return cls.objects.filter(
            models.Q(sender=user_a, receiver=user_b, status=cls.STATUS_ACCEPTED) |
            models.Q(sender=user_b, receiver=user_a, status=cls.STATUS_ACCEPTED)
        ).exists()
