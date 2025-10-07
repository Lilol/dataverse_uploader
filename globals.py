"""
Project-wide path configuration.

Set environment variables to override defaults:
- DATAVERSE_MASS_UPLOADER_ROOT    -> DEFAULT_ROOT
- DATAVERSE_ZIP_OUTPUT_DIR        -> ZIP_OUTPUT_DIR_NAME
"""
import os

# Default directory where files/images live (can be overridden via env var)
DEFAULT_ROOT = os.environ.get(
    "DATAVERSE_MASS_UPLOADER_ROOT",
    r"D:\NextCloud\CloudDetection\kepek\png"
)

# Name (or path) for the folder where zip archives are written (relative to cwd unless absolute)
ZIP_OUTPUT_DIR_NAME = os.environ.get("DATAVERSE_ZIP_OUTPUT_DIR", "zips")

