# IP Address Analysis Dashboard

A comprehensive full-stack web application designed for cybercrime investigations, specifically engineered to analyze IP addresses and timestamps from diverse file formats (HTML, PDF, TXT) from platforms like Facebook, WhatsApp, and Google.

## Problem Statement

In modern cybercrime investigations, especially those involving widely used platforms like Facebook, WhatsApp, and Google, analyzing logs containing IP addresses and timestamps is a crucial step in tracing activities and identifying suspects. However, these logs are typically provided in diverse formats such as HTML, PDF, and TXT, and are often unstructured or inconsistently formatted, making manual extraction tedious and error-prone. Investigators must not only extract IP addresses and their associated timestamps but also perform essential tasks like converting timestamps from UTC to IST and retrieving ISP or geolocation details for deeper context. This project addresses these challenges by automating the entire workflow—extraction, parsing, time zone conversion, data enrichment, and presentation—through a Python-based backend script and an intuitive frontend dashboard. The goal is to streamline digital evidence handling and accelerate the investigative process through intelligent automation and visualization.

## Methodology

The solution is built using Python for the backend processing and a modern React-based interface for the frontend. The methodology includes the following steps:

- **Extract text** from PDF, HTML, and TXT using libraries like PyMuPDF, BeautifulSoup, and native file handling
- **Parse extracted lines** using regular expressions and JSON parsing where necessary
- **Detect IP addresses** and associated ports and match them with corresponding timestamps
- **Convert UTC timestamps** into IST using `datetime` and `pytz`
- **Perform IP lookups** using the `ipinfo.io` API to obtain ISP, country, and proxy classification
- **Save structured data** into Excel for reporting purposes using Pandas
- **Provide interactive dashboard** for investigators to manage, analyse, and download data

## Analysis

Upon running the backend scripts on sample datasets, the following analysis observations were made:

1. All file types were successfully processed without manual intervention
2. IP addresses embedded in complex formats (e.g., [2401:abcd:1234...]:37156) were parsed accurately
3. Matching of timestamps and IPs maintained logical consistency even with scattered ordering in logs
4. UTC to IST conversion matched exact forensic requirements
5. Use of ipinfo.io enriched the raw data with meaningful attributes such as organization (ISP), country, and proxy usage
6. Frontend interface displayed results in a manner suitable for courtroom evidence documentation and investigative work

## Findings

1. Over 95% of IP entries successfully mapped to an ISP and country of origin
2. Proxy detection flagged several connections as VPN, TOR, or Hosting-based access
3. Logs from WhatsApp and Facebook were parsed without format-related issues
4. The Excel output was verified to be directly usable for legal or operational reporting
5. Frontend allowed multiple case entries, seamless toggling, and a future-ready design for map integration

## How to Run the Project

### Prerequisites

-   **Node.js and npm:** Required for the frontend. You can download from [nodejs.org](https://nodejs.org/).
-   **Python:** Required for the backend. You can download from [python.org](https://python.org/).

### Step 1: Install Dependencies (Only needs to be done once)

Open a terminal in the `dissertation` folder and run:
```bash
npm run install-deps
```
This will install both backend and frontend dependencies automatically.

### Step 2: Start the Full Application

In the same terminal, run:
```bash
npm start
```
This will start both the backend server and frontend application simultaneously. The dashboard will automatically open in your web browser, usually at `http://localhost:3000`.

### Alternative: Run Frontend and Backend Separately

If you prefer to run them separately, you can use:
- **Backend:** `npm run backend`
- **Frontend:** `npm run frontend`

The application is now running and ready to use!

## Features

### Core Functionality
- **Multi-format Support**: Process HTML, PDF, and TXT files containing IP logs
- **Intelligent Parsing**: Extract IP addresses and timestamps from complex log formats
- **Time Zone Conversion**: Automatically convert UTC timestamps to IST for forensic analysis
- **IP Intelligence**: Enrich data with ISP information, geolocation, and proxy detection
- **Export Capabilities**: Generate Excel reports suitable for legal documentation

### Technical Features
- **Automated Workflow**: End-to-end processing without manual intervention
- **High Accuracy**: 95%+ success rate in IP-to-ISP mapping
- **Proxy Detection**: Identify VPN, TOR, and hosting-based connections
- **Interactive Dashboard**: Professional interface for case management
- **Real-time Processing**: Immediate analysis and visualization

## Technology Stack

### Backend
- **Python 3.x**: Core processing language
- **Flask**: Web framework for API endpoints
- **PyMuPDF**: PDF text extraction
- **BeautifulSoup4**: HTML parsing
- **Pandas**: Data manipulation and Excel export
- **Requests**: API integration for IP lookups
- **pytz**: Time zone handling

### Frontend
- **React 18**: Modern UI framework
- **Axios**: HTTP client for API communication
- **CSS3**: Responsive styling
- **HTML5**: Semantic markup

### APIs & Services
- **ipinfo.io**: IP intelligence and geolocation data

## Project Structure

```
dissertation/
├── ip_dashboard_backend/
│   ├── app.py                 # Flask application and API endpoints
│   ├── ip_analyzer.py         # Core IP analysis logic
│   ├── requirements.txt       # Python dependencies
│   └── uploads/               # File upload directory
├── ip_dashboard_frontend/
│   ├── src/
│   │   ├── App.js            # Main React component
│   │   ├── ScanForm.js       # File upload interface
│   │   └── ScanResults.js    # Results display component
│   ├── public/               # Static assets
│   └── package.json          # Frontend dependencies
├── package.json              # Root project configuration
└── README.md                 # Project documentation
```

## API Endpoints

### POST `/api/analyze`
Upload and analyze files containing IP logs.

**Request**: `multipart/form-data`
- `file`: File to analyze (PDF, HTML, TXT)

**Response**: JSON object containing:
- Extracted IP addresses with timestamps
- ISP and geolocation data
- Proxy classification
- IST-converted timestamps

### GET `/api/download/<filename>`
Download generated Excel reports.

## Configuration

### Environment Variables
- `IPINFO_TOKEN`: API token for ipinfo.io (optional for enhanced features)

### Supported File Formats
- **PDF**: Text-based PDF documents
- **HTML**: Web pages and HTML reports
- **TXT**: Plain text log files

## Contributing

This project is designed for academic and forensic research purposes. Contributions are welcome in the following areas:
- Additional file format support
- Enhanced IP intelligence features
- UI/UX improvements
- Performance optimizations

## License

This project is licensed under the MIT License - see the repository for details.

## Acknowledgments

- ipinfo.io for providing IP intelligence services
- Open-source community for the tools and libraries used in this project