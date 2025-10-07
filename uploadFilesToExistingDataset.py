"""
Mass upload files to an existing dataset in a Harvard Dataverse.
"""

import argparse
import json
import os
import time
from functools import partial
from os.path import join, isfile

from pyDataverse.api import NativeApi

from upload_uitilities import maximum_retry_count, error_files, total_errors, vp, upload, \
    maximum_wait_between_retries
from zip_images import scan_and_zip

# import default paths from globals
from globals import DEFAULT_ROOT, ZIP_OUTPUT_DIR_NAME

_csv = partial(str.split, sep=",")


def main() -> None:
    argparser = argparse.ArgumentParser(description="Mass upload files to existing dataset in a Harvard Dataverse.")
    argparser.add_argument("-d", "--dataset", dest="dataset", required=True, help="Dataset pid to upload to.")
    argparser.add_argument("-u", "--dataverseBaseUrl", dest="base_url", required=True, help="Dataverse base URL.")
    argparser.add_argument("-k", "--apiKey", dest="api_key", default=os.environ.get("DataverseApiKey"),
                           help="Dataverse API key/token; or set DataverseApiKey env var")
    argparser.add_argument("-v", "--verbose", dest="verbosity", action="count", default=0, help="Verbosity level.")
    argparser.add_argument("--description", dest="description", help="File description to set for all files.")
    argparser.add_argument("--tags", dest="tags", type=_csv, help="Comma delimited list of file tags")
    argparser.add_argument("infile", nargs="+",
                           help="The name(s) of the file(s) to upload, or a directory to scan for zip files.")
    args = argparser.parse_args()

    if not args.api_key:
        print("ERROR: API key/token must be defined either on the command line or in an environment variable.")
        argparser.print_usage()
        return

    api = NativeApi(args.base_url, args.api_key)

    # use provided infile[0] as root dir if it is a directory, otherwise fall back to DEFAULT_ROOT
    provided = args.infile[0]
    root_dir = provided if os.path.isdir(provided) else DEFAULT_ROOT

    # ensure output path for created zips exists (use ZIP_OUTPUT_DIR_NAME from globals)
    output_path = os.path.join(os.getcwd(), ZIP_OUTPUT_DIR_NAME)
    os.makedirs(output_path, exist_ok=True)

    # produce zip archives (scan_and_zip handles uploading each archive after creation)
    scan_and_zip(root_dir, output_path, root_dir, args, api)

    # Collect zip files in output_path and upload any remaining zip files (if not already uploaded)
    for filename in os.listdir(output_path):
        if not filename.lower().endswith(".zip"):
            continue
        filepath = join(output_path, filename)
        if not isfile(filepath):
            continue

        if total_errors > 0:
            time.sleep(0.1)  # small delay after errors
        filesize = os.lstat(filepath).st_size
        file_metadata = {"filename": filename, "directoryLabel": "total_sky_images"}
        file_metadata_json = json.dumps(file_metadata)
        vp(1, f"File size: {filesize}", None, args)

        current_upload_errors = 0
        upload_success = False
        while not upload_success:
            try:
                upload(filesize, filepath, file_metadata_json, args, api)
                upload_success = True
            except NotImplementedError as e:
                print(e)
                break
            except RuntimeError:
                current_upload_errors += 1
                if current_upload_errors > maximum_retry_count:
                    # increment error_files counter in module if desired; keep state handling minimal here
                    break
                retry_delay = min(2 ** (current_upload_errors - 1), maximum_wait_between_retries)
                print(f"Retrying upload of {filename} after waiting {retry_delay} seconds.")
                time.sleep(retry_delay)

    print()  # newline for progress output


if __name__ == "__main__":
    main()
