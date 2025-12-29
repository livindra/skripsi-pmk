**Struktur Folder & Dataset**
### Dataset

- **datasets/FMD/**: berisi foto sapi yang terkena penyakit PMK (Penyakit Mulut dan Kuku)
- **datasets/Healthy/**: berisi foto sapi sehat

pmk_project/
│
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── config.py                   # Configuration settings
├── .env                        # Environment variables (optional)
│
├── static/
│   ├── css/
│   │   └── style.css          # Custom CSS
│   ├── js/
│   │   └── script.js          # Custom JavaScript
│   └── images/
│       ├── logo.png           # Logo aplikasi
│       └── favicon.ico        # Favicon
│
├── templates/
│   ├── base.html              # Base template
│   ├── index.html             # Halaman utama
│   ├── diagnosis.html         # Halaman diagnosis
│   ├── history.html           # Halaman riwayat
│   └── info.html              # Halaman informasi
│
├── models/
│   ├── __init__.py
│   └── database.py            # Database models & operations
│
├── services/
│   ├── __init__.py
│   ├── image_processor.py     # Image processing service
│   └── expert_system.py       # Expert system service
│
├── utils/
│   ├── __init__.py
│   └── helpers.py             # Helper functions
│
└── tests/                     # Unit tests
    ├── __init__.py
    ├── test_app.py
    ├── test_models.py
    └── test_services.py