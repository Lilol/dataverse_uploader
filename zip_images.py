"""
Scan a directory tree and create zip archives, uploading each archive via provided upload helpers.
"""

import json
import os
import zipfile
import time
from typing import Optional

from upload_uitilities import maximum_retry_count, maximum_wait_between_retries, vp, upload
from globals import DEFAULT_ROOT, ZIP_OUTPUT_DIR_NAME

MAX_FILE_COUNT = 1000
_zip_count = 0
_files_so_far = 0
_zip_file: Optional[zipfile.ZipFile] = None


def upload_zip_file(filename: str, args, api) -> None:
    file_metadata = {"filename": filename, "directoryLabel": "total_sky_images"}
    file_metadata_json = json.dumps(file_metadata)
    filesize = os.lstat(filename).st_size
    vp(1, f"File size: {filesize}", None, args)
    current_upload_errors = 0
    upload_success = False
    while not upload_success:
        try:
            upload(filesize, filename, file_metadata_json, args, api)
            upload_success = True
        except NotImplementedError as e:
            print(e)
            break
        except RuntimeError:
            current_upload_errors += 1
            if current_upload_errors > maximum_retry_count:
                break
            retry_delay = min(2 ** (current_upload_errors - 1), maximum_wait_between_retries)
            print(f"Retrying upload of {filename} after waiting {retry_delay} seconds.")
            time.sleep(retry_delay)


def scan_and_zip(root: str, output_path: str, path: str, args, api) -> None:
    """
    Walk `path` (a subtree of `root`) and write zip archives to `output_path`.
    Each archive will be uploaded via upload_zip_file() when closed.
    """
    global _zip_count, _files_so_far, _zip_file

    for current_dir, subdirs, files in os.walk(path):
        for filename in files:
            if _files_so_far % MAX_FILE_COUNT == 0:
                if _zip_file is not None:
                    _zip_file.close()
                    print(f"File writing is done: {_zip_file.filename}")
                    upload_zip_file(_zip_file.filename, args, api)
                    try:
                        os.remove(_zip_file.filename)
                    except PermissionError:
                        time.sleep(10)
                        try:
                            os.remove(_zip_file.filename)
                        except PermissionError:
                            pass

                zip_path = os.path.join(output_path, f"archive_{_zip_count}.zip")
                _zip_file = zipfile.ZipFile(zip_path, "w")
                _files_so_far = 0
                _zip_count += 1

            orig_file_path = os.path.join(current_dir, filename)
            _files_so_far += 1
            _zip_file.write(orig_file_path, os.path.relpath(orig_file_path, root))

        # recurse into subdirs using current_dir so nested walking is correct
        for subdir in subdirs:
            scan_and_zip(root, output_path, os.path.join(current_dir, subdir), args, api)


if __name__ == "__main__":
    # Example invocation when running directly; uses DEFAULT_ROOT and ZIP_OUTPUT_DIR_NAME from globals.py
    scan_and_zip(DEFAULT_ROOT, os.path.join(os.getcwd(), ZIP_OUTPUT_DIR_NAME), DEFAULT_ROOT, None, None)
