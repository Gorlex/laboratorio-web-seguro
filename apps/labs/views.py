from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect, csrf_exempt
from django.views.decorators.http import require_POST
from django.db import DatabaseError
from django.utils import timezone
from .registry import LABORATORIOS
from .services import iniciar_laboratorio, finalizar_laboratorio
from .models import LaboratorioActivo
import json
from uuid import UUID

@csrf_exempt
@require_POST
def validar_resultado_view(request):
    """
    Valida la estructura de un evento JSON y verifica que corresponda
    a un laboratorio autorizado y a una ejecución activa registrada
    en Django, sin almacenar el cumplimiento académico.
    """
    # Verificar el Content-Type
    content_type = request.content_type
    if content_type != 'application/json':
        return JsonResponse({
            "success": False,
            "message": "Formato de contenido no soportado. Se requiere application/json"
        }, status=415)
    
    # Limitar el tamaño del cuerpo a 4096 bytes
    try:
        content_length = int(request.META.get("CONTENT_LENGTH") or 0)
    except (ValueError, TypeError):
        return JsonResponse({
            "success": False,
            "message": "Content-Length inválido"
        }, status=400)

    if content_length < 0:
        return JsonResponse({
            "success": False,
            "message": "Content-Length inválido"
        }, status=400)

    if content_length > 4096:
        return JsonResponse({
            "success": False,
            "message": "El cuerpo de la solicitud excede los 4096 bytes"
        }, status=413)

    # Leer como máximo 4097 bytes para detectar exceso de tamaño
    body = request.read(4097)

    if len(body) > 4096:
        return JsonResponse({
            "success": False,
            "message": "El cuerpo de la solicitud excede los 4096 bytes"
        }, status=413)
    
    # Procesar el cuerpo JSON
    try:
        data = json.loads(body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        return JsonResponse({
            "success": False,
            "message": "Formato JSON inválido en el cuerpo de la solicitud"
        }, status=400)
    
    # Verificar que el contenido sea un diccionario
    if not isinstance(data, dict):
        return JsonResponse({
            "success": False,
            "message": "El contenido debe ser un objeto JSON (diccionario)"
        }, status=400)
    
    # Validar campos obligatorios
    # lab_id: cadena de texto no vacía, máximo 100 caracteres
    if 'lab_id' not in data or not isinstance(data['lab_id'], str) or not data['lab_id'].strip() or len(data['lab_id']) > 100:
        return JsonResponse({
            "success": False,
            "message": "El campo lab_id es obligatorio, debe ser una cadena no vacía y con máximo 100 caracteres"
        }, status=400)
    
    # execution_id: cadena de texto con formato UUID válido
    if 'execution_id' not in data or not isinstance(data['execution_id'], str):
        return JsonResponse({
            "success": False,
            "message": "El campo execution_id es obligatorio y debe ser una cadena de texto"
        }, status=400)
    
    try:
        execution_id = UUID(data['execution_id'])
    except ValueError:
        return JsonResponse({
            "success": False,
            "message": "El campo execution_id debe tener un formato UUID válido"
        }, status=400)
    
    # nota_id: número entero positivo, excluyendo valores booleanos, máximo 2**63 - 1
    if (
        'nota_id' not in data
        or type(data['nota_id']) is not int
        or not 1 <= data['nota_id'] <= 2**63 - 1
    ):
        return JsonResponse({
            "success": False,
            "message": "El campo nota_id es obligatorio, debe ser un número entero positivo y no puede exceder 2^63 - 1"
        }, status=400)
    
    # metodo: cadena de texto no vacía, máximo 100 caracteres
    if 'metodo' not in data or not isinstance(data['metodo'], str) or not data['metodo'].strip() or len(data['metodo']) > 100:
        return JsonResponse({
            "success": False,
            "message": "El campo metodo es obligatorio, debe ser una cadena no vacía y con máximo 100 caracteres"
        }, status=400)
    
    # evento_candidato: valor booleano estrictamente igual a True
    if 'evento_candidato' not in data or not isinstance(data['evento_candidato'], bool) or data['evento_candidato'] is not True:
        return JsonResponse({
            "success": False,
            "message": "El campo evento_candidato es obligatorio y debe ser estrictamente el valor booleano True"
        }, status=400)
    
    # Si llegamos aquí, la estructura es válida
    # Obtener los datos previamente validados
    lab_id = data['lab_id']
    metodo = data['metodo']

    # Verificar que el laboratorio esté autorizado
    if lab_id not in LABORATORIOS:
        return JsonResponse({
            "success": False,
            "message": "Laboratorio no autorizado"
        }, status=404)

    # Métodos de validación autorizados por laboratorio
    metodos_autorizados = {
        "xss-stored": "xss_stored_alert"
    }

    # Verificar el método de validación
    if metodos_autorizados.get(lab_id) != metodo:
        return JsonResponse({
            "success": False,
            "message": "Método de validación no autorizado"
        }, status=400)

    # Consultar el registro del laboratorio
    try:
        lab_registro = LaboratorioActivo.objects.get(
            lab_id=lab_id
        )

    except LaboratorioActivo.DoesNotExist:
        return JsonResponse({
            "success": False,
            "message": "El laboratorio no tiene una ejecución registrada"
        }, status=409)

    except DatabaseError as db_error:
        print(f"Error al consultar laboratorio activo: {db_error}")
        return JsonResponse({
            "success": False,
            "message": "Error interno al validar el laboratorio"
        }, status=500)

    # Verificar que el laboratorio esté activo
    if not lab_registro.activo:
        return JsonResponse({
            "success": False,
            "message": "El laboratorio no se encuentra activo"
        }, status=409)

    # Verificar que exista un UUID registrado
    if lab_registro.execution_id is None:
        return JsonResponse({
            "success": False,
            "message": "El laboratorio no tiene un UUID registrado"
        }, status=409)

    # Comparar el UUID recibido con el registrado
    if lab_registro.execution_id != execution_id:
        return JsonResponse({
            "success": False,
            "message": "El UUID no corresponde a la ejecución activa"
        }, status=409)

    # Todas las validaciones son satisfactorias
    return JsonResponse({
        "success": True,
        "message": "Evento candidato validado correctamente"
    }, status=200)


@require_POST
@csrf_protect
def iniciar_laboratorio_view(request, lab_id):
    """
    Inicia un laboratorio autorizado mediante Docker Compose.
    """
    # Verificar que el laboratorio esté en la lista blanca
    if lab_id not in LABORATORIOS:
        return JsonResponse({
            "success": False,
            "message": "Laboratorio no autorizado"
        }, status=404)

    # Iniciar el laboratorio usando el servicio existente
    try:
        resultado = iniciar_laboratorio(lab_id)
    except Exception as e:
        # Registrar la excepción y devolver error 500
        print(f"Error al iniciar laboratorio: {e}")
        return JsonResponse({
            "success": False,
            "message": "Error interno al iniciar el laboratorio"
        }, status=500)

    # Devolver la respuesta JSON
    if resultado["success"]:
        return JsonResponse({
            "success": True,
            "message": "Laboratorio iniciado correctamente"
        })
    else:
        return JsonResponse({
            "success": False,
            "message": "No fue posible iniciar el laboratorio"
        }, status=503)


@require_POST
@csrf_protect
def finalizar_laboratorio_view(request, lab_id):
    """
    Finaliza un laboratorio autorizado mediante Docker Compose.
    """
    # Verificar que el laboratorio esté en la lista blanca
    if lab_id not in LABORATORIOS:
        return JsonResponse({
            "success": False,
            "message": "Laboratorio no autorizado"
        }, status=404)

    # Finalizar el laboratorio usando el servicio existente
    try:
        resultado = finalizar_laboratorio(lab_id)
    except Exception as e:
        # Registrar la excepción y devolver error 500
        print(f"Error al finalizar laboratorio: {e}")
        return JsonResponse({
            "success": False,
            "message": "Error interno al finalizar el laboratorio"
        }, status=500)

    # Devolver la respuesta JSON
    if resultado["success"]:
        return JsonResponse({
            "success": True,
            "message": "Laboratorio finalizado correctamente"
        })
    else:
        return JsonResponse({
            "success": False,
            "message": "No fue posible finalizar el laboratorio"
        }, status=503)


@require_POST
@csrf_protect
def registrar_actividad_view(request, lab_id):
    """
    Registra la última actividad de un laboratorio activo.
    """
    # Verificar que el laboratorio esté en la lista blanca
    if lab_id not in LABORATORIOS:
        return JsonResponse({
            "success": False,
            "message": "Laboratorio no autorizado"
        }, status=404)

    try:
        # Obtener la hora actual
        ahora = timezone.now()

        # Actualizar únicamente el campo ultima_actividad de un registro activo
        actualizados = LaboratorioActivo.objects.filter(
            lab_id=lab_id,
            activo=True
        ).update(
            ultima_actividad=ahora
        )

        # Si no se actualizó ningún registro, el laboratorio no está activo
        if actualizados == 0:
            return JsonResponse({
                "success": False,
                "message": "El laboratorio no se encuentra activo"
            }, status=409)

        # Si se actualizó correctamente
        return JsonResponse({
            "success": True,
            "message": "Actividad registrada correctamente",
            "lab_id": lab_id,
            "ultima_actividad": ahora.isoformat()
        })

    except DatabaseError as db_error:
        # Registrar el error pero devolver respuesta genérica al cliente
        print(f"Error de base de datos al registrar actividad: {db_error}")
        return JsonResponse({
            "success": False,
            "message": "No fue posible registrar la actividad del laboratorio"
        }, status=500)
