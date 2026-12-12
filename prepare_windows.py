"""Download recommended model cache using the same environment as the launcher."""
from windows_server import configure
import runpy
configure()
runpy.run_module("download_models", run_name="__main__")
