#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════════
THE BRAIN - llama.cpp Server
═══════════════════════════════════════════════════════════════════════════════

This is the IMMORTAL component of Mortal Agent.
- Starts ONCE at system boot
- Loads the GGUF model into RAM (30-50 seconds)
- Keeps the model loaded FOREVER
- Listens for connections from the mortal agent.py

The key insight: We pay the model loading cost ONCE, then the model
stays in RAM between agent heartbeats.

Usage:
    python llama_server.py --config /opt/mortal_agent/config/config.yaml
    
Or run via systemd service (recommended).
═══════════════════════════════════════════════════════════════════════════════
"""

import argparse
import logging
import os
import signal
import sys
import yaml
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [BRAIN] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def start_llama_cpp_server(config: dict):
    """
    Start the llama.cpp server with model preloaded.
    
    This uses the llama-cpp-python server which keeps the model in memory.
    """
    from llama_cpp import LlamaServer
    
    brain_config = config['brain']
    
    model_path = brain_config['model_path']
    host = brain_config['host']
    port = brain_config['port']
    n_ctx = brain_config['n_ctx']
    n_gpu_layers = brain_config['n_gpu_layers']
    n_threads = brain_config['n_threads']
    
    # Verify model exists
    if not os.path.exists(model_path):
        logger.error(f"Model not found: {model_path}")
        sys.exit(1)
    
    logger.info("=" * 60)
    logger.info("THE BRAIN - Initializing llama.cpp Server")
    logger.info("=" * 60)
    logger.info(f"Model: {model_path}")
    logger.info(f"Server: http://{host}:{port}")
    logger.info(f"Context: {n_ctx} tokens")
    logger.info(f"GPU Layers: {n_gpu_layers}")
    logger.info(f"Threads: {n_threads}")
    logger.info("=" * 60)
    logger.info("Loading model into RAM (this takes 30-50 seconds)...")
    logger.info("After loading, model will STAY in RAM between agent heartbeats.")
    logger.info("=" * 60)
    
    # Create the server with model preloaded
    # The server will keep the model in memory
    server = LlamaServer(
        model_path=model_path,
        host=host,
        port=port,
        n_ctx=n_ctx,
        n_gpu_layers=n_gpu_layers,
        n_threads=n_threads,
        verbose=True
    )
    
    logger.info("Model loaded! Server ready for connections.")
    logger.info("The Brain is now IMMORTAL - model stays in RAM.")
    logger.info("Waiting for mortal agent.py heartbeats...")
    
    # Start the server (this blocks)
    server.run()


def start_tgi_server(config: dict):
    """
    Alternative: Start using TGI-style server via llama-cpp-python.
    
    This creates a server compatible with TGIServerProvider.
    """
    import subprocess
    
    brain_config = config['brain']
    
    model_path = brain_config['model_path']
    host = brain_config['host']
    port = brain_config['port']
    n_ctx = brain_config['n_ctx']
    n_gpu_layers = brain_config['n_gpu_layers']
    n_threads = brain_config['n_threads']
    
    # Verify model exists
    if not os.path.exists(model_path):
        logger.error(f"Model not found: {model_path}")
        sys.exit(1)
    
    logger.info("=" * 60)
    logger.info("THE BRAIN - Starting llama-server")
    logger.info("=" * 60)
    logger.info(f"Model: {model_path}")
    logger.info(f"Server: http://{host}:{port}")
    logger.info(f"Context: {n_ctx} tokens")
    logger.info(f"GPU Layers: {n_gpu_layers}")
    logger.info(f"Threads: {n_threads}")
    logger.info("=" * 60)
    
    # Use llama-server CLI (comes with llama-cpp-python)
    # This keeps model loaded and serves HTTP API
    cmd = [
        "python", "-m", "llama_cpp.server",
        "--model", model_path,
        "--host", host,
        "--port", str(port),
        "--n_ctx", str(n_ctx),
        "--n_gpu_layers", str(n_gpu_layers),
        "--n_threads", str(n_threads),
    ]
    
    logger.info(f"Starting server: {' '.join(cmd)}")
    logger.info("Model will stay loaded in RAM between agent heartbeats!")
    
    # This process stays running
    subprocess.run(cmd)


def main():
    parser = argparse.ArgumentParser(
        description="THE BRAIN - Immortal llama.cpp server for Mortal Agent"
    )
    parser.add_argument(
        "--config", "-c",
        default="/opt/mortal_agent/config/config.yaml",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["server", "tgi"],
        default="tgi",
        help="Server mode: 'server' uses LlamaServer, 'tgi' uses HTTP server"
    )
    
    args = parser.parse_args()
    
    # Load config
    config = load_config(args.config)
    
    # Handle graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Shutdown signal received. The Brain sleeps...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start server
    if args.mode == "server":
        start_llama_cpp_server(config)
    else:
        start_tgi_server(config)


if __name__ == "__main__":
    main()
