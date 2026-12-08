from django.conf import settings
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from core.user.infra.user_django_app.models import User


class TermosAceiteTest(TestCase):
    """Aceite dos termos de uso e da política de privacidade (LGPD)."""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="admin.termos@test.local", password="password-123", name="Admin", user_type=User.ADMIN
        )
        self.student = User.objects.create_user(
            email="aluno.termos@test.local", password="password-123", name="Aluno", user_type=User.STUDENT
        )

    def _me(self):
        self.client.force_authenticate(user=self.student)
        return self.client.get(f"/api/users/{self.student.id}/")

    def test_termos_aceitos_falso_por_padrao(self):
        response = self._me()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIs(response.data["termos_aceitos"], False)

    def test_aceitar_termos_grava_versao_e_data(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post("/api/users/aceitar-termos/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIs(response.data["termos_aceitos"], True)
        self.assertEqual(response.data["termos_versao"], settings.TERMOS_VERSAO)

        self.student.refresh_from_db()
        self.assertEqual(self.student.termos_versao, settings.TERMOS_VERSAO)
        self.assertIsNotNone(self.student.termos_aceitos_em)
        self.assertIs(self._me().data["termos_aceitos"], True)

    def test_termos_versao_antiga_nao_conta(self):
        User.objects.filter(id=self.student.id).update(termos_versao="2025-01")
        self.assertIs(self._me().data["termos_aceitos"], False)

    def test_termos_aceitos_so_para_a_propria_pessoa(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(f"/api/users/{self.student.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("termos_aceitos", response.data)

    def test_aceitar_termos_exige_login(self):
        response = self.client.post("/api/users/aceitar-termos/")
        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))
        self.student.refresh_from_db()
        self.assertIsNone(self.student.termos_aceitos_em)
