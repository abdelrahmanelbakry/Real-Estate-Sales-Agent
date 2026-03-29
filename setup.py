"""Setup script for Real Estate AI Valuation Pipeline."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="real-estate-ai-valuation",
    version="1.0.0",
    author="Real Estate AI Team",
    author_email="team@realestate-ai.com",
    description="AI-powered real estate valuation and sales assistance pipeline",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/real-estate-ai-valuation",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Office/Business :: Financial",
    ],
    python_requires=">=3.11",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=8.2.2",
            "pytest-asyncio>=0.23.7",
            "pytest-mock>=3.14.0",
            "pytest-cov>=5.0.0",
            "pytest-xdist>=3.6.1",
            "black>=24.4.2",
            "flake8>=7.1.0",
            "mypy>=1.10.1",
            "isort>=5.13.2",
            "coverage>=7.6.1",
            "httpx>=0.27.0",
            "aiofiles>=23.2.1",
            "respx>=0.21.1",
            "faker>=24.18.1",
            "factory-boy==3.3.0",
        ],
        "docs": [
            "sphinx>=7.4.7",
            "sphinx-rtd-theme>=2.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "real-estate-pipeline=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.json", "*.yaml", "*.yml", "*.md", "*.txt"],
    },
    zip_safe=False,
)
