#!/usr/bin/env python3
"""
Mortal Agent - Self-evolving AI agent with ephemeral execution

Installation:
    pip install .
    # or
    pip install git+https://github.com/YOUR_USERNAME/mortal-agent.git
"""

from setuptools import setup, find_packages

setup(
    name="mortal-agent",
    version="0.1.0",
    author="Your Name",
    author_email="your@email.com",
    description="Self-evolving AI agent with ephemeral execution - designed for minimal hardware",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/bxck75/mortal-agent-v2",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.10",
    install_requires=[
        "llama-cpp-python>=0.2.0",
        "llama-cpp-agent>=0.2.0",
        "pyyaml>=6.0",
        "psutil>=5.9.0",
        "requests>=2.28.0",
        "python-telegram-bot>=20.0",
    ],
    entry_points={
        "console_scripts": [
            "mortal-agent=agent:main",
            "mortal-chat=chat:main",
            "mortal-telegram=telegram_bot:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
