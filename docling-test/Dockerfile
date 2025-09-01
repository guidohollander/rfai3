FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Install JupyterLab / Notebook
RUN pip install --no-cache-dir \
    jupyterlab \
    notebook \
    ipywidgets

# Install Docling (latest from GitHub main branch)
RUN pip install --no-cache-dir git+https://github.com/DS4SD/docling.git@main

RUN python -c "import docling; from docling.models import ocr; ocr.ensure_models_downloaded()"

# Expose Jupyter port
EXPOSE 8888

# Set workdir
WORKDIR /workspace

# Default command: start Jupyter Lab
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
