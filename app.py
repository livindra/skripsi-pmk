"""
Main Flask application for PMK Diagnosis System
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from flask import Flask, render_template, request, jsonify, send_file, Response
from flask_cors import CORS
import logging

# Import project modules
from config import config
from models.database import Database
from services.image_prosessor import PMKImageProcessor
from services.expert_system import ForwardChainingEngine
from utils.helpers import create_response, validate_image_file, generate_case_id

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pmk_system.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(config['development'])

# Enable CORS
CORS(app)


# Initialize services (MySQL)
db = Database(
    host=app.config['MYSQL_HOST'],
    user=app.config['MYSQL_USER'],
    password=app.config['MYSQL_PASSWORD'],
    database=app.config['MYSQL_DB']
)
image_processor = PMKImageProcessor({
    'image_size': app.config['IMAGE_SIZE'],
    'detection_threshold': app.config['DETECTION_THRESHOLD']
})
expert_system = ForwardChainingEngine()

# Create necessary directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/uploads', exist_ok=True)

# ==================== ROUTES ====================

# --- Confusion Matrix Helper ---
def compute_confusion_matrix(history, disease_labels):
    # disease_labels: list of all possible disease names
    # history: list of dicts with 'disease' and 'ground_truth' (if available)
    # If ground_truth is not available, use 'disease' as both prediction and truth (for demo)
    matrix = {label: {l: 0 for l in disease_labels} for label in disease_labels}
    for item in history:
        pred = item.get('disease')
        truth = item.get('ground_truth', item.get('disease'))  # fallback: use prediction as truth
        if pred in disease_labels and truth in disease_labels:
            matrix[truth][pred] += 1
    return matrix

# --- Confusion Matrix API ---
@app.route('/api/confusion-matrix', methods=['GET'])
def get_confusion_matrix():
    """Get confusion matrix for diagnosis evaluation"""
    try:
        # Get all possible disease labels from rules
        rules = db.get_all_rules()
        disease_labels = sorted(list({rule['disease_name'] for rule in rules}))
        # Get history (limit 1000 for performance)
        history = db.get_diagnosis_history(limit=1000)
        # For demo, assume ground_truth = disease (no manual label yet)
        matrix = compute_confusion_matrix(history, disease_labels)
        return jsonify(create_response(
            success=True,
            data={
                'labels': disease_labels,
                'matrix': matrix
            },
            message="Confusion matrix generated"
        ))
    except Exception as e:
        logger.error(f"Error generating confusion matrix: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify(create_response(
        success=True,
        message="PMK Diagnosis System is running",
        data={
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        }
    ))

@app.route('/api/symptoms', methods=['GET'])
def get_symptoms():
    """Get all symptoms"""
    try:
        symptoms = db.get_all_symptoms()
        return jsonify(create_response(
            success=True,
            data=symptoms,
            message=f"Retrieved {len(symptoms)} symptoms"
        ))
    except Exception as e:
        logger.error(f"Error getting symptoms: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/process-image', methods=['POST'])
def process_image():
    """Process uploaded image for symptom detection"""
    try:
        if 'image' not in request.files:
            return jsonify(create_response(
                success=False,
                error="No image file provided",
                code=400
            ))
        
        file = request.files['image']
        if file.filename == '':
            return jsonify(create_response(
                success=False,
                error="No file selected",
                code=400
            ))

        # Simpan file gambar ke folder uploads
        uploads_dir = os.path.join(app.root_path, 'static', 'uploads')
        os.makedirs(uploads_dir, exist_ok=True)
        filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
        file_path = os.path.join(uploads_dir, filename)
        file.save(file_path)
        rel_image_path = os.path.join('static', 'uploads', filename)

        # Read file content
        with open(file_path, 'rb') as f:
            image_bytes = f.read()

        # Validate image
        validation = validate_image_file(image_bytes)
        if not validation['valid']:
            return jsonify(create_response(
                success=False,
                error=validation['message'],
                code=400
            ))

        # Process image
        processed_bytes, detected_symptoms, analysis = image_processor.process_image(image_bytes)

        if not processed_bytes:
            return jsonify(create_response(
                success=False,
                error="Failed to process image",
                code=500
            ))

        # Convert processed image to base64
        processed_b64 = image_processor.bytes_to_base64(processed_bytes)

        # Ambil gejala tambahan dari form-data (bisa berupa JSON string atau list)
        additional_symptoms = request.form.get('additional_symptoms')
        if additional_symptoms:
            try:
                import json as _json
                if isinstance(additional_symptoms, str):
                    additional_symptoms = _json.loads(additional_symptoms)
            except Exception:
                additional_symptoms = []
        else:
            additional_symptoms = []

        # Gabungkan gejala hasil deteksi gambar dan gejala tambahan user
        all_symptoms = list(set(detected_symptoms + additional_symptoms))

        # Diagnosis dengan forward chaining
        additional_info = {}  # Bisa diisi info lain jika perlu
        diagnosis_result = expert_system.diagnose(all_symptoms, additional_info)

        # Simpan ke tabel history
        diagnosis_result['created_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        diagnosis_result['image_path'] = rel_image_path
        try:
            diagnosis_id = db.save_diagnosis(diagnosis_result)
        except Exception as db_error:
            logger.warning(f"Failed to save diagnosis to database: {str(db_error)}")
            diagnosis_id = None

        # Simpan analisis gambar ke diagnosis_image
        analysis_id = None
        try:
            analysis_id = db.save_image_analysis({
                'diagnosis_id': diagnosis_id,
                'original_image': image_bytes,
                'processed_image': processed_bytes,
                'detected_symptoms': detected_symptoms,
                'analysis_result': analysis,
                'processing_time': 0.0
            })
        except Exception as db_err:
            logger.error(f"Failed to save image analysis: {db_err}")

        # Get symptom names
        symptom_names = []
        for symptom_id in detected_symptoms:
            symptom = db.get_symptom_by_id(symptom_id)
            if symptom:
                symptom_names.append(symptom['name'])

        return jsonify(create_response(
            success=True,
            data={
                'processed_image': f"data:image/jpeg;base64,{processed_b64}",
                'detected_symptoms': detected_symptoms,
                'detected_symptom_names': symptom_names,
                'analysis': analysis,
                'detected_count': len(detected_symptoms),
                'image_path': rel_image_path,
                'diagnosis_id': diagnosis_id,
                'analysis_id': analysis_id,
                'all_symptoms': all_symptoms,
                'diagnosis_result': diagnosis_result
            },
            message="Image processed and diagnosis completed"
        ))
        
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/diagnose', methods=['POST'])
def diagnose():
    """Perform diagnosis"""
    try:
        data = request.json
        if not data:
            return jsonify(create_response(
                success=False,
                error="No data provided",
                code=400
            ))
        
        symptoms = data.get('symptoms', [])
        if not symptoms:
            return jsonify(create_response(
                success=False,
                error="No symptoms provided",
                code=400
            ))
        
        additional_info = data.get('additional_info', {})
        
        # Validate symptoms
        validation = expert_system.validate_symptoms(symptoms)
        if not validation['is_valid']:
            return jsonify(create_response(
                success=False,
                error=f"Invalid symptoms: {validation['invalid']}",
                code=400
            ))
        
        # Perform diagnosis
        diagnosis_result = expert_system.diagnose(symptoms, additional_info)
        
        # Generate case ID if not present
        if not diagnosis_result.get('case_id'):
            diagnosis_result['case_id'] = generate_case_id()

        # Pastikan field sesuai dengan kolom tabel history
        diagnosis_result['created_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # Mapping disease ke diseases jika perlu
        if 'disease' in diagnosis_result:
            diagnosis_result['diseases'] = diagnosis_result['disease']
        # Pastikan patient_id ada (jika tidak, isi string kosong)
        if 'patient_id' not in diagnosis_result:
            diagnosis_result['patient_id'] = ''

        # Ambil image_path dari request jika ada (hasil upload gambar)
        if 'image_path' in data:
            diagnosis_result['image_path'] = data['image_path']

        # Save to database
        try:
            diagnosis_id = db.save_diagnosis(diagnosis_result)
            diagnosis_result['id'] = diagnosis_id
        except Exception as db_error:
            logger.warning(f"Failed to save diagnosis to database: {str(db_error)}")
            diagnosis_result['id'] = None
        
        return jsonify(create_response(
            success=True,
            data=diagnosis_result,
            message="Diagnosis completed successfully"
        ))
        
    except Exception as e:
        logger.error(f"Error in diagnosis: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/history', methods=['GET'])
def get_history():
    """Get diagnosis history"""
    try:
        limit = request.args.get('limit', 20, type=int)
        history = db.get_history(limit)
        
        return jsonify(create_response(
            success=True,
            data=history,
            message=f"Retrieved {len(history)} history items"
        ))
    except Exception as e:
        logger.error(f"Error getting history: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/history/<int:history_id>', methods=['GET'])
def get_history_detail(history_id):
    """Get detailed history"""
    try:
        diagnosis = db.get_diagnosis_by_id(history_id)
        if not diagnosis:
            return jsonify(create_response(
                success=False,
                error="Diagnosis not found",
                code=404
            ))
        
        # Parse JSON fields
        diagnosis['symptoms'] = expert_system.json_deserialize(diagnosis['symptoms'])
        diagnosis['additional_info'] = expert_system.json_deserialize(diagnosis['additional_info'])
        diagnosis['recommendations'] = expert_system.json_deserialize(diagnosis['recommendations'])
        
        return jsonify(create_response(
            success=True,
            data=diagnosis,
            message="Diagnosis details retrieved"
        ))
    except Exception as e:
        logger.error(f"Error getting history detail: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """Get system statistics"""
    try:
        stats = db.get_statistics()
        
        return jsonify(create_response(
            success=True,
            data=stats,
            message="Statistics retrieved"
        ))
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/rules', methods=['GET'])
def get_rules():
    """Get all inference rules"""
    try:
        rules = db.get_all_rules()
        
        return jsonify(create_response(
            success=True,
            data=rules,
            message=f"Retrieved {len(rules)} rules"
        ))
    except Exception as e:
        logger.error(f"Error getting rules: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.route('/api/export/<int:history_id>', methods=['GET'])
def export_report(history_id):
    """Export diagnosis report"""
    try:
        diagnosis = db.get_diagnosis_by_id(history_id)
        if not diagnosis:
            return jsonify(create_response(
                success=False,
                error="Diagnosis not found",
                code=404
            ))
        
        # Parse JSON fields
        symptoms = expert_system.json_deserialize(diagnosis['symptoms'])
        recommendations = expert_system.json_deserialize(diagnosis['recommendations'])
        
        # Create HTML report
        html_report = f"""
        <!DOCTYPE html>
        <html lang="id">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Laporan Diagnosis PMK - {diagnosis['case_id']}</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .header {{ border-bottom: 3px solid #dc3545; padding-bottom: 20px; margin-bottom: 30px; }}
                .section {{ margin-bottom: 30px; }}
                .confidence-badge {{ font-size: 1.2rem; padding: 5px 15px; }}
                @media print {{
                    .no-print {{ display: none; }}
                    body {{ margin: 20px; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1 class="text-danger">🐄 Laporan Diagnosis PMK</h1>
                    <p class="text-muted">Sistem Pakar Diagnosis Penyakit Mulut dan Kuku pada Sapi</p>
                </div>
                
                <div class="section">
                    <h3>Informasi Diagnosis</h3>
                    <table class="table table-bordered">
                        <tr><th width="30%">ID Kasus</th><td>{diagnosis['case_id']}</td></tr>
                        <tr><th>Tanggal</th><td>{diagnosis['date']}</td></tr>
                        <tr><th>Diagnosis</th><td>{diagnosis['disease']}</td></tr>
                        <tr><th>Tingkat Kepercayaan</th>
                            <td>
                                <span class="badge {'bg-success' if diagnosis['confidence'] >= 80 else 'bg-warning' if diagnosis['confidence'] >= 60 else 'bg-danger'} confidence-badge">
                                    {diagnosis['confidence']}%
                                </span>
                            </td>
                        </tr>
                    </table>
                </div>
                
                <div class="section">
                    <h3>Gejala yang Ditemukan</h3>
                    <div class="row">
                        {''.join(f'<div class="col-md-6"><div class="alert alert-info">{symptom}</div></div>' for symptom in symptoms)}
                    </div>
                </div>
                
                <div class="section">
                    <h3>Rekomendasi Penanganan</h3>
                    <ol class="list-group">
                        {''.join(f'<li class="list-group-item">{rec}</li>' for rec in recommendations)}
                    </ol>
                </div>
                
                <div class="mt-5 text-muted">
                    <p>Laporan ini dihasilkan secara otomatis oleh Sistem Pakar Diagnosis PMK.</p>
                    <p>Konsultasikan dengan dokter hewan untuk tindakan lebih lanjut.</p>
                    <p class="no-print">
                        <button class="btn btn-primary" onclick="window.print()">🖨️ Cetak Laporan</button>
                        <button class="btn btn-secondary" onclick="window.close()">❌ Tutup</button>
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return Response(
            html_report,
            mimetype='text/html',
            headers={'Content-Disposition': f'attachment;filename=diagnosis_{diagnosis["case_id"]}.html'}
        )
        
    except Exception as e:
        logger.error(f"Error exporting report: {str(e)}")
        return jsonify(create_response(
            success=False,
            error=str(e),
            code=500
        ))

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify(create_response(
        success=False,
        error="Endpoint not found",
        code=404
    )), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify(create_response(
        success=False,
        error="Internal server error",
        code=500
    )), 500

# ==================== MAIN ENTRY POINT ====================

if __name__ == '__main__':
    # Initialize database
    try:
        db.init_tables()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
    
    # Print startup information
    print("=" * 70)
    print("SISTEM PAKAR DIAGNOSIS PENYAKIT MULUT DAN KUKU (PMK) PADA SAPI")
    print("=" * 70)
    print(f"Version: 1.0.0")
    # print(f"Environment: Development")
    print(f"Database: {app.config['MYSQL_DB']} at {app.config['MYSQL_HOST']}")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Server running at: http://localhost:5000")
    print("=" * 70)
    print("Endpoints:")
    print("  GET  /              - Main application interface")
    print("  GET  /api/health    - Health check")
    print("  GET  /api/symptoms  - Get all symptoms")
    print("  POST /api/process-image - Process image for symptom detection")
    print("  POST /api/diagnose  - Perform diagnosis")
    print("  GET  /api/history   - Get diagnosis history")
    print("  GET  /api/stats     - Get system statistics")
    print("  GET  /api/rules     - Get inference rules")
    print("=" * 70)
    print("Press Ctrl+C to stop the server")
    print("=" * 70)
    
    # Run Flask app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )