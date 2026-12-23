# ==========================================
# Python Virtual Environments
# ==========================================
.venv/
venv/
env/
ENV/

# ==========================================
# Python Cache and Compiled Files
# ==========================================
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.mypy_cache/
.ruff_cache/
.pyre/
.pytype/

# ==========================================
# Python Packaging and Build Artifacts
# ==========================================
build/
dist/
*.egg-info/
.eggs/
*.egg
pip-wheel-metadata/

# ==========================================
# Environment Variables and Secrets
# ==========================================
.env
.env.*
!.env.example
*.pem
*.key
secrets.json
credentials.json

# ==========================================
# ChromaDB Vector Database
# ==========================================
chrome_langchain_db/
chroma_db/
chroma/
chroma.sqlite3

# ==========================================
# Local AI Models and Model Artifacts
# ==========================================
models/
*.gguf
*.ggml
*.safetensors
*.bin
*.pt
*.pth
*.onnx

# ==========================================
# Logs and Temporary Files
# ==========================================
*.log
logs/
tmp/
temp/
*.tmp
*.bak

# ==========================================
# Jupyter Notebook Checkpoints
# ==========================================
.ipynb_checkpoints/

# ==========================================
# IDE Configuration
# ==========================================
.vscode/
.idea/

# ==========================================
# Operating System Files
# ==========================================
.DS_Store
Thumbs.db
desktop.ini

# ==========================================
# Streamlit Local Configuration
# ==========================================
.streamlit/secrets.toml

# ==========================================
# Test and Coverage Reports
# ==========================================
.coverage
.coverage.*
htmlcov/
coverage.xml
test-results/