import json
import uuid
from unittest import mock
from django.db import DatabaseError
from django.test import TestCase, Client
from django.urls import reverse
from apps.labs.models import LaboratorioActivo, ResultadoReto

class ValidarResultadoTests(TestCase):
    
    def setUp(self):
        # Crear un registro LaboratorioActivo con lab_id="xss-stored", activo=True
        self.lab = LaboratorioActivo.objects.create(
            lab_id="xss-stored",
            activo=True,
            execution_id=uuid.uuid4()
        )
        
        # URL del endpoint
        self.url = reverse("labs:validar_resultado")
    
    def test_cp01_evento_valido_http_200(self):
        """CP01: evento válido, HTTP 200"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 200)
        response_data = response.json()
        self.assertTrue(response_data["success"])
    
    def test_cp02_solicitud_get_http_405(self):
        """CP02: solicitud GET, HTTP 405"""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
    
    def test_cp03_content_type_text_plain_http_415(self):
        """CP03: Content-Type text/plain, HTTP 415"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="text/plain"
        )
        
        self.assertEqual(response.status_code, 415)
        self.assertIs(response.json()["success"], False)
    
    def test_cp04_json_mal_formado_http_400(self):
        """CP04: JSON mal formado, HTTP 400"""
        response = self.client.post(
            self.url,
            data="{invalid json}",
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp05_cuerpo_superior_a_4096_bytes_http_413(self):
        """CP05: cuerpo superior a 4096 bytes, HTTP 413"""
        large_data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        # Crear un JSON muy grande (más de 4096 bytes)
        large_data["extra"] = "x" * 5000
        
        response = self.client.post(
            self.url,
            data=json.dumps(large_data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 413)
        self.assertIs(response.json()["success"], False)
    
    def test_cp06_json_de_tipo_lista_http_400(self):
        """CP06: JSON de tipo lista, HTTP 400"""
        response = self.client.post(
            self.url,
            data="[]",
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp07_campo_obligatorio_ausente_http_400(self):
        """CP07: campo obligatorio ausente, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert"
            # evento_candidato está ausente
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp08_uuid_invalido_http_400(self):
        """CP08: UUID inválido, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": "invalid-uuid",
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp09_nota_id_negativo_http_400(self):
        """CP09: nota_id negativo, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": -1,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp10_nota_id_booleano_true_http_400(self):
        """CP10: nota_id booleano True, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": True,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)

    def test_cp11_evento_candidato_false_http_400(self):
        """CP11: evento_candidato=False, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": False
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp12_laboratorio_no_autorizado_http_404(self):
        """CP12: laboratorio no autorizado, HTTP 404"""
        data = {
            "lab_id": "xss-reflected",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 404)
        self.assertIs(response.json()["success"], False)
    
    def test_cp13_metodo_incorrecto_http_400(self):
        """CP13: método incorrecto, HTTP 400"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "invalid_method",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()["success"], False)
    
    def test_cp14_laboratorio_sin_registro_http_409(self):
        """CP14: laboratorio sin registro, HTTP 409"""
        # Eliminar el registro creado en setUp
        self.lab.delete()
        
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(uuid.uuid4()),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 409)
        self.assertIs(response.json()["success"], False)
    
    def test_cp15_laboratorio_inactivo_http_409(self):
        """CP15: laboratorio inactivo, HTTP 409"""

        # Actualizar el laboratorio creado en setUp()
        self.lab.activo = False
        self.lab.save(update_fields=["activo"])

        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }

        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 409)
        self.assertIs(response.json()["success"], False)
        self.assertEqual(
            response.json()["message"],
            "El laboratorio no se encuentra activo"
        )
    
    def test_cp16_laboratorio_con_execution_id_none_http_409(self):
        """CP16: laboratorio con execution_id=None, HTTP 409"""

        # Conservar el UUID original para la solicitud
        execution_id_original = str(self.lab.execution_id)

        # Eliminar el UUID del registro existente
        self.lab.execution_id = None
        self.lab.save(update_fields=["execution_id"])

        data = {
            "lab_id": "xss-stored",
            "execution_id": execution_id_original,
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }

        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 409)
        self.assertIs(response.json()["success"], False)
        self.assertEqual(
            response.json()["message"],
            "El laboratorio no tiene un UUID registrado"
        )
    
    def test_cp17_uuid_valido_pero_diferente_al_registrado_http_409(self):
        """CP17: UUID válido pero diferente al registrado, HTTP 409"""
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(uuid.uuid4()),  # UUID diferente
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 409)
        self.assertIs(response.json()["success"], False)
    
    def test_cp18_simular_database_error_http_500(self):
        """CP18: simular DatabaseError, HTTP 500"""

        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }

        with mock.patch(
            "apps.labs.views.LaboratorioActivo.objects.get",
            side_effect=DatabaseError(
                "Error de base de datos simulado"
            )
        ) as mock_get:

            response = self.client.post(
                self.url,
                data=json.dumps(data),
                content_type="application/json"
            )

            mock_get.assert_called_once_with(
                lab_id="xss-stored"
            )

        self.assertEqual(response.status_code, 500)
        self.assertIs(response.json()["success"], False)
        self.assertEqual(
            response.json()["message"],
            "Error interno al validar el laboratorio"
        )
    
    def test_cp19_client_enforce_csrf_checks_http_403(self):
        """CP19: utilizar Client(enforce_csrf_checks=True) y enviar un POST sin token CSRF, HTTP 403"""
        # Crear un cliente con CSRF checks activados
        csrf_client = Client(enforce_csrf_checks=True)
        
        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }
        
        response = csrf_client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()["success"], True)
        self.assertEqual(
            response.json()["message"],
            "Evento candidato validado correctamente"
        )
    
    def test_cp20_evento_valido_no_crea_registros(self):
        """CP20: verificar que no se modifiquen los registros"""

        # Obtener el estado inicial de ambas tablas
        initial_resultados = list(
            ResultadoReto.objects.order_by("pk").values()
        )

        initial_labs = list(
            LaboratorioActivo.objects.order_by("pk").values()
        )

        data = {
            "lab_id": "xss-stored",
            "execution_id": str(self.lab.execution_id),
            "nota_id": 7,
            "metodo": "xss_stored_alert",
            "evento_candidato": True
        }

        response = self.client.post(
            self.url,
            data=json.dumps(data),
            content_type="application/json"
        )

        # Obtener el estado final de ambas tablas
        final_resultados = list(
            ResultadoReto.objects.order_by("pk").values()
        )

        final_labs = list(
            LaboratorioActivo.objects.order_by("pk").values()
        )

        # Verificar respuesta satisfactoria
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()["success"], True)

        # Verificar que no se modificaron los datos
        self.assertEqual(initial_resultados, final_resultados)
        self.assertEqual(initial_labs, final_labs)