from django.conf import settings
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate
from core.user.domain.validations import (
    validate_user_collaborator_status, 
    validate_evaluator_creation,
    validate_user_advisor_status
)

from .models import User, Evaluator, Class, UserClass, Specialty, Certificate


class UserViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserClass
        fields = [
            "id",
            "class_name",
            "user",
            "year",
        ]
class UserClassSerializer(serializers.Serializer):
    class_name = serializers.CharField(source='class_name.name')
    year = serializers.IntegerField()
    


class UserRetrieveSerializer(serializers.Serializer):
    """Usado no login (users/<id>) e na atualizacao do usuario logado no front.
    O front le is_advisor/is_collaborator/is_evaluator/is_management do usuario
    logado, entao todos precisam vir aqui — sem eles o menu Administrativo e a
    aprovacao de proposta pelo orientador nao funcionam."""

    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(read_only=True)
    name = serializers.CharField(read_only=True)
    user_type = serializers.CharField(read_only=True)
    user_classes = UserClassSerializer(many=True, read_only=True)
    is_advisor = serializers.BooleanField(read_only=True)
    is_collaborator = serializers.BooleanField(read_only=True)
    is_management = serializers.BooleanField(read_only=True)
    is_evaluator = serializers.SerializerMethodField()

    def get_is_evaluator(self, obj):
        return hasattr(obj, "evaluator")

    def to_representation(self, instance):
        data = super().to_representation(instance)

        # is_management e permissao interna: so a propria pessoa e quem administra enxergam.
        viewer = getattr(self.context.get("request"), "user", None)
        can_see_management = bool(
            viewer
            and getattr(viewer, "is_authenticated", False)
            and (
                viewer.id == instance.id
                or viewer.user_type == User.ADMIN
                or getattr(viewer, "is_management", False)
            )
        )
        if not can_see_management:
            data.pop("is_management", None)

        # LGPD: se a pessoa já aceitou a versão atual dos termos. Só ela mesma vê.
        if viewer and getattr(viewer, "is_authenticated", False) and viewer.id == instance.id:
            data["termos_aceitos"] = instance.termos_versao == settings.TERMOS_VERSAO

        return data
    

class UserSerializer(serializers.ModelSerializer):
    user_classes = UserClassSerializer(many=True, read_only=True)
    is_evaluator = serializers.SerializerMethodField()

    def get_is_evaluator(self, obj):
        return hasattr(obj, 'evaluator')

    def validate(self, attrs):
        # Usando validação do domínio para colaboradores
        user_type = attrs.get('user_type', getattr(self.instance, 'user_type', None))
        is_collaborator = attrs.get('is_collaborator', getattr(self.instance, 'is_collaborator', False))
        
        attrs_to_validate = {
            'user_type': user_type,
            'is_collaborator': is_collaborator
        }
        validate_user_collaborator_status(attrs_to_validate)
        
        # Usando validação do domínio para orientadores
        is_advisor = attrs.get('is_advisor', getattr(self.instance, 'is_advisor', False))
        
        attrs_to_validate = {
            'user_type': user_type,
            'is_advisor': is_advisor
        }
        validate_user_advisor_status(attrs_to_validate)
        
        return attrs

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "name",
            "user_type",
            "user_classes",
            "team",
            "name_search",
            "registration",
            "is_evaluator",
            "is_advisor",
            "is_collaborator",
            "specialities"
        ]
        depth=2
    def Create(self, validated_data):
        return User.objects.create_user(**validated_data)

class EvaluatorUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "user_type",
        ]


class EvaluatorSerializer(serializers.ModelSerializer):
    user = EvaluatorUserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.exclude(user_type=User.STUDENT),
        source='user',
        write_only=True
    )
    
    def validate_user_id(self, value):
        # Usando validação do domínio para avaliadores
        validate_evaluator_creation(value)
        return value
    
    class Meta:
        model = Evaluator
        fields = ["id", "user", "user_id"]

class UserPublicSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = [
            "id",
            "email",
            "name",
            "user_type",
            "user_classes",
            "is_evaluator",
            "is_advisor",
            "is_collaborator",
            "specialities",
        ]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if not email or not password:
            raise serializers.ValidationError('É necessário fornecer email e senha.')


        user = authenticate(request=self.context.get('request'), email=email, password=password)


        if not user:
            raise serializers.ValidationError('Email ou senha inválidos.')

        # Marcar confirmação na primeira autenticação bem-sucedida (evita reautenticar)
        if not user.is_confirmed:
            from django.db import transaction
            with transaction.atomic():
                User.objects.filter(id=user.id).update(is_confirmed=True)

        # Evita uma segunda chamada a authenticate feita por super().validate
        # Geramos os tokens diretamente
        self.user = user
        refresh = self.get_token(user)
        data = {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }

        return data
class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = ["id", "name"]
        depth = 1

class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = ["id", "name"]
        depth = 1
        
class CertificateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Certificate
        fields = ["id", "user_id", "work_id", "hash_validate", "created_at", "updated_at"]
        read_only_fields = ["id", "hash_validate", "created_at", "updated_at"]

