from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from register.models import Profile, ensure_profile
from register.serializers import normalize_phone


class UserSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=20,
        write_only=True,
    )
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = get_user_model()
        fields = ('id', 'username', 'first_name', 'last_name', 'email', 'phone', 'password')

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if phone and Profile.objects.filter(phone=phone).exclude(
            user=getattr(self.instance, 'pk', None)
        ).exists():
            raise serializers.ValidationError('Bu telefon raqam boshqa foydalanuvchiga biriktirilgan.')
        return phone or ''

    @transaction.atomic
    def create(self, validated_data):
        phone = validated_data.pop('phone', '')
        user = self.Meta.model.objects.create_user(**validated_data)
        profile = ensure_profile(user)
        profile.phone = phone or None
        profile.save(update_fields=['phone'])
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        phone = validated_data.pop('phone', None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=['password'])
        if phone is not None:
            profile = ensure_profile(instance)
            profile.phone = phone or None
            profile.save(update_fields=['phone'])
        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)
        profile = getattr(instance, 'profile', None)
        data['phone'] = profile.phone if profile else ''
        return data