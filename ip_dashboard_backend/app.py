from flask import Flask, request, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
import io
import pandas as pd
from docx import Document
from ip_analyzer import analyze_file
import uuid # For generating unique file IDs
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

# Configurations
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ip_dashboard.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['GENERATED_FILES_FOLDER'] = 'generated_files' # New folder for generated files
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['GENERATED_FILES_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)

# --- Database Models ---
class Intermediary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

class Case(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fir_number = db.Column(db.String(100), nullable=False)
    case_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    uploads = db.relationship('Upload', backref='case', lazy=True, cascade="all, delete-orphan")

class Upload(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'), nullable=False)
    intermediary_id = db.Column(db.Integer, db.ForeignKey('intermediary.id'), nullable=False)
    remarks = db.Column(db.String(255))
    filename = db.Column(db.String(255), nullable=False)
    intermediary = db.relationship('Intermediary')

# --- Database Initialization ---
with app.app_context():
    db.create_all()
    if not Intermediary.query.first():
        default_names = ["WhatsApp", "Google", "Facebook", "Twitter", "Instagram", "Telegram", "Other"]
        for name in default_names:
            db.session.add(Intermediary(name=name))
        db.session.commit()
        print("Default intermediaries seeded.")

# --- Helper function for generating JIO format ---
def generate_jio_format(ip_data_rows):
    """Generates content in JIO's TAB-separated format."""
    header = "TYPE\tVALUE\tFDATE\tFTIME\tTDATE\tTTIME"
    lines = [header]
    for row in ip_data_rows:
        # Assuming ip_data_rows contains 'TYPE', 'VALUE', 'FDATE', 'FTIME', 'TDATE', 'TTIME'
        # You might need to adjust column names based on your analyze_file output
        line = f"{row.get('TYPE', '')}\t{row.get('VALUE', '')}\t{row.get('FDATE', '')}\t{row.get('FTIME', '')}\t{row.get('TDATE', '')}\t{row.get('TTIME', '')}"
        lines.append(line)
    return "\n".join(lines)

# --- Helper function for generating Other TSPs format (DOCX with CSV content) ---
def generate_other_tsps_format(ip_data_rows, tsps, time_before, time_after):
    """Generates a DOCX with CSV-like content for other TSPs."""
    doc = Document()
    doc.add_heading('Request for Information', level=1)
    doc.add_paragraph(f"This request is for the following TSPs: {', '.join(tsps)}")
    doc.add_paragraph(f"Requested time window: {time_before} minutes before to {time_after} minutes after relevant events.")
    
    # Prepare data for CSV-like format
    # S.NO.,IP Address,Requested From Date,Requested From Time,Requested Till Date,Requested Till Time
    csv_lines = [
        "S.NO.,IP Address,Requested From Date,Requested From Time,Requested Till Date,Requested Till Time"
    ]
    for i, row in enumerate(ip_data_rows):
        # Assuming IP data rows have 'IP Address', 'From Date', 'From Time', 'Till Date', 'Till Time'
        # You might need to adjust column names based on your analyze_file output
        # For simplicity, using dummy dates/times if not present in analysis data
        ip_address = row.get('IP Address', row.get('VALUE', ''))
        
        # Example of converting YYYYMMDD and HHMMSS to DD-MM-YYYY and HH:MM
        # This part will need to be robustly implemented based on your analyze_file output
        fdate = row.get('FDATE', 'YYYYMMDD')
        ftime = row.get('FTIME', 'HHMMSS')
        tdate = row.get('TDATE', 'YYYYMMDD')
        ttime = row.get('TTIME', 'HHMMSS')

        # Basic formatting, assuming dates are YYYYMMDD and times HHMMSS
        formatted_fdate = f"{fdate[6:8]}-{fdate[4:6]}-{fdate[0:4]}" if len(fdate) == 8 else fdate
        formatted_ftime = f"{ftime[0:2]}:{ftime[2:4]}" if len(ftime) == 6 else ftime
        formatted_tdate = f"{tdate[6:8]}-{tdate[4:6]}-{tdate[0:4]}" if len(tdate) == 8 else tdate
        formatted_ttime = f"{ttime[0:2]}:{ttime[2:4]}" if len(ttime) == 6 else ttime

        csv_line = f"{i+1},{ip_address},{formatted_fdate} ,{formatted_ftime},{formatted_tdate} ,{formatted_ttime}"
        csv_lines.append(csv_line)
    
    doc.add_paragraph("\n".join(csv_lines))
    return doc

# --- API Endpoints ---
@app.route('/api/cases', methods=['GET'])
def get_cases():
    cases = Case.query.order_by(Case.created_at.desc()).all()
    return jsonify([{
        'id': c.id, 'fir_number': c.fir_number, 'case_name': c.case_name,
        'description': c.description, 'created_at': c.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'upload_count': len(c.uploads)
    } for c in cases])

@app.route('/api/cases', methods=['POST'])
def create_case():
    data = request.form
    if not data.get('fir_number') or not data.get('case_name'):
        return jsonify({'error': 'FIR/Case number and Case name are required.'}), 400

    new_case = Case(fir_number=data.get('fir_number'), case_name=data.get('case_name'), description=data.get('description'))
    db.session.add(new_case)
    db.session.commit()

    files = request.files.getlist('files')
    intermediaries = request.form.getlist('intermediaries')
    remarks = request.form.getlist('remarks')
    intermediary_map = {i.name: i.id for i in Intermediary.query.all()}

    for i, file in enumerate(files):
        if file and file.filename:
            filename = file.filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            intermediary_id = intermediary_map.get(intermediaries[i])
            if not intermediary_id:
                return jsonify({'error': f'Intermediary "{intermediaries[i]}" not found.'}), 400
            
            new_upload = Upload(case_id=new_case.id, intermediary_id=intermediary_id, remarks=remarks[i], filename=filename)
            db.session.add(new_upload)

    db.session.commit()
    return jsonify({'message': 'Case created successfully', 'case_id': new_case.id}), 201

@app.route('/api/analyze/<int:case_id>', methods=['POST'])
def analyze_case_for_display(case_id):
    case = Case.query.get_or_404(case_id)
    if not case.uploads:
        return jsonify([])

    all_ip_data = []
    ip_cache = {}
    for upload in case.uploads:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], upload.filename)
        try:
            ip_data_rows = analyze_file(file_path, ip_cache)
            for row in ip_data_rows:
                row['Source File'] = upload.filename
            all_ip_data.extend(ip_data_rows)
        except Exception as e:
            app.logger.error(f"Failed to analyze file {upload.filename}: {e}")
            continue
    return jsonify(all_ip_data)

# New endpoint to download selected IP logs as Excel
@app.route('/api/download_selected_ip_logs/<int:case_id>', methods=['POST'])
def download_selected_ip_logs(case_id):
    data = request.get_json()
    filenames_to_download = data.get('filenames', [])

    case = Case.query.get_or_404(case_id)
    
    all_ip_data = []
    ip_cache = {}
    for upload in case.uploads:
        if upload.filename in filenames_to_download:
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], upload.filename)
            try:
                ip_data_rows = analyze_file(file_path, ip_cache)
                # Filter analysis data to only include relevant columns for download if needed
                # For now, just extend all data
                all_ip_data.extend(ip_data_rows)
            except Exception as e:
                app.logger.error(f"Failed to analyze file {upload.filename} for download: {e}")
                continue
    
    if not all_ip_data:
        return jsonify({'error': 'No IP data found for selected files.'}), 400

    df = pd.DataFrame(all_ip_data)
    output_buffer = io.BytesIO()
    df.to_excel(output_buffer, index=False)
    output_buffer.seek(0)
    
    return send_file(output_buffer, as_attachment=True, download_name=f"case_{case.id}_Selected_IP_Logs.xlsx")


# New endpoint to GENERATE TSP Request (POST request)
@app.route('/api/generate_tsp_request/<int:case_id>', methods=['POST'])
def generate_tsp_request(case_id):
    data = request.get_json()
    time_before = int(data.get('time_before', 0))
    time_after = int(data.get('time_after', 0))
    tsps = data.get('tsps', [])

    print(f"DEBUG: Received TSPs: {tsps}") # DEBUG PRINT

    case = Case.query.get_or_404(case_id)

    # First, get all relevant IP data for the case
    all_ip_data = []
    ip_cache = {}
    for upload in case.uploads:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], upload.filename)
        try:
            ip_data_rows = analyze_file(file_path, ip_cache)
            all_ip_data.extend(ip_data_rows)
        except Exception as e:
            app.logger.error(f"Failed to analyze file {upload.filename} for TSP request generation: {e}")
            continue
    
    if not all_ip_data:
        return jsonify({'error': 'No IP data available to generate TSP request.'}), 400

    # Determine which format to generate
    file_content = None
    file_extension = None
    mime_type = None # Initialize mime_type
    
    if 'JIO' in tsps and len(tsps) == 1: # Only JIO selected
        print("DEBUG: Generating JIO (TXT) format.") # DEBUG PRINT
        file_content = generate_jio_format(all_ip_data)
        file_extension = 'txt'
        mime_type = 'text/plain'
    else: # Other broadband TSPs selected, or a mix (default to DOCX for complexity)
        print("DEBUG: Generating Other Broadband (DOCX) format.") # DEBUG PRINT
        # For a mix, you might want to generate multiple files or a more complex DOCX
        # For simplicity, if JIO is mixed with others, it will fall into the DOCX category
        doc_obj = generate_other_tsps_format(all_ip_data, tsps, time_before, time_after)
        
        output_buffer = io.BytesIO()
        doc_obj.save(output_buffer)
        output_buffer.seek(0)
        file_content = output_buffer.getvalue() # Get binary content
        file_extension = 'docx'
        mime_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'

    if file_content is None:
        return jsonify({'error': 'Failed to generate file content.'}), 500

    # Save the generated file temporarily and return its ID
    unique_file_id = str(uuid.uuid4())
    temp_filename = f"{unique_file_id}.{file_extension}"
    temp_filepath = os.path.join(app.config['GENERATED_FILES_FOLDER'], temp_filename)

    # Handle binary vs text content saving
    if file_extension == 'txt':
        with open(temp_filepath, 'w', encoding='utf-8') as f:
            f.write(file_content)
    else: # docx
        with open(temp_filepath, 'wb') as f:
            f.write(file_content)

    return jsonify({'message': 'File generated successfully', 'file_id': unique_file_id, 'file_extension': file_extension, 'mime_type': mime_type}), 200

# New endpoint to DOWNLOAD the generated TSP Request file
@app.route('/api/download_generated_tsp_file/<string:file_id>', methods=['GET'])
def download_generated_tsp_file(file_id):
    # Find the file in the generated_files folder based on file_id (prefix)
    # We need to know the extension to serve it correctly
    found_file = None
    for filename in os.listdir(app.config['GENERATED_FILES_FOLDER']):
        if filename.startswith(file_id):
            found_file = filename
            break
    
    if not found_file:
        return jsonify({'error': 'Generated file not found.'}), 404

    file_path = os.path.join(app.config['GENERATED_FILES_FOLDER'], found_file)
    
    # Determine mime type based on extension
    file_extension = found_file.split('.')[-1]
    if file_extension == 'txt':
        mime_type = 'text/plain'
    elif file_extension == 'docx':
        mime_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    else:
        mime_type = 'application/octet-stream' # Default for unknown types

    return send_file(file_path, as_attachment=True, download_name=found_file, mimetype=mime_type)


# Existing endpoint for general analysis report (Excel) - Renamed for clarity
@app.route('/api/download_analysis_report/<int:case_id>', methods=['GET'])
def download_analysis_report(case_id):
    case = Case.query.get_or_404(case_id)
    all_ip_data = []
    ip_cache = {}
    for upload in case.uploads:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], upload.filename)
        try:
            ip_data_rows = analyze_file(file_path, ip_cache)
            all_ip_data.extend(ip_data_rows)
        except Exception as e:
            app.logger.error(f"Failed to analyze file {upload.filename} for report: {e}")
            continue
    
    if not all_ip_data:
        return jsonify({'error': 'No IP data to generate a report.'}), 400

    df = pd.DataFrame(all_ip_data)
    output_buffer = io.BytesIO()
    df.to_excel(output_buffer, index=False)
    output_buffer.seek(0)
    
    return send_file(output_buffer, as_attachment=True, download_name=f"case_{case.id}_IP_Analysis_Report.xlsx")

# Existing endpoint for generic TSP request (Word) - This can be deprecated or repurposed
# if the new generate_tsp_request endpoint covers all needs.
# For now, keeping it as is, but it's not used by the new frontend logic.
@app.route('/api/download_tsp_request/<int:case_id>', methods=['GET'])
def download_tsp_request(case_id):
    case = Case.query.get_or_404(case_id)
    doc = Document()
    doc.add_heading(f'Generic Request for Information - Case: {case.case_name}', 0)
    doc.add_paragraph("This is a generic TSP request document. Please refer to the generated specific requests for detailed information.")
    
    file_stream = io.BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    return send_file(file_stream, as_attachment=True, download_name=f"case_{case.id}_Generic_TSP_Request.docx")

@app.route('/api/cases/<int:case_id>', methods=['DELETE'])
def delete_case(case_id):
    case = Case.query.get_or_404(case_id)
    
    # Delete associated uploaded files
    for upload in case.uploads:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], upload.filename))
        except OSError as e:
            app.logger.error(f"Error deleting uploaded file {upload.filename}: {e}")
    
    # Delete associated generated files (if any exist for this case)
    # This might require linking generated files to cases in the DB
    # For now, a simpler approach: iterate all generated files and check if they match case ID prefix
    # (This is less robust; better to store generated file info in DB linked to case)
    # For a more robust solution, you'd have a 'GeneratedFile' model linked to 'Case'
    for filename in os.listdir(app.config['GENERATED_FILES_FOLDER']):
        if filename.startswith(f"case_{case_id}_"): # Assuming generated files are named with case_id prefix
             try:
                os.remove(os.path.join(app.config['GENERATED_FILES_FOLDER'], filename))
             except OSError as e:
                app.logger.error(f"Error deleting generated file {filename}: {e}")

    db.session.delete(case)
    db.session.commit()
    
    return jsonify({'message': f'Case {case_id} deleted successfully.'})

if __name__ == '__main__':
    app.run(debug=True)

