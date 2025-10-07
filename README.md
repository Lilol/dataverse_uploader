# dataverse_uploader

Python utilities to download files from and mass-upload files to a Harvard Dataverse instance. Includes helpers to zip many images into archive files for batch upload.

Contents
- downloadDatasetFiles.py — download all files from an existing dataset by PID.
- uploadFilesToExistingDataset.py — mass upload files (or archives) to an existing dataset.
- zip_images.py — recursively create zip archives from a directory (used by the uploader).
- upload_uitilities.py — shared upload helpers and configuration.
- requirements.txt — basic Python packages (additionally you need pyDataverse and var_dump).

Prerequisites
- Python 3.8+
- pip
- Optional: curl (used for large transfers)
- Python packages:
  - pyDataverse
  - var_dump
  - plus any packages listed in requirements.txt

Install
1. Install system prerequisites (curl if you plan to use it).
2. Install Python requirements:
   pip install -r requirements.txt
3. Install additional required packages:
   pip install pyDataverse var_dump

Configuration / Environment variables
- DataverseApiKey — (optional) API token. If not provided on the command line, scripts will read this environment variable.
- DataverseMassUploaderCurlUseThreshold — (optional) override threshold (bytes) when to prefer curl over pyDataverse for uploads. Default is set inside upload_uitilities.py.
- DataverseMassUploaderMaximumRetryCount — (optional) maximum retry attempts for uploads.
- DataverseMassUploaderMaximumWaitBetweenRetries — (optional) maximum wait between retries (seconds).

Project path settings (globals.py)
- New file: C:\work\dataverse_uploader\globals.py
  - DEFAULT_ROOT: default root directory where image/files live (used if you don't pass a directory to the uploader).
  - ZIP_OUTPUT_DIR_NAME: name (or path) for the folder where zip archives will be created (relative to cwd unless you set an absolute path).
- You can modify these values directly in globals.py or set the corresponding environment variables:
  - DATAVERSE_MASS_UPLOADER_ROOT overrides DEFAULT_ROOT
  - DATAVERSE_ZIP_OUTPUT_DIR overrides ZIP_OUTPUT_DIR_NAME

Examples
- To change defaults without editing code, set environment variables and then run the scripts:
  - Windows (PowerShell):
    $Env:DATAVERSE_MASS_UPLOADER_ROOT = "C:\data\images"
    $Env:DATAVERSE_ZIP_OUTPUT_DIR = "my_zips"
  - Linux/macOS:
    export DATAVERSE_MASS_UPLOADER_ROOT="/home/user/images"
    export DATAVERSE_ZIP_OUTPUT_DIR="my_zips"

Notes
- Scripts currently include some hard-coded paths (e.g. root paths in uploader and zip scripts). Adjust those paths or pass appropriate arguments where supported.
- curl is optional but recommended for large file transfers. If curl is not available and a file exceeds the threshold, the uploader will raise an error.

Usage

1) Download all files from a dataset
- Script: downloadDatasetFiles.py
- Purpose: download every file from the dataset's latest version.
- Example:
  python downloadDatasetFiles.py -d <dataset_pid> -u https://dataverse.example.edu -k <API_TOKEN>
- Options:
  - -d / --dataset : dataset persistent identifier (required)
  - -u / --dataverseBaseUrl : base URL of the Dataverse instance (required)
  - -k / --apiKey : API token (or set DataverseApiKey env var)
  - -o / --overwrite-existing : overwrite files on disk if sizes differ

2) Mass upload files to an existing dataset
- Script: uploadFilesToExistingDataset.py
- Purpose: create zip archives (via zip_images.py) and upload them to a dataset or upload files from a directory.
- Example:
  python uploadFilesToExistingDataset.py -d <dataset_pid> -u https://dataverse.example.edu -k <API_TOKEN> <file-or-directory>
- Common options:
  - -d / --dataset : dataset persistent identifier (required)
  - -u / --dataverseBaseUrl : base URL of the Dataverse instance (required)
  - -k / --apiKey : API token (or set DataverseApiKey env var)
  - -v / --verbose : increase verbosity (repeat for more verbosity)
  - --description : set a description applied to uploaded files
  - --tags : comma-separated tags/categories for uploaded files (e.g. Data, Code, Documentation)
- Note: The uploader scripts may currently use configured `root` paths inside the files. Edit those variables or replace with CLI-driven paths if you need different behavior.

3) Create zip archives of images (helper)
- Script: zip_images.py
- Purpose: scan directories and create zip archives that contain up to a configurable number of files (default set in the script).
- Example (from within repo):
  python zip_images.py
- The upload pipeline in uploadFilesToExistingDataset.py calls scan_and_zip(...) to produce and upload archives automatically.

Troubleshooting
- If uploads fail due to rate/rapid calls, the code includes retry logic and backoff controlled by environment variables and constants in upload_uitilities.py.
- If you see PermissionError when removing a zip after upload on Windows, the uploader waits and retries removal.

Contributing / Modifying
- The code contains Windows-style paths by default. If you use Linux/macOS, update the path variables or pass relative paths via the scripts that accept file/directory args.
- Consider adding argparse options to zip_images.py to make it more portable and avoid editing source paths.

License
- No license file included. Add a LICENSE to the repository if you plan to publish or share this project.
