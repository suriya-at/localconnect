import json
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Message, Person, FollowRequest

# Global dict to track active usernames and their connection counts
ONLINE_USER_COUNTS = {}


def add_online_user(username: str) -> bool:
    """Increment connection count; return True if user just transitioned to online."""
    count = ONLINE_USER_COUNTS.get(username, 0)
    ONLINE_USER_COUNTS[username] = count + 1
    return count == 0


def remove_online_user(username: str) -> bool:
    """Decrement connection count; return True if user just transitioned to offline."""
    if username in ONLINE_USER_COUNTS:
        ONLINE_USER_COUNTS[username] -= 1
        if ONLINE_USER_COUNTS[username] <= 0:
            ONLINE_USER_COUNTS.pop(username, None)
            return True
    return False


def get_online_users() -> list:
    """Return list of active online usernames."""
    return list(ONLINE_USER_COUNTS.keys())


# Compatibility alias
ONLINE_USERS = ONLINE_USER_COUNTS


class ChatConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):
        self.user = self.scope.get("user")

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]

        # Security check: verify accepted follow request between users
        is_allowed = await self.is_follow_accepted_by_identifier(self.user, self.room_name)
        if not is_allowed:
            await self.close(code=4003)
            return

        self.room_group_name = f"chat_{self.room_name}"

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        # Track user online presence
        just_online = add_online_user(self.user.username)

        await self.accept()

        # Notify presence channel if user transitioned to online
        if just_online:
            await self.channel_layer.group_send(
                "global_presence",
                {
                    "type": "presence_update",
                    "username": self.user.username,
                    "status": "online"
                }
            )

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

        if hasattr(self, "user") and self.user.is_authenticated:
            went_offline = remove_online_user(self.user.username)
            # Notify presence channel if user transitioned to offline
            if went_offline:
                await self.channel_layer.group_send(
                    "global_presence",
                    {
                        "type": "presence_update",
                        "username": self.user.username,
                        "status": "offline"
                    }
                )

    async def receive_json(self, content):
        msg_type = content.get("type")

        if msg_type == "chat_message":
            recipient_username = content.get("recipient")
            text_content = content.get("content", "").strip()
            attachment_url = content.get("attachment_url", "")

            if not recipient_username or (not text_content and not attachment_url):
                return

            recipient_user = await self.get_user(recipient_username)
            if not recipient_user:
                return

            # Save message to database
            message = await self.save_message(
                sender=self.user,
                recipient=recipient_user,
                content=text_content,
                attachment_url=attachment_url
            )

            # Broadcast message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat_message_broadcast",
                    "id": message.id,
                    "sender": self.user.username,
                    "recipient": recipient_username,
                    "content": message.content,
                    "attachment_url": attachment_url or (message.attachment.url if message.attachment else ""),
                    "timestamp": message.timestamp.strftime("%H:%M"),
                    "is_read": False,
                }
            )

        elif msg_type == "typing":
            is_typing = content.get("is_typing", True)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "typing_broadcast",
                    "sender": self.user.username,
                    "is_typing": is_typing
                }
            )

        elif msg_type == "read_receipt":
            target_username = content.get("sender")
            if target_username:
                await self.mark_messages_as_read(sender_username=target_username, recipient=self.user)
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        "type": "read_receipt_broadcast",
                        "reader": self.user.username,
                        "sender": target_username
                    }
                )

    async def chat_message_broadcast(self, event):
        await self.send_json(event)

    async def typing_broadcast(self, event):
        # Don't echo typing back to the sender
        if event["sender"] != self.user.username:
            await self.send_json(event)

    async def read_receipt_broadcast(self, event):
        await self.send_json(event)

    @database_sync_to_async
    def get_user(self, username):
        try:
            return User.objects.get(username=username)
        except User.DoesNotExist:
            return None

    @database_sync_to_async
    def save_message(self, sender, recipient, content, attachment_url):
        msg = Message.objects.create(
            sender=sender,
            recipient=recipient,
            content=content
        )
        if attachment_url and attachment_url.startswith("/media/"):
            # store relative path if pre-uploaded
            relative_path = attachment_url.replace("/media/", "")
            msg.attachment = relative_path
            msg.save()
        return msg

    @database_sync_to_async
    def mark_messages_as_read(self, sender_username, recipient):
        Message.objects.filter(
            sender__username=sender_username,
            recipient=recipient,
            is_read=False
        ).update(is_read=True)

    @database_sync_to_async
    def is_follow_accepted_by_identifier(self, current_user, room_name):
        parts = room_name.split("_")
        target_user = None
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            id1, id2 = int(parts[0]), int(parts[1])
            if current_user.id not in (id1, id2):
                return False
            target_id = id2 if current_user.id == id1 else id1
            target_user = User.objects.filter(id=target_id).first()
        else:
            target_user = User.objects.filter(username=room_name).first()
            if target_user and current_user.id == target_user.id:
                return False

        if not target_user:
            return False

        return FollowRequest.is_follow_accepted(current_user, target_user)



class PresenceConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):
        self.user = self.scope.get("user")

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(
            "global_presence",
            self.channel_name
        )

        just_online = add_online_user(self.user.username)
        await self.accept()

        # Send initial online users list
        await self.send_json({
            "type": "online_list",
            "users": get_online_users()
        })

        if just_online:
            await self.channel_layer.group_send(
                "global_presence",
                {
                    "type": "presence_update",
                    "username": self.user.username,
                    "status": "online"
                }
            )

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            "global_presence",
            self.channel_name
        )

        if hasattr(self, "user") and self.user.is_authenticated:
            went_offline = remove_online_user(self.user.username)
            if went_offline:
                await self.channel_layer.group_send(
                    "global_presence",
                    {
                        "type": "presence_update",
                        "username": self.user.username,
                        "status": "offline"
                    }
                )

    async def presence_update(self, event):
        await self.send_json(event)
