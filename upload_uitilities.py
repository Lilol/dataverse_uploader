"""
Shared upload helpers and configuration for dataverse uploader scripts.
"""

import os
import subprocess
from var_dump import var_dump
from typing import Any

# import shared path settings from globals.py
from globals import DEFAULT_ROOT, ZIP_OUTPUT_DIR_NAME

curl_available = subprocess.run(["curl --version"], shell=True, capture_output=True).returncode == 0
curl_use_threshold = int(os.environ.get("DataverseMassUploaderCurlUseThreshold", 2 ** 25))
maximum_retry_count = int(os.environ.get("DataverseMassUploaderMaximumRetryCount", 10))
maximum_wait_between_retries = int(os.environ.get("DataverseMassUploaderMaximumWaitBetweenRetries", 60))

uploaded_files = 0
error_files = 0
total_errors = 0


def vp(level: int, message: str, obj: Any = None, args: Any = None) -> None:
    """Verbose print helper depending on args.verbosity."""
    if getattr(args, "verbosity", 0) >= level:
        print(message)
        if obj is not None:
            var_dump(obj)


def print_progress() -> None:
    print(f"Files uploaded: {uploaded_files}      Files failed to upload: {error_files}       Total errors: {total_errors}",
          end="\r", flush=True)


def success(filename: str, response: Any, args: Any) -> None:
    global uploaded_files
    vp(1, f"Successful upload: {filename}", None, args)
    vp(2, f"  Response message was: '{response}'", None, args)
    uploaded_files += 1


def error(filename: str, response_string: str, response: Any, args: Any) -> None:
    global total_errors
    print(f"\nError uploading {filename}")
    print(f"  Response message was: '{response_string}'")
    vp(3, "", response, args)
    total_errors += 1
    raise RuntimeError()


def upload_with_curl(filename: str, file_metadata: str, filesize: int, args: Any) -> None:
    vp(1, f"Size of {filename} is large ({filesize} bytes), uploading with curl.", None, args)
    command = (
        f'curl -f -H "X-Dataverse-key:{args.apiKey}" -X POST -F "file=@{filename}" '
        f'-F \'jsonData={file_metadata}\' "{args.baseUrl}/api/datasets/:persistentId/add?persistentId={args.dataset}"'
    )
    vp(2, "running command:\n" + command, None, args)
    response = subprocess.run(command, shell=True, capture_output=True)
    vp(2, "response:", response, args)
    if response.returncode != 0:
        error(filename, response.stdout.decode(errors="replace"), response, args)
    else:
        success(filename, response.stdout.decode(errors="replace"), args)
    print_progress()


def upload_with_pydataverse(filename: str, file_metadata: str, args: Any, api: Any) -> None:
    response = api.upload_datafile(args.dataset, filename, json_str=file_metadata, is_pid=True)
    # pyDataverse Response handling may differ; handle bytes/content access defensively
    status_code = getattr(response, "status_code", None)
    content = getattr(response, "_content", getattr(response, "content", b""))
    if status_code != 200:
        error(filename, content.decode(errors="replace") if isinstance(content, (bytes, bytearray)) else str(content), response,
              args)
    else:
        success(filename, content.decode(errors="replace") if isinstance(content, (bytes, bytearray)) else str(content), args)
    print_progress()


def upload(filesize: int, filename: str, file_metadata: str, args: Any, api: Any) -> None:
    if filesize >= curl_use_threshold:
        if not curl_available:
            raise NotImplementedError(
                f"ERROR: Not uploading {filename}: size is too big ({filesize} bytes), but curl is unavailable.")
        upload_with_curl(filename, file_metadata, filesize, args)
    else:
        upload_with_pydataverse(filename, file_metadata, args, api)
