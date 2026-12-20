from collections.abc import Mapping

from rest_framework import serializers


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown = set(data) - set(self.fields)
            if unknown:
                raise serializers.ValidationError(
                    {field: ["Неизвестное поле."] for field in sorted(unknown)}
                )
        return super().to_internal_value(data)


class RegisterSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=8, max_length=128, write_only=True)
    full_name = serializers.CharField(min_length=2, max_length=255)


class LoginSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=1, max_length=128, write_only=True)


class RefreshSerializer(StrictSerializer):
    refresh_token = serializers.CharField(write_only=True)


class UserPatchSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=255, required=False)
    full_name = serializers.CharField(min_length=2, max_length=255, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Передайте хотя бы одно поле для изменения.")
        return attrs


class SlotFieldsSerializer(StrictSerializer):
    title = serializers.CharField(min_length=2, max_length=255)
    description = serializers.CharField(max_length=10000, allow_null=True, allow_blank=True, required=False)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    location = serializers.CharField(max_length=255, allow_null=True, allow_blank=True, required=False)
    format = serializers.ChoiceField(choices=("offline", "online", "hybrid"))
    online_url = serializers.URLField(max_length=500, allow_null=True, required=False)
    capacity = serializers.IntegerField(min_value=1, max_value=10000)
    is_recurring = serializers.BooleanField(required=False, default=False)
    recurrence_rule = serializers.CharField(max_length=255, allow_null=True, allow_blank=True, required=False)

    def validate(self, attrs):
        current = self.context.get("current", {})
        values = {**current, **attrs}
        if values["ends_at"] <= values["starts_at"]:
            raise serializers.ValidationError({"ends_at": ["Должно быть позже starts_at."]})
        online_url = values.get("online_url")
        if values["format"] in ("online", "hybrid") and not online_url:
            raise serializers.ValidationError({"online_url": ["Обязательно для online/hybrid формата."]})
        if values["format"] == "offline" and online_url:
            raise serializers.ValidationError({"online_url": ["Для offline формата должно быть null."]})
        recurring = values.get("is_recurring", False)
        recurrence_rule = values.get("recurrence_rule")
        if recurring and not recurrence_rule:
            raise serializers.ValidationError({"recurrence_rule": ["Обязательно для повторяющегося слота."]})
        if not recurring and recurrence_rule:
            raise serializers.ValidationError({"recurrence_rule": ["Должно быть null, если слот не повторяется."]})
        return attrs


class SlotCreateSerializer(SlotFieldsSerializer):
    title = serializers.CharField(min_length=2, max_length=255)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    format = serializers.ChoiceField(choices=("offline", "online", "hybrid"))
    capacity = serializers.IntegerField(min_value=1, max_value=10000)


class SlotPatchSerializer(StrictSerializer):
    title = serializers.CharField(min_length=2, max_length=255, required=False)
    description = serializers.CharField(max_length=10000, allow_null=True, allow_blank=True, required=False)
    starts_at = serializers.DateTimeField(required=False)
    ends_at = serializers.DateTimeField(required=False)
    location = serializers.CharField(max_length=255, allow_null=True, allow_blank=True, required=False)
    format = serializers.ChoiceField(choices=("offline", "online", "hybrid"), required=False)
    online_url = serializers.URLField(max_length=500, allow_null=True, required=False)
    capacity = serializers.IntegerField(min_value=1, max_value=10000, required=False)
    is_recurring = serializers.BooleanField(required=False)
    recurrence_rule = serializers.CharField(max_length=255, allow_null=True, allow_blank=True, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Передайте хотя бы одно поле для изменения.")
        current = self.context["current"]
        merged = SlotFieldsSerializer(data={**current, **attrs})
        if not merged.is_valid():
            raise serializers.ValidationError(merged.errors)
        return attrs


class SlotReplaceSerializer(SlotFieldsSerializer):
    description = serializers.CharField(max_length=10000, allow_null=True, allow_blank=True)
    location = serializers.CharField(max_length=255, allow_null=True, allow_blank=True)
    online_url = serializers.URLField(max_length=500, allow_null=True)
    is_recurring = serializers.BooleanField()
    recurrence_rule = serializers.CharField(max_length=255, allow_null=True, allow_blank=True)


class BookingCreateSerializer(StrictSerializer):
    slot_id = serializers.IntegerField(min_value=1)


class BookingCancelSerializer(StrictSerializer):
    cancel_reason = serializers.CharField(max_length=500, allow_null=True, allow_blank=True, required=False)


class WaitlistCreateSerializer(StrictSerializer):
    slot_id = serializers.IntegerField(min_value=1)
