from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
from datetime import datetime
import os
from contextlib import closing
import json
import urllib.request
import urllib.error
import socket
from uuid import UUID

app = Flask(__name__)

# ⚠️ CLAVE SECRETA - Necesaria para sesiones
app.secret_key = 'clave_secreta_de_laboratorio_no_usar_en_produccion_12345'

# Configuración de sesión
app.config['SESSION_COOKIE_NAME'] = 'sesion_paciente'
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 1 día
app.config['SESSION_COOKIE_HTTPONLY'] = False  # ⚠️ SOLO PARA LABORATORIO

# Función para conectar a la base de datos
def get_db():
    conn = sqlite3.connect('notas.db')
    conn.row_factory = sqlite3.Row
    return conn

# Función para inicializar la base de datos
# Función para inicializar la base de datos con datos ficticios
def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Crear la tabla si no existe
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notas_medicas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente TEXT NOT NULL,
            nota TEXT NOT NULL,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Verificar si ya hay datos (para no duplicar al reiniciar)
    cursor.execute('SELECT COUNT(*) FROM notas_medicas')
    if cursor.fetchone()[0] == 0:
        # Datos ficticios precargados
        notas_iniciales = [
            {
                'paciente': 'Roberto Sánchez López',
                'nota': 'Paciente masculino de 58 años acude a consulta por dolor torácico de 3 días de evolución. Se realiza electrocardiograma sin alteraciones agudas. Se indica reposo relativo y se programa ecocardiograma para la próxima semana. Tensión arterial: 140/90 mmHg.'
            },
            {
                'paciente': 'Lucía Martínez Ruiz',
                'nota': 'Paciente femenina de 32 años, gestante de 24 semanas. Control prenatal rutinario sin complicaciones. Peso: 68 kg, tensión arterial: 110/70 mmHg. Fetocardia presente y regular. Se solicitan análisis de laboratorio de segundo trimestre.'
            },
            {
                'paciente': 'Miguel Ángel Torres',
                'nota': 'Paciente masculino de 45 años con antecedente de diabetes mellitus tipo 2. Hemoglobina glicosilada: 7.8%. Se ajusta dosis de metformina a 1000 mg cada 12 horas. Se refuerza educación sobre dieta y ejercicio. Próximo control en 3 meses.'
            },
            {
                'paciente': 'Carmen Elena Vega',
                'nota': 'Paciente femenina de 67 años con diagnóstico de hipertensión arterial sistémica. Actualmente en tratamiento con losartán 50 mg/día. Tensión arterial en consultorio: 135/85 mmHg. Sin síntomas asociados. Se mantiene esquema actual.'
            }
           
        ]
        
        for nota in notas_iniciales:
            cursor.execute(
                'INSERT INTO notas_medicas (paciente, nota) VALUES (?, ?)',
                (nota['paciente'], nota['nota'])
            )
        
        conn.commit()
        print("✅ Base de datos inicializada con 4 notas ficticias")
    else:
        print("ℹ️  La base de datos ya contiene datos, no se insertaron registros nuevos.")
    
    conn.close()

# Datos ficticios de médicos
MEDICOS = [
    {
        'id': 1,
        'nombre': 'Dra. María Elena Rodríguez',
        'especialidad': 'Cardiología',
        'semblanza': 'Especialista en cardiología clínica e intervencionista con más de 15 años de experiencia en el diagnóstico y tratamiento de enfermedades cardiovasculares. Graduada con honores de la Universidad Nacional.',
        'certificaciones': [
            'Consejo Colombiano de Cardiología A.C.',
            'American Heart Association',
            'Sociedad Interamericana de Cardiología'
        ],
        'servicios': [
            'Electrocardiograma',
            'Ecocardiograma',
            'Prueba de esfuerzo',
            'Holter de ritmo',
            'Monitoreo ambulatorio de presión arterial'
        ],
        'enfermedades': [
            'Hipertensión arterial',
            'Arritmias cardiacas',
            'Insuficiencia cardiaca',
            'Enfermedad coronaria',
            'Cardiopatías congénitas'
        ],
        'horarios': [
            'Lunes a Viernes: 9:00 AM - 2:00 PM',
            'Sábados: 9:00 AM - 1:00 PM'
        ],
        'imagen': 'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&h=300&fit=crop'
    },
    {
        'id': 2,
        'nombre': 'Dr. Carlos Alberto Mendoza',
        'especialidad': 'Pediatría',
        'semblanza': 'Pediatra con subespecialidad en neonatología. Dedicado al cuidado integral de la salud infantil desde el nacimiento hasta la adolescencia. Enfoque en medicina preventiva y desarrollo infantil.',
        'certificaciones': [
            'Consejo Colombiano de Pediatría A.C.',
            'Academia Americana de Pediatría',
            'Sociedad Latinoamericana de Pediatría'
        ],
        'servicios': [
            'Consulta pediátrica general',
            'Control de niño sano',
            'Vacunación',
            'Evaluación del desarrollo',
            'Atención de urgencias pediátricas'
        ],
        'enfermedades': [
            'Infecciones respiratorias',
            'Asma infantil',
            'Alergias alimentarias',
            'Enfermedades infecciosas',
            'Problemas de crecimiento'
        ],
        'horarios': [
            'Lunes a Viernes: 10:00 AM - 3:00 PM',
            'Urgencias: 24/7'
        ],
        'imagen': 'https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&h=300&fit=crop'
    },
    {
        'id': 3,
        'nombre': 'Dra. Ana Lucía Fernández',
        'especialidad': 'Dermatología',
        'semblanza': 'Dermatóloga clínica y estética con amplia experiencia en el tratamiento de enfermedades de la piel, cabello y uñas. Especializada en dermatología cosmética y procedimientos láser.',
        'certificaciones': [
            'Consejo Mexicano de Dermatología A.C.',
            'American Academy of Dermatology',
            'Sociedad Española de Dermatología'
        ],
        'servicios': [
            'Consulta dermatológica',
            'Dermatoscopia digital',
            'Biopsias de piel',
            'Tratamientos láser',
            'Peelings químicos',
            'Crioterapia'
        ],
        'enfermedades': [
            'Acné',
            'Psoriasis',
            'Dermatitis atópica',
            'Cáncer de piel',
            'Alopecia',
            'Rosácea'
        ],
        'horarios': [
            'Lunes a Viernes: 8:00 AM - 1:00 PM y 4:00 PM - 7:00 PM',
            'Sábados: 9:00 AM - 2:00 PM'
        ],
        'imagen': 'https://images.unsplash.com/photo-1594824476967-48c8b964273f?w=300&h=300&fit=crop'
    }
]

# Ruta principal - Dashboard de médicos
@app.route('/')
def dashboard():
    # Simulamos un "login" creando una sesión con datos del usuario
    if 'usuario_id' not in session:
        session['usuario_id'] = 1001
        session['usuario_nombre'] = 'Dr. García'
        session['rol'] = 'medico'
    
    return render_template('dashboard.html', 
                         medicos=MEDICOS, 
                         usuario=session.get('usuario_nombre'))

# Ruta para formulario de notas médicas
@app.route('/notas')
def index():
    return render_template('index.html', usuario=session.get('usuario_nombre'))

# Ruta para guardar la nota
@app.route('/guardar', methods=['POST'])
def guardar():
    paciente = request.form.get('paciente')
    nota = request.form.get('nota')
    
    if paciente and nota:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO notas_medicas (paciente, nota) VALUES (?, ?)',
            (paciente, nota)
        )
        conn.commit()
        conn.close()
        return redirect(url_for('listar'))
    
    return redirect(url_for('index'))

# Ruta para listar las notas (AQUÍ ESTÁ LA VULNERABILIDAD)
@app.route('/listar')
def listar():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM notas_medicas ORDER BY fecha_creacion DESC')
    notas = cursor.fetchall()
    conn.close()
    return render_template('listar.html', notas=notas, usuario=session.get('usuario_nombre'))

# Función auxiliar para enviar resultado a Django
def enviar_resultado_django(nota_id):
    """
    Envía un evento candidato a Django mediante HTTP POST.
    """
    # Obtener execution_id desde el entorno
    execution_id = os.getenv("LAB_EXECUTION_ID")
    
    # Validar que execution_id exista y sea un UUID válido
    if not execution_id:
        app.logger.error("LAB_EXECUTION_ID no disponible")
        return {
            "success": False,
            "message": "ID de ejecución no disponible"
        }, 500
    # Validar el UUID
    try:
        execution_id = str(UUID(execution_id))
    except ValueError:
        app.logger.error("LAB_EXECUTION_ID inválido")
        
        return {
            "success": False,
            "message": "ID de ejecución inválido"
        }, 500

    # Construir el payload
    payload = {
        "lab_id": "xss-stored",
        "execution_id": execution_id,
        "nota_id": nota_id,
        "metodo": "xss_stored_alert",
        "evento_candidato": True
    }

    # Serializar y codificar el payload
    json_data = json.dumps(payload).encode('utf-8')

    # Crear la solicitud HTTP
    req = urllib.request.Request(
        url="http://host.docker.internal:8000/labs/validar-resultado/",
        data=json_data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        method='POST'
    )

    try:
        # Ejecutar la solicitud con timeout
        with urllib.request.urlopen(req, timeout=5) as response:
            # Leer y decodificar la respuesta
            status_code = response.status
            response_data = response.read(4097)
            
            if len(response_data) > 4096:
                    app.logger.warning(
                        "Respuesta de Django demasiado extensa"
                    )

                    return {
                        "success": False,
                        "message": "Respuesta de Django no válida"
                    }, 502

            result = json.loads(
                    response_data.decode("utf-8")
                )            
        # Comprobar que Django aceptó el evento
        if (
            status_code == 200
            and isinstance(result, dict)
            and result.get("success") is True
        ):
            return {
                "success": True,
                "lab_id": "xss-stored",
                "nota_id": nota_id,
                "metodo": "xss_stored_alert",
                "message": "Evento candidato validado correctamente"
            }, 200

        app.logger.warning(
            "Django devolvió una respuesta no válida"
        )

        return {
            "success": False,
            "message": "Respuesta de Django no válida"
        }, 502

    except urllib.error.HTTPError as e:

        codigo_http = e.code

        app.logger.warning(
            "Django rechazó el evento: HTTP %s",
            codigo_http
        )

        e.close()

        mensajes = {
            400: "Django rechazó los datos del evento",
            404: "Laboratorio no autorizado por Django",
            409: "La ejecución del laboratorio no es válida"
        }

        if codigo_http in mensajes:
            return {
                "success": False,
                "message": mensajes[codigo_http]
            }, codigo_http

        return {
            "success": False,
            "message": "Error en el servicio receptor de Django"
        }, 502

    except urllib.error.URLError as e:

        app.logger.warning(
            "Error de comunicación con Django: %s",
            e.reason
        )

        if isinstance(e.reason, (TimeoutError, socket.timeout)):
            return {
                "success": False,
                "message": "Tiempo de espera agotado"
            }, 504

        return {
            "success": False,
            "message": "No se puede conectar con Django"
        }, 503

    except (TimeoutError, socket.timeout):

        app.logger.warning(
            "Tiempo de espera agotado al consultar Django"
        )

        return {
            "success": False,
            "message": "Tiempo de espera agotado"
        }, 504

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
        RecursionError
    ):

        app.logger.warning(
            "Respuesta JSON inválida recibida desde Django"
        )

        return {
            "success": False,
            "message": "Error al procesar respuesta de Django"
        }, 502

    except Exception:

        app.logger.exception(
            "Error inesperado al enviar resultado a Django"
        )

        return {
            "success": False,
            "message": "Error interno del servidor"
        }, 500

# Nuevo endpoint para validar el evento XSS candidato
@app.route('/validar-reto', methods=['POST'])
def validar_reto():
    """
    Comprueba un evento candidato de XSS almacenado
    y lo envía a Django para su validación.
    """

    # Verificar el formato de la solicitud
    if not request.is_json:
        return jsonify({
            "success": False,
            "message": "Solicitud inválida: se requiere formato JSON"
        }), 400

    # Obtener y validar el contenido JSON
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Contenido JSON inválido"
        }), 400

    # Verificar la existencia del identificador
    if "nota_id" not in data:
        return jsonify({
            "success": False,
            "message": "Falta el campo nota_id"
        }), 400

    nota_id = data["nota_id"]

    # Validar tipo y rango del identificador
    if type(nota_id) is not int or not 1 <= nota_id <= 2**63 - 1:
        return jsonify({
            "success": False,
            "message": "Identificador de nota inválido"
        }), 400

    try:
        # Garantizar el cierre de la conexión SQLite
        with closing(get_db()) as conn:
            cursor = conn.cursor()

            cursor.execute(
                'SELECT id FROM notas_medicas WHERE id = ?',
                (nota_id,)
            )

            result = cursor.fetchone()

        # Comprobar que la nota existe
        if result is None:
            return jsonify({
                "success": False,
                "lab_id": "xss-stored",
                "nota_id": nota_id,
                "metodo": "xss_stored_alert",
                "message": "Nota no encontrada"
            }), 404

        # Aceptar el evento candidato a Django
        
        resultado, codigo_http = enviar_resultado_django(nota_id)
        return jsonify(resultado), codigo_http

    except sqlite3.Error:
        # Manejar errores de SQLite sin exponer detalles internos
        app.logger.exception(
            "Error SQLite al comprobar evento candidato XSS"
        )

        return jsonify({
            "success": False,
            "message": "Error interno del servidor"
        }), 500
    except Exception:
        # Manejar otros errores
        app.logger.exception(
            "Error inesperado al validar el evento candidato"
        )
        return jsonify({
            "success": False,
            "message": "Error interno del servidor"
        }), 500

if __name__ == '__main__':
    init_db()
    # Cambiar el host a 0.0.0.0 para que sea accesible desde Docker
    app.run(debug=True, host='0.0.0.0', port=5000)
