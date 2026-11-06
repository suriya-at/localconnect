import os

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, Http404, HttpResponse, HttpResponseForbidden
from django.urls import reverse_lazy
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import ListView, View, DetailView, CreateView, UpdateView, DeleteView
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.functions import Lower

from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend

from .models import Person, Message, FollowRequest, Skill, MAX_PROFILE_SKILLS
from .forms import PersonForm, RegisterForm
from .serializers import PersonSerializer, SkillSerializer, MessageSerializer
from .permissions import IsOwner
from .filters import PersonFilter


   
class PeopleView(LoginRequiredMixin, ListView):

    model = Person
    template_name = "core/person.html"
    context_object_name = "persons"
    paginate_by = 5

    def get_queryset(self):

     persons = (
        Person.objects
        .all()
        .order_by("id")
        .select_related("user")
        .prefetch_related("skills")
    )

     location = self.request.GET.get("location", "").strip()
     skill = self.request.GET.get("skill", "").strip()

    # Remember the last search in session
     if location or skill:
        self.request.session["last_location"] = location
        self.request.session["last_skill"] = skill

    # Location search
     if location:
        persons = persons.filter(
            location__icontains=location
        )

    # Skill search
     if skill:

        skills = [
            s.strip()
            for s in skill.split(",")
            if s.strip()
        ]

        query = Q()

        for s in skills:
            query |= Q(
                skills__name__icontains=s
            )

        persons = persons.filter(
            query
        ).distinct()

     return persons
 
    def get_context_data(self, **kwargs):

     context = super().get_context_data(**kwargs)

     context["location"] = self.request.GET.get(
        "location",
        ""
    )

     context["skill"] = self.request.GET.get(
        "skill",
        ""
    )

     context["current_user"] = self.request.user

    # Read session
     context["last_location"] = self.request.session.get(
        "last_location",
        ""
    )

     context["last_skill"] = self.request.session.get(
        "last_skill",
        ""
    )
     context["theme"] = self.request.COOKIES.get(
    "theme",
    "light"
)

     user = self.request.user
     if user.is_authenticated:
         # Pending incoming requests
         context["pending_incoming_requests"] = FollowRequest.objects.filter(
             receiver=user,
             status=FollowRequest.STATUS_PENDING
         ).select_related("sender", "sender__person")

         # Build maps for follow statuses
         sent_reqs = {
             fr.receiver_id: fr for fr in FollowRequest.objects.filter(sender=user)
         }
         received_reqs = {
             fr.sender_id: fr for fr in FollowRequest.objects.filter(receiver=user)
         }

         for person in context["persons"]:
             if not person.user or person.user == user:
                 person.follow_status = "self"
                 continue

             p_user_id = person.user.id
             sent = sent_reqs.get(p_user_id)
             received = received_reqs.get(p_user_id)

             if (sent and sent.status == FollowRequest.STATUS_ACCEPTED) or (received and received.status == FollowRequest.STATUS_ACCEPTED):
                 person.follow_status = "accepted"
             elif sent and sent.status == FollowRequest.STATUS_PENDING:
                 person.follow_status = "sent_pending"
             elif received and received.status == FollowRequest.STATUS_PENDING:
                 person.follow_status = "received_pending"
                 person.incoming_request_id = received.id
             else:
                 person.follow_status = "none"

     return context





    
def _normalise_skill_name(value):
    """Return a consistent, user-facing skill name or an empty string."""
    return " ".join((value or "").split())


@login_required
@require_GET
def skill_search(request):
    query = _normalise_skill_name(request.GET.get("q", ""))
    skills = Skill.objects.all()
    if query:
        skills = skills.filter(name__icontains=query)

    skills = skills.order_by(Lower("name"))[:10]
    return JsonResponse({
        "skills": [{"id": skill.id, "name": skill.name} for skill in skills],
        "max_skills": MAX_PROFILE_SKILLS,
    })


@login_required
@require_POST
def skill_create(request):
    name = _normalise_skill_name(request.POST.get("name", ""))
    if not name:
        return JsonResponse({"error": "Enter a skill name."}, status=400)
    if len(name) > 100:
        return JsonResponse({"error": "A skill name must be 100 characters or fewer."}, status=400)

    # The database constraint is the final guard against concurrent, differently
    # cased submissions. Reuse the canonical skill whenever it already exists.
    skill = Skill.objects.filter(name__iexact=name).first()
    created = False
    if skill is None:
        try:
            with transaction.atomic():
                skill = Skill.objects.create(name=name)
                created = True
        except IntegrityError:
            skill = Skill.objects.get(name__iexact=name)

    return JsonResponse({"id": skill.id, "name": skill.name, "created": created})


@login_required
def person_form(request):

    if request.method == "POST":
        form = PersonForm(request.POST, request.FILES)

        if form.is_valid():
            person = form.save(commit=False)
            person.user = request.user
            person.save()
            form.save_m2m()
            messages.success(request, "Profile created successfully!")
            return redirect("people")
    else:
        form = PersonForm()

    return render(request, "core/person_form.html", {
        "form": form
    })

@login_required
def edit_person(request):

    person = get_object_or_404(Person, user=request.user)

    if request.method == "POST":
        form = PersonForm(request.POST, request.FILES, instance=person)

        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("people")

    else:
        form = PersonForm(instance=person)

    return render(request, "core/person_form.html", {
        "form": form
    })

class PersonDeleteView(LoginRequiredMixin, DeleteView):
    model = Person
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("people")
    def get_queryset(self):
        return Person.objects.filter(
            user=self.request.user
        )

    def form_valid(self, form):
        messages.success(
            self.request,
            "Person deleted successfully!"
        )
        return super().form_valid(form)

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()

            Person.objects.create(
                user=user,
                name=user.username,
                location="Unknown"
            )

            return redirect("login")

    else:
        form = RegisterForm()

    return render(request, "core/register.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("people")

        else:
            return render(
                request,
                "core/login.html",
                {"error": "Invalid username or password"}
            )

    return render(request, "core/login.html")

def logout_view(request):
    logout(request)
    return redirect("login")


def home_view(request):
    return render(request, "core/home.html", {
        "user": request.user,
        "theme": request.COOKIES.get("theme", "light")
    })


@login_required
def send_follow_request(request, user_id):
    if request.method != "POST":
        return redirect("people")

    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, "You cannot send a follow request to yourself.")
        return redirect("people")

    follow_req, created = FollowRequest.objects.get_or_create(
        sender=request.user,
        receiver=target_user
    )
    if not created and follow_req.status == FollowRequest.STATUS_REJECTED:
        follow_req.status = FollowRequest.STATUS_PENDING
        follow_req.save()
        messages.success(request, f"Follow request re-sent to @{target_user.username}.")
    elif created:
        messages.success(request, f"Follow request sent to @{target_user.username}.")
    else:
        messages.info(request, f"Follow request to @{target_user.username} is already {follow_req.status}.")

    return redirect("people")


@login_required
def accept_follow_request(request, request_id):
    if request.method != "POST":
        return redirect("people")

    follow_req = get_object_or_404(FollowRequest, pk=request_id, receiver=request.user)
    follow_req.status = FollowRequest.STATUS_ACCEPTED
    follow_req.save()
    messages.success(request, f"Accepted follow request from @{follow_req.sender.username}!")
    return redirect("people")


@login_required
def reject_follow_request(request, request_id):
    if request.method != "POST":
        return redirect("people")

    follow_req = get_object_or_404(FollowRequest, pk=request_id, receiver=request.user)
    follow_req.status = FollowRequest.STATUS_REJECTED
    follow_req.save()
    messages.info(request, f"Rejected follow request from @{follow_req.sender.username}.")
    return redirect("people")


@login_required
def cancel_follow_request(request, user_id):
    if request.method != "POST":
        return redirect("people")

    FollowRequest.objects.filter(sender=request.user, receiver_id=user_id).delete()
    messages.info(request, "Follow request cancelled.")
    return redirect("people")


class PersonDetailView(LoginRequiredMixin, DetailView):
    model = Person
    template_name = "core/person_detail.html"
    context_object_name = "person"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        person = self.object
        user = self.request.user
        context["theme"] = self.request.COOKIES.get("theme", "light")
        
        if not person.user or person.user == user:
            context["follow_status"] = "self"
        else:
            p_user = person.user
            sent = FollowRequest.objects.filter(sender=user, receiver=p_user).first()
            received = FollowRequest.objects.filter(sender=p_user, receiver=user).first()

            if (sent and sent.status == FollowRequest.STATUS_ACCEPTED) or (received and received.status == FollowRequest.STATUS_ACCEPTED):
                context["follow_status"] = "accepted"
            elif sent and sent.status == FollowRequest.STATUS_PENDING:
                context["follow_status"] = "sent_pending"
            elif received and received.status == FollowRequest.STATUS_PENDING:
                context["follow_status"] = "received_pending"
                context["incoming_request_id"] = received.id
            else:
                context["follow_status"] = "none"

        return context
    
    
class PersonCreateView(LoginRequiredMixin, CreateView):
    model = Person
    form_class = PersonForm
    template_name = "core/person_form.html"
    success_url = reverse_lazy("people")

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Profile created successfully!")
        return super().form_valid(form)
 
class PersonUpdateView(LoginRequiredMixin, UpdateView):
    model = Person
    form_class = PersonForm
    template_name = "core/person_form.html"
    success_url = reverse_lazy("people")

    def get_queryset(self):
        return Person.objects.filter(
            user=self.request.user
        )

    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully!")
        return super().form_valid(form)

    
class DeleteAccountView(LoginRequiredMixin, View):

    def get(self, request):
        theme = request.session.get("theme", "light")
        return render(request, "core/confirm_delete_account.html", {"theme": theme})

    def post(self, request):
        user = request.user

        logout(request)
        user.delete()
        messages.success(request, "Your account has been deleted successfully.")

        return redirect("login")
    
    
def set_theme(request):

    theme = request.GET.get(
        "theme",
        "light"
    )

    response = redirect("people")

    response.set_cookie(
        "theme",
        theme,
        max_age=60 * 60 * 24 * 30
    )

    return response
class PersonAPIView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):

     if pk:

         person = get_object_or_404(
            Person,
            pk=pk
         )

         serializer = PersonSerializer(person)

         return Response(serializer.data)
 
     persons = Person.objects.all()

     serializer = PersonSerializer(
    persons,
     many=True
    )

     return Response(serializer.data)

    def post(self, request):

     serializer = PersonSerializer(
        data=request.data,
        context={"request": request}
    )

     if serializer.is_valid():

        serializer.save(
            user=request.user
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

     return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )

    
    def put(self, request, pk):

     person = get_object_or_404(
        Person,
        pk=pk,
        user=request.user
    )

     serializer = PersonSerializer(
        person,
        data=request.data
    )

     if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

     return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
     
    def patch(self, request, pk):
        print("Logged in user:", request.user)
        print("Logged in user ID:", request.user.id)
        print("Person ID:", pk)
        
        person = get_object_or_404(
            Person,
            pk=pk,
            user=request.user
        )
        self.check_object_permissions(request, person)
        serializer = PersonSerializer(
            person,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):
        person = get_object_or_404(
            Person,
            pk=pk,
            user=request.user
        )

        person.delete()

        return Response({
            "message": "Person deleted successfully"
        })


class PersonViewSet(ModelViewSet):
    serializer_class = PersonSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def handle_exception(self, exc):
        from rest_framework.exceptions import NotAuthenticated
        response = super().handle_exception(exc)
        if isinstance(exc, NotAuthenticated) and response is not None:
            response.status_code = 401
        return response
    filter_backends = [
    DjangoFilterBackend,
    SearchFilter,
    OrderingFilter,
]
    filterset_fields = {
    "location": ["exact", "icontains"],
    "skills": ["exact"],
}
    filterset_class = PersonFilter
    ordering_fields = ["name", "location"]
    ordering = ["name"]
    search_fields = ["name", "location"]
    def get_queryset(self):
        queryset = Person.objects.all()

        location = self.request.query_params.get("location")

        if location:
            queryset = queryset.filter(
                location__icontains=location
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    @action(detail=True, methods=["get"])
    def skills(self, request, pk=None):
     person = self.get_object()

     serializer = SkillSerializer(
        person.skills.all(),
        many=True
    )

     return Response(serializer.data)


class ChatView(LoginRequiredMixin, View):
    def get(self, request, username=None):
        theme = request.COOKIES.get("theme", "dark")
        target_user = None
        if username:
            target_user = get_object_or_404(User, username=username)
            # Security check: MUST have accepted follow request
            if not FollowRequest.is_follow_accepted(request.user, target_user):
                messages.error(request, f"Messaging is locked. You must have an accepted follow request with @{username} to chat.")
                return redirect("people")

        # Contacts list: Only users with accepted follow requests
        accepted_user_ids = set()
        reqs = FollowRequest.objects.filter(
            (Q(sender=request.user) | Q(receiver=request.user)) & Q(status=FollowRequest.STATUS_ACCEPTED)
        )
        for r in reqs:
            accepted_user_ids.add(r.receiver_id if r.sender_id == request.user.id else r.sender_id)

        contacts = User.objects.filter(id__in=accepted_user_ids).select_related("person")

        return render(request, "core/chat.html", {
            "current_user": request.user,
            "target_username": username,
            "target_user": target_user,
            "contacts": contacts,
            "theme": theme,
        })


class ConversationListAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        current_user = request.user
        accepted_user_ids = set()
        reqs = FollowRequest.objects.filter(
            (Q(sender=current_user) | Q(receiver=current_user)) & Q(status=FollowRequest.STATUS_ACCEPTED)
        )
        for r in reqs:
            accepted_user_ids.add(r.receiver_id if r.sender_id == current_user.id else r.sender_id)

        users = User.objects.filter(id__in=accepted_user_ids).select_related("person")
        data = []

        for u in users:
            user_ids = sorted([current_user.id, u.id])
            room_name = f"{user_ids[0]}_{user_ids[1]}"

            last_msg = Message.objects.filter(
                (Q(sender=current_user, recipient=u) | Q(sender=u, recipient=current_user))
            ).order_by("-timestamp").first()

            unread_count = Message.objects.filter(
                sender=u,
                recipient=current_user,
                is_read=False
            ).count()

            person_obj = getattr(u, "person", None)
            profile_pic = person_obj.profile_picture.url if (person_obj and person_obj.profile_picture) else ""

            data.append({
                "username": u.username,
                "name": person_obj.name if (person_obj and person_obj.name) else u.username,
                "profile_picture": profile_pic,
                "location": person_obj.location if person_obj else "Local",
                "room_name": room_name,
                "unread_count": unread_count,
                "last_message": last_msg.content if last_msg else ("Sent an attachment" if (last_msg and last_msg.attachment) else ""),
                "last_message_time": last_msg.timestamp.strftime("%H:%M") if last_msg else "",
                "last_message_sender": last_msg.sender.username if last_msg else "",
            })

        return Response(data)


class ChatMessageHistoryAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, username):
        target_user = get_object_or_404(User, username=username)

        # Security check: MUST have accepted follow request
        if not FollowRequest.is_follow_accepted(request.user, target_user):
            return Response({"error": "Forbidden: Follow request not accepted"}, status=status.HTTP_403_FORBIDDEN)

        messages = Message.objects.filter(
            (Q(sender=request.user, recipient=target_user) | Q(sender=target_user, recipient=request.user))
        ).order_by("timestamp")

        # Mark messages from target_user as read
        Message.objects.filter(sender=target_user, recipient=request.user, is_read=False).update(is_read=True)

        serializer = MessageSerializer(messages, many=True)
        return Response(serializer.data)


class ChatMessageUploadAPI(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file_obj = request.FILES.get("attachment")
        if not file_obj:
            return Response({"error": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST)

        recipient_username = request.data.get("recipient")
        recipient = get_object_or_404(User, username=recipient_username)

        # Security check: MUST have accepted follow request
        if not FollowRequest.is_follow_accepted(request.user, recipient):
            return Response({"error": "Forbidden: Follow request not accepted"}, status=status.HTTP_403_FORBIDDEN)

        msg = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            content=request.data.get("content", ""),
            attachment=file_obj
        )

        return Response({
            "id": msg.id,
            "attachment_url": msg.attachment.url if msg.attachment else "",
            "content": msg.content,
            "sender": request.user.username,
            "recipient": recipient.username,
            "timestamp": msg.timestamp.strftime("%H:%M")
        })


def _render_admin_setup_page(
    title: str,
    heading: str,
    body_text: str,
    note_title: str,
    note_text: str,
    status_code: int = 200,
) -> HttpResponse:
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        :root {{
            --bg: #0f172a;
            --card-bg: #1e293b;
            --border: #334155;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-green: #10b981;
            --accent-green-bg: rgba(16, 185, 129, 0.12);
            --warn-border: #f59e0b;
            --warn-bg: rgba(245, 158, 11, 0.12);
            --warn-text: #fbbf24;
            --btn-bg: #2563eb;
            --btn-hover: #1d4ed8;
        }}
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: var(--bg);
            color: var(--text-main);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
        }}
        .setup-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            max-width: 540px;
            width: 100%;
            padding: 36px 32px;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.4), 0 8px 10px -6px rgba(0, 0, 0, 0.3);
        }}
        .icon-wrap {{
            width: 52px;
            height: 52px;
            border-radius: 12px;
            background: var(--accent-green-bg);
            color: var(--accent-green);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 26px;
            margin-bottom: 20px;
        }}
        h1 {{
            font-size: 1.45rem;
            font-weight: 700;
            margin-bottom: 12px;
            color: var(--text-main);
            line-height: 1.35;
        }}
        p.desc {{
            font-size: 1rem;
            color: var(--text-muted);
            margin-bottom: 24px;
            line-height: 1.5;
        }}
        .alert-box {{
            background: var(--warn-bg);
            border-left: 4px solid var(--warn-border);
            padding: 16px;
            border-radius: 8px;
            margin-bottom: 28px;
        }}
        .alert-box strong {{
            display: block;
            color: var(--warn-text);
            font-size: 0.9rem;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            margin-bottom: 6px;
        }}
        .alert-box p {{
            color: #fef3c7;
            font-size: 0.95rem;
            line-height: 1.45;
        }}
        .alert-box code {{
            background: rgba(0, 0, 0, 0.3);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: monospace;
            color: #fde68a;
        }}
        .btn-admin {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 100%;
            background: var(--btn-bg);
            color: #ffffff;
            font-weight: 600;
            padding: 12px 20px;
            border-radius: 8px;
            text-decoration: none;
            transition: background 0.15s ease;
            font-size: 1rem;
        }}
        .btn-admin:hover {{
            background: var(--btn-hover);
        }}
    </style>
</head>
<body>
    <div class="setup-card">
        <div class="icon-wrap">✓</div>
        <h1>{heading}</h1>
        <p class="desc">{body_text}</p>
        <div class="alert-box">
            <strong>{note_title}</strong>
            <p>{note_text}</p>
        </div>
        <a href="/admin/" class="btn-admin">Go to Django Admin Panel &rarr;</a>
    </div>
</body>
</html>"""
    return HttpResponse(html, status=status_code)


@require_GET
@never_cache
def setup_admin(request, secret):
    """
    Temporary one-time admin setup endpoint for deployment environments (e.g. Render Free)
    without shell access.
    """
    # 1. Gating check: Must be explicitly enabled
    enabled = os.environ.get("ADMIN_SETUP_ENABLED", "").strip().lower()
    if enabled not in ("true", "1", "yes"):
        raise Http404("Not Found")

    # 2. Secret authentication: Constant-time comparison against ADMIN_SETUP_SECRET
    expected_secret = os.environ.get("ADMIN_SETUP_SECRET", "")
    if not expected_secret or not constant_time_compare(secret, expected_secret):
        return HttpResponseForbidden("Forbidden")

    # 3. Read admin credentials from environment
    admin_username = os.environ.get("ADMIN_USERNAME", "").strip()
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")

    if not admin_username or not admin_password:
        return HttpResponseForbidden("Forbidden")

    User = get_user_model()

    # 4. Check if the specified username already exists
    existing_user = User.objects.filter(username=admin_username).first()
    if existing_user:
        if existing_user.is_superuser:
            return _render_admin_setup_page(
                title="Admin Account Exists - LocaConnect",
                heading="Admin account already exists.",
                body_text="You can now log in to the Django admin panel.",
                note_title="IMPORTANT:",
                note_text="Disable <code>ADMIN_SETUP_ENABLED</code> in Render Environment before continuing.",
                status_code=200,
            )
        return _render_admin_setup_page(
            title="User Already Exists - LocaConnect",
            heading="Account conflict detected.",
            body_text="A user with this username already exists and is not a superuser.",
            note_title="IMPORTANT:",
            note_text="Disable <code>ADMIN_SETUP_ENABLED</code> in Render Environment before continuing.",
            status_code=400,
        )

    # 5. One-time setup protection: refuse if any superuser already exists
    if User.objects.filter(is_superuser=True).exists():
        return _render_admin_setup_page(
            title="Admin Setup Disabled - LocaConnect",
            heading="Admin account already exists.",
            body_text="An administrator account is already present. Additional admin setup is disabled.",
            note_title="IMPORTANT:",
            note_text="Disable <code>ADMIN_SETUP_ENABLED</code> in Render Environment before continuing.",
            status_code=200,
        )

    # 6. Atomically create the superuser
    with transaction.atomic():
        user = User(
            username=admin_username,
            email=admin_email,
            is_staff=True,
            is_superuser=True,
            is_active=True,
        )
        user.set_password(admin_password)
        user.save()

    return _render_admin_setup_page(
        title="Admin Setup Success - LocaConnect",
        heading="Admin account created successfully.",
        body_text="You can now log in to the Django admin panel.",
        note_title="IMPORTANT:",
        note_text="Disable <code>ADMIN_SETUP_ENABLED</code> in Render Environment before continuing.",
        status_code=200,
    )

